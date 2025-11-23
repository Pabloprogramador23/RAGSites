# 🗑️ Arquivos Obsoletos Removidos

## Data: 2025-11-23

### Arquivos Removidos do Diretório Raiz:
1. `check_collections.py` - Script de debug obsoleto
2. `check_merged.py` - Script de debug obsoleto
3. `debug_otimista.py` - Script de debug específico
4. `demo_deteccao.py` - Demo de teste
5. `demo_sistema_datas.py` - Demo de teste
6. `main.py` - Antigo main (substituído por unified_rag.py)
7. `main_busca.py` - Antigo sistema de busca
8. `query.py` - Antigo sistema de query
9. `test_simples.py` - Teste obsoleto
10. `read_files.py` - Duplicado (existe em impressos/)

### Arquivos Removidos do Diretório rag/:
1. `pipeline_ascom_fortaleza.py` - Pipeline antigo (substituído por configs/ascom.py)
2. `pipeline_blog_eliomar.py` - Pipeline antigo (substituído por configs/blog_eliomar.py)
3. `pipeline_estadoce.py` - Pipeline antigo (substituído por configs/estadoce.py)
4. `pipeline_ibandce.py` - Pipeline antigo (substituído por configs/ibandce.py)
5. `pipeline_opiniaoce.py` - Pipeline antigo (substituído por configs/opiniaoce.py)
6. `pipeline_otimista.py` - Pipeline antigo (substituído por configs/otimista.py)
7. `pipeline_povo.py` - Pipeline antigo (substituído por configs/opovo.py)
8. `pipeline.py` - Pipeline genérico obsoleto
9. `build_all_collections.py` - Substituído por run_all_pipelines.py
10. `rag_query.py` - Sistema antigo de query
11. `run_analysis.py` - Script de análise obsoleto
12. `run_scrape_and_rag.py` - Script obsoleto
13. `test_web2chroma.py` - Teste obsoleto

### Arquivos Mantidos (Sistema Atual):
✅ `unified_rag.py` - Sistema RAG unificado
✅ `news_retriever.py` - Retriever de notícias
✅ `app.py` - Interface Streamlit
✅ `run_all_pipelines.py` - Orquestrador de scraping
✅ `rag/pipeline_news_parallel.py` - Pipeline paralelo (ATUAL)
✅ `rag/pipeline_news_standalone.py` - Pipeline standalone (ATUAL)
✅ `rag/configs/*` - Configurações modulares por site
✅ `rag/web2chroma.py` - Indexação no ChromaDB
✅ `rag/utils.py` - Utilitários de scraping
✅ `chunks.py` - Sistema de chunking
✅ `datasets.py` - Configuração de datasets
✅ `retriever.py` - Retriever de documentos
✅ `augmentation.py` - Geração de prompts
✅ `generation.py` - Interface Gemini
✅ `semantic_encoder.py` - Geração de embeddings
✅ `test_unified_system.py` - Teste do sistema unificado
✅ `agentRAG/*` - Sistema agêntico

### Motivo da Remoção:
- Pipelines antigos do Django foram substituídos pelo sistema modular de configs
- Scripts de debug e demo não são necessários em produção
- Arquivos duplicados foram removidos
- Sistema antigo de query foi substituído pelo unified_rag.py

### Backup:
✅ Commit inicial criado antes da remoção: `b14db6f`
✅ Todos os arquivos podem ser recuperados via Git se necessário
