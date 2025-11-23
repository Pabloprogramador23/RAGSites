# Scraping Sequencial vs Paralelo - Comparacao

## Problema Atual: SEQUENCIAL (Lento)

### Como funciona:
```python
for link in links:
    article = await extract_article(page, link)  # Espera terminar
    articles.append(article)
```

### Fluxo:
```
Artigo 1 → [30s] → Artigo 2 → [30s] → Artigo 3 → [30s]
Total: 90 segundos para 3 artigos
```

### Problemas:
- ❌ **1 artigo por vez** (desperdica tempo)
- ❌ **Espera ociosa** (navegador parado enquanto processa)
- ❌ **Escala linear** (10 artigos = 5 minutos)

---

## Solucao: PARALELO (Rapido!)

### Como funciona:
```python
tasks = [extract_article(browser, link, i) for i, link in enumerate(links)]
results = await asyncio.gather(*tasks)  # Todos simultaneos!
```

### Fluxo:
```
Artigo 1 ┐
Artigo 2 ├→ [30s] → Todos prontos!
Artigo 3 ┘

Total: 30 segundos para 3 artigos
```

### Vantagens:
- ✅ **5-10 artigos simultaneos**
- ✅ **Usa tempo de espera** (enquanto um carrega, outros processam)
- ✅ **Escala sub-linear** (10 artigos = ~1 minuto)

---

## Comparacao de Performance

| Artigos | Sequencial | Paralelo (5 workers) | Ganho |
|---------|------------|----------------------|-------|
| 3       | ~90s       | ~30s                 | 3x    |
| 10      | ~300s (5min) | ~60s (1min)        | 5x    |
| 50      | ~1500s (25min) | ~300s (5min)     | 5x    |
| 100     | ~3000s (50min) | ~600s (10min)    | 5x    |

---

## Diferencas Tecnicas

### Sequencial (pipeline_news_standalone.py)

```python
# 1 pagina compartilhada
page = await browser.new_page()

# Processa um por vez
for link in links:
    article = await extract_article(page, link)
```

**Problema**: Todos usam a mesma pagina, entao precisam esperar.

---

### Paralelo (pipeline_news_parallel.py)

```python
# Cada artigo tem seu proprio contexto
async def extract_article(browser, url, index):
    context = await browser.new_context()  # Contexto proprio!
    page = await context.new_page()        # Pagina propria!
    
    # Extrai...
    
    await context.close()

# Semaforo para limitar workers
semaphore = asyncio.Semaphore(max_workers)

# Processa todos em paralelo
tasks = [extract_with_semaphore(link, i) for i, link in enumerate(links)]
results = await asyncio.gather(*tasks)
```

**Vantagem**: Cada artigo tem seu proprio contexto, podem rodar simultaneamente!

---

## Como Usar

### Sequencial (Lento - para testes)
```powershell
.\venv\Scripts\python.exe -m rag.pipeline_news_standalone --site opovo --max-articles 10
```

### Paralelo (Rapido - para producao)
```powershell
.\venv\Scripts\python.exe -m rag.pipeline_news_parallel --site opovo --max-articles 10 --workers 5
```

**Parametros**:
- `--max-articles`: Quantos artigos extrair
- `--workers`: Quantos artigos processar simultaneamente (default: 5)

---

## Configuracao de Workers

### Recomendacoes:

| Cenario | Workers | Motivo |
|---------|---------|--------|
| Teste local | 3-5 | Nao sobrecarregar maquina |
| Producao | 5-10 | Balanco entre velocidade e recursos |
| Servidor potente | 10-20 | Maximo desempenho |

### Como escolher:

```powershell
# Conservador (seguro)
--workers 3

# Balanceado (recomendado)
--workers 5

# Agressivo (rapido, mas usa mais recursos)
--workers 10
```

---

## Limitacoes e Cuidados

### 1. Memoria
- Cada worker usa ~50-100MB
- 10 workers = ~1GB de RAM

### 2. Rede
- Muitos workers podem ser bloqueados pelo site
- Recomendado: max 10 workers

### 3. Rate Limiting
- Alguns sites limitam requisicoes
- Se houver erros 429, reduza workers

---

## Exemplo Pratico

### Scraping de 50 artigos:

```powershell
# Sequencial: ~25 minutos
.\venv\Scripts\python.exe -m rag.pipeline_news_standalone --site opovo --max-articles 50

# Paralelo: ~5 minutos (5x mais rapido!)
.\venv\Scripts\python.exe -m rag.pipeline_news_parallel --site opovo --max-articles 50 --workers 10
```

---

## Scraping de Multiplos Sites

Para scraping de varios sites simultaneamente, crie um script:

```python
# scrape_all_sites.py
import asyncio
from rag.pipeline_news_parallel import NewsScraperParallel, SITE_CONFIGS

async def scrape_all():
    sites = ["opovo", "estadoce", "ascom"]
    
    tasks = []
    for site in sites:
        config = SITE_CONFIGS[site]
        scraper = NewsScraperParallel(config)
        tasks.append(scraper.run(max_articles=20, max_workers=5))
    
    results = await asyncio.gather(*tasks)
    
    for site, result in zip(sites, results):
        print(f"{site}: {result['articles_extracted']} artigos")

asyncio.run(scrape_all())
```

**Tempo**: ~2-3 minutos para 60 artigos (3 sites x 20 artigos)

---

## Resumo

| Aspecto | Sequencial | Paralelo |
|---------|------------|----------|
| Velocidade | Lento | 5-10x mais rapido |
| Uso de CPU | Baixo | Medio |
| Uso de RAM | Baixo | Medio-Alto |
| Complexidade | Simples | Media |
| Recomendado para | Testes | Producao |

---

## Proximos Passos

1. **Testar paralelo**:
   ```powershell
   .\venv\Scripts\python.exe -m rag.pipeline_news_parallel --site opovo --max-articles 10 --workers 5
   ```

2. **Comparar tempos**:
   - Anotar tempo do sequencial
   - Anotar tempo do paralelo
   - Calcular ganho

3. **Ajustar workers**:
   - Comecar com 5
   - Aumentar se tiver recursos
   - Reduzir se houver erros

4. **Automatizar**:
   - Criar script para rodar diariamente
   - Usar agendador (cron, Task Scheduler)
