"""Configuração do site Otimista"""
from rag.news_config import NewsScraperConfig

CONFIG = NewsScraperConfig(
    name="Otimista",
    base_url=[
        "https://ootimista.com.br/noticias?category=economy&title=economia&page=1",
        "https://ootimista.com.br/noticias?category=politic&title=política&page=1"
    ],
    article_link_selector="a[href]", 
    link_regex=r'ootimista\.com\.br/noticias/[^?]+',
    title_selector="h1",
    date_selector="time",
    author_selector=".author, .byline",
    paragraph_selectors=["article p", "div.article-body p", "div.content p"],
    container_selectors=["article", "div.article-body", "div.content"],
)
