"""Configuração do site Estado CE"""
from rag.news_config import NewsScraperConfig

CONFIG = NewsScraperConfig(
    name="Estado CE",
    base_url=[
        "https://oestadoce.com.br/category/politica/",
        "https://oestadoce.com.br/category/economia/"
    ],
    article_link_selector="a[href*='/ultimas/'], a[href*='/politica/'], a[href*='/economia/']",
    link_regex=r'oestadoce\.com\.br/(?!category/)[^/]+/[^/]+',
    title_selector="h1",
    date_selector="time",
    author_selector="div.author a",
    paragraph_selectors=["article p", "div.entry-content p", "div.article-body p"],
    container_selectors=["article", "div.entry-content", "div.article-body"],
)
