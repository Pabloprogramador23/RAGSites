from news_retriever import NewsRetriever
from datetime import datetime

nr = NewsRetriever()
today = datetime.now().date().strftime('%Y%m%d')
col_name = f"all_news_{today}"

print(f"Checking collection: {col_name}")
try:
    results = nr.client.get_collection(col_name).get()
    count = len(results['ids'])
    print(f"Collection {col_name} exists with {count} items.")
    if count > 0:
        print("Sample metadata:", results['metadatas'][0])
except Exception as e:
    print(f"Error: {e}")
