from __future__ import annotations

from typing import List, Optional
from playwright.async_api import Page


async def extract_body_text(page: Page, paragraph_selectors: List[str], container_selectors: List[str], wait_for: Optional[str] = None) -> str:
    """
    Try multiple paragraph selectors to obtain the article body text. If no paragraphs
    are found, try container selectors and return the container.inner_text() as fallback.

    - paragraph_selectors: list of selector strings to try (in order) to get <p> nodes
    - container_selectors: list of selectors to fetch the container's innerText
    - wait_for: optional selector to wait for (useful for JS heavy sites)
    """
    if wait_for:
        try:
            await page.wait_for_selector(wait_for, timeout=3000)
        except Exception:
            # ignore wait timeouts
            pass

    # Try paragraph selectors first
    for sel in paragraph_selectors:
        try:
            paragraphs = await page.query_selector_all(sel)
        except Exception:
            paragraphs = []
        body_parts = []
        for p in paragraphs:
            try:
                text = await p.text_content()
            except Exception:
                text = ""
            if text and text.strip():
                body_parts.append(text.strip())
        if body_parts:
            return "\n\n".join(body_parts)

    # Fallback to container selectors (inner_text)
    for csel in container_selectors:
        try:
            el = await page.query_selector(csel)
        except Exception:
            el = None
        if el:
            try:
                text = await el.inner_text()
            except Exception:
                text = ""
            if text and text.strip():
                return text.strip()

    return ""


async def extract_body_text_with_retries(page: Page, primary_paragraph_selectors: List[str], primary_container_selectors: List[str], fallback_paragraphs: List[str] = None, fallback_containers: List[str] = None, wait_for: Optional[str] = None, min_length: int = 50) -> str:
    """
    Attempt to extract article body, try multiple strategies if the first extraction returns a short or empty result.

    - primary_paragraph_selectors: selectors tried first (paragraph selectors).
    - primary_container_selectors: container fallback if paragraph selectors fail.
    - fallback_paragraphs/containers: additional selectors to try if body length is small.
    - wait_for: selector to wait for before extraction.
    - min_length: if extracted body length less than this, continue trying other selectors.
    """
    body = await extract_body_text(page, primary_paragraph_selectors, primary_container_selectors, wait_for=wait_for)
    if body and len(body) >= min_length:
        return body

    # small or empty body - try more aggressive fallbacks
    # small wait to allow JS to load
    try:
        await page.wait_for_timeout(500)
    except Exception:
        pass

    if fallback_paragraphs:
        body = await extract_body_text(page, fallback_paragraphs, fallback_containers or [], wait_for=wait_for)
        if body and len(body) >= min_length:
            return body

    # Final fallback: try very permissive selectors
    permissive_paragraphs = fallback_paragraphs or ["div.post p", "div.entry p", "p", "article p", "div.content p"]
    permissive_containers = fallback_containers or ["article", "div.entry-content", "div.post-content", "div.content"]
    body = await extract_body_text(page, permissive_paragraphs, permissive_containers, wait_for=wait_for)
    return body
