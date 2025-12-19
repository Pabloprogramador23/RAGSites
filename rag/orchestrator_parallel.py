import asyncio
from datetime import datetime
from rag.configs import SITE_CONFIGS
from rag.pipeline_news_parallel import NewsScraperParallel

# --- CONFIGURAÇÃO DE PERFORMANCE ---
# Quantos SITES podem rodar ao mesmo tempo?
# Se você tem 16GB de RAM, tente 3 ou 4. Se tiver 32GB+, pode aumentar.
MAX_SIMULTANEOUS_SITES = 5 

async def process_site_safely(semaphore, site_key, config):
    """
    Processa um único site respeitando o semáforo global.
    """
    async with semaphore:
        print(f"🚦 [INÍCIO] Iniciando pipeline para: {config.name.upper()}...")
        
        scraper = NewsScraperParallel(config)
        
        try:
            # Aqui definimos workers=5 para os artigos DENTRO desse site
            result = await scraper.run(
                max_articles=30,   
                save_to_chroma=True,
                max_workers=5,
                target_date=datetime.now().date()
            )
            
            return {
                "site": config.name,
                "status": "Sucesso",
                "artigos": result.get('articles_extracted', 0),
                "chunks": result.get('chunks_saved', 0),
                "colecao": result.get('collection_name', 'N/A'),
                "tempo": result.get('elapsed_seconds', 0)
            }
        except Exception as e:
            print(f"❌ [ERRO] Falha em {config.name}: {e}")
            return {"site": config.name, "status": "Erro", "erro": str(e)}

async def run_all_sites_parallel():
    start_global = datetime.now()
    print(f"🚀 INICIANDO ORQUESTRADOR PARALELO - {start_global.isoformat()}")
    print(f"⚡ Limite de Sites Simultâneos: {MAX_SIMULTANEOUS_SITES}")
    print("="*60)

    # Cria o limitador de concorrência
    semaphore = asyncio.Semaphore(MAX_SIMULTANEOUS_SITES)

    # Prepara as tarefas (Tasks)
    tasks = []
    sites_to_run = SITE_CONFIGS.keys() # Ou filtre manualmente: ["opovo", "g1"]

    for site_key in sites_to_run:
        config = SITE_CONFIGS.get(site_key)
        if not config:
            continue
        
        # Agenda a tarefa na fila do Event Loop
        task = process_site_safely(semaphore, site_key, config)
        tasks.append(task)

    # --- O PULO DO GATO: GATHER ---
    # Isso dispara todas as tasks ao mesmo tempo (respeitando o semáforo)
    # e aguarda todas terminarem para prosseguir.
    results = await asyncio.gather(*tasks)

    # --- Relatório Final ---
    end_global = datetime.now()
    total_time = (end_global - start_global).total_seconds()

    print("\n" + "="*60)
    print(f"📊 RESUMO GERAL DA INGESTÃO PARALELA")
    print(f"⏱️ Tempo Total da Operação: {total_time:.1f}s")
    print("="*60)
    
    total_artigos = 0
    for item in results:
        if item["status"] == "Sucesso":
            print(f"✅ {item['site']:<20} | Artigos: {item['artigos']:<3} | Chunks: {item['chunks']:<3} | Tempo: {item['tempo']:.1f}s")
            total_artigos += item['artigos']
        else:
            print(f"❌ {item['site']:<20} | Erro: {item.get('erro')}")
    print("="*60)
    print(f"🏆 Total de Artigos Processados: {total_artigos}")
    
    return results

if __name__ == "__main__":
    # --- CORREÇÃO PARA WINDOWS ---
    # O Playwright EXIGE o ProactorEventLoop no Windows.
    # Não devemos forçar o SelectorEventLoop.
    import sys
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        
    asyncio.run(run_all_sites_parallel())