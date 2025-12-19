from __future__ import annotations

import uuid
import sqlite3
import hashlib
import base64
import binascii
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

import chromadb
import torch
from sentence_transformers import SentenceTransformer

import importlib.util
from pathlib import Path as _Path
from urllib.parse import urlparse


# --- INICIO: CLASS DE CONTROLE DE ESTADO (DATA LAKE EM ARQUIVO) ---
class ArticleTracker:
    """
    Gerencia estado no SQLite e salva imagens (Data Lake) no sistema de arquivos.
    """
    
    def __init__(self, db_root_path: Path):
        # Pasta raiz onde fica o DB e a pasta de imagens
        self.root_path = db_root_path
        self.db_path = self.root_path / "article_tracker.db"
        
        # Cria a pasta para salvar as imagens
        self.images_dir = self.root_path / "images_lake"
        self.images_dir.mkdir(parents=True, exist_ok=True)

        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.execute('PRAGMA journal_mode=WAL;') 
        self.cursor = self.conn.cursor()
        self._setup_db()

    def _setup_db(self):
        # Tabela híbrida: Metadados + Caminho do Arquivo de Imagem
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS processed_articles (
                url_hash TEXT PRIMARY KEY,
                url TEXT,
                collection_name TEXT,
                title TEXT,
                full_text TEXT,
                html_raw TEXT,
                screenshot_path TEXT, 
                processed_at TIMESTAMP
            )
        ''')
        self.conn.commit()

    def _get_hash(self, url: str) -> str:
        return hashlib.md5(url.encode('utf-8')).hexdigest()

    def _save_image_to_disk(self, b64_string: str, file_name: str) -> str:
        """
        Converte Base64 para arquivo PNG e salva no disco.
        Retorna o caminho relativo do arquivo ou string vazia se falhar.
        """
        if not b64_string:
            return ""

        try:
            # Limpeza: remove o cabeçalho "data:image/png;base64," se existir
            if "base64," in b64_string:
                b64_string = b64_string.split("base64,")[1]
            
            # Decodifica e salva
            image_data = base64.b64decode(b64_string)
            file_path = self.images_dir / f"{file_name}.png"
            
            with open(file_path, "wb") as f:
                f.write(image_data)
            
            # Retorna caminho relativo para salvar no banco (melhor para portabilidade)
            return f"images_lake/{file_name}.png"
            
        except (binascii.Error, OSError) as e:
            print(f"⚠️ Erro ao salvar imagem {file_name}: {e}")
            return ""

    def filter_new_articles(self, articles: List[Dict], collection_name: str) -> List[Dict]:
        """Retorna apenas os artigos que ainda não estão no DB para esta coleção."""
        new_articles = []
        self.cursor.execute(
            'SELECT url_hash FROM processed_articles WHERE collection_name = ?', 
            (collection_name,)
        )
        existing_hashes = {row[0] for row in self.cursor.fetchall()}

        for article in articles:
            url = article.get("url", "")
            if not url: continue
            
            url_hash = self._get_hash(url)
            if url_hash not in existing_hashes:
                new_articles.append(article)
        
        return new_articles

    def mark_batch_as_processed(self, articles: List[Dict], collection_name: str):
        """Salva metadados no SQLite e imagens no disco."""
        data = []
        now = datetime.now()
        
        for article in articles:
            url = article.get("url", "")
            if url:
                url_hash = self._get_hash(url)
                
                # 1. Processa a imagem (Salva no Disco)
                b64_img = article.get("screenshot", "")
                saved_path = ""
                if b64_img:
                    saved_path = self._save_image_to_disk(b64_img, url_hash)

                # 2. Prepara dados para o SQLite
                data.append((
                    url_hash,
                    url,
                    collection_name,
                    article.get("title", ""),
                    article.get("body", ""),
                    article.get("html_content", ""),
                    saved_path,  # Salvamos o caminho, não o binário gigante
                    now
                ))
        
        if data:
            self.cursor.executemany('''
                INSERT OR IGNORE INTO processed_articles 
                (url_hash, url, collection_name, title, full_text, html_raw, screenshot_path, processed_at) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', data)
            self.conn.commit()

    def clear_history(self, collection_name: str):
        # Limpa o histórico do banco para permitir reprocessamento total se necessário
        self.cursor.execute('DELETE FROM processed_articles WHERE collection_name = ?', (collection_name,))
        self.conn.commit()

    def close(self):
        self.conn.close()
# --- FIM: CLASS DE CONTROLE DE ESTADO ---


def _load_chunks_class() -> type:
    """Carrega dinamicamente a classe Chunks."""
    chunks_file = _Path(__file__).resolve().parent.parent / "chunks.py"
    if not chunks_file.exists():
        chunks_file = _Path(__file__).resolve().parent / "impressos" / "chunks.py"
    
    if not chunks_file.exists():
        raise FileNotFoundError(f"Chunks module not found at {chunks_file}")
    
    spec = importlib.util.spec_from_file_location("chunks_module", str(chunks_file))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, "Chunks")

Chunks = _load_chunks_class()


def _resolve_db_path(db_path: Optional[str | Path] = None) -> Path:
    if db_path:
        p = Path(db_path)
    else:
        p = Path.cwd() / "chroma_db"
    
    p.mkdir(parents=True, exist_ok=True)
    return p


def build_collection_from_articles(
    articles: List[Dict[str, object]],
    collection_name: str,
    db_path: Optional[str | Path] = None,
    chunk_size: int = 5000,
    overlap_size: int = 1000,
    reset_collection: bool = True,
    one_chunk_per_article: bool = True,
) -> Dict[str, object]:
    
    if not articles:
        return {"chunks_saved": 0, "collection_name": collection_name}

    db_path = _resolve_db_path(db_path)
    
    # Inicializa Tracker (agora criando pastas de imagens também)
    tracker = ArticleTracker(db_path)
    client = chromadb.PersistentClient(path=str(db_path))

    if reset_collection:
        print(f"⚠️ Reset collection ativado. Limpando coleção '{collection_name}'...")
        try:
            client.delete_collection(name=collection_name)
            tracker.clear_history(collection_name)
        except Exception:
            pass

    try:
        collection = client.get_collection(name=collection_name)
    except Exception:
        collection = client.create_collection(name=collection_name, metadata={"source": "web-scrape"})

    # --- FILTRAGEM ---
    articles_to_process = articles
    if not reset_collection:
        print(f"🔍 Verificando duplicatas entre {len(articles)} artigos...")
        articles_to_process = tracker.filter_new_articles(articles, collection_name)
        skipped_count = len(articles) - len(articles_to_process)
        if skipped_count > 0:
            print(f"⏩ Pulando {skipped_count} artigos já processados.")
    
    if not articles_to_process:
        print("✅ Nenhum artigo novo para processar.")
        tracker.close()
        return {"chunks_saved": 0, "collection_name": collection_name, "total_documents": collection.count()}

    print(f"⚙️ Processando {len(articles_to_process)} novos artigos...")
    
    chunker = Chunks(chunk_size=chunk_size, overlap_size=overlap_size)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    modelo = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2", device=device)

    all_chunks = []
    successful_articles = []

    for idx, article in enumerate(articles_to_process, start=1):
        body = article.get("body", "") or ""
        title = article.get("title", "") or ""
        url = article.get("url", "") or ""
        pub_date = article.get("pub_date")

        if not url: continue

        text = f"{title}\n\n{body}" if title else body
        
        try:
            site = urlparse(url).netloc
        except Exception:
            site = ''

        source_info = {
            "source": "web-article",
            "source_file": url,
            "site": site,
            "page_number": idx,
            "title": title,
            "author": article.get("author"),
            "pub_date": (pub_date.isoformat() if hasattr(pub_date, 'isoformat') else str(pub_date)) if pub_date else None,
            "url": url,
            "body_length": len(body or ""),
        }
        
        if one_chunk_per_article:
            chunk_list = [{
                'chunk_id': 0,
                'chunk_text': text,
                'chunk_size': len(text),
                'total_chunks': 1,
                'chunk_start_char': 0,
                'source_info': source_info
            }]
        else:
            chunk_list = chunker.create_chunks_with_metadata(text, source_info)

        if chunk_list:
            all_chunks.extend(chunk_list)
            successful_articles.append(article)

    if not all_chunks:
        tracker.close()
        return {"chunks_saved": 0, "collection_name": collection_name}

    documents = [c["chunk_text"] for c in all_chunks]
    embeddings = modelo.encode(documents).tolist()
    ids = [str(uuid.uuid4()) for _ in all_chunks]

    def _sanitize_metadata(entry: Dict[str, object]) -> Dict[str, object]:
        out: Dict[str, object] = {}
        for k, v in entry.items():
            if k == "chunk_text": continue
            if v is None: continue
            if isinstance(v, (str, int, float, bool)):
                out[k] = v
            else:
                out[k] = str(v)
        return out

    metadatas = [ _sanitize_metadata(dict(c)) for c in all_chunks ]

    collection.add(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)

    # --- SALVA NO DATA LAKE (IMAGENS EM ARQUIVO + METADADOS NO SQLITE) ---
    tracker.mark_batch_as_processed(successful_articles, collection_name)
    tracker.close()

    return {
        "chunks_saved": len(all_chunks), 
        "collection_name": collection_name, 
        "total_documents": collection.count(),
        "new_articles_processed": len(successful_articles)
    }


def build_and_generate(
    articles: List[Dict[str, object]],
    collection_name: str,
    model: str = "gemini-2.5-flash",
    db_path: Optional[str | Path] = None,
    chunk_size: int = 5000,
    overlap_size: int = 1000,
    reset_collection: bool = True,
    topicos_arquivo: Optional[str | Path] = None,
    one_chunk_per_article: bool = True,
) -> Dict[str, object]:
    result = build_collection_from_articles(
        articles,
        collection_name=collection_name,
        db_path=db_path,
        chunk_size=chunk_size,
        overlap_size=overlap_size,
        reset_collection=reset_collection,
        one_chunk_per_article=one_chunk_per_article,
    )
    if result.get("chunks_saved", 0) == 0:
        return {**result, "analysis": None}

    try:
        from .impressos.pipeline import generate_analysis
    except Exception as exc: 
        result["analysis"] = None
        result["analysis_error"] = f"impressos.pipeline not available: {exc}"
        return result

    try:
        analysis_text = generate_analysis(result["collection_name"], model=model, topicos_arquivo=topicos_arquivo)
        result["analysis"] = analysis_text
    except Exception as exc:
        result["analysis"] = None
        result["analysis_error"] = str(exc)

    return result
