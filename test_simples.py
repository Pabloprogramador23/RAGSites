#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Teste simples do sistema RAG - Compativel com Windows
"""

def test_imports():
    """Testa imports basicos."""
    print("\n" + "="*60)
    print("1. TESTANDO IMPORTS")
    print("="*60)
    
    try:
        import chromadb
        print("OK - chromadb")
    except Exception as e:
        print(f"ERRO - chromadb: {e}")
        return False
    
    try:
        import sentence_transformers
        print("OK - sentence_transformers")
    except Exception as e:
        print(f"ERRO - sentence_transformers: {e}")
        return False
    
    try:
        from google import genai
        print("OK - google-genai")
    except Exception as e:
        print(f"ERRO - google-genai: {e}")
        return False
    
    try:
        import streamlit
        print("OK - streamlit")
    except Exception as e:
        print(f"ERRO - streamlit: {e}")
        return False
    
    try:
        from datasets import Datasets
        print("OK - datasets.py")
    except Exception as e:
        print(f"ERRO - datasets.py: {e}")
        return False
    
    print("\nTodos os imports OK!")
    return True


def test_datasets():
    """Testa configuracao de datasets."""
    print("\n" + "="*60)
    print("2. TESTANDO DATASETS")
    print("="*60)
    
    try:
        from datasets import Datasets
        
        datasets = Datasets()
        
        print(f"\nTotal de datasets: {len(datasets.datasets)}")
        
        print("\nDocumentos:")
        for d in datasets.get_document_datasets():
            print(f"  - {d['dataset']} ({d['locale']})")
        
        print("\nNoticias:")
        for d in datasets.get_news_datasets():
            print(f"  - {d['dataset']} ({d['locale']})")
        
        print("\nDatasets OK!")
        return True
        
    except Exception as e:
        print(f"ERRO: {e}")
        return False


def test_news_retriever():
    """Testa NewsRetriever."""
    print("\n" + "="*60)
    print("3. TESTANDO NEWS RETRIEVER")
    print("="*60)
    
    try:
        from news_retriever import NewsRetriever
        
        print("\nInicializando NewsRetriever...")
        retriever = NewsRetriever()
        
        # Listar colecoes
        all_collections = retriever.list_collections()
        print(f"\nTotal de colecoes: {len(all_collections)}")
        
        news_collections = retriever.get_news_collections(days_back=30)
        print(f"Colecoes de noticias (ultimos 30 dias): {len(news_collections)}")
        
        if news_collections:
            print("\nColecoes encontradas:")
            for col in news_collections[:5]:
                stats = retriever.get_collection_stats(col)
                print(f"  - {col}: {stats.get('count', 0)} chunks")
        else:
            print("\nNenhuma colecao de noticias encontrada.")
            print("Execute um scraping primeiro:")
            print("  python rag\\pipeline_news_standalone.py --site opovo --max-articles 5")
        
        print("\nNewsRetriever OK!")
        return True
        
    except Exception as e:
        print(f"ERRO: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_chromadb():
    """Testa conexao com ChromaDB."""
    print("\n" + "="*60)
    print("4. TESTANDO CHROMADB")
    print("="*60)
    
    try:
        import chromadb
        from pathlib import Path
        
        db_path = Path("./chroma_db")
        print(f"\nCaminho do DB: {db_path.absolute()}")
        print(f"DB existe: {db_path.exists()}")
        
        if not db_path.exists():
            print("\nCriando diretorio chroma_db...")
            db_path.mkdir(parents=True, exist_ok=True)
        
        print("\nConectando ao ChromaDB...")
        client = chromadb.PersistentClient(path=str(db_path))
        
        collections = client.list_collections()
        print(f"\nColecoes encontradas: {len(collections)}")
        
        for col in collections[:5]:
            print(f"  - {col.name}: {col.count()} documentos")
        
        print("\nChromaDB OK!")
        return True
        
    except Exception as e:
        print(f"ERRO: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Executa todos os testes."""
    print("\n" + "="*60)
    print("TESTE RAPIDO DO SISTEMA RAG")
    print("="*60)
    
    results = {}
    
    # Teste 1: Imports
    results["Imports"] = test_imports()
    
    # Teste 2: Datasets
    if results["Imports"]:
        results["Datasets"] = test_datasets()
    
    # Teste 3: ChromaDB
    if results["Imports"]:
        results["ChromaDB"] = test_chromadb()
    
    # Teste 4: NewsRetriever
    if results["Imports"]:
        results["NewsRetriever"] = test_news_retriever()
    
    # Resumo
    print("\n" + "="*60)
    print("RESUMO DOS TESTES")
    print("="*60)
    
    for name, passed in results.items():
        status = "PASSOU" if passed else "FALHOU"
        print(f"{status} - {name}")
    
    total = len(results)
    passed = sum(1 for r in results.values() if r)
    
    print(f"\nTotal: {passed}/{total} testes passaram")
    
    if passed == total:
        print("\nTodos os testes passaram! Sistema pronto.")
    else:
        print("\nAlguns testes falharam. Verifique os erros acima.")
    
    print("\n" + "="*60)
    print("PROXIMOS PASSOS")
    print("="*60)
    print("\n1. Configure sua GEMINI_API_KEY no arquivo .env")
    print("\n2. Faca scraping de noticias:")
    print("   python rag\\pipeline_news_standalone.py --site opovo --max-articles 10")
    print("\n3. Execute a interface:")
    print("   streamlit run app.py")
    print("\n" + "="*60 + "\n")


if __name__ == "__main__":
    main()
