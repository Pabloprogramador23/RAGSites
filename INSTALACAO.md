# Guia de Instalação Manual - RAG Unificado

## Passo a Passo

### 1. Criar Ambiente Virtual

```powershell
python -m venv venv
```

### 2. Ativar Ambiente Virtual

```powershell
.\venv\Scripts\Activate.ps1
```

Se der erro de execução, execute antes:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### 3. Atualizar pip

```powershell
python -m pip install --upgrade pip
```

### 4. Instalar Dependências (uma por vez para evitar erros)

#### Core RAG
```powershell
pip install chromadb
pip install sentence-transformers
pip install google-genai
```

#### Scraping
```powershell
pip install playwright
playwright install chromium
```

#### Processamento
```powershell
pip install markitdown
pip install python-dotenv
```

#### Interface
```powershell
pip install streamlit
```

#### Utilitários
```powershell
pip install python-dateutil
```

### 5. Configurar API Key

Crie/edite o arquivo `.env`:

```
GEMINI_API_KEY=sua_chave_aqui
```

### 6. Testar Instalação

```powershell
python -c "import chromadb; import sentence_transformers; import streamlit; print('OK!')"
```

---

## Instalação Rápida (se não der erro de permissão)

```powershell
# Criar e ativar venv
python -m venv venv
.\venv\Scripts\Activate.ps1

# Instalar tudo de uma vez
pip install -r requirements.txt

# Instalar browsers
playwright install chromium

# Configurar .env
echo "GEMINI_API_KEY=sua_chave" > .env
```

---

## Próximos Passos

Após instalação bem-sucedida:

1. **Testar o sistema**:
   ```powershell
   python test_unified_system.py
   ```

2. **Fazer scraping de teste**:
   ```powershell
   python rag\pipeline_news_standalone.py --site opovo --max-articles 5
   ```

3. **Executar interface**:
   ```powershell
   streamlit run app.py
   ```

---

## Troubleshooting

### Erro de Permissão no Windows

Execute o PowerShell como Administrador ou:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Erro ao instalar chromadb

Tente:
```powershell
pip install --upgrade pip setuptools wheel
pip install chromadb --no-cache-dir
```

### Erro ao instalar playwright

```powershell
pip install playwright
python -m playwright install chromium
```

### Erro "GEMINI_API_KEY não encontrada"

Certifique-se que o arquivo `.env` existe e contém:
```
GEMINI_API_KEY=sua_chave_real_aqui
```

---

## Verificar Instalação

```powershell
# Verificar Python
python --version

# Verificar pacotes instalados
pip list | findstr "chromadb sentence google streamlit playwright"

# Testar imports
python -c "import chromadb, sentence_transformers, streamlit; print('Tudo OK!')"
```
