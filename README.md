# 📰 RAG Unificado - Documentos & Notícias

Sistema RAG integrado que combina busca em documentos acadêmicos e notícias de portais brasileiros.

## 🎯 Funcionalidades

### ✅ Dual-Mode RAG
- **Documentos**: Papers, PDFs, artigos técnicos
- **Notícias**: Scraping de portais de notícias em tempo real

### ✅ Roteamento Inteligente
- Detecção automática do tipo de consulta
- Seleção do dataset mais apropriado
- Suporte a múltiplas fontes

### ✅ Filtros Avançados
- Filtro por site/portal (notícias)
- Filtro temporal automático (hoje, semana, mês)
- Controle de número de resultados

---

## 🏗️ Arquitetura

```
┌─────────────────────────────────────────────────────────────┐
│                    UNIFIED RAG SYSTEM                        │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────┐         ┌──────────────┐                  │
│  │   AgentRAG   │────────▶│  Datasets    │                  │
│  │  (Routing)   │         │  (Config)    │                  │
│  └──────────────┘         └──────────────┘                  │
│         │                                                     │
│         ├─────────────┬──────────────┐                      │
│         ▼             ▼              ▼                       │
│  ┌──────────┐  ┌─────────────┐  ┌──────────┐               │
│  │Document  │  │    News     │  │Augment & │               │
│  │Retriever │  │  Retriever  │  │Generate  │               │
│  └──────────┘  └─────────────┘  └──────────┘               │
│         │             │              │                       │
│         └─────────────┴──────────────┘                      │
│                       ▼                                      │
│              ┌─────────────────┐                            │
│              │   ChromaDB      │                            │
│              │  Vector Store   │                            │
│              └─────────────────┘                            │
└─────────────────────────────────────────────────────────────┘
```

---

## 📁 Estrutura de Arquivos

### Arquivos Principais

```
RAGSites/
├── unified_rag.py              # Sistema RAG unificado (NOVO)
├── news_retriever.py           # Retriever de notícias (NOVO)
├── datasets.py                 # Configuração de datasets (ATUALIZADO)
├── app.py                      # Interface Streamlit (ATUALIZADO)
│
├── retriever.py                # Retriever de documentos (EXISTENTE)
├── augmentation.py             # Geração de prompts (EXISTENTE)
├── generation.py               # Interface Gemini (EXISTENTE)
├── chunks.py                   # Sistema de chunking (EXISTENTE)
├── semantic_encoder.py         # Geração de embeddings (EXISTENTE)
│
├── rag/                        # Pipelines de notícias
│   ├── web2chroma.py          # Indexação de artigos (ADAPTADO)
│   ├── pipeline_news_standalone.py  # Pipeline genérico (NOVO)
│   ├── pipeline_povo.py       # Pipeline O Povo
│   ├── pipeline_estadoce.py   # Pipeline Estado CE
│   ├── utils.py               # Helpers de scraping
│   └── ...
│
└── agentRAG/                   # Sistema de roteamento
    ├── agenticRAG.py
    ├── agenticRAGemini.py
    └── ...
```

---

## 🚀 Como Usar

### 1. Instalação

```bash
# Instalar dependências
pip install -r requirements.txt

# Ou com uv
uv sync
```

### 2. Configurar API Keys

Crie/edite o arquivo `.env`:

```env
GEMINI_API_KEY=sua_chave_aqui
```

### 3. Indexar Documentos (Opcional)

```bash
# Indexar papers sintéticos
python main.py

# Indexar documentos de direito
python semantic_encoder.py
```

### 4. Fazer Scraping de Notícias

#### Opção A: Pipeline Standalone (Recomendado)

```bash
# Scraping do O Povo
python rag/pipeline_news_standalone.py --site opovo --max-articles 10

# Scraping genérico (customizado)
python rag/pipeline_news_standalone.py --site generic --base-url https://exemplo.com --max-articles 5
```

#### Opção B: Pipelines Originais (Requer Django)

```bash
# Pipeline O Povo
python rag/pipeline_povo.py

# Todos os sites
python -m rag.build_all_collections --max-articles 5
```

### 5. Executar Interface Streamlit

```bash
streamlit run app.py
```

Acesse: http://localhost:8501

---

## 💬 Exemplos de Uso

### Via Interface Streamlit

1. Abra http://localhost:8501
2. Escolha o tipo de busca (Automático/Notícias/Documentos)
3. Digite sua pergunta
4. Veja a resposta com fontes

### Via Python (Programático)

```python
from unified_rag import UnifiedRAG

# Inicializar
rag = UnifiedRAG()

# Pergunta sobre notícias
result = rag.query(
    question="Quais as principais notícias de hoje sobre a Prefeitura?",
    n_results=5,
    force_type="news",  # Opcional: forçar tipo
    site_filter="opovo"  # Opcional: filtrar por site
)

print(result["answer"])
print(f"Tipo: {result['metadata']['dataset_type']}")
print(f"Chunks: {result['metadata']['chunks_found']}")

# Pergunta sobre documentos
result = rag.query(
    question="O que são datasets sintéticos?",
    n_results=5,
    force_type="documents"
)

print(result["answer"])
```

### Apenas Notícias

```python
from news_retriever import NewsRetriever

retriever = NewsRetriever()

# Listar coleções disponíveis
collections = retriever.get_news_collections(days_back=7)
print(f"Coleções da última semana: {collections}")

# Buscar notícias
results = retriever.search(
    query="Prefeitura de Fortaleza",
    n_results=5,
    site_filter="opovo",
    days_back=1  # Apenas hoje
)

for result in results:
    print(f"- {result['title']}")
    print(f"  Fonte: {result['site']}")
    print(f"  Relevância: {1 - result['distance']:.1%}")
```

---

## 📊 Datasets Disponíveis

### Documentos

| Dataset | Descrição | Idioma |
|---------|-----------|--------|
| `synthetic_dataset_papers` | Papers sobre datasets sintéticos | EN |
| `direito_constitucional` | Documentos jurídicos | PT-BR |

### Notícias

Coleções dinâmicas no formato: `{site}_{YYYYMMDD}`

Exemplos:
- `opovo_20251122` - O Povo de 22/11/2025
- `ascom_20251122` - ASCOM Fortaleza de 22/11/2025
- `web_all_20251122` - Consolidado de todos os sites

**Sites suportados:**
- O Povo (opovo.com.br)
- Estado CE
- ASCOM Fortaleza
- Blog do Eliomar
- iBandCE
- Opinião CE
- Otimista

---

## 🔧 Configuração Avançada

### Adicionar Novo Site de Notícias

Edite `rag/pipeline_news_standalone.py`:

```python
SITE_CONFIGS = {
    # ... configs existentes ...
    
    "meu_site": NewsScraperConfig(
        name="Meu Site",
        base_url="https://meusite.com/noticias/",
        article_link_selector="a.noticia",
        title_selector="h1.titulo",
        date_selector="time.data",
        author_selector="span.autor",
        paragraph_selectors=["article p"],
        container_selectors=["article"],
    ),
}
```

### Customizar Datasets

Edite `datasets.py`:

```python
self.datasets = [
    # ... datasets existentes ...
    
    {
        "dataset": "meu_dataset",
        "description": "Descrição do dataset",
        "locale": "pt-br",
        "type": "news",  # ou "documents"
        "pattern": "meu_site_\\d{8}$"  # Regex para matching
    },
]
```

---

## 🐛 Troubleshooting

### "Nenhuma coleção encontrada"

**Causa**: Não há notícias indexadas.

**Solução**: Execute um pipeline de scraping:
```bash
python rag/pipeline_news_standalone.py --site opovo --max-articles 10
```

### "GEMINI_API_KEY não configurada"

**Causa**: API key não está no `.env`.

**Solução**: Adicione a chave:
```bash
echo "GEMINI_API_KEY=sua_chave" >> .env
```

### "Erro ao buscar documentos"

**Causa**: Collection não existe no ChromaDB.

**Solução**: Indexe os documentos primeiro:
```bash
python main.py
```

### Playwright não instalado

**Causa**: Browsers do Playwright não foram instalados.

**Solução**:
```bash
playwright install chromium
```

---

## 📈 Melhorias Futuras

- [ ] Cache de respostas frequentes
- [ ] Histórico persistente de conversas
- [ ] Export de respostas (PDF/Markdown)
- [ ] Agendamento automático de scraping
- [ ] Interface web para gerenciar pipelines
- [ ] Suporte a mais idiomas
- [ ] Análise de sentimento nas notícias
- [ ] Detecção de fake news
- [ ] Integração com Telegram/WhatsApp

---

## 📝 Changelog

### v2.0 - Sistema Unificado (2025-11-22)

**✨ Novidades:**
- Sistema RAG unificado (documentos + notícias)
- Retriever especializado para notícias
- Pipeline standalone sem dependências Django
- Interface Streamlit melhorada
- Roteamento inteligente entre datasets

**🔧 Melhorias:**
- `web2chroma.py` agora funciona sem Django
- `datasets.py` expandido com tipos de datasets
- `app.py` completamente redesenhado

**🐛 Correções:**
- Bug no `app.py` (variável `query` não definida)
- Imports incorretos no `agentRAG/__init__.py`

---

## 📄 Licença

Parte do projeto RAGSites - Sistema RAG para Documentos e Notícias
