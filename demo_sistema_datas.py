#!/usr/bin/env python
"""
Demonstração do Sistema de Datas nas Notícias.

Execute: python demo_sistema_datas.py
"""
import re
from datetime import datetime, timedelta
from collections import defaultdict


def demo_collections_por_data():
    """Mostra como as collections são organizadas por data."""
    print("="*70)
    print("📅 DEMO 1: Collections Organizadas por Data")
    print("="*70)
    
    from news_retriever import NewsRetriever
    
    retriever = NewsRetriever()
    
    # Listar todas as coleções
    all_collections = retriever.list_collections()
    print(f"\n📊 Total de coleções: {len(all_collections)}")
    
    # Filtrar apenas notícias (com data no nome)
    pattern = re.compile(r'(.+)_(\d{8})$')
    news_collections = []
    
    for col in all_collections:
        match = pattern.match(col)
        if match:
            site = match.group(1)
            date_str = match.group(2)
            date = datetime.strptime(date_str, '%Y%m%d').date()
            news_collections.append({
                'name': col,
                'site': site,
                'date': date,
                'date_str': date_str
            })
    
    print(f"📰 Coleções de notícias: {len(news_collections)}")
    
    # Agrupar por data
    by_date = defaultdict(list)
    for col in news_collections:
        by_date[col['date']].append(col['site'])
    
    print("\n📅 Notícias disponíveis por data:\n")
    for date in sorted(by_date.keys(), reverse=True)[:10]:
        sites = ', '.join(by_date[date])
        dias_atras = (datetime.now().date() - date).days
        
        if dias_atras == 0:
            label = "HOJE"
        elif dias_atras == 1:
            label = "ONTEM"
        else:
            label = f"{dias_atras} dias atrás"
        
        print(f"  {date.strftime('%d/%m/%Y')} ({label})")
        print(f"    Sites: {sites}")
        print(f"    Collections: {len(by_date[date])}")
        print()


def demo_deteccao_periodo():
    """Demonstra a detecção automática de período."""
    print("="*70)
    print("🔍 DEMO 2: Detecção Automática de Período")
    print("="*70)
    
    from news_retriever import NewsRetriever
    
    retriever = NewsRetriever()
    
    # Testar diferentes perguntas
    perguntas = [
        ("Notícias de hoje", 0),
        ("O que aconteceu ontem?", 1),
        ("Notícias desta semana", 7),
        ("Resumo do mês", 30),
        ("Últimos dias", 7),
        ("Notícias recentes", 0),
        ("Notícias", 7),  # Default
    ]
    
    print("\n🧪 Testando detecção de período:\n")
    
    for pergunta, esperado in perguntas:
        detectado = retriever.detect_time_range(pergunta)
        status = "✅" if detectado == esperado else "⚠️"
        
        print(f"{status} '{pergunta}'")
        print(f"   Período detectado: {detectado} dias")
        
        # Mostrar quais coleções seriam buscadas
        collections = retriever.get_news_collections(days_back=detectado)
        print(f"   Coleções a buscar: {len(collections)}")
        
        if collections:
            print(f"   Exemplo: {collections[0]}")
        print()


def demo_metadados_chunk():
    """Mostra os metadados de um chunk incluindo pub_date."""
    print("="*70)
    print("📋 DEMO 3: Metadados do Chunk (incluindo pub_date)")
    print("="*70)
    
    from news_retriever import NewsRetriever
    
    retriever = NewsRetriever()
    
    # Buscar algumas notícias
    print("\n🔍 Buscando notícias...")
    
    try:
        results = retriever.search("notícias", n_results=3, days_back=30)
        
        if not results:
            print("⚠️ Nenhum resultado encontrado.")
            print("   Execute um scraping primeiro:")
            print("   python rag/pipeline_news_standalone.py --site opovo --max-articles 5")
            return
        
        print(f"\n✅ {len(results)} resultados encontrados\n")
        
        for i, result in enumerate(results[:3], 1):
            print(f"📰 Resultado {i}:")
            print(f"   Título: {result.get('title', 'N/A')[:60]}...")
            print(f"   📅 Data Publicação: {result.get('pub_date', 'N/A')}")
            print(f"   🌐 Site: {result.get('site', 'N/A')}")
            print(f"   👤 Autor: {result.get('author', 'N/A')}")
            print(f"   🔗 URL: {result.get('url', 'N/A')[:50]}...")
            print(f"   📊 Relevância: {1 - result.get('distance', 1):.1%}")
            print(f"   📦 Collection: {result.get('collection', 'N/A')}")
            print()
            
    except Exception as e:
        print(f"❌ Erro: {e}")


def demo_filtros_avancados():
    """Demonstra filtros avançados por data e site."""
    print("="*70)
    print("🎯 DEMO 4: Filtros Avançados (Data + Site)")
    print("="*70)
    
    from news_retriever import NewsRetriever
    
    retriever = NewsRetriever()
    
    query = "economia"
    
    print(f"\n❓ Query: '{query}'\n")
    
    # Teste 1: Apenas hoje
    print("1️⃣ Apenas HOJE:")
    try:
        results = retriever.search(query, days_back=0, n_results=3)
        print(f"   Resultados: {len(results)}")
        if results:
            print(f"   Exemplo: {results[0].get('title', 'N/A')[:50]}...")
    except Exception as e:
        print(f"   ⚠️ {e}")
    
    # Teste 2: Última semana
    print("\n2️⃣ ÚLTIMA SEMANA:")
    try:
        results = retriever.search(query, days_back=7, n_results=3)
        print(f"   Resultados: {len(results)}")
        if results:
            print(f"   Exemplo: {results[0].get('title', 'N/A')[:50]}...")
    except Exception as e:
        print(f"   ⚠️ {e}")
    
    # Teste 3: Site específico
    print("\n3️⃣ SITE ESPECÍFICO (opovo):")
    try:
        results = retriever.search(query, site_filter="opovo", n_results=3)
        print(f"   Resultados: {len(results)}")
        if results:
            print(f"   Exemplo: {results[0].get('title', 'N/A')[:50]}...")
            print(f"   Site: {results[0].get('site', 'N/A')}")
    except Exception as e:
        print(f"   ⚠️ {e}")
    
    # Teste 4: Site + Data
    print("\n4️⃣ SITE + DATA (opovo, hoje):")
    try:
        results = retriever.search(query, site_filter="opovo", days_back=0, n_results=3)
        print(f"   Resultados: {len(results)}")
        if results:
            print(f"   Exemplo: {results[0].get('title', 'N/A')[:50]}...")
    except Exception as e:
        print(f"   ⚠️ {e}")


def demo_ordenacao():
    """Demonstra diferentes formas de ordenar resultados."""
    print("\n" + "="*70)
    print("📊 DEMO 5: Ordenação de Resultados")
    print("="*70)
    
    from news_retriever import NewsRetriever
    
    retriever = NewsRetriever()
    
    print("\n🔍 Buscando notícias...")
    
    try:
        results = retriever.search("política", n_results=5, days_back=7)
        
        if not results:
            print("⚠️ Nenhum resultado encontrado.")
            return
        
        print(f"\n✅ {len(results)} resultados encontrados\n")
        
        # Ordenação 1: Por relevância (padrão)
        print("1️⃣ ORDENADO POR RELEVÂNCIA (padrão):")
        for i, r in enumerate(results[:3], 1):
            relevancia = 1 - r.get('distance', 1)
            print(f"   {i}. {r.get('title', 'N/A')[:40]}...")
            print(f"      Relevância: {relevancia:.1%} | Data: {r.get('pub_date', 'N/A')[:10]}")
        
        # Ordenação 2: Por data
        print("\n2️⃣ ORDENADO POR DATA (mais recente primeiro):")
        sorted_by_date = sorted(
            results,
            key=lambda x: x.get('pub_date', ''),
            reverse=True
        )
        for i, r in enumerate(sorted_by_date[:3], 1):
            print(f"   {i}. {r.get('title', 'N/A')[:40]}...")
            print(f"      Data: {r.get('pub_date', 'N/A')[:10]}")
        
    except Exception as e:
        print(f"❌ Erro: {e}")


def main():
    """Executa todas as demos."""
    print("\n" + "="*70)
    print("📅 DEMONSTRAÇÃO: Sistema de Datas nas Notícias")
    print("="*70)
    
    try:
        # Demo 1: Collections por data
        demo_collections_por_data()
        
        # Demo 2: Detecção de período
        demo_deteccao_periodo()
        
        # Demo 3: Metadados
        demo_metadados_chunk()
        
        # Demo 4: Filtros avançados
        demo_filtros_avancados()
        
        # Demo 5: Ordenação
        demo_ordenacao()
        
    except KeyboardInterrupt:
        print("\n\n⚠️ Demo interrompida pelo usuário.")
    except Exception as e:
        print(f"\n\n❌ Erro na demo: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "="*70)
    print("✅ DEMO CONCLUÍDA")
    print("="*70)
    print("\n💡 Para entender melhor, leia:")
    print("   - SISTEMA_DATAS.md")
    print("   - news_retriever.py")
    print("   - web2chroma.py (linha 106)")
    print("\n📝 Resumo:")
    print("   ✅ Collections têm data no nome (opovo_20251122)")
    print("   ✅ Chunks têm pub_date nos metadados")
    print("   ✅ Detecção automática de período (hoje, ontem, semana)")
    print("   ✅ Filtros por data + site")
    print("   ✅ Ordenação por relevância ou data")
    print("\n" + "="*70 + "\n")


if __name__ == "__main__":
    main()
