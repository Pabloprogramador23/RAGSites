"""Configuração do site Otimista"""
from rag.news_config import NewsScraperConfig

CONFIG = NewsScraperConfig(
    name="Otimista",
    base_url=[
        "https://ootimista.com.br/noticias?category=economy&title=economia&page=1",
        "https://ootimista.com.br/noticias?category=politic&title=política&page=1"
    ],
    article_link_selector="a[href*='noticias/']", 
    link_regex=r'noticias/[^?]+',
    title_selector="h1.post-title, h1.entry-title, h1.title, h2.post-title, h2.entry-title, h2.title, .article-title",
    date_selector=None, # Data nao confiavel/acessivel
    author_selector=".author, .byline, .posted-by",
    paragraph_selectors=["article p", "div.article-body p", "div.content p", "div.entry-content p"],
    container_selectors=["article", "div.article-body", "div.content", "div.entry-content"],
    allow_no_date=True,
)
