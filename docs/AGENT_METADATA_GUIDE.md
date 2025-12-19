# Guia para Agente de IA: Implementando Busca com Metadados e Filtros

**Objetivo Principal:** Modificar um pipeline de RAG (Retrieval-Augmented Generation) para suportar buscas filtradas por metadados. Isso tornará as respostas mais rápidas e precisas, permitindo que o sistema consulte apenas um subconjunto relevante de dados (ex: notícias de uma fonte específica ou de uma data).

A implementação é dividida em duas fases principais:
1.  **Fase 1: Enriquecer os Dados na Ingestão:** Modificar o script que salva os dados no banco de dados vetorial para incluir metadados (`source`, `date`) em cada "chunk" de texto.
2.  **Fase 2: Utilizar Filtros na Recuperação:** Modificar o script que faz a busca no banco de dados para que ele possa usar filtros e restringir o escopo da busca.

---

### Fase 1: Modificar o Pipeline de Ingestão

O objetivo desta fase é garantir que cada documento salvo no banco de dados vetorial (ChromaDB ou similar) esteja acompanhado de um dicionário de metadados.

#### **Passo 1: Localize o Ponto de Ingestão**

Encontre o script e a função responsáveis por adicionar dados ao banco de dados. Procure pela chamada de método que realiza a inserção, que geralmente se parece com:

```python
# Exemplo de como a chamada pode ser hoje
collection.add(
    documents=lista_de_textos,
    ids=lista_de_ids
)
```

#### **Passo 2: Extraia os Metadados**

Antes da chamada `collection.add()`, você precisa ter uma lista de dicionários de metadados. Cada dicionário na lista deve corresponder a um documento na `lista_de_textos`.

A estrutura do dicionário de metadados deve ser:

```python
# Estrutura padrão de metadados para cada chunk
metadata = {
    "source": "nome_do_site_de_noticia",  # ex: "diariodonordeste", "opovo"
    "date": "YYYY-MM-DD",              # ex: "2025-11-25"
    "url": "https://..."                 # URL original do artigo (opcional, mas recomendado)
}
```

O código que extrai notícias da web deve ser adaptado para capturar também a **fonte** (que geralmente é fixa para cada script de scraping) e a **data de publicação** (extraída do HTML da página).

#### **Passo 3: Modifique a Chamada de Inserção**

Altere a chamada `collection.add()` para incluir o parâmetro `metadatas`. É crucial que a `lista_de_metadados` tenha exatamente o mesmo número de itens que a `lista_de_textos`.

```python
# Como a chamada deve ficar
collection.add(
    documents=lista_de_textos,
    metadatas=lista_de_metadados, # Parâmetro adicionado
    ids=lista_de_ids
)
```

**Resumo da Ação para a Fase 1:**
1.  Identifique o script de ingestão de dados.
2.  Para cada documento processado, extraia a `source` e a `date`.
3.  Monte uma lista de dicionários de metadados.
4.  Passe essa lista para o parâmetro `metadatas` da função `collection.add()`.

---

### Fase 2: Modificar o Pipeline de Recuperação (Busca)

O objetivo desta fase é permitir que o sistema filtre os dados *antes* de realizar a busca por similaridade semântica.

#### **Passo 1: Localize o Ponto de Busca**

Encontre o script e a função responsáveis por fazer buscas no banco de dados vetorial. Procure pela chamada de método que realiza a consulta, que geralmente se parece com:

```python
# Exemplo de como a chamada de busca pode ser hoje
search_results = collection.query(
    query_texts=["pergunta do usuário"],
    n_results=5
)
```

#### **Passo 2: Implemente a Lógica de Filtro**

A função de busca deve ser modificada para aceitar um parâmetro de filtro. Este parâmetro será um dicionário que segue a sintaxe de consulta do ChromaDB (ou do seu banco de dados vetorial).

Exemplos de dicionários de filtro:

```python
# Filtro para buscar apenas na fonte "opovo"
where_filter_source = {"source": {"$eq": "opovo"}}

# Filtro para buscar apenas em uma data específica
where_filter_date = {"date": {"$eq": "2025-11-25"}}

# Filtro combinado: fonte "opovo" E data "2025-11-25"
where_filter_combined = {
    "$and": [
        {"source": {"$eq": "opovo"}},
        {"date": {"$eq": "2025-11-25"}}
    ]
}
```

#### **Passo 3: Modifique a Chamada de Busca**

Altere a chamada `collection.query()` para incluir o parâmetro `where`, passando o dicionário de filtro.

```python
# Como a chamada de busca deve ficar
search_results = collection.query(
    query_texts=["pergunta do usuário"],
    n_results=5,
    where=where_filter_combined # Parâmetro adicionado
)
```

**Resumo da Ação para a Fase 2:**
1.  Identifique a função que realiza as buscas no banco de dados.
2.  Modifique-a para que aceite um parâmetro opcional, `where_filter`.
3.  Passe este dicionário `where_filter` diretamente para o parâmetro `where` da função `collection.query()`.
4.  Construa a lógica externa que monta o dicionário `where_filter` com base nas necessidades do usuário (ex: se ele pediu notícias de uma data ou fonte específica).
