# 🚀 Guia Rápido - RAG Unificado

## ⚡ Comandos Essenciais

### 1️⃣ Testar o Sistema
```bash
python test_unified_system.py
```

### 2️⃣ Fazer Scraping de Notícias

#### O Povo (Recomendado para teste)
```bash
python rag/pipeline_news_standalone.py --site opovo --max-articles 10
```

#### Site Customizado
```bash
python rag/pipeline_news_standalone.py --site generic --base-url https://exemplo.com --max-articles 5
```

### 3️⃣ Executar Interface Streamlit
```bash
streamlit run app.py
```

### 4️⃣ Uso via Python

```python
from unified_rag import UnifiedRAG

# Inicializar
rag = UnifiedRAG()

# Pergunta automática (sistema decide)
result = rag.query("Quais as principais notícias de hoje?")
print(result["answer"])

# Forçar busca em notícias
result = rag.query(
    "Prefeitura de Fortaleza",
    force_type="news",
    site_filter="opovo",
    n_results=5
)

# Forçar busca em documentos
result = rag.query(
    "O que são datasets sintéticos?",
    force_type="documents",
    n_results=5
)
```

---

## 📊 Verificar Dados

### Listar Coleções Disponíveis
```python
from news_retriever import NewsRetriever

retriever = NewsRetriever()

# Todas as coleções
print(retriever.list_collections())

# Apenas notícias (últimos 7 dias)
print(retriever.get_news_collections(days_back=7))

# Estatísticas de uma coleção
stats = retriever.get_collection_stats("opovo_20251122")
print(stats)
```

### Listar Datasets
```python
from unified_rag import UnifiedRAG

rag = UnifiedRAG()
datasets = rag.list_available_datasets()

print("Documentos:", datasets['documents'])
print("Notícias:", datasets['news'])
```

---

## 🔧 Configuração Inicial

### 1. Instalar Dependências
```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Configurar API Key
```bash
echo "GEMINI_API_KEY=sua_chave_aqui" > .env
```

### 3. Indexar Documentos (Opcional)
```bash
# Papers sintéticos
python main.py

# Direito constitucional
python semantic_encoder.py
```

---

## 🐛 Troubleshooting Rápido

### Erro: "Nenhuma coleção encontrada"
```bash
# Solução: Fazer scraping
python rag/pipeline_news_standalone.py --site opovo --max-articles 5
```

### Erro: "GEMINI_API_KEY não configurada"
```bash
# Solução: Adicionar no .env
echo "GEMINI_API_KEY=sua_chave" >> .env
```

### Erro: "playwright not found"
```bash
# Solução: Instalar browsers
playwright install chromium
```

### Erro: "Collection não existe"
```bash
# Solução: Indexar documentos
python main.py
```

---

## 📝 Exemplos de Perguntas

### 📰 Notícias
- "Quais as principais notícias de hoje?"
- "O que foi publicado sobre a Prefeitura de Fortaleza?"
- "Notícias de ontem sobre política"
- "No O Povo, quais foram as notícias desta semana?"

### 📄 Documentos
- "O que são datasets sintéticos?"
- "Explique sobre abandono afetivo no direito constitucional"
- "Como detectar objetos em imagens usando datasets sintéticos?"

---

## 🎯 Workflow Recomendado

### Primeira Vez
1. ✅ Testar sistema: `python test_unified_system.py`
2. ✅ Fazer scraping: `python rag/pipeline_news_standalone.py --site opovo --max-articles 10`
3. ✅ Executar interface: `streamlit run app.py`
4. ✅ Testar perguntas na interface

### Uso Diário
1. ✅ Fazer scraping matinal: `python rag/pipeline_news_standalone.py --site opovo --max-articles 20`
2. ✅ Usar interface para consultas
3. ✅ (Opcional) Scraping de outros sites

### Desenvolvimento
1. ✅ Adicionar novo site em `rag/pipeline_news_standalone.py`
2. ✅ Adicionar dataset em `datasets.py`
3. ✅ Testar com `test_unified_system.py`

---

## 📚 Documentação Completa

- **README.md** - Documentação principal
- **INTEGRATION_SUMMARY.md** - Resumo da integração
- **rag/README.md** - Documentação dos pipelines
- **rag/RAG_QUERY_README.md** - Sistema de consultas

---

## 💡 Dicas

### Performance
- Use `n_results=3-5` para respostas rápidas
- Use `n_results=10-15` para respostas mais completas
- Filtro por site reduz tempo de busca

### Qualidade
- Perguntas específicas = respostas melhores
- Mencione período temporal ("hoje", "ontem")
- Use filtros quando souber a fonte

### Scraping
- Execute diariamente para manter atualizado
- Use `--max-articles 20-50` para cobertura boa
- Combine múltiplos sites com `build_all_collections.py`

---

Criado em: 2025-11-22
