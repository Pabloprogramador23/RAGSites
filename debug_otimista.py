import asyncio
from rag.pipeline_news_parallel import NewsScraperParallel, SITE_CONFIGS

async def main():
    config = SITE_CONFIGS['otimista']
    print(f"Testing {config.name}")
    scraper = NewsScraperParallel(config)
    
    # Manually run parts of run() to debug
    from playwright.async_api import async_playwright
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        links = await scraper.get_article_links(page)
        print(f"Links found: {len(links)}")
        for l in links[:50]:
            print(f"Link: {l}")
            
        if not links:
            print("No links found!")
            return

        # Don't extract for now, just list links
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
