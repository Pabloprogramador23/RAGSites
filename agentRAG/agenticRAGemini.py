import os
from google import genai
import json

from .agenticRAGAbstract import AgentRAGAbstract


class AgentRAGemini(AgentRAGAbstract):
    
    def __init__(self):
        super().__init__()
        
        # Configurar API key do Gemini
        self.model = "gemini-2.5-flash"
        self.client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))



    def create_prompt(self, query):
                # Construir descrição dos datasets
        prompt = f'''
            🎯 Sua missão:
            Com base na solicitação do usuário "{query}" escolha
            somente um dataset é mais apropriado da lista abaixo:
            '''
            

        for dataset in self.datasets.datasets:
            prompt += f"- {dataset['description']} escreva -> {dataset['dataset']}. Dataset Locale: {dataset['locale']}"

                
        prompt += r"""\n
        Eu quero como saida um json com as seguintes informações do dataset escolhido:
        - dataset_name: 
        - locale:
        - query: 

        A query deve ser traduzida para o locale do dataset escolhido.
        Não adicione explicações, justificativas ou qualquer outro texto.
        Não adicione caracteres especiais ou caracteres de escape.
        Não adicione ```json ou ``` envolvendo o json de resposta, se vc colocar isso vc será demitido.

        Exemplo de saida:
        {"dataset_name": "dataset", "locale": "en", "query": "This is my question"}

        É IMPERATIVO:
        Não escreva nada além do json de resposta.
        """

        return prompt

    def query(self, query):
        """
        Implementa o método abstrato query para conectar com o Gemini
        """
            
            # Criar prompt com contexto
        prompt = self.create_prompt(query)
            
            
        response = self.client.models.generate_content(
            model=f"models/{self.model}",
            contents=[prompt]
        )

        response = json.loads(response.text)    
        return response
            

