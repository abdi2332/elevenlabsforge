import asyncio
import httpx
import re
from playwright.async_api import Page

class CaptchaSolver:
    @staticmethod
    async def click_turnstile_checkbox(page: Page) -> bool:
        """
        Locates the Cloudflare Turnstile iframe and attempts to auto-click the checkbox.
        """
        print("🔍 Searching for Cloudflare Turnstile checkbox...")
        try:
            # Let frames load
            await asyncio.sleep(2)
            
            # Find the Cloudflare Turnstile iframe. 
            # Turnstile usually has src containing 'challenges.cloudflare.com' or has an iframe with id starting with 'cf-chl-widget-'
            iframe_element = None
            for frame in page.frames:
                if "challenges.cloudflare.com" in frame.url:
                    # Found the frame! Let's get the element handle to click inside
                    print(f"👉 Found Cloudflare Turnstile frame: {frame.url}")
                    
                    # Try to select the checkbox inside the iframe
                    # The checkbox usually has dynamic selectors but class `#challenge-stage` or `input[type="checkbox"]`
                    checkbox = await frame.query_selector("span.mark") or \
                               await frame.query_selector("#challenge-stage") or \
                               await frame.query_selector("input[type='checkbox']")
                    
                    if checkbox:
                        print("🖱️ Found Turnstile checkbox, clicking...")
                        await checkbox.click()
                        await asyncio.sleep(3)
                        return True
            print("⚠️ Turnstile iframe checkbox selector not found directly.")
        except Exception as e:
            print(f"⚠️ Error clicking Turnstile checkbox: {e}")
        return False

    @staticmethod
    async def solve_turnstile_via_api(page: Page, api_key: str) -> bool:
        """
        Optional 2Captcha solver fallback.
        """
        if not api_key:
            print("⚠️ No 2Captcha API key specified. Skipping API solver.")
            return False

        print("🤖 Attempting to solve Turnstile via 2Captcha API...")
        try:
            url = page.url
            # Extract sitekey from Turnstile widget div/iframe
            # Usually elements like: <div class="cf-turnstile" data-sitekey="KEY">
            sitekey = None
            
            # Attempt to extract sitekey from HTML source or page elements
            content = await page.content()
            match = re.search(r'data-sitekey=["\']([a-zA-Z0-9_-]+)["\']', content)
            if match:
                sitekey = match.group(1)
            else:
                # Check frames for sitekey in queries/params
                for frame in page.frames:
                    frame_match = re.search(r'k=([a-zA-Z0-9_-]+)', frame.url)
                    if frame_match:
                        sitekey = frame_match.group(1)
                        break

            if not sitekey:
                print("⚠️ Could not extract Cloudflare sitekey.")
                return False

            print(f"🔑 Found Cloudflare Sitekey: {sitekey}")
            
            # 2Captcha endpoint
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Submit captcha token request
                submit_url = "http://2captcha.com/in.php"
                params = {
                    "key": api_key,
                    "method": "turnstile",
                    "sitekey": sitekey,
                    "pageurl": url,
                    "json": 1
                }
                res = await client.get(submit_url, params=params)
                res_data = res.json()
                if res_data.get("status") != 1:
                    print(f"❌ 2Captcha submit error: {res_data.get('request')}")
                    return False

                request_id = res_data.get("request")
                print(f"⏳ Solver task created! ID: {request_id}. Waiting for token...")

                # Retrieve solution code
                retrieve_url = "http://2captcha.com/res.php"
                retrieve_params = {
                    "key": api_key,
                    "action": "get",
                    "id": request_id,
                    "json": 1
                }

                for _ in range(24): # Wait up to 120 seconds
                    await asyncio.sleep(5)
                    poll_res = await client.get(retrieve_url, params=retrieve_params)
                    poll_data = poll_res.json()
                    
                    if poll_data.get("status") == 1:
                        token = poll_data.get("request")
                        print("✅ Solved! Injecting token and submitting...")
                        
                        # Inject Turnstile token into the cf-turnstile-response inputs
                        await page.evaluate(f"""
                            document.querySelectorAll('[name="cf-turnstile-response"]').forEach(el => el.value = "{token}");
                            document.querySelectorAll('[name="g-recaptcha-response"]').forEach(el => el.value = "{token}");
                        """)
                        
                        # Dispatch events or submit if needed
                        return True
                    
                    if poll_data.get("request") != "CAPCHA_NOT_READY":
                        print(f"❌ 2Captcha resolution failed: {poll_data.get('request')}")
                        return False
                        
            print("⚠️ 2Captcha solving timed out.")
        except Exception as e:
            print(f"⚠️ Error using 2Captcha API: {e}")
        return False
