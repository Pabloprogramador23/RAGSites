# 🔍 Como Funciona a Detecção Automática e Busca Simultânea

## 📊 Visão Geral

O sistema usa **3 camadas de detecção** para determinar automaticamente se deve buscar em documentos ou notícias:

```
┌─────────────────────────────────────────────────────────────┐
│                    PERGUNTA DO USUÁRIO                       │
│         "Quais as principais notícias de hoje?"              │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                  CAMADA 1: AgentRAG (Gemini)                 │
│  • Analisa a pergunta com IA                                │
│  • Compara com descrições dos datasets                      │
│  • Retorna: {"dataset_name": "noticias_recentes"}           │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│            CAMADA 2: Matching de Tipo (datasets.py)          │
│  • Busca dataset_name nos datasets configurados             │
│  • Verifica o campo "type" (news ou documents)              │
│  • Retorna: type = "news"                                   │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│         CAMADA 3: Fallback por Palavras-Chave               │
│  • Se não encontrou dataset, analisa palavras-chave         │
│  • Keywords de notícias: hoje, ontem, notícia, etc          │
│  • Retorna: type = "news" ou "documents"                    │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                  ROTEAMENTO PARA RETRIEVER                   │
│  • Se type = "news" → NewsRetriever                         │
│  • Se type = "documents" → Retriever                        │
└─────────────────────────────────────────────────────────────┘
```

---

## 🎯 Detalhamento das Camadas

### **Camada 1: AgentRAG (IA com Gemini)** 🤖

**Localização**: `agentRAG/agenticRAGemini.py`

**Como funciona**:
1. Recebe a pergunta do usuário
2. Cria um prompt com **todos os datasets disponíveis**
3. Envia para o **Gemini 2.5 Flash**
4. Gemini analisa e escolhe o dataset mais apropriado

**Exemplo de Prompt enviado ao Gemini**:
```
🎯 Sua missão:
Com base na solicitação do usuário "Quais as principais notícias de hoje?" 
escolha somente um dataset mais apropriado da lista abaixo:

- A construção, utilização ou detecção usando datasets sintéticos 
  escreva -> synthetic_dataset_papers. Dataset Locale: en

- Se a consulta envolver direito, leis, processos ou jurisprudência 
  escreva -> direito_constitucional. Dataset Locale: pt-br

- Notícias recentes de portais brasileiros (O Povo, Estado CE, etc). 
  Use para perguntas sobre acontecimentos atuais, política, economia 
  escreva -> noticias_recentes. Dataset Locale: pt-br

Retorne JSON: {"dataset_name": "...", "locale": "...", "query": "..."}
```

**Resposta do Gemini**:
```json
{
  "dataset_name": "noticias_recentes",
  "locale": "pt-br",
  "query": "Quais as principais notícias de hoje?"
}
```

---

### **Camada 2: Matching de Tipo** 📋

**Localização**: `unified_rag.py` (linhas 82-88)

**Código**:
```python
# Determinar tipo baseado no dataset selecionado
matching_datasets = [d for d in self.datasets.datasets if d['dataset'] == dataset_name]
if matching_datasets:
    dataset_type = matching_datasets[0].get('type', 'documents')
else:
    # Fallback: detectar por palavras-chave
    dataset_type = self._detect_type_from_query(question)
```

**Como funciona**:
1. Pega o `dataset_name` retornado pelo Gemini
2. Busca nos datasets configurados (`datasets.py`)
3. Extrai o campo `type` do dataset encontrado

**Exemplo**:
```python
# Em datasets.py
{
    "dataset": "noticias_recentes", 
    "description": "Notícias recentes...", 
    "locale": "pt-br",
    "type": "news",  # ← Este campo define o tipo!
}

# Resultado: dataset_type = "news"
```

---

### **Camada 3: Fallback por Palavras-Chave** 🔤

**Localização**: `unified_rag.py` (linhas 141-155)

**Código**:
```python
def _detect_type_from_query(self, query: str) -> str:
    """Detecta tipo de dataset baseado em palavras-chave."""
    query_lower = query.lower()
    
    # Palavras-chave de notícias
    news_keywords = [
        'notícia', 'hoje', 'ontem', 'semana', 'recente', 'atual',
        'aconteceu', 'publicado', 'reportagem', 'jornal', 'portal',
        'prefeitura', 'governo', 'política', 'economia'
    ]
    
    if any(keyword in query_lower for keyword in news_keywords):
        return 'news'
    
    return 'documents'
```

**Quando é usado**:
- Se o Gemini retornar um dataset que não existe
- Se houver erro na Camada 1 ou 2
- Como **backup de segurança**

---

## 🔄 Fluxo Completo Passo a Passo

### **Exemplo 1: Pergunta sobre Notícias**

```python
# Usuário pergunta:
"Quais as principais notícias de hoje sobre a Prefeitura?"

# 1. AgentRAG (Gemini)
→ Analisa a pergunta
→ Identifica: "notícias", "hoje", "Prefeitura"
→ Retorna: {"dataset_name": "noticias_recentes", "locale": "pt-br"}

# 2. Matching de Tipo
→ Busca "noticias_recentes" em datasets.py
→ Encontra: {"dataset": "noticias_recentes", "type": "news"}
→ Define: dataset_type = "news"

# 3. Roteamento
→ Como type = "news", usa NewsRetriever
→ NewsRetriever.search(query="...", n_results=5)

# 4. NewsRetriever
→ Detecta período temporal: "hoje" = 0 dias
→ Busca coleções: opovo_20251122, ascom_20251122, etc
→ Faz busca semântica em todas
→ Retorna top 5 chunks mais relevantes

# 5. Geração
→ Augmentation cria prompt com chunks
→ Gemini gera resposta contextualizada
→ Retorna resposta + metadata
```

---

### **Exemplo 2: Pergunta sobre Documentos**

```python
# Usuário pergunta:
"O que são datasets sintéticos?"

# 1. AgentRAG (Gemini)
→ Analisa a pergunta
→ Identifica: tema técnico, sem palavras temporais
→ Retorna: {"dataset_name": "synthetic_dataset_papers", "locale": "en"}

# 2. Matching de Tipo
→ Busca "synthetic_dataset_papers" em datasets.py
→ Encontra: {"dataset": "synthetic_dataset_papers", "type": "documents"}
→ Define: dataset_type = "documents"

# 3. Roteamento
→ Como type = "documents", usa Retriever
→ Retriever(collection_name="synthetic_dataset_papers")

# 4. Retriever
→ Busca na coleção específica
→ Retorna top 5 chunks

# 5. Geração
→ Augmentation + Gemini
→ Retorna resposta
```

---

## 🎨 Código Simplificado do Fluxo

```python
def query(self, question: str):
    # ETAPA 1: Detecção Automática
    if force_type:
        dataset_type = force_type  # Usuário forçou o tipo
    else:
        # Camada 1: Gemini decide
        dataset_info = self.agent.query(question)
        dataset_name = dataset_info['dataset_name']
        
        # Camada 2: Busca tipo nos datasets
        matching = [d for d in self.datasets.datasets 
                   if d['dataset'] == dataset_name]
        
        if matching:
            dataset_type = matching[0]['type']  # 'news' ou 'documents'
        else:
            # Camada 3: Fallback por palavras-chave
            dataset_type = self._detect_type_from_query(question)
    
    # ETAPA 2: Roteamento para Retriever correto
    if dataset_type == 'news':
        chunks = self.news_retriever.search(question, n_results)
    else:
        chunks = self.retriever.search(question, n_results)
    
    # ETAPA 3: Geração da resposta
    prompt = self.augmentation.generate_prompt(question, chunks)
    answer = self.generation.generate(prompt)
    
    return {"answer": answer, "metadata": {"type": dataset_type}}
```

---

## 🧪 Testando a Detecção

### Teste 1: Forçar Tipo
```python
from unified_rag import UnifiedRAG

rag = UnifiedRAG()

# Forçar busca em notícias
result = rag.query(
    "datasets sintéticos",  # Pergunta técnica
    force_type="news"       # Mas força busca em notícias
)
print(result['metadata']['dataset_type'])  # → "news"
```

### Teste 2: Detecção Automática
```python
# Pergunta com palavras-chave de notícias
result = rag.query("Quais as notícias de hoje?")
print(result['metadata']['dataset_type'])  # → "news"

# Pergunta técnica
result = rag.query("O que são datasets sintéticos?")
print(result['metadata']['dataset_type'])  # → "documents"
```

### Teste 3: Ver o Processo
```python
# Ativa logs detalhados
result = rag.query("Notícias sobre a Prefeitura")

# Output no console:
# 🤖 Processando: 'Notícias sobre a Prefeitura'
# 🎯 Dataset selecionado: noticias_recentes (tipo: news)
# 🔍 Buscando em 3 coleção(ões): ['opovo_20251122', ...]
# 📚 15 chunks recuperados
# 💭 Gerando resposta...
```

---

## 💡 Vantagens desta Abordagem

### ✅ **Tripla Camada de Segurança**
1. **IA (Gemini)** - Inteligente e contextual
2. **Configuração** - Controle explícito via datasets.py
3. **Fallback** - Sempre funciona mesmo se algo falhar

### ✅ **Flexibilidade**
- Usuário pode forçar tipo (`force_type="news"`)
- Sistema decide automaticamente se não forçado
- Fácil adicionar novos datasets

### ✅ **Transparência**
- Metadata mostra qual tipo foi usado
- Logs mostram o processo de decisão
- Fácil debugar e entender

---

## 🔧 Como Adicionar Novo Tipo de Dataset

### 1. Adicionar em `datasets.py`
```python
{
    "dataset": "meu_novo_dataset",
    "description": "Descrição clara do que contém",
    "locale": "pt-br",
    "type": "news",  # ou "documents" ou criar novo tipo
    "pattern": "meu_dataset_\\d{8}$"  # opcional
}
```

### 2. Criar Retriever (se novo tipo)
```python
# Se for tipo novo, criar retriever específico
class MeuRetriever:
    def search(self, query, n_results):
        # Lógica de busca específica
        pass
```

### 3. Adicionar Roteamento em `unified_rag.py`
```python
if dataset_type == 'news':
    chunks = self.news_retriever.search(...)
elif dataset_type == 'documents':
    chunks = self.retriever.search(...)
elif dataset_type == 'meu_tipo':  # Novo tipo
    chunks = self.meu_retriever.search(...)
```

---

## 📊 Resumo Visual

```
PERGUNTA → AgentRAG (Gemini) → Dataset Name
                ↓
         Datasets.py → Type (news/documents)
                ↓
         ┌──────────┴──────────┐
         ↓                     ↓
    NewsRetriever         Retriever
         ↓                     ↓
    Chunks de             Chunks de
    Notícias              Documentos
         └──────────┬──────────┘
                    ↓
              Augmentation
                    ↓
              Generation (Gemini)
                    ↓
                RESPOSTA
```

---

**Conclusão**: O sistema usa **IA + Configuração + Fallback** para detectar automaticamente se deve buscar em notícias ou documentos, tornando a experiência transparente para o usuário! 🎉
