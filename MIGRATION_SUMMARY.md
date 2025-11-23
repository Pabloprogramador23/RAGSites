# Migração de Pipelines para Sistema Standalone

## Objetivo
Resolver o erro `ModuleNotFoundError: No module named 'django'` e permitir a execução paralela de todos os sites de notícias.

## Mudanças Realizadas

### 1. `rag/pipeline_news_parallel.py`
- **Novas Configurações**: Adicionadas configurações (`NewsScraperConfig`) para todos os sites que antes dependiam do Django:
    - Estado CE
    - Otimista
    - ASCOM Fortaleza
    - Blog do Eliomar
    - iBand CE
    - Opinião CE
- **Suporte a Múltiplas URLs**: Atualizado `NewsScraperParallel` para aceitar listas de `base_url` (necessário para Estado CE e Otimista).
- **Retorno de Artigos**: O método `run()` agora retorna a lista de artigos extraídos, facilitando a consolidação.

### 2. `run_all_pipelines.py`
- **Reescrita Completa**: O script foi reescrito para:
    - Importar configurações diretamente de `rag.pipeline_news_parallel`.
    - Executar scraping em paralelo para **todos** os sites configurados.
    - Consolidar os resultados em uma coleção única (`all_news_YYYYMMDD`) usando `web2chroma` diretamente, eliminando a dependência do script antigo `build_all_collections.py`.

## Como Executar

Para rodar o scraping de **todos** os sites e criar a coleção unificada:

```powershell
.\venv\Scripts\python.exe run_all_pipelines.py --max-articles 10 --workers 5 --build-merged
```

## Resultados
- **Erro de Django Eliminado**: O sistema agora é 100% standalone.
- **Performance**: Todos os sites rodam em paralelo com Playwright.
- **Consolidação**: A coleção `all_news_YYYYMMDD` é gerada automaticamente ao final.

## Próximos Passos (Opcional)
- Refinar os seletores CSS de alguns sites se eles retornarem 0 artigos (devido a mudanças no layout dos sites).
- Agendar a execução deste script diariamente.
