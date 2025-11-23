from retriever import Retriever

retriever = Retriever(
    docs_dir="docs", #diretório dos documentos
    chunk_size=2000, #tamanho do chunk
    overlap_size=500, #tamanho da sobreposição
)

# Construir base vetorial
stats = retriever.build(collection_name="synthetic_dataset_papers")

# Imprimir estatísticas
print(stats)



