# 📰 RAG - Pipelines de Scraping de Notícias

Sistema modular de scraping de notícias com configurações por site.

## 🏗️ Estrutura

```
rag/
├── configs/                      # Configurações por site (MODULAR)
│   ├── __init__.py              # Carrega todas as configs automaticamente
│   ├── opovo.py                 # O Povo
│   ├── g1ceara.py               # G1 Ceará
│   ├── diariodonordeste.py      # Diário do Nordeste
│   ├── estadoce.py              # Estado CE
│   ├── ascom.py                 # ASCOM Fortaleza
│   ├── blog_eliomar.py          # Blog do Eliomar
│   ├── blog_roberto_moreira.py  # Blog Roberto Moreira
│   ├── gcmais.py                # GCMais
│   ├── opiniaoce.py             # Opinião CE
│   ├── otimista.py              # Otimista
│   └── generic.py               # Configuração genérica
│
├── pipeline_news_parallel.py    # Pipeline PARALELO (5-10x mais rápido)
├── pipeline_news_standalone.py  # Pipeline standalone (sequencial)
├── web2chroma.py                # Indexação no ChromaDB
├── utils.py                     # Utilitários de scraping
├── news_config.py               # Classe NewsScraperConfig
│
├── datasets/                    # Datasets de impressos (análise)
└── impressos/                   # Sistema de análise de impressos
```

## 🚀 Como Usar

### 1. Scraping de Site Específico (Paralelo - Recomendado)

```bash
# O Povo (10 artigos, 5 workers)
python -m rag.pipeline_news_parallel --site opovo --max-articles 10 --workers 5

# G1 Ceará
python -m rag.pipeline_news_parallel --site g1ceara --max-articles 20 --workers 10

# Diário do Nordeste
python -m rag.pipeline_news_parallel --site diariodonordeste --max-articles 15
```

### 2. Scraping de TODOS os Sites (Orquestrador)

```bash
# Do diretório raiz:
python run_all_pipelines.py --max-articles 10 --workers 5 --build-merged
```

### 3. Adicionar Novo Site

Crie um arquivo em `configs/meu_site.py`:

```python
from rag.news_config import NewsScraperConfig

CONFIG = NewsScraperConfig(
    name="Meu Site",
    base_url="https://meusite.com/noticias/",
    article_link_selector="a.noticia",
    link_regex=r'meusite\.com/noticias/.+',  # Opcional
    title_selector="h1.titulo",
    date_selector="time",
    author_selector="span.autor",
    paragraph_selectors=["article p", "div.content p"],
    container_selectors=["article", "div.content"],
)
```

O sistema carrega automaticamente! 🎉

## 📊 Sites Configurados

| Site | Arquivo | Status |
|------|---------|--------|
| O Povo | `opovo.py` | ✅ |
| G1 Ceará | `g1ceara.py` | ✅ |
| Diário do Nordeste | `diariodonordeste.py` | ✅ |
| Estado CE | `estadoce.py` | ✅ |
| ASCOM Fortaleza | `ascom.py` | ✅ |
| Blog Eliomar | `blog_eliomar.py` | ✅ |
| Blog Roberto Moreira | `blog_roberto_moreira.py` | ✅ |
| GCMais | `gcmais.py` | ✅ |
| Opinião CE | `opiniaoce.py` | ✅ |
| Otimista | `otimista.py` | ✅ |

## 🔧 Componentes

### `pipeline_news_parallel.py`
- ✅ Scraping **assíncrono** com Playwright
- ✅ 5-10 artigos **simultâneos** (configurável)
- ✅ 5-10x **mais rápido** que sequencial
- ✅ Parsing de datas em português
- ✅ Salvamento automático no ChromaDB

### `web2chroma.py`
- ✅ Indexação de artigos no ChromaDB
- ✅ Chunking inteligente (5000 chars, overlap 1000)
- ✅ Embeddings multilíngues
- ✅ Metadados ricos (site, data, autor, URL)

### `utils.py`
- ✅ Funções auxiliares de scraping
- ✅ Extração de texto com fallbacks
- ✅ Limpeza de HTML

## 📝 Formato das Coleções

Coleções são criadas com o padrão: `{site}_{YYYYMMDD}`

Exemplos:
- `opovo_20251123` - O Povo de 23/11/2025
- `g1ceara_20251123` - G1 Ceará de 23/11/2025
- `all_news_20251123` - Consolidado de todos os sites

## 🎯 Metadados dos Artigos

Cada artigo indexado contém:

```python
{
    "url": "https://...",
    "title": "Título do artigo",
    "pub_date": datetime,
    "author": "Nome do autor",
    "body": "Texto completo",
    "site": "www.opovo.com.br",
    "fetched_at": datetime
}
```

## 📚 Documentação Adicional

- **README.md** (raiz) - Documentação completa do sistema
- **QUICKSTART.md** - Guia rápido de uso
- **GUIA_SCRAPING.md** - Guia detalhado de scraping

---

**Sistema modular e escalável para scraping de notícias brasileiras** 🚀
