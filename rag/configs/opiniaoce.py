"""Configuração do site Opinião CE"""
from rag.news_config import NewsScraperConfig

CONFIG = NewsScraperConfig(
    name="Opiniao CE",
    base_url="https://opiniaoce.com.br/",
    article_link_selector="a[href*='opiniaoce.com.br']",
    link_regex=r'opiniaoce\.com\.br/[^/]+-[^/]+-[^/]+/$',
    title_selector="h1.entry-title, h1",
    date_selector="time.entry-date, time",
    author_selector="span.author a",
    paragraph_selectors=["div.entry-content p", "article p"],
    container_selectors=["div.entry-content", "article"],
)
