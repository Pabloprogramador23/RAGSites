"""Configuração do site Blog Roberto Moreira"""
from rag.news_config import NewsScraperConfig

CONFIG = NewsScraperConfig(
    name="Blog Roberto Moreira",
    base_url="https://www.blogrobertomoreira.com",
    article_link_selector="h3.post-title a",
    link_regex=r'blogrobertomoreira\.com/\d{4}/\d{2}/.+\.html$',
    title_selector="h3.post-title, h1",
    date_selector="time",
    author_selector="span.author, div.author",
    paragraph_selectors=["div.post-body p", "div.post-content p"],
    container_selectors=["div.post-body", "div.post-content"],
)
