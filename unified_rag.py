# path: unified_rag.py
"""
Sistema RAG Unificado que integra documentos e notícias.

Combina:
- Retriever de documentos (papers, PDFs)
- NewsRetriever (notícias de sites)
- AgentRAG (roteamento inteligente)
- Augmentation e Generation (respostas)
"""
from __future__ import annotations

from typing import Dict, List, Optional

from retriever import Retriever
from news_retriever import NewsRetriever
from augmentation import Augmentation
from generation import Generation
from agentRAG.agenticRAG import AgentRAG
from datasets import Datasets


class UnifiedRAG:
    """Sistema RAG unificado para documentos e notícias."""
    
    def __init__(
        self,
        db_path: str = "./chroma_db",
        model: str = "gemini-2.5-flash"
    ):
        """
        Inicializa o sistema RAG unificado.
        
        Args:
            db_path: Caminho para o ChromaDB
            model: Modelo Gemini a usar
        """
        self.db_path = db_path
        self.model = model
        
        # Componentes
        self.agent = AgentRAG()
        self.news_retriever = NewsRetriever(db_path=db_path)
        self.augmentation = Augmentation()
        self.generation = Generation(model=model)
        self.datasets = Datasets()
        
        print("✅ UnifiedRAG inicializado")
    
    def query(
        self,
        question: str,
        n_results: int = 5,
        force_type: Optional[str] = None,  # 'news' ou 'documents'
        site_filter: Optional[str] = None,
        return_chunks: bool = False
    ) -> Dict[str, object]:
        """
        Faz uma pergunta ao sistema RAG unificado.
        
        Args:
            question: Pergunta do usuário
            n_results: Número de chunks a recuperar
            force_type: Forçar tipo de dataset ('news' ou 'documents')
            site_filter: Filtrar por site específico (apenas para notícias)
            return_chunks: Se deve retornar os chunks na resposta
            
        Returns:
            Dict com answer, chunks (opcional), metadata
        """
        print(f"\n🤖 Processando: '{question}'")
        
        # 1. Roteamento: Determinar qual dataset usar
        if force_type:
            dataset_type = force_type
            dataset_info = {"type": force_type}
            print(f"📌 Tipo forçado: {force_type}")
        else:
            dataset_info = self.agent.query(question)
            dataset_name = dataset_info.get('dataset_name', '')
            
            # Determinar tipo baseado no dataset selecionado
            matching_datasets = [d for d in self.datasets.datasets if d['dataset'] == dataset_name]
            if matching_datasets:
                dataset_type = matching_datasets[0].get('type', 'documents')
            else:
                # Fallback: detectar por palavras-chave
                dataset_type = self._detect_type_from_query(question)
            
            print(f"🎯 Dataset selecionado: {dataset_name} (tipo: {dataset_type})")
        
        # 2. Retrieval: Buscar chunks relevantes
        if dataset_type == 'news':
            chunks = self._retrieve_news(question, n_results, site_filter)
        else:
            chunks = self._retrieve_documents(question, n_results, dataset_info.get('dataset_name'))
        
        if not chunks:
            return {
                "answer": "❌ Não encontrei informações suficientes para responder sua pergunta.",
                "chunks": [],
                "metadata": {
                    "dataset_type": dataset_type,
                    "chunks_found": 0
                }
            }
        
        print(f"📚 {len(chunks)} chunks recuperados")
        
        # 3. Augmentation: Criar prompt contextualizado
        # Converter chunks para formato esperado pelo Augmentation
        chunk_texts = []
        for chunk in chunks:
            if isinstance(chunk, dict):
                chunk_texts.append(chunk.get('chunk_text', str(chunk)))
            else:
                chunk_texts.append(str(chunk))
        
        prompt = self.augmentation.generate_prompt(question, chunk_texts)
        
        # 4. Generation: Gerar resposta
        print("💭 Gerando resposta...")
        answer = self.generation.generate(prompt)
        
        # 5. Preparar resposta
        result = {
            "answer": answer,
            "metadata": {
                "dataset_type": dataset_type,
                "dataset_name": dataset_info.get('dataset_name', 'unknown'),
                "chunks_found": len(chunks),
                "model": self.model
            }
        }
        
        if return_chunks:
            result["chunks"] = chunks
        
        return result
    
    def _detect_type_from_query(self, query: str) -> str:
        """Detecta tipo de dataset baseado em palavras-chave."""
        query_lower = query.lower()
        
        # Palavras-chave de notícias
        news_keywords = [
            'notícia', 'hoje', 'ontem', 'semana', 'recente', 'atual',
            'aconteceu', 'publicado', 'reportagem', 'jornal', 'portal',
            'prefeitura', 'governo', 'política', 'economia'
        ]
        
        if any(keyword in query_lower for keyword in news_keywords):
            return 'news'
        
        return 'documents'
    
    def _retrieve_news(
        self,
        query: str,
        n_results: int,
        site_filter: Optional[str]
    ) -> List[Dict[str, object]]:
        """Recupera chunks de notícias."""
        try:
            return self.news_retriever.search(
                query=query,
                n_results=n_results,
                site_filter=site_filter
            )
        except Exception as e:
            print(f"❌ Erro ao buscar notícias: {e}")
            return []
    
    def _retrieve_documents(
        self,
        query: str,
        n_results: int,
        collection_name: Optional[str]
    ) -> List[str]:
        """Recupera chunks de documentos."""
        try:
            if not collection_name:
                print("⚠️ Nenhuma collection especificada para documentos")
                return []
            
            retriever = Retriever(collection_name=collection_name, db_path=self.db_path)
            chunks = retriever.search(query, n_results=n_results, show_metadata=False)
            
            # Garantir que retorna lista de strings
            if isinstance(chunks, list):
                return chunks
            return []
        except Exception as e:
            print(f"❌ Erro ao buscar documentos: {e}")
            return []
    
    def list_available_datasets(self) -> Dict[str, List[str]]:
        """Lista datasets disponíveis por tipo."""
        return {
            "documents": [d['dataset'] for d in self.datasets.get_document_datasets()],
            "news": self.news_retriever.get_news_collections(days_back=30)
        }


def main():
    """Exemplo de uso do UnifiedRAG."""
    rag = UnifiedRAG()
    
    print("\n" + "="*60)
    print("📊 DATASETS DISPONÍVEIS")
    print("="*60)
    
    datasets = rag.list_available_datasets()
    print("\n📄 Documentos:")
    for doc in datasets['documents']:
        print(f"  - {doc}")
    
    print("\n📰 Notícias (últimos 30 dias):")
    for news in datasets['news'][:5]:
        print(f"  - {news}")
    
    print("\n" + "="*60)
    print("🧪 TESTE DE CONSULTAS")
    print("="*60)
    
    # Teste 1: Notícias
    print("\n[1] Pergunta sobre notícias:")
    result = rag.query(
        "Quais as principais notícias de hoje sobre a Prefeitura de Fortaleza?",
        n_results=3
    )
    print(f"\n📝 Resposta:\n{result['answer'][:200]}...")
    print(f"\n📊 Metadata: {result['metadata']}")
    
    # Teste 2: Documentos
    print("\n[2] Pergunta sobre documentos:")
    result = rag.query(
        "O que são datasets sintéticos?",
        n_results=3
    )
    print(f"\n📝 Resposta:\n{result['answer'][:200]}...")
    print(f"\n📊 Metadata: {result['metadata']}")


if __name__ == "__main__":
    main()
