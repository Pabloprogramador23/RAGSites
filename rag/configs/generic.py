"""Configuração genérica de fallback"""
from rag.news_config import NewsScraperConfig

CONFIG = NewsScraperConfig(
    name="Generic News",
    base_url="",
    article_link_selector="a",
    title_selector="h1",
    date_selector="time",
    author_selector="",
    paragraph_selectors=["article p", "div.content p", "p"],
    container_selectors=["article", "div.content", "main"],
)
