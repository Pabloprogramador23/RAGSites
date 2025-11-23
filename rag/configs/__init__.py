"""
Módulo para carregar todas as configurações de sites.
"""
import importlib
import os
from pathlib import Path

def load_all_configs():
    """Carrega todas as configurações de sites do diretório configs."""
    configs = {}
    configs_dir = Path(__file__).parent
    
    # Listar todos os arquivos .py exceto __init__.py
    for file_path in configs_dir.glob("*.py"):
        if file_path.name == "__init__.py":
            continue
        
        # Nome do módulo sem extensão
        module_name = file_path.stem
        
        try:
            # Importar o módulo dinamicamente
            module = importlib.import_module(f"rag.configs.{module_name}")
            
            # Pegar a configuração CONFIG do módulo
            if hasattr(module, "CONFIG"):
                configs[module_name] = module.CONFIG
        except Exception as e:
            print(f"Erro ao carregar config {module_name}: {e}")
    
    return configs

# Carregar todas as configurações automaticamente
SITE_CONFIGS = load_all_configs()
