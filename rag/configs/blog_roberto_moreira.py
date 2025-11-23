"""Configuração do site Blog Roberto Moreira"""
from rag.news_config import NewsScraperConfig

CONFIG = NewsScraperConfig(
    name="Blog Roberto Moreira",
    base_url="https://www.blogrobertomoreira.com",
    article_link_selector="a[href*='blogrobertomoreira.com']",
    # Assuming article URLs have pattern /2025/11/... . Use a permissive regex.
    link_regex=r'blogrobertomoreira\.com/.+\.html',
    title_selector="h1",
    date_selector="time",
    author_selector="span.author, div.author",
    paragraph_selectors=["article p", "div.content p", "div.post-content p"],
    container_selectors=["article", "div.content", "div.post-content"],
)
