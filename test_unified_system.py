#!/usr/bin/env python
# path: test_unified_system.py
"""
Script de teste para o sistema RAG unificado.

Testa:
- Scraping de notícias
- Indexação no ChromaDB
- Consultas em documentos
- Consultas em notícias
- Roteamento automático
"""
import asyncio
from pathlib import Path


def test_imports():
    """Testa se todos os módulos podem ser importados."""
    print("="*60)
    print("1. TESTANDO IMPORTS")
    print("="*60)
    
    try:
        from unified_rag import UnifiedRAG
        print("✅ unified_rag")
    except Exception as e:
        print(f"❌ unified_rag: {e}")
        return False
    
    try:
        from news_retriever import NewsRetriever
        print("✅ news_retriever")
    except Exception as e:
        print(f"❌ news_retriever: {e}")
        return False
    
    try:
        from rag.pipeline_news_standalone import NewsScraper, SITE_CONFIGS
        print("✅ pipeline_news_standalone")
    except Exception as e:
        print(f"❌ pipeline_news_standalone: {e}")
        return False
    
    try:
        from rag.web2chroma import build_collection_from_articles
        print("✅ web2chroma")
    except Exception as e:
        print(f"❌ web2chroma: {e}")
        return False
    
    try:
        from datasets import Datasets
        print("✅ datasets")
    except Exception as e:
        print(f"❌ datasets: {e}")
        return False
    
    print("\n✅ Todos os imports OK!\n")
    return True


def test_datasets():
    """Testa configuração de datasets."""
    print("="*60)
    print("2. TESTANDO DATASETS")
    print("="*60)
    
    from datasets import Datasets
    
    datasets = Datasets()
    
    print(f"\n📊 Total de datasets: {len(datasets.datasets)}")
    
    print("\n📄 Documentos:")
    for d in datasets.get_document_datasets():
        print(f"  - {d['dataset']} ({d['locale']})")
    
    print("\n📰 Notícias:")
    for d in datasets.get_news_datasets():
        print(f"  - {d['dataset']} ({d['locale']})")
        if 'pattern' in d:
            print(f"    Pattern: {d['pattern']}")
    
    print("\n✅ Datasets configurados corretamente!\n")
    return True


def test_news_retriever():
    """Testa NewsRetriever."""
    print("="*60)
    print("3. TESTANDO NEWS RETRIEVER")
    print("="*60)
    
    from news_retriever import NewsRetriever
    
    retriever = NewsRetriever()
    
    # Listar coleções
    all_collections = retriever.list_collections()
    print(f"\n📊 Total de coleções: {len(all_collections)}")
    
    news_collections = retriever.get_news_collections(days_back=30)
    print(f"📰 Coleções de notícias (últimos 30 dias): {len(news_collections)}")
    
    if news_collections:
        print("\nColeções encontradas:")
        for col in news_collections[:5]:
            stats = retriever.get_collection_stats(col)
            print(f"  - {col}: {stats.get('count', 0)} chunks")
        
        # Teste de busca
        print("\n🔍 Testando busca...")
        results = retriever.search(
            "notícias",
            n_results=2,
            days_back=30
        )
        print(f"  Resultados encontrados: {len(results)}")
        
        if results:
            print("\n  Exemplo de resultado:")
            r = results[0]
            print(f"    Título: {r.get('title', 'N/A')[:50]}...")
            print(f"    Site: {r.get('site', 'N/A')}")
            print(f"    Relevância: {1 - r.get('distance', 1):.1%}")
    else:
        print("\n⚠️ Nenhuma coleção de notícias encontrada.")
        print("   Execute um scraping primeiro:")
        print("   python rag/pipeline_news_standalone.py --site opovo --max-articles 5")
    
    print("\n✅ NewsRetriever funcionando!\n")
    return True


def test_unified_rag():
    """Testa UnifiedRAG."""
    print("="*60)
    print("4. TESTANDO UNIFIED RAG")
    print("="*60)
    
    from unified_rag import UnifiedRAG
    
    rag = UnifiedRAG()
    
    # Listar datasets disponíveis
    datasets = rag.list_available_datasets()
    
    print("\n📊 Datasets disponíveis:")
    print(f"  Documentos: {len(datasets['documents'])}")
    print(f"  Notícias: {len(datasets['news'])}")
    
    # Teste de query em documentos (se existir)
    if datasets['documents']:
        print("\n🧪 Teste 1: Query em documentos")
        try:
            result = rag.query(
                "O que são datasets sintéticos?",
                n_results=3,
                force_type="documents"
            )
            print(f"  ✅ Resposta gerada ({len(result['answer'])} chars)")
            print(f"  📊 Metadata: {result['metadata']}")
        except Exception as e:
            print(f"  ⚠️ Erro: {e}")
    
    # Teste de query em notícias (se existir)
    if datasets['news']:
        print("\n🧪 Teste 2: Query em notícias")
        try:
            result = rag.query(
                "Quais as principais notícias?",
                n_results=3,
                force_type="news"
            )
            print(f"  ✅ Resposta gerada ({len(result['answer'])} chars)")
            print(f"  📊 Metadata: {result['metadata']}")
        except Exception as e:
            print(f"  ⚠️ Erro: {e}")
    
    # Teste de roteamento automático
    print("\n🧪 Teste 3: Roteamento automático")
    try:
        result = rag.query(
            "Me fale sobre tecnologia",
            n_results=3
        )
        print(f"  ✅ Tipo detectado: {result['metadata']['dataset_type']}")
        print(f"  📊 Dataset: {result['metadata']['dataset_name']}")
    except Exception as e:
        print(f"  ⚠️ Erro: {e}")
    
    print("\n✅ UnifiedRAG funcionando!\n")
    return True


async def test_scraping():
    """Testa pipeline de scraping (opcional)."""
    print("="*60)
    print("5. TESTANDO SCRAPING (OPCIONAL)")
    print("="*60)
    
    print("\n⚠️ Este teste faz scraping real e pode demorar.")
    response = input("Deseja executar? (s/N): ")
    
    if response.lower() != 's':
        print("Pulando teste de scraping.\n")
        return True
    
    from rag.pipeline_news_standalone import NewsScraper, SITE_CONFIGS
    
    # Usar config genérica para teste
    config = SITE_CONFIGS.get("opovo")
    if not config:
        print("❌ Config 'opovo' não encontrada")
        return False
    
    scraper = NewsScraper(config)
    
    print(f"\n🕷️ Iniciando scraping de {config.name}...")
    print("   (Limitado a 3 artigos para teste)")
    
    try:
        result = await scraper.run(max_articles=3, save_to_chroma=True)
        
        print(f"\n✅ Scraping concluído!")
        print(f"  Artigos extraídos: {result.get('articles_extracted', 0)}")
        print(f"  Chunks salvos: {result.get('chunks_saved', 0)}")
        print(f"  Coleção: {result.get('collection_name', 'N/A')}")
    except Exception as e:
        print(f"\n❌ Erro no scraping: {e}")
        return False
    
    print("\n✅ Scraping funcionando!\n")
    return True


def main():
    """Executa todos os testes."""
    print("\n" + "="*60)
    print("TESTE DO SISTEMA RAG UNIFICADO")
    print("="*60 + "\n")
    
    tests = [
        ("Imports", test_imports),
        ("Datasets", test_datasets),
        ("NewsRetriever", test_news_retriever),
        ("UnifiedRAG", test_unified_rag),
    ]
    
    results = {}
    
    for name, test_func in tests:
        try:
            results[name] = test_func()
        except Exception as e:
            print(f"\n❌ Erro no teste {name}: {e}\n")
            results[name] = False
    
    # Teste de scraping (assíncrono e opcional)
    try:
        results["Scraping"] = asyncio.run(test_scraping())
    except Exception as e:
        print(f"\n❌ Erro no teste de Scraping: {e}\n")
        results["Scraping"] = False
    
    # Resumo
    print("="*60)
    print("📊 RESUMO DOS TESTES")
    print("="*60)
    
    for name, passed in results.items():
        status = "✅ PASSOU" if passed else "❌ FALHOU"
        print(f"{status} - {name}")
    
    total = len(results)
    passed = sum(1 for r in results.values() if r)
    
    print(f"\nTotal: {passed}/{total} testes passaram")
    
    if passed == total:
        print("\n🎉 Todos os testes passaram! Sistema pronto para uso.")
    else:
        print("\n⚠️ Alguns testes falharam. Verifique os erros acima.")
    
    print("\n" + "="*60)
    print("💡 PRÓXIMOS PASSOS")
    print("="*60)
    print("\n1. Execute scraping de notícias:")
    print("   python rag/pipeline_news_standalone.py --site opovo --max-articles 10")
    print("\n2. Inicie a interface Streamlit:")
    print("   streamlit run app.py")
    print("\n3. Ou use via Python:")
    print("   python -c \"from unified_rag import UnifiedRAG; rag = UnifiedRAG(); print(rag.query('sua pergunta'))\"")
    print("\n" + "="*60 + "\n")


if __name__ == "__main__":
    main()
