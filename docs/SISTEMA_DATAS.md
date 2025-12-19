# 📅 Sistema de Datas nas Notícias - Guia Completo

## ✅ Sim, as Notícias TÊM Datas!

O sistema de datas é **fundamental** e funciona em **3 níveis**:

---

## 🎯 Nível 1: Data no Nome da Collection

### Formato: `{site}_{YYYYMMDD}`

```
opovo_20251122      ← O Povo de 22/11/2025
ascom_20251122      ← ASCOM de 22/11/2025
estadoce_20251121   ← Estado CE de 21/11/2025
web_all_20251122    ← Consolidado de 22/11/2025
```

### Como é Criado

Quando você executa o scraping:

```python
# Em pipeline_news_standalone.py (linha 124)
collection_name = f"{self.config.name.lower().replace(' ', '_')}_{datetime.now().date().strftime('%Y%m%d')}"

# Resultado: "opovo_20251122"
```

### Como é Usado

O `NewsRetriever` extrai a data do nome:

```python
# Em news_retriever.py (linhas 56-73)
pattern = re.compile(r'(.+)_(\d{8})$')  # Regex para extrair data

for col_name in all_collections:
    match = pattern.match(col_name)
    if match:
        date_str = match.group(2)  # "20251122"
        col_date = datetime.strptime(date_str, '%Y%m%d').date()
        
        # Filtra por período
        if col_date >= cutoff_date:
            news_collections.append(col_name)
```

---

## 🎯 Nível 2: Data nos Metadados do Chunk

### Estrutura dos Metadados

Cada chunk salvo no ChromaDB tem:

```python
{
    "source": "web-article",
    "url": "https://www.opovo.com.br/...",
    "site": "www.opovo.com.br",
    "title": "Título da notícia",
    "author": "Nome do jornalista",
    "pub_date": "2025-11-22T10:30:00",  # ← DATA DE PUBLICAÇÃO!
    "body_length": 3500,
    "chunk_id_in_page": 0,
    "page_number": 1,
    "chunk_text": "Conteúdo..."
}
```

### Como é Extraído

Durante o scraping:

```python
# Em pipeline_news_standalone.py (linhas 119-122)
pub_date_str = await page.locator("time").first.text_content()
pub_date = self.parse_date(pub_date_str.strip())

# Salvo no artigo
return {
    "url": url,
    "title": title,
    "pub_date": pub_date,  # ← datetime object
    "author": author,
    "body": body,
}
```

### Como é Salvo

No ChromaDB:

```python
# Em web2chroma.py (linha 106)
"pub_date": (pub_date.isoformat() if hasattr(pub_date, 'isoformat') 
             else str(pub_date)) if pub_date else None

# Resultado: "2025-11-22T10:30:00"
```

---

## 🎯 Nível 3: Detecção Automática de Período

### Palavras-Chave Temporais

O sistema detecta automaticamente o período baseado na pergunta:

```python
# Em news_retriever.py (linhas 92-121)
def detect_time_range(self, query: str) -> int:
    query_lower = query.lower()
    
    # Hoje/agora → 0 dias
    if any(word in query_lower for word in ['hoje', 'agora', 'atual', 'recente']):
        return 0
    
    # Ontem → 1 dia
    if 'ontem' in query_lower:
        return 1
    
    # Esta semana → 7 dias
    if any(word in query_lower for word in ['semana', 'últimos dias']):
        return 7
    
    # Este mês → 30 dias
    if any(word in query_lower for word in ['mês', 'últimas semanas']):
        return 30
    
    # Default: última semana
    return 7
```

### Exemplos Práticos

| Pergunta | Período Detectado | Coleções Buscadas |
|----------|-------------------|-------------------|
| "Notícias de hoje" | 0 dias | Apenas hoje (22/11) |
| "O que aconteceu ontem?" | 1 dia | Ontem (21/11) |
| "Notícias desta semana" | 7 dias | Últimos 7 dias |
| "Resumo do mês" | 30 dias | Últimos 30 dias |
| "Notícias" (sem palavra temporal) | 7 dias (default) | Última semana |

---

## 🔍 Como Funciona a Busca por Data

### Fluxo Completo

```
1. Usuário pergunta: "Quais as notícias de hoje?"
   ↓
2. detect_time_range() → retorna 0 (hoje)
   ↓
3. get_news_collections(days_back=0)
   ├─ Lista todas as coleções
   ├─ Extrai data do nome (regex)
   ├─ Filtra: col_date >= (hoje - 0 dias)
   └─ Retorna: ["opovo_20251122", "ascom_20251122", ...]
   ↓
4. Busca semântica em TODAS as coleções filtradas
   ↓
5. Retorna chunks ordenados por relevância
```

### Código da Busca

```python
# Em news_retriever.py (linhas 143-203)
def search(self, query, n_results=5, days_back=None):
    # 1. Detectar período
    if days_back is None:
        days_back = self.detect_time_range(query)
    
    # 2. Filtrar coleções por data
    collections = self.get_news_collections(days_back=days_back)
    
    # 3. Buscar em todas as coleções
    all_results = []
    for col_name in collections:
        collection = self.client.get_collection(name=col_name)
        results = collection.query(
            query_embeddings=query_embedding,
            n_results=n_results,
            include=['documents', 'distances', 'metadatas']
        )
        
        # 4. Adicionar resultados com metadados (incluindo pub_date!)
        for doc, distance, metadata in zip(...):
            all_results.append({
                'chunk_text': doc,
                'distance': distance,
                'pub_date': metadata.get('pub_date'),  # ← DATA!
                'title': metadata.get('title'),
                'site': metadata.get('site'),
                **metadata
            })
    
    # 5. Ordenar por relevância
    all_results.sort(key=lambda x: x['distance'])
    return all_results
```

---

## 💡 Casos de Uso Práticos

### 1. Buscar Notícias de Hoje

```python
from news_retriever import NewsRetriever

retriever = NewsRetriever()

# Automático (detecta "hoje")
results = retriever.search("Notícias de hoje sobre economia")

# Manual
results = retriever.search("economia", days_back=0)

for r in results:
    print(f"📅 {r['pub_date']}")
    print(f"📰 {r['title']}")
    print(f"🌐 {r['site']}")
```

### 2. Comparar Notícias de Diferentes Dias

```python
# Hoje
hoje = retriever.search("Prefeitura", days_back=0)

# Ontem
ontem = retriever.search("Prefeitura", days_back=1)

# Última semana
semana = retriever.search("Prefeitura", days_back=7)

print(f"Hoje: {len(hoje)} resultados")
print(f"Ontem: {len(ontem)} resultados")
print(f"Semana: {len(semana)} resultados")
```

### 3. Filtrar por Site E Data

```python
# Notícias do O Povo de hoje
results = retriever.search(
    query="política",
    days_back=0,
    site_filter="opovo"
)

for r in results:
    print(f"{r['pub_date']} - {r['title']}")
```

### 4. Buscar em Collection Específica

```python
# Buscar apenas na collection do dia 22/11
results = retriever.search(
    query="economia",
    collection_name="opovo_20251122"
)
```

---

## 📊 Visualizar Datas Disponíveis

### Script para Ver Todas as Datas

```python
from news_retriever import NewsRetriever
from datetime import datetime

retriever = NewsRetriever()

# Listar todas as coleções de notícias (últimos 30 dias)
collections = retriever.get_news_collections(days_back=30)

print("📅 Datas disponíveis:\n")

# Agrupar por data
from collections import defaultdict
by_date = defaultdict(list)

for col in collections:
    # Extrair data do nome
    match = re.match(r'(.+)_(\d{8})$', col)
    if match:
        site = match.group(1)
        date_str = match.group(2)
        date = datetime.strptime(date_str, '%Y%m%d').date()
        by_date[date].append(site)

# Mostrar
for date in sorted(by_date.keys(), reverse=True):
    sites = ', '.join(by_date[date])
    print(f"{date.strftime('%d/%m/%Y')} - {sites}")
```

**Exemplo de Output**:
```
📅 Datas disponíveis:

22/11/2025 - opovo, ascom, estadoce
21/11/2025 - opovo, ascom
20/11/2025 - opovo
```

---

## 🔧 Customizar Detecção de Período

### Adicionar Novas Palavras-Chave

Edite `news_retriever.py` (linhas 92-121):

```python
def detect_time_range(self, query: str) -> int:
    query_lower = query.lower()
    
    # Hoje
    if any(word in query_lower for word in ['hoje', 'agora', 'atual', 'recente', 'últimas horas']):
        return 0
    
    # Últimos 3 dias
    if any(word in query_lower for word in ['últimos 3 dias', 'três dias']):
        return 3
    
    # Quinzena
    if any(word in query_lower for word in ['quinzena', 'últimas duas semanas']):
        return 15
    
    # ... resto do código
```

---

## 🎯 Filtros Avançados por Data

### Filtrar por Intervalo de Datas Específico

Você pode adicionar este método ao `NewsRetriever`:

```python
def search_by_date_range(
    self,
    query: str,
    start_date: datetime,
    end_date: datetime,
    n_results: int = 5
) -> List[Dict]:
    """Busca notícias em um intervalo de datas específico."""
    
    all_collections = self.list_collections()
    pattern = re.compile(r'(.+)_(\d{8})$')
    
    # Filtrar coleções no intervalo
    filtered_collections = []
    for col_name in all_collections:
        match = pattern.match(col_name)
        if match:
            date_str = match.group(2)
            col_date = datetime.strptime(date_str, '%Y%m%d').date()
            
            if start_date.date() <= col_date <= end_date.date():
                filtered_collections.append(col_name)
    
    # Buscar nas coleções filtradas
    # ... (mesmo código do search())
```

**Uso**:
```python
from datetime import datetime

# Buscar entre 20/11 e 22/11
results = retriever.search_by_date_range(
    query="economia",
    start_date=datetime(2025, 11, 20),
    end_date=datetime(2025, 11, 22),
    n_results=10
)
```

---

## 📈 Ordenar Resultados por Data

### Por Relevância (Padrão)

```python
results = retriever.search("política", n_results=10)
# Já vem ordenado por relevância (menor distance)
```

### Por Data (Mais Recente Primeiro)

```python
results = retriever.search("política", n_results=10)

# Ordenar por pub_date
results_sorted = sorted(
    results,
    key=lambda x: x.get('pub_date', ''),
    reverse=True  # Mais recente primeiro
)

for r in results_sorted:
    print(f"{r['pub_date']} - {r['title']}")
```

### Por Data E Relevância

```python
# Ordenar por data, depois por relevância
results_sorted = sorted(
    results,
    key=lambda x: (x.get('pub_date', ''), x['distance']),
    reverse=True
)
```

---

## ✅ Resumo

### O Sistema de Datas Funciona em 3 Níveis:

1. **Nome da Collection** (`opovo_20251122`)
   - Permite filtrar coleções por período
   - Usado pelo `get_news_collections(days_back=N)`

2. **Metadados do Chunk** (`pub_date: "2025-11-22T10:30:00"`)
   - Data exata de publicação da notícia
   - Retornado em cada resultado
   - Pode ser usado para ordenação

3. **Detecção Automática** (palavras-chave)
   - "hoje" → 0 dias
   - "ontem" → 1 dia
   - "semana" → 7 dias
   - "mês" → 30 dias

### Você Pode:

✅ Buscar notícias de hoje, ontem, semana, mês  
✅ Filtrar por site + data  
✅ Buscar em intervalo de datas específico  
✅ Ordenar por data ou relevância  
✅ Ver todas as datas disponíveis  
✅ Customizar detecção de período  

---

**O sistema de datas é robusto e fundamental para sua aplicação!** 🎉
