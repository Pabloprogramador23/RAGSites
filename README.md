# 🌌 Cosmic RAG: Unified Intelligence Platform

![Python](https://img.shields.io/badge/Python-3.10-blue?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Gemini AI](https://img.shields.io/badge/Gemini_AI-Flash-8E75B2?style=for-the-badge)

A high-performance **Hybrid RAG (Retrieval-Augmented Generation)** system that unifies real-time news scraping with academic document analysis in a stunning "Cosmic Premium" interface.

> 🇧🇷 **[Leia em Português](README_PT.md)**

## 📸 Interface Preview

| **Dashboard & Parallel Scraping** | **Intelligent Chat** |
|:---:|:---:|
| ![Home](assets/home.png) | ![Chat](assets/chat.png) |

| **Automated Content Generator** |
|:---:|
| ![Generator](assets/generator.png) |

---

## ⚡ Key Features

-   **Dual-Mode RAG Engine**: Seamlessly routes queries between **Live News** (Web) and **Static Documents** (PDFs/Papers).
-   **Parallel News Scraper**: High-speed, async scraper using Playwright to fetch articles from multiple portals (O Povo, Otimista, G1, etc.) simultaneously.
-   **Vector Search & Filtering**: Powered by **ChromaDB**, allowing precise filtering by source, date (today/yesterday), and relevance score.
-   **Security-First**: Built-in malware/ad blocking for safe scraping.
-   **Cosmic UI**: Custom Glassmorphism design system built on Streamlit.

## 🚀 Quick Start (Docker)

Run the entire application with a single command:

```bash
docker-compose up --build
```
Access the app at: **http://localhost:8501**

## 🛠️ Tech Stack

-   **Core**: Python 3.10, Asyncio
-   **AI/LLM**: Google Gemini 1.5 Flash
-   **Vector Store**: ChromaDB
-   **Scraping**: Playwright (Headless Browsers)
-   **UI**: Streamlit + Custom CSS Module

## 📂 Project Structure

```
.
├── rag/                  # Scrapers & RAG Pipeline
│   ├── pipeline_news_parallel.py  # Async Scraping Engine
│   └── web2chroma.py     # Embedding & Indexing
├── pages/                # Streamlit UI Pages
├── Dockerfile            # Container Definition
├── docker-compose.yml    # Orchestration
└── assets/               # Image resources
```

---
*Created by Pablo Magalhães - 2025*
