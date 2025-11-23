"""Configuração do Blog do Eliomar"""
from rag.news_config import NewsScraperConfig

CONFIG = NewsScraperConfig(
    name="Blog do Eliomar",
    base_url="https://blogdoeliomar.com/",
    article_link_selector="h2.entry-title a, article a[href*='blogdoeliomar.com']",
    title_selector="h1.entry-title, h1.elementor-heading-title",
    date_selector="time.entry-date, time.published",
    author_selector="span.author a",
    paragraph_selectors=["div.entry-content p", "div.elementor-widget-theme-post-content p", "article p"],
    container_selectors=["div.entry-content", "article"],
)
