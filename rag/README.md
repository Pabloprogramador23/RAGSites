# RAG — Web → Chroma integration

Este diretório contém a integração entre scrapers de sites e o pipeline RAG usado para jornais impressos.

Principais arquivos:
- `web2chroma.py`: Helper para construir uma collection ChromaDB a partir de uma lista de artigos (list[dict]).
- `test_web2chroma.py`: Script de teste que cria uma pequena collection com amostras.
- `impressos/`: Código existente que processa PDFs, extrai texto, cria *chunks* e gera análise com `gemini`.

Uso:

1. Gerar collection a partir de artigos em memória:
```powershell
python -c "from rag.web2chroma import build_collection_from_articles; print(build_collection_from_articles([{'url':'https://ex.com','title':'T','body':'texto'}], 'colecao_test'))"
```

2. Observação sobre análise de texto (Gemini):
```powershell
# As pipelines de scraping agora apenas constroem coleções ChromaDB com os chunks
# extraídos e preservam metadados por artigo (site, url, title, pub_date, author).
# A geração de análise de texto (ex.: via Gemini) não é executada automaticamente pelos
# scrapers — execute a geração de análise separadamente usando a função `build_and_generate`
# em `rag.web2chroma.build_and_generate` ou via o fluxo `impressos.pipeline.generate_analysis`.
# Você também pode usar o comando Django `run_rag_analysis` para gerar a análise a partir
# de uma coleção existente ou rebuildar a coleção a partir dos Artigos salvos no DB e, em seguida,
# gerar a análise.
```

Notas:
- Este helper preserva metadados por artigo (title, url, author, pub_date, body_length, page_number).
- O script evita alterar a pasta `impressos/` para garantir que o fluxo existente para PDF continue funcionando.


Observação: a maioria das pipelines legadas (`pipeline_*`) agora coletam os artigos extraídos e geram automaticamente uma collection ChromaDB (nome no formato `<pipeline>_YYYYMMDD`). A geração de análise (Gemini) é um passo separado e deverá ser executada manualmente quando for necessária.

Exemplo de uso do comando Django para gerar análise:
```powershell
# Rebuild e gerar análise para pipeline 'povo'
python manage.py run_rag_analysis --pipeline povo --rebuild

# Gerar análise para uma coleção existente
python manage.py run_rag_analysis --collection povo_20251115
```
