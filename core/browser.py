import asyncio
import random
from playwright.async_api import async_playwright

from config import PROXY, HEADLESS, PROFILES_DIR

class BrowserManager:
    @staticmethod
    async def create_context():
        PROFILES_DIR.mkdir(exist_ok=True)
        profile_path = PROFILES_DIR / f"profile_{int(asyncio.get_event_loop().time())}"

        p = await async_playwright().start()
        
        context = await p.chromium.launch_persistent_context(
            user_data_dir=str(profile_path),
            headless=HEADLESS,
            proxy={"server": PROXY} if PROXY else None,
            viewport={"width": random.choice([1920, 1440, 1366]), "height": random.choice([1080, 900, 768])},
            locale=random.choice(["en-US", "en-GB"]),
            timezone_id=random.choice(["Europe/Berlin", "America/New_York"]),
            args=["--disable-blink-features=AutomationControlled"]
        )

        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
        """)

        page = context.pages[0] if context.pages else await context.new_page()
        return context, page, p   # Return playwright instance too for proper cleanup