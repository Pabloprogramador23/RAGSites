"""Configuração do site Diário do Nordeste"""
from rag.news_config import NewsScraperConfig

CONFIG = NewsScraperConfig(
    name="Diário do Nordeste",
    base_url="https://diariodonordeste.verdesmares.com.br/ultima-hora",
    article_link_selector="a[href*='diariodonordeste.verdesmares.com.br']",
    link_regex=r'^https?://diariodonordeste\.verdesmares\.com\.br/(?!.*assine|.*ultima-hora|.*politica-de-privacidade)(?:[^/]+/)*[^/]+-[^/]+',
    title_selector="h1",
    date_selector="time",
    author_selector="span.author, div.author",
    paragraph_selectors=["article p", "div.content p", "div.article-body p"],
    container_selectors=["article", "div.content", "div.article-body"],
    pagination_param="page",
)
