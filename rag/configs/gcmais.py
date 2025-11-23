"""Configuração do site GCMais"""
from rag.news_config import NewsScraperConfig

CONFIG = NewsScraperConfig(
    name="GCMais",
    base_url="https://gcmais.com.br/categoria/noticias",
    article_link_selector="a[href*='gcmais.com.br']",
    link_regex=r'gcmais\.com\.br/[^/]+/[^/]+$',  # Artigos com padrão /categoria/slug
    title_selector="h1",
    date_selector="time",
    author_selector="span.author, div.author",
    paragraph_selectors=["article p", "div.content p", "div.entry-content p"],
    container_selectors=["article", "div.content", "div.entry-content"],
)
