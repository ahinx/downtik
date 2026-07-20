import re
import json
from pathlib import Path
from datetime import datetime
from .errors import PlaywrightNotInstalledError

try:
    from playwright.async_api import async_playwright

    HAS_PLAYWRIGHT = True
except ImportError:
    HAS_PLAYWRIGHT = False


class AdvancedScraper:
    def __init__(self, delay_range: tuple[int, int] = (3, 6)):
        self.delay_range = delay_range

    async def scrape_video_page(self, url: str) -> dict:
        if not HAS_PLAYWRIGHT:
            raise PlaywrightNotInstalledError()

        data = {}
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport={"width": 1920, "height": 1080},
            )
            page = await context.new_page()

            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                await page.wait_for_timeout(3000)

                caption = (
                    await page.eval_on_selector(
                        """[data-e2e="caption-text"]""", "el => el?.innerText || ''"
                    )
                    if await page.query_selector('[data-e2e="caption-text"]')
                    else ""
                )

                hashtags_raw = (
                    await page.eval_on_selector(
                        """[data-e2e="caption-text"]""",
                        "el => el?.querySelectorAll('a[href*=\"tag\"]') ? Array.from(el.querySelectorAll('a[href*=\"tag\"]')).map(a => a.innerText) : []",
                    )
                    if await page.query_selector('[data-e2e="caption-text"]')
                    else []
                )

                sound_el = await page.query_selector('[data-e2e="music-title"]')
                sound_name = await sound_el.inner_text() if sound_el else ""

                sound_author_el = await page.query_selector('[data-e2e="music-author"]')
                sound_author = (
                    await sound_author_el.inner_text() if sound_author_el else ""
                )

                sound_link_el = await page.query_selector('[data-e2e="music-title"] a')
                sound_href = (
                    await sound_link_el.get_attribute("href") if sound_link_el else ""
                )
                sound_id = ""
                if sound_href and "/music/" in sound_href:
                    sound_id = sound_href.split("/music/")[-1].split("?")[0]

                view_count_el = await page.query_selector('[data-e2e="video-views"]')
                view_count_text = (
                    await view_count_el.inner_text() if view_count_el else ""
                )
                view_count = self._parse_number(view_count_text)

                like_el = await page.query_selector('[data-e2e="like-count"]')
                like_count = self._parse_number(
                    await like_el.inner_text() if like_el else "0"
                )

                comment_el = await page.query_selector('[data-e2e="comment-count"]')
                comment_count = self._parse_number(
                    await comment_el.inner_text() if comment_el else "0"
                )

                share_el = await page.query_selector('[data-e2e="share-count"]')
                share_count = self._parse_number(
                    await share_el.inner_text() if share_el else "0"
                )

                save_el = await page.query_selector('[data-e2e="save-count"]')
                save_count = self._parse_number(
                    await save_el.inner_text() if save_el else "0"
                )

                data = {
                    "caption": caption,
                    "hashtags": [h.lstrip("#") for h in hashtags_raw],
                    "hashtag_count": len(hashtags_raw),
                    "sound": {
                        "name": sound_name,
                        "author": sound_author,
                        "id": sound_id,
                    },
                    "view_count": view_count,
                    "like_count": like_count,
                    "comment_count": comment_count,
                    "share_count": share_count,
                    "save_count": save_count,
                }

            except Exception as e:
                data = {"error": str(e)}
            finally:
                await browser.close()

        return data

    async def scrape_sound_page(self, sound_id: str) -> dict:
        if not HAS_PLAYWRIGHT:
            raise PlaywrightNotInstalledError()

        data = {}
        url = f"https://www.tiktok.com/music/{sound_id}"

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                viewport={"width": 1920, "height": 1080},
            )
            page = await context.new_page()

            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                await page.wait_for_timeout(3000)

                usage_el = await page.query_selector('[data-e2e="music-usage-count"]')
                usage_count_text = await usage_el.inner_text() if usage_el else "0"
                usage_count = self._parse_number(usage_count_text)

                video_count_el = await page.query_selector('[data-e2e="video-count"]')
                video_count_text = (
                    await video_count_el.inner_text() if video_count_el else "0"
                )
                video_count = self._parse_number(video_count_text)

                data = {
                    "sound_id": sound_id,
                    "usage_count": usage_count,
                    "video_count": video_count,
                    "url": url,
                }
            except Exception as e:
                data = {"error": str(e), "sound_id": sound_id}
            finally:
                await browser.close()

        return data

    def _parse_number(self, text: str) -> int:
        text = text.strip().replace(",", "").replace(" ", "")
        multipliers = {"K": 1000, "M": 1000000, "B": 1000000000}
        if text and text[-1] in multipliers:
            try:
                return int(float(text[:-1]) * multipliers[text[-1]])
            except ValueError:
                return 0
        try:
            return int(text) if text else 0
        except ValueError:
            return 0
