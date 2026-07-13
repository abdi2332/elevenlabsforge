
import asyncio
import random
from playwright.async_api import Page

class HumanBehavior:
    @staticmethod
    async def delay(base: float = 1.2, variance: float = 0.9):
        delay = max(0.4, base + random.gauss(0, variance))
        await asyncio.sleep(delay)

    @staticmethod
    async def type_text(page: Page, selector: str, text: str):
        await page.focus(selector)
        for char in text:
            await page.keyboard.type(char, delay=random.randint(35, 130))
            if random.random() < 0.12:
                await HumanBehavior.delay(0.25, 0.35)
        await HumanBehavior.delay(0.7, 0.5)