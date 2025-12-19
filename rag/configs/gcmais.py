"""Configuração do site GCMais"""
from rag.news_config import NewsScraperConfig

CONFIG = NewsScraperConfig(
    name="GCMais",
    base_url="https://gcmais.com.br/categoria/noticias",
    article_link_selector="a[href*='gcmais.com.br']",
    link_regex=r'gcmais\.com\.br/[^/]+/[^/]+$',  # Artigos com padrão /categoria/slug
    title_selector="h1",
    date_selector=None, # Data nao confiavel/acessivel
    author_selector=".author, .byline, .posted-by",
    paragraph_selectors=["article p", "div.article-body p", "div.content p", "div.entry-content p"],
    container_selectors=["article", "div.article-body", "div.content", "div.entry-content"],
    pagination_param="page",
    allow_no_date=True,
)
