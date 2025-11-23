# Setup do Ambiente RAG Unificado
# Execute: .\setup.ps1

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  RAG Unificado - Setup do Ambiente" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 1. Verificar Python
Write-Host "[1/5] Verificando Python..." -ForegroundColor Yellow
python --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Python não encontrado! Instale Python 3.10+ primeiro." -ForegroundColor Red
    exit 1
}
Write-Host "✅ Python OK" -ForegroundColor Green
Write-Host ""

# 2. Criar ambiente virtual (se não existir)
if (Test-Path "venv") {
    Write-Host "[2/5] Ambiente virtual já existe" -ForegroundColor Yellow
} else {
    Write-Host "[2/5] Criando ambiente virtual..." -ForegroundColor Yellow
    python -m venv venv
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Erro ao criar ambiente virtual" -ForegroundColor Red
        exit 1
    }
    Write-Host "✅ Ambiente virtual criado" -ForegroundColor Green
}
Write-Host ""

# 3. Ativar ambiente virtual e atualizar pip
Write-Host "[3/5] Atualizando pip..." -ForegroundColor Yellow
.\venv\Scripts\python.exe -m pip install --upgrade pip --quiet
Write-Host "✅ Pip atualizado" -ForegroundColor Green
Write-Host ""

# 4. Instalar dependências
Write-Host "[4/5] Instalando dependências..." -ForegroundColor Yellow
Write-Host "    (Isso pode demorar alguns minutos)" -ForegroundColor Gray
.\venv\Scripts\pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Erro ao instalar dependências" -ForegroundColor Red
    exit 1
}
Write-Host "✅ Dependências instaladas" -ForegroundColor Green
Write-Host ""

# 5. Instalar browsers do Playwright
Write-Host "[5/5] Instalando browsers do Playwright..." -ForegroundColor Yellow
.\venv\Scripts\playwright install chromium
if ($LASTEXITCODE -ne 0) {
    Write-Host "⚠️  Erro ao instalar browsers (você pode instalar depois)" -ForegroundColor Yellow
} else {
    Write-Host "✅ Browsers instalados" -ForegroundColor Green
}
Write-Host ""

# Verificar .env
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Configuração Final" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

if (Test-Path ".env") {
    Write-Host "✅ Arquivo .env encontrado" -ForegroundColor Green
} else {
    Write-Host "⚠️  Arquivo .env não encontrado" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Criando .env de exemplo..." -ForegroundColor Gray
    @"
# API Keys
GEMINI_API_KEY=sua_chave_aqui

# Opcional
OPENAI_API_KEY=
"@ | Out-File -FilePath ".env" -Encoding UTF8
    Write-Host "✅ Arquivo .env criado" -ForegroundColor Green
    Write-Host ""
    Write-Host "⚠️  IMPORTANTE: Edite o arquivo .env e adicione sua GEMINI_API_KEY" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  ✅ Setup Concluído!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Próximos passos:" -ForegroundColor Cyan
Write-Host ""
Write-Host "1. Configure sua API key no arquivo .env" -ForegroundColor White
Write-Host "   GEMINI_API_KEY=sua_chave_aqui" -ForegroundColor Gray
Write-Host ""
Write-Host "2. Ative o ambiente virtual:" -ForegroundColor White
Write-Host "   .\venv\Scripts\Activate.ps1" -ForegroundColor Gray
Write-Host ""
Write-Host "3. Teste o sistema:" -ForegroundColor White
Write-Host "   python test_unified_system.py" -ForegroundColor Gray
Write-Host ""
Write-Host "4. Faça scraping de notícias:" -ForegroundColor White
Write-Host "   python rag\pipeline_news_standalone.py --site opovo --max-articles 10" -ForegroundColor Gray
Write-Host ""
Write-Host "5. Execute a interface:" -ForegroundColor White
Write-Host "   streamlit run app.py" -ForegroundColor Gray
Write-Host ""
Write-Host ""
Write-Host "Documentacao completa: README.md" -ForegroundColor Cyan
Write-Host ""
