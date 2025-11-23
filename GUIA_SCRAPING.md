# Guia Rapido - Testando o Scraping

## Status da Instalacao

- [x] Python 3.12.9
- [x] Ambiente virtual (venv)
- [x] Dependencias instaladas
- [ ] Chromium (instalando agora...)

---

## Apos Chromium Instalar

### 1. Testar Scraping Basico (3 artigos)

```powershell
.\venv\Scripts\python.exe rag\pipeline_news_standalone.py --site opovo --max-articles 3
```

**O que vai acontecer:**
1. Playwright abre o site O Povo
2. Coleta links de noticias
3. Extrai titulo, data, autor, corpo de 3 artigos
4. Salva no ChromaDB (colecao: `o_povo_20251122`)

**Tempo estimado:** 1-2 minutos

---

### 2. Scraping Completo (10 artigos)

```powershell
.\venv\Scripts\python.exe rag\pipeline_news_standalone.py --site opovo --max-articles 10
```

**Tempo estimado:** 3-5 minutos

---

### 3. Verificar Colecoes Criadas

```powershell
.\venv\Scripts\python.exe -c "from news_retriever import NewsRetriever; r = NewsRetriever(); print('\nColecoes:', r.list_collections())"
```

---

### 4. Testar Busca nas Noticias

```powershell
.\venv\Scripts\python.exe -c "from news_retriever import NewsRetriever; r = NewsRetriever(); results = r.search('noticias', n_results=3); print(f'\n{len(results)} resultados'); [print(f\"- {r.get('title', 'N/A')}\") for r in results[:3]]"
```

---

## Troubleshooting

### Erro: "Chromium not found"
```powershell
.\venv\Scripts\python.exe -m playwright install chromium
```

### Erro ao acessar site
- Verifique conexao com internet
- Tente com menos artigos: `--max-articles 1`

### Erro de timeout
- Aumente timeout ou use `--max-articles 3`

---

## Proximos Passos

Apos scraping bem-sucedido:

1. **Configurar GEMINI_API_KEY** no .env
2. **Testar interface Streamlit**:
   ```powershell
   .\venv\Scripts\streamlit.exe run app.py
   ```
3. **Fazer perguntas sobre as noticias**

---

## Comandos Uteis

### Ver progresso da instalacao do Chromium
```powershell
# O comando esta rodando em background
# Aguarde a mensagem de conclusao
```

### Cancelar instalacao (se necessario)
```powershell
# Ctrl+C no terminal
```

### Reinstalar Chromium
```powershell
.\venv\Scripts\python.exe -m playwright install --force chromium
```
