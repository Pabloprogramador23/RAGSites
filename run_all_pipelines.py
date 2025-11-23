# path: run_all_pipelines.py
"""
Orquestração completa das pipelines de scraping (STANDALONE & PARALELO).

- Executa o scraper paralelo para CADA site configurado em SITE_CONFIGS.
- Salva cada coleção individual no ChromaDB (ex: opovo_20251122).
- (Opcional) Consolida TODOS os artigos coletados em uma única coleção (ex: all_news_20251122).
- NÃO depende do Django nem dos pipelines antigos.

Uso:
    .\\venv\\Scripts\\python.exe run_all_pipelines.py \
        --max-articles 10 \
        --workers 5 \
        --build-merged
"""

import asyncio
import argparse
from datetime import datetime
from typing import List, Dict

# Importa a classe paralela e as configs (agora completas)
from rag.pipeline_news_parallel import NewsScraperParallel, SITE_CONFIGS
from rag.web2chroma import build_collection_from_articles

async def scrape_site(name: str, config, max_articles: int, workers: int) -> Dict:
    """Roda o scraper paralelo para um site específico e devolve o resultado."""
    scraper = NewsScraperParallel(config)
    # O scraper já salva no Chroma individualmente se save_to_chroma=True
    result = await scraper.run(
        max_articles=max_articles,
        save_to_chroma=True,
        max_workers=workers,
    )
    return {"name": name, "result": result}

async def main():
    parser = argparse.ArgumentParser(description="Orquestra todas as pipelines de scraping")
    parser.add_argument("--max-articles", type=int, default=10,
                        help="Número máximo de artigos por site")
    parser.add_argument("--workers", type=int, default=5,
                        help="Workers simultâneos por site")
    parser.add_argument("--build-merged", action="store_true",
                        help="Depois de todos os scrapes, cria coleção única 'all_news_YYYYMMDD'")
    args = parser.parse_args()

    start = datetime.now()
    print(f"[{start.isoformat()}] Iniciando orquestração de {len(SITE_CONFIGS)} sites")

    # Cria tasks para todos os sites configurados (exceto 'generic' se quiser evitar)
    # Vamos rodar todos que estão em SITE_CONFIGS.
    tasks = []
    for name, cfg in SITE_CONFIGS.items():
        if name == 'generic': continue # Pula o generico na execucao em massa
        tasks.append(scrape_site(name, cfg, args.max_articles, args.workers))

    # Aguarda todos os scrapes
    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Processar resultados
    total_articles = 0
    total_chunks = 0
    all_collected_articles = []

    print("\n" + "=" * 60)
    print("RESUMO DA EXECUÇÃO")
    print("=" * 60)

    for res in results:
        if isinstance(res, Exception):
            print(f"⚠️ ERRO GERAL: {res}")
            continue
        
        site_name = res["name"]
        result_data = res["result"]
        
        count = result_data.get('articles_extracted', 0)
        chunks = result_data.get('chunks_saved', 0)
        elapsed = result_data.get('elapsed_seconds', 0)
        
        print(f"✅ {site_name.upper():<15} | {count} artigos | {chunks} chunks | {elapsed:.1f}s")
        
        total_articles += count
        total_chunks += chunks
        
        # Coletar artigos para o merge (se disponivel no resultado)
        if "articles" in result_data:
            all_collected_articles.extend(result_data["articles"])

    # Consolidação (Merge)
    if args.build_merged and all_collected_articles:
        merged_name = f"all_news_{datetime.now().date().strftime('%Y%m%d')}"
        print("\n" + "-" * 60)
        print(f"Construindo coleção consolidada: {merged_name}")
        print(f"Total de artigos para merge: {len(all_collected_articles)}")
        
        try:
            merged_result = build_collection_from_articles(
                all_collected_articles,
                merged_name,
                reset_collection=True
            )
            print(f"🔹 Coleção consolidada criada com sucesso!")
            print(f"   Chunks salvos: {merged_result.get('chunks_saved', 0)}")
        except Exception as e:
            print(f"❌ Erro ao criar coleção consolidada: {e}")

    elapsed_total = (datetime.now() - start).total_seconds()
    print("\n" + "=" * 60)
    print(f"✅ ORQUESTRAÇÃO COMPLETA")
    print(f"   Sites processados: {len(tasks)}")
    print(f"   Artigos totais:   {total_articles}")
    print(f"   Chunks totais:    {total_chunks}")
    print(f"   Tempo total:      {elapsed_total:.1f}s")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())