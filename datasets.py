

class Datasets:
    def __init__(self):
        self.datasets = [
            # Datasets de documentos/papers
            {
                "dataset": "synthetic_dataset_papers", 
                "description": "A construção, utilização ou detecção usando datasets sintéticos", 
                "locale": "en",
                "type": "documents"
            },
            
            {
                "dataset": "direito_constitucional", 
                "description": "Se a consulta envolver direito, leis, processos ou jurisprudência", 
                "locale": "pt-br",
                "type": "documents"
            },
            
            # Datasets de notícias (padrão: busca na coleção mais recente)
            {
                "dataset": "noticias_recentes", 
                "description": "Notícias recentes de portais brasileiros (O Povo, Estado CE, etc). Use para perguntas sobre acontecimentos atuais, política, economia, eventos locais", 
                "locale": "pt-br",
                "type": "news",
                "pattern": ".*_\\d{8}$"  # Padrão para coleções com data (ex: opovo_20251122)
            },
            
            {
                "dataset": "opovo", 
                "description": "Notícias específicas do portal O Povo (Ceará)", 
                "locale": "pt-br",
                "type": "news",
                "pattern": "opovo_\\d{8}$"
            },
        ]
    
    def get_news_datasets(self):
        """Retorna apenas datasets de notícias."""
        return [d for d in self.datasets if d.get("type") == "news"]
    
    def get_document_datasets(self):
        """Retorna apenas datasets de documentos."""
        return [d for d in self.datasets if d.get("type") == "documents"]
