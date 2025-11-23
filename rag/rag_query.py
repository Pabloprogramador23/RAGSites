"""
RAG Query System - Sistema de perguntas sobre artigos coletados.

Permite ao usuário fazer perguntas naturais como:
- "Quais os principais temas do dia de hoje sobre a Prefeitura de Fortaleza?"
- "No site O Povo quais foram as principais notícias de hoje?"
- "O que saiu sobre economia essa semana?"
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime, timedelta

import chromadb
from sentence_transformers import SentenceTransformer
from django.utils import timezone


class RAGRetriever:
    """Busca semântica em chunks de artigos com filtros de metadados."""
    
    def __init__(self, db_path: Optional[str | Path] = None):
        """
        Inicializa o sistema de busca RAG.
        
        Args:
            db_path: Caminho para o banco ChromaDB (usa BASE_DIR/chroma_db se não especificado)
        """
        self.db_path = self._resolve_db_path(db_path)
        self.client = chromadb.PersistentClient(path=str(self.db_path))
        
        # Carregar modelo de embeddings (mesmo usado na indexação)
        print("🔄 Carregando modelo de embeddings...")
        self.modelo = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
        print("✅ Modelo carregado!")
    
    def detect_time_range(self, question: str) -> int:
        """Detecta quantos dias para trás buscar baseado na pergunta do usuário.
        
        Usa análise de texto simples para detectar expressões temporais comuns.
        
        Args:
            question: Pergunta do usuário
        
        Returns:
            Número de dias para trás (0 = só hoje, 7 = semana, 30 = mês)
        """
        question_lower = question.lower()
        
        # Mapeamento de expressões temporais
        if any(word in question_lower for word in ["semana", "últimos 7 dias", "ultimos 7 dias", "7 dias"]):
            return 7
        elif any(word in question_lower for word in ["mês", "últimos 30 dias", "ultimos 30 dias", "30 dias", "último mês", "ultimo mes"]):
            return 30
        elif any(word in question_lower for word in ["últimos 3 dias", "ultimos 3 dias", "3 dias"]):
            return 3
        elif any(word in question_lower for word in ["ontem", "yesterday"]):
            return 1
        elif any(word in question_lower for word in ["hoje", "today", "dia", "últimas horas", "ultimas horas"]):
            return 0
        
        # Default: buscar só no dia mais recente
        return 0
    
    def _resolve_db_path(self, db_path: Optional[str | Path]) -> Path:
        """Resolve o caminho do banco ChromaDB."""
        if db_path:
            return Path(db_path)
        try:
            from django.conf import settings
            if settings.configured:
                return Path(settings.BASE_DIR) / "chroma_db"
        except Exception:
            pass
        return Path.cwd() / "chroma_db"
    
    def list_collections(self) -> List[str]:
        """Lista todas as coleções disponíveis."""
        collections = self.client.list_collections()
        return [c.name for c in collections]
    
    def search(
        self,
        query_text: str,
        collection_name: Optional[str] = None,
        n_results: int = 5,
        site_filter: Optional[str] = None,
        date_filter: Optional[datetime] = None,
        date_range_days: int = 1,
        auto_detect_time_range: bool = True,
    ) -> List[Dict[str, object]]:
        """
        Busca chunks relevantes baseado na query.
        
        Args:
            query_text: Pergunta do usuário
            collection_name: Nome da coleção específica ou None para buscar em todas as coleções da data mais recente
            n_results: Número de chunks a retornar POR COLEÇÃO
            site_filter: Filtrar por site específico (ex: "www.opovo.com.br")
            date_filter: Data para filtrar artigos (usa hoje se None)
            date_range_days: Quantos dias incluir na busca (padrão: 1 dia)
            auto_detect_time_range: Se True, detecta o período temporal da pergunta automaticamente
        
        Returns:
            Lista de dicts com {text, metadata, distance} ordenados por relevância
        """
        # Detectar período temporal da pergunta
        if auto_detect_time_range and not collection_name:
            detected_days = self.detect_time_range(query_text)
            if detected_days > 0:
                print(f"🕒 Detectado período: últimos {detected_days} dias")
                date_range_days = detected_days
        
        # Gerar embedding da query UMA VEZ
        query_embedding = self.modelo.encode([query_text]).tolist()
        
        # Construir filtros de metadados
        where_filter = self._build_where_filter(site_filter, date_filter, date_range_days)
        
        all_chunks = []
        
        # Se collection_name foi especificada, buscar só nela
        if collection_name:
            collections_to_search = [collection_name]
        else:
            # Buscar em TODAS as coleções do período especificado
            collections_to_search = self._get_latest_collections(days_back=date_range_days)
            if not collections_to_search:
                print("❌ Nenhuma coleção encontrada no ChromaDB")
                return []
        
        print(f"🔍 Buscando em {len(collections_to_search)} coleção(ões)")
        
        # Buscar em cada coleção
        for col_name in collections_to_search:
            try:
                collection = self.client.get_collection(name=col_name)
            except Exception as e:
                print(f"⚠️ Coleção '{col_name}' não encontrada: {e}")
                continue
            
            # Executar busca
            try:
                results = collection.query(
                    query_embeddings=query_embedding,
                    n_results=n_results,
                    include=["documents", "distances", "metadatas"],
                    where=where_filter if where_filter else None,
                )
                
                # Formatar resultados
                if results["documents"] and len(results["documents"][0]) > 0:
                    for idx, (doc, metadata, distance) in enumerate(
                        zip(
                            results["documents"][0],
                            results["metadatas"][0],
                            results["distances"][0],
                        )
                    ):
                        all_chunks.append({
                            "text": doc,
                            "metadata": metadata,
                            "distance": distance,
                            "relevance_score": 1 - distance,
                            "collection": col_name,
                        })
            except Exception as e:
                print(f"⚠️ Erro ao buscar na coleção '{col_name}': {e}")
                continue
        
        # Ordenar TODOS os chunks por relevância (menor distância = maior relevância)
        all_chunks.sort(key=lambda x: x["distance"])
        
        # Retornar apenas os top N mais relevantes de TODAS as coleções
        return all_chunks[:n_results * 2]  # Retornar um pouco mais para ter variedade
    
    def _get_latest_collection(self) -> Optional[str]:
        """Retorna a coleção mais recente baseada no nome (formato: pipeline_YYYYMMDD).
        
        DEPRECATED: Use _get_latest_collections() para buscar em múltiplas coleções.
        """
        collections = self._get_latest_collections()
        return collections[0] if collections else None
    
    def _get_latest_collections(self, days_back: int = 0) -> List[str]:
        """Retorna TODAS as coleções das datas mais recentes (formato: pipeline_YYYYMMDD).
        
        Args:
            days_back: Quantos dias para trás incluir (0 = só hoje, 7 = última semana, 30 = último mês)
        
        Isso permite buscar em todos os jornais/sites de múltiplos dias.
        """
        collections = self.list_collections()
        if not collections:
            return []
        
        # Filtrar coleções web (não de impressos)
        web_collections = [c for c in collections if any(
            prefix in c for prefix in ["povo_", "ascom_", "blog_", "oestadoce_", "otimista_", "ibandce_", "opiniaoce_"]
        )]
        
        if not web_collections:
            return [collections[-1]]  # Fallback para última coleção qualquer
        
        # Extrair datas das coleções (formato: pipeline_YYYYMMDD)
        collections_with_dates = []
        for col in web_collections:
            try:
                # Extrai a data do final do nome
                date_str = col.split("_")[-1]
                if len(date_str) == 8 and date_str.isdigit():  # YYYYMMDD
                    collections_with_dates.append((col, date_str))
            except Exception:
                continue
        
        if not collections_with_dates:
            return web_collections[-1:]
        
        # Ordenar por data (mais recente primeiro)
        collections_with_dates.sort(key=lambda x: x[1], reverse=True)
        
        if days_back == 0:
            # Pegar apenas a data mais recente
            latest_date = collections_with_dates[0][1]
            latest_collections = [col for col, date in collections_with_dates if date == latest_date]
            print(f"📅 Data mais recente: {latest_date} ({len(latest_collections)} coleções)")
            return latest_collections
        else:
            # Pegar as últimas N datas únicas
            unique_dates = sorted(list(set(date for col, date in collections_with_dates)), reverse=True)
            
            # Calcular quantas datas precisamos (aproximado, pois pode não ter coleta todos os dias)
            target_dates = unique_dates[:min(days_back + 1, len(unique_dates))]
            
            selected_collections = [col for col, date in collections_with_dates if date in target_dates]
            
            print(f"📅 Buscando em {len(target_dates)} datas: {', '.join(target_dates)}")
            print(f"📚 Total: {len(selected_collections)} coleções")
            
            return selected_collections
    
    def _build_where_filter(
        self,
        site_filter: Optional[str],
        date_filter: Optional[datetime],
        date_range_days: int,
    ) -> Optional[Dict]:
        """Constrói filtro WHERE para ChromaDB."""
        conditions = []
        
        # Filtro por site
        if site_filter:
            # Normalizar site (remover www., http://, etc)
            site_clean = site_filter.lower().replace("www.", "").replace("http://", "").replace("https://", "").strip("/")
            conditions.append({"site": {"$contains": site_clean}})
        
        # Filtro por data (não implementado diretamente no ChromaDB - precisa filtrar depois)
        # ChromaDB não suporta filtros de data nativamente bem, então vamos filtrar por collection name
        
        if len(conditions) == 0:
            return None
        elif len(conditions) == 1:
            return conditions[0]
        else:
            return {"$and": conditions}
    
    def get_collections_by_date(self, target_date: Optional[datetime] = None) -> List[str]:
        """Retorna coleções de uma data específica (formato: pipeline_YYYYMMDD)."""
        if target_date is None:
            target_date = timezone.now()
        
        date_str = target_date.strftime("%Y%m%d")
        collections = self.list_collections()
        
        return [c for c in collections if date_str in c]
    
    def _get_collections_by_date_range(self, date_start: str, date_end: str) -> List[str]:
        """Retorna coleções dentro de um intervalo de datas.
        
        Args:
            date_start: Data inicial em formato YYYY-MM-DD (ou vazio para sem limite)
            date_end: Data final em formato YYYY-MM-DD (ou vazio para hoje)
        
        Returns:
            Lista de nomes de coleções no intervalo
        """
        from datetime import datetime
        
        collections = self.list_collections()
        
        # Filtrar coleções web
        web_collections = [c for c in collections if any(
            prefix in c for prefix in ["povo_", "ascom_", "blog_", "oestadoce_", "otimista_", "ibandce_", "opiniaoce_"]
        )]
        
        # Extrair coleções com datas
        collections_with_dates = []
        for col in web_collections:
            try:
                date_str = col.split("_")[-1]
                if len(date_str) == 8 and date_str.isdigit():  # YYYYMMDD
                    collections_with_dates.append((col, date_str))
            except Exception:
                continue
        
        if not collections_with_dates:
            return []
        
        # Converter datas do usuário para YYYYMMDD
        if date_start:
            try:
                start_dt = datetime.strptime(date_start, "%Y-%m-%d")
                start_str = start_dt.strftime("%Y%m%d")
            except ValueError:
                start_str = "00000000"
        else:
            start_str = "00000000"  # Sem limite inferior
        
        if date_end:
            try:
                end_dt = datetime.strptime(date_end, "%Y-%m-%d")
                end_str = end_dt.strftime("%Y%m%d")
            except ValueError:
                end_str = "99999999"
        else:
            end_str = "99999999"  # Sem limite superior
        
        # Filtrar coleções no intervalo
        filtered_collections = [
            col for col, date_str in collections_with_dates
            if start_str <= date_str <= end_str
        ]
        
        print(f"📅 Período: {date_start or 'início'} até {date_end or 'hoje'}")
        print(f"📚 Encontradas {len(filtered_collections)} coleções")
        
        return filtered_collections


class RAGAugmentation:
    """Geração de prompts otimizados para consultas RAG."""
    
    @staticmethod
    def generate_prompt(query_text: str, chunks: List[Dict[str, object]]) -> str:
        """
        Gera prompt formatado para o LLM com contexto dos chunks.
        
        Args:
            query_text: Pergunta do usuário
            chunks: Lista de chunks retornados pela busca
        
        Returns:
            Prompt formatado para o Gemini
        """
        # Extrair textos e metadados
        chunk_texts = []
        for idx, chunk in enumerate(chunks, 1):
            text = chunk.get("text", "")
            metadata = chunk.get("metadata", {})
            
            # Formatar chunk com metadados relevantes
            site = metadata.get("site", "Desconhecido")
            title = metadata.get("title", "")
            author = metadata.get("author", "")
            url = metadata.get("url", "")
            
            chunk_header = f"[Fonte {idx}: {site}"
            if title:
                chunk_header += f" - {title}"
            if author:
                chunk_header += f" | Autor: {author}"
            chunk_header += "]"
            
            chunk_texts.append(f"{chunk_header}\n{text}")
        
        # Juntar chunks
        separador = "\n\n" + "="*80 + "\n\n"
        chunks_formatados = f"Conhecimento Coletado\n{'='*80}\n\n{separador.join(chunk_texts)}"
        
        # Gerar prompt
        prompt = f"""Você é um assistente especializado em análise de notícias e clipping jornalístico.

Responda à pergunta do usuário em português (pt-br) usando APENAS as informações fornecidas nos chunks de notícias abaixo.

INSTRUÇÕES:
1. Combine informações de múltiplas fontes quando relevante
2. Cite as fontes mencionando o site/jornal quando possível
3. Se houver dados conflitantes, mencione isso
4. Use formatação Markdown para facilitar a leitura
5. Se as informações fornecidas NÃO forem suficientes para responder, diga claramente: 
   "Não encontrei informações suficientes sobre isso nos artigos coletados."

<chunks>
{chunks_formatados}
</chunks>

<query>
{query_text}
</query>

Resposta:"""
        
        return prompt


class RAGGeneration:
    """Interface para gerar respostas usando Gemini."""
    
    def __init__(self, model: str = "gemini-2.5-flash"):
        """
        Inicializa o gerador com Gemini.
        
        Args:
            model: Nome do modelo Gemini a usar
        """
        from dotenv import load_dotenv
        load_dotenv()
        
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            # Tentar pegar do Django settings
            try:
                from django.conf import settings
                api_key = getattr(settings, "GEMINI_API_KEY", None)
            except Exception:
                pass
        
        if not api_key:
            raise ValueError("GEMINI_API_KEY não configurada no .env ou Django settings")
        
        from google import genai
        self.client = genai.Client(api_key=api_key)
        self.model = model
    
    def generate(self, prompt: str) -> str:
        """
        Gera resposta usando Gemini.
        
        Args:
            prompt: Prompt completo com contexto e pergunta
        
        Returns:
            Resposta do modelo
        """
        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
            )
            return response.text
        except Exception as e:
            return f"❌ Erro ao gerar resposta: {e}"


class RAGPipeline:
    """Pipeline completo RAG: Retrieval → Augmentation → Generation."""
    
    def __init__(self, db_path: Optional[str | Path] = None, model: str = "gemini-2.5-flash"):
        """
        Inicializa pipeline RAG completo.
        
        Args:
            db_path: Caminho para ChromaDB
            model: Modelo Gemini a usar
        """
        self.retriever = RAGRetriever(db_path)
        self.augmentation = RAGAugmentation()
        self.generation = RAGGeneration(model)
    
    def query(
        self,
        question: str,
        collection_name: Optional[str] = None,
        n_results: int = 5,
        site_filter: Optional[str] = None,
        date_filter: Optional[datetime] = None,
        return_chunks: bool = False,
    ) -> Dict[str, object]:
        """
        Executa query RAG completa.
        
        Args:
            question: Pergunta do usuário
            collection_name: Coleção específica (auto-detecta se None)
            n_results: Número de chunks a buscar
            site_filter: Filtrar por site (ex: "opovo.com.br")
            date_filter: Filtrar por data
            return_chunks: Se True, retorna também os chunks usados
        
        Returns:
            Dict com {answer, chunks (opcional), metadata}
        """
        print(f"🔍 Buscando chunks relevantes para: '{question}'")
        
        # 1. RETRIEVAL - Buscar chunks relevantes
        chunks = self.retriever.search(
            query_text=question,
            collection_name=collection_name,
            n_results=n_results,
            site_filter=site_filter,
            date_filter=date_filter,
        )
        
        if not chunks:
            return {
                "answer": "❌ Não encontrei artigos relevantes para responder sua pergunta.",
                "chunks": [],
                "metadata": {
                    "chunks_found": 0,
                    "collections_searched": 0,
                    "sources": [],
                },
            }
        
        # Contar quantas coleções diferentes foram usadas
        collections_used = list(set(chunk.get("collection", "") for chunk in chunks))
        sources_used = list(set(chunk.get("metadata", {}).get("site", "") for chunk in chunks))
        
        print(f"✅ Encontrados {len(chunks)} chunks de {len(collections_used)} coleção(ões)")
        print(f"📰 Sites: {', '.join(sources_used)}")
        
        # 2. AUGMENTATION - Gerar prompt otimizado
        prompt = self.augmentation.generate_prompt(question, chunks)
        
        # 3. GENERATION - Gerar resposta com Gemini
        print("🤖 Gerando resposta com Gemini...")
        answer = self.generation.generate(prompt)
        
        result = {
            "answer": answer,
            "metadata": {
                "chunks_found": len(chunks),
                "collections_searched": len(collections_used),
                "collections": collections_used,
                "sources": sources_used,
                "model": self.generation.model,
            },
        }
        
        if return_chunks:
            result["chunks"] = chunks
        
        return result
