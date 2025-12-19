"""Módulo contendo a definição da configuração de scraping de notícias.
Separado para evitar importações circulares entre os arquivos de configuração e o pipeline.
"""
from __future__ import annotations

from datetime import datetime
from typing import List, Union, Optional

class NewsScraperConfig:
    """Configuracao base para scrapers de noticias."""

    def __init__(
        self,
        name: str,
        base_url: Union[str, List[str]],
        article_link_selector: str,
        title_selector: str = "h1",
        date_selector: str = "time",
        author_selector: str = "",
        paragraph_selectors: List[str] = None,
        container_selectors: List[str] = None,
        max_pages: int = 1,
        link_regex: str = None,  # Regex para validar links de artigos
        pagination_param: str = None, # Parametro de paginacao na URL (ex: "page")
        pagination_type: str = "query", # "query" (default) ou "path"
        pagination_path: str = None, # Path template para paginacao (ex: "/index/feed/pagina-{page}.ghtml")
        allow_no_date: bool = False, # Se True, permite artigos sem data (ignora filtro de data)
    ):
        self.name = name
        self.base_url = base_url
        self.article_link_selector = article_link_selector
        self.title_selector = title_selector
        self.date_selector = date_selector
        self.author_selector = author_selector
        self.paragraph_selectors = paragraph_selectors or ["article p", "div.content p"]
        self.container_selectors = container_selectors or ["article", "div.content"]
        self.max_pages = max_pages
        self.link_regex = link_regex
        self.pagination_param = pagination_param
        self.pagination_type = pagination_type
        self.pagination_path = pagination_path
        self.allow_no_date = allow_no_date
