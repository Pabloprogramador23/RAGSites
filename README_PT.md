# 🌌 Cosmic RAG: Plataforma de Inteligência Unificada

![Python](https://img.shields.io/badge/Python-3.10-blue?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Gemini AI](https://img.shields.io/badge/Gemini_AI-Flash-8E75B2?style=for-the-badge)

Um sistema de **RAG Híbrido (Geração Aumentada por Recuperação)** de alta performance que unifica scraping de notícias em tempo real com análise de documentos acadêmicos em uma interface deslumbrante "Cosmic Premium".

> 🇺🇸 **[Read in English](README.md)**

## 📸 Prévia da Interface

| **Dashboard & Scraping Paralelo** | **Chat Inteligente** |
|:---:|:---:|
| ![Home](assets/home.png) | ![Chat](assets/chat.png) |

| **Gerador de Conteúdo Automatizado** |
|:---:|
| ![Generator](assets/generator.png) |

---

## ⚡ Principais Funcionalidades

-   **Motor RAG Modo-Duplo**: Roteia consultas inteligentemente entre **Notícias Ao Vivo** (Web) e **Documentos Estáticos** (PDFs/Papers).
-   **Scraper de Notícias Paralelo**: Scraper assíncrono de alta velocidade usando Playwright para coletar artigos de múltiplos portais (O Povo, Otimista, G1, etc.) simultaneamente.
-   **Busca Vetorial & Filtros**: Alimentado por **ChromaDB**, permitindo filtragem precisa por fonte, data (hoje/ontem) e pontuação de relevância.
-   **Foco em Segurança**: Bloqueio nativo de malwares e anúncios para um scraping seguro.
-   **Interface Cosmic**: Sistema de design Glassmorphism customizado construído sobre o Streamlit.

## 🚀 Início Rápido (Docker)

Rode a aplicação inteira com um único comando:

```bash
docker-compose up --build
```
Acesse o app em: **http://localhost:8501**

## 🛠️ Stack Tecnológico

-   **Core**: Python 3.10, Asyncio
-   **IA/LLM**: Google Gemini 1.5 Flash
-   **Banco Vetorial**: ChromaDB
-   **Scraping**: Playwright (Browsers Headless)
-   **UI**: Streamlit + Módulo CSS Customizado

## 📂 Estrutura do Projeto

```
.
├── rag/                  # Scrapers & Pipeline RAG
│   ├── pipeline_news_parallel.py  # Motor de Scraping Async
│   └── web2chroma.py     # Embedding & Indexação
├── pages/                # Páginas da UI Streamlit
├── Dockerfile            # Definição do Container
├── docker-compose.yml    # Orquestração
└── assets/               # Recursos de Imagem
```

---
*Criado por Pablo Magalhães - 2025*
