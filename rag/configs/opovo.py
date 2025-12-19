"""Configuração do site O Povo"""
from rag.news_config import NewsScraperConfig

CONFIG = NewsScraperConfig(
    name="O Povo",
    base_url="https://www.opovo.com.br/sitemap-news.xml",
    article_link_selector="a[href*='/noticias/']",
    link_regex=r'opovo\.com\.br/.+/\d{4}/\d{2}/\d{2}/.+\.html$',
    title_selector="h1",
    date_selector="time",
    author_selector="div.author a",
    paragraph_selectors=["div.text-container p", "article p"],
    container_selectors=["div.text-container", "article"],
)
