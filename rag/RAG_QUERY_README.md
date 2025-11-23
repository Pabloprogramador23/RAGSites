# 🔍 Sistema RAG Query - Consultas sobre Artigos

Sistema completo de **Retrieval-Augmented Generation (RAG)** para fazer perguntas sobre os artigos coletados pelos pipelines de web scraping.

## 🎯 Funcionalidades

### ✅ Perguntas Naturais
Faça perguntas em linguagem natural sobre os artigos coletados:
- "Quais os principais temas do dia sobre a Prefeitura de Fortaleza?"
- "No site O Povo quais foram as principais notícias de hoje?"
- "O que foi publicado sobre economia essa semana?"
- "Resumo das notícias políticas de hoje"

### ✅ Filtros Avançados
- **Por site**: Filtrar por fonte específica (O Povo, ASCOM, Blog do Eliomar, etc)
- **Por data**: Buscar em coleções de datas específicas
- **Número de resultados**: Controlar quantos chunks usar (5-20)

### ✅ Fontes Citadas
- Cada resposta inclui as fontes consultadas
- Links diretos para os artigos originais
- Metadados completos (site, autor, título)

---

## 📁 Arquitetura

```
rag/
├── rag_query.py           # Core RAG (Retriever, Augmentation, Generation, Pipeline)
└── web2chroma.py          # Indexação de artigos (já existente)

app/
├── views/
│   └── rag_query_view.py  # Views Django
├── url_configs/
│   └── rag_query_urls.py  # URLs
└── templates/
    └── rag_query/
        ├── page.html                    # Interface principal
        └── partials/
            ├── answer.html              # Partial de resposta
            └── error.html               # Partial de erro
```

---

## 🔄 Fluxo de Funcionamento

```mermaid
1. USUÁRIO FAZ PERGUNTA
   ↓
2. RAGRetriever → Busca semântica no ChromaDB
   - Gera embedding da pergunta
   - Busca top-K chunks mais similares
   - Aplica filtros (site, data)
   ↓
3. RAGAugmentation → Gera prompt otimizado
   - Formata chunks com metadados
   - Adiciona instruções para o LLM
   - Contexto + Pergunta
   ↓
4. RAGGeneration → Gemini responde
   - Processa com Gemini 2.0 Flash
   - Retorna resposta em Markdown
   ↓
5. UI EXIBE RESULTADO
   - Resposta formatada
   - Fontes citadas com links
   - Metadados da busca
```

---

## 🚀 Como Usar

### 1. Via Interface Web

Acesse: `http://localhost:8000/consultar-noticias/`

1. Digite sua pergunta no campo de texto
2. (Opcional) Adicione filtros por site
3. Clique em "Buscar Resposta"
4. Aguarde a resposta formatada com fontes

### 2. Via API REST

```bash
curl -X POST http://localhost:8000/consultar-noticias/api/query/ \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Quais os principais temas sobre prefeitura?",
    "site_filter": "opovo.com.br",
    "n_results": 5
  }'
```

### 3. Via Python (programático)

```python
from rag.rag_query import RAGPipeline

# Inicializar
rag = RAGPipeline()

# Fazer pergunta
result = rag.query(
    question="Quais os principais temas sobre a Prefeitura de Fortaleza?",
    n_results=5,
    site_filter="opovo.com.br",
    return_chunks=True
)

print(result["answer"])
print(f"Fontes: {len(result['chunks'])}")
```

---

## 🧪 Testar o Sistema

Execute o script de teste:

```bash
python test_rag_query.py
```

O script irá:
1. ✅ Conectar ao ChromaDB
2. ✅ Listar coleções disponíveis
3. ✅ Executar 3 perguntas de teste
4. ✅ Mostrar respostas e fontes

---

## ⚙️ Configuração

### Variáveis de Ambiente

```env
GEMINI_API_KEY=sua_chave_aqui
```

### Parâmetros Ajustáveis

**rag_query.py**:
```python
# Modelo Gemini
model = "gemini-2.0-flash-exp"  # Pode trocar por gemini-1.5-pro, etc

# Número de chunks
n_results = 5  # Padrão: 5 (pode ir de 1 a 20)

# Embedding model
SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")  # Fixo
```

---

## 📊 Metadados dos Chunks

Cada chunk armazenado no ChromaDB contém:

```python
{
    "source": "web-article",
    "url": "https://...",
    "site": "www.opovo.com.br",
    "title": "Título do artigo",
    "author": "Nome do autor",
    "pub_date": "2025-11-16T10:30:00",
    "body_length": 5234,
    "chunk_text": "Texto do chunk...",
    "chunk_id_in_page": 0,
    "page_number": 1
}
```

---

## 🎨 Interface

### Características
- ✅ Design moderno com gradientes
- ✅ Textarea expansível automaticamente
- ✅ Loading spinner durante processamento
- ✅ Exemplos de perguntas clicáveis
- ✅ Filtros avançados (site, quantidade)
- ✅ Respostas em Markdown formatado
- ✅ Seção de fontes com links
- ✅ Metadados da busca

### Tecnologias
- HTMX para interações dinâmicas
- Bootstrap 5 para layout
- Bootstrap Icons
- Markdown rendering

---

## 🔗 Endpoints

| Método | URL | Descrição |
|--------|-----|-----------|
| GET | `/consultar-noticias/` | Página principal |
| POST | `/consultar-noticias/api/query/` | API REST (JSON) |
| POST | `/consultar-noticias/htmx/query/` | HTMX endpoint (HTML) |
| GET | `/consultar-noticias/api/collections/` | Listar coleções |

---

## 💡 Exemplos de Perguntas

### Por Tema
- "Quais os principais temas do dia sobre saúde?"
- "O que foi publicado sobre educação esta semana?"
- "Resumo das notícias de segurança pública"

### Por Entidade
- "Notícias sobre a Prefeitura de Fortaleza"
- "O que saiu sobre o prefeito?"
- "Menções à CDL Fortaleza"

### Por Site
- "No site O Povo quais foram as principais notícias?"
- "O que o Blog do Eliomar publicou sobre política?"
- "Notícias da ASCOM Fortaleza de hoje"

### Por Categoria
- "Notícias de economia desta semana"
- "Eventos culturais anunciados"
- "Resumo das notícias políticas"

---

## 🐛 Troubleshooting

### "Nenhuma coleção encontrada"
**Solução**: Execute um pipeline primeiro para coletar artigos:
```bash
python rag/pipeline_povo.py
```

### "GEMINI_API_KEY não configurada"
**Solução**: Adicione a chave no `.env`:
```env
GEMINI_API_KEY=sua_chave_aqui
```

### "Não encontrei informações suficientes"
**Solução**: 
- Aumente `n_results` (ex: 10 ou 15)
- Remova filtros muito restritivos
- Certifique-se que artigos sobre o tema foram coletados

---

## 🚀 Próximos Passos

- [ ] Cache de respostas frequentes
- [ ] Histórico de perguntas do usuário
- [ ] Export de respostas (PDF/Word)
- [ ] Análise de sentimento nas respostas
- [ ] Sugestões automáticas de perguntas
- [ ] Multi-idioma (EN/ES)
- [ ] Integração com Telegram/WhatsApp

---

## 📝 Licença

Parte do sistema AppClippingDjangoLivre
