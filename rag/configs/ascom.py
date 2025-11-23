"""Configuração do site ASCOM Fortaleza"""
from rag.news_config import NewsScraperConfig

CONFIG = NewsScraperConfig(
    name="ASCOM Fortaleza",
    base_url="https://www.fortaleza.ce.gov.br/noticias",
    article_link_selector="a.btn-reveal",
    title_selector="h1, h2.title",
    date_selector="time, .date, .published",
    author_selector="",
    paragraph_selectors=["article p", "div.content p", "div.item-page p"],
    container_selectors=["article", "div.content", "div.item-page"],
)
