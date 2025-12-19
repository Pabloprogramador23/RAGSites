"""Configuração do site Governo do Ceará"""
from rag.news_config import NewsScraperConfig

CONFIG = NewsScraperConfig(
    name="Ceará Gov",
    base_url="https://www.ceara.gov.br/home2-2-2-2-2-2-2-2-2-2-2-2/todas-as-noticias/",
    article_link_selector="a[href*='/2025/']", # Ajustar conforme o ano corrente ou regex mais amplo
    link_regex=r'ceara\.gov\.br/\d{4}/\d{2}/\d{2}/.+',
    title_selector="h1",
    date_selector="span.date-post, div.date-post, time, .date",
    author_selector="p.author-post, div.author-post, .author",
    paragraph_selectors=["div.entry-content p", "article p", "div.post-content p"],
    container_selectors=["div.entry-content", "article", "div.post-content"],
    pagination_type="path",
    pagination_path="/page/{page}/",
)
