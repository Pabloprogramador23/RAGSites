"""Configuração do site G1 Ceará"""
from rag.news_config import NewsScraperConfig

CONFIG = NewsScraperConfig(
    name="G1 Ceará",
    base_url="https://g1.globo.com/ce/ceara/ultimas-noticias",
    article_link_selector="a[href*='.ghtml']",
    link_regex=r'g1\.globo\.com/ce/ceara/.+\.ghtml',
    title_selector="h1.content-head__title",
    date_selector="time",
    author_selector="div.content-publication-data__from",
    paragraph_selectors=["article p.content-text__container", "div.mc-article-body p"],
    container_selectors=["article", "div.mc-article-body"],
    pagination_type="path",
    pagination_path="/index/feed/pagina-{page}.ghtml",
)
