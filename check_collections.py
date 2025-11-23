from news_retriever import NewsRetriever

r = NewsRetriever()
cols = r.get_news_collections(days_back=1)

print('\nColecoes de noticias:')
for c in cols:
    stats = r.get_collection_stats(c)
    print(f'  - {c}: {stats.get("count", 0)} chunks')

print(f'\nTotal: {len(cols)} colecoes')
