# path: news_retriever.py
"""
Retriever especializado para notícias que integra com o sistema RAG existente.

Suporta:
- Busca em coleções de notícias por data
- Filtros por site/fonte
- Detecção automática de período temporal
- Integração com o sistema de datasets
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

import chromadb
from sentence_transformers import SentenceTransformer


class NewsRetriever:
    """Retriever especializado para busca em notícias."""
    
    def __init__(self, db_path: str = "./chroma_db"):
        """
        Inicializa o retriever de notícias.
        
        Args:
            db_path: Caminho para o banco ChromaDB
        """
        self.db_path = Path(db_path)
        self.client = chromadb.PersistentClient(path=str(self.db_path))
        self.modelo = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        
        print(f"✅ NewsRetriever inicializado")
        print(f"📊 Coleções disponíveis: {len(self.list_collections())}")
    
    def list_collections(self) -> List[str]:
        """Lista todas as coleções disponíveis."""
        return [col.name for col in self.client.list_collections()]
    
    def get_news_collections(self, days_back: int = 7) -> List[str]:
        """
        Retorna coleções de notícias dos últimos N dias.
        
        Args:
            days_back: Quantos dias para trás buscar
            
        Returns:
            Lista de nomes de coleções
        """
        all_collections = self.list_collections()
        news_collections = []
        
        # Padrão: nome_YYYYMMDD
        pattern = re.compile(r'(.+)_(\d{8})$')
        
        today = datetime.now().date()
        cutoff_date = today - timedelta(days=days_back)
        
        for col_name in all_collections:
            match = pattern.match(col_name)
            if match:
                date_str = match.group(2)
                try:
                    col_date = datetime.strptime(date_str, '%Y%m%d').date()
                    if col_date >= cutoff_date:
                        news_collections.append(col_name)
                except ValueError:
                    continue
        
        return sorted(news_collections, reverse=True)  # Mais recentes primeiro
    
    def get_latest_collection(self, site_prefix: Optional[str] = None) -> Optional[str]:
        """
        Retorna a coleção mais recente, opcionalmente filtrada por site.
        
        Args:
            site_prefix: Prefixo do site (ex: 'opovo', 'ascom')
            
        Returns:
            Nome da coleção ou None
        """
        collections = self.get_news_collections(days_back=30)
        
        if site_prefix:
            collections = [c for c in collections if c.startswith(site_prefix)]
        
        return collections[0] if collections else None
    
    def detect_time_range(self, query: str) -> int:
        """
        Detecta o período temporal baseado na query.
        
        Args:
            query: Pergunta do usuário
            
        Returns:
            Número de dias para trás (0 = hoje, 7 = semana, 30 = mês)
        """
        query_lower = query.lower()
        
        # Hoje/agora
        if any(word in query_lower for word in ['hoje', 'agora', 'atual', 'recente']):
            return 0
        
        # Ontem
        if 'ontem' in query_lower:
            return 1
        
        # Esta semana
        if any(word in query_lower for word in ['semana', 'últimos dias', 'dias atrás']):
            return 7
        
        # Este mês
        if any(word in query_lower for word in ['mês', 'últimas semanas']):
            return 30
        
        # Default: última semana
        return 7
    
    def search(
        self,
        query: str,
        n_results: int = 5,
        site_filter: Optional[str] = None,
        days_back: Optional[int] = None,
        collection_name: Optional[str] = None
    ) -> List[Dict[str, object]]:
        """
        Busca notícias relevantes.
        
        Args:
            query: Pergunta do usuário
            n_results: Número de resultados por coleção
            site_filter: Filtrar por site específico (ex: 'opovo')
            days_back: Quantos dias para trás buscar (None = auto-detect)
            collection_name: Nome específico da coleção (ignora outros filtros)
            
        Returns:
            Lista de chunks com metadados
        """
        # Determinar período
        if days_back is None:
            days_back = self.detect_time_range(query)
        
        # Determinar coleções a buscar
        if collection_name:
            collections = [collection_name]
        else:
            collections = self.get_news_collections(days_back=days_back)
            if site_filter:
                collections = [c for c in collections if c.startswith(site_filter)]
        
        if not collections:
            print(f"⚠️ Nenhuma coleção encontrada (days_back={days_back}, site_filter={site_filter})")
            return []
        
        print(f"🔍 Buscando em {len(collections)} coleção(ões): {collections[:3]}...")
        
        # Gerar embedding da query
        query_embedding = self.modelo.encode([query]).tolist()
        
        # Buscar em todas as coleções
        all_results = []
        for col_name in collections:
            try:
                collection = self.client.get_collection(name=col_name)
                
                # Construir filtro WHERE se necessário
                where_filter = None
                if site_filter:
                    where_filter = {"site": {"$contains": site_filter}}
                
                results = collection.query(
                    query_embeddings=query_embedding,
                    n_results=n_results,
                    include=['documents', 'distances', 'metadatas'],
                    where=where_filter
                )
                
                # Processar resultados
                for i, (doc, distance, metadata) in enumerate(zip(
                    results['documents'][0],
                    results['distances'][0],
                    results['metadatas'][0]
                )):
                    all_results.append({
                        'chunk_text': doc,
                        'distance': distance,
                        'collection': col_name,
                        **metadata
                    })
            except Exception as e:
                print(f"⚠️ Erro ao buscar em {col_name}: {e}")
                continue
        
        # Ordenar por relevância (menor distância = mais relevante)
        all_results.sort(key=lambda x: x['distance'])
        
        # Limitar ao número de resultados solicitados
        return all_results[:n_results * len(collections)]
    
    def get_collection_stats(self, collection_name: str) -> Dict[str, object]:
        """Retorna estatísticas de uma coleção."""
        try:
            collection = self.client.get_collection(name=collection_name)
            return {
                "name": collection_name,
                "count": collection.count(),
                "metadata": collection.metadata
            }
        except Exception as e:
            return {"name": collection_name, "error": str(e)}


if __name__ == "__main__":
    # Teste básico
    retriever = NewsRetriever()
    
    print("\n📰 Coleções de notícias disponíveis:")
    news_cols = retriever.get_news_collections(days_back=30)
    for col in news_cols[:5]:
        stats = retriever.get_collection_stats(col)
        print(f"  - {col}: {stats.get('count', 0)} chunks")
    
    print("\n🔍 Teste de busca:")
    results = retriever.search(
        "Quais as principais notícias de hoje?",
        n_results=3
    )
    
    for i, result in enumerate(results[:3], 1):
        print(f"\n  [{i}] {result.get('title', 'Sem título')}")
        print(f"      Fonte: {result.get('site', 'N/A')}")
        print(f"      Relevância: {1 - result['distance']:.2%}")
        print(f"      Snippet: {result['chunk_text'][:100]}...")
