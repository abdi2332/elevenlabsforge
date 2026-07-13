import asyncio
from core.browser import BrowserManager
from core.email_service import EmailService
from core.human import HumanBehavior
from core.captcha import CaptchaSolver
from config import LOG_FILE, CAPTCHA_SOLVER_KEY

class ElevenLabsForge:
    async def run(self):
        context = None
        playwright_instance = None
        
        try:
            context, page, playwright_instance = await BrowserManager.create_context()
            
            # Warmup
            await page.goto("https://www.google.com", wait_until="domcontentloaded")
            await HumanBehavior.delay(9, 5)

            email_data = await EmailService.create_temp_email()

            await page.goto("https://elevenlabs.io/app/sign-up", wait_until="domcontentloaded")
            await HumanBehavior.delay(7, 4)

            await HumanBehavior.type_text(page, 'input[type="email"]', email_data["email"])
            await HumanBehavior.delay(2.5, 1.5)
            await HumanBehavior.type_text(page, 'input[type="password"]', email_data["password"])
            await HumanBehavior.delay(3, 2)

            # Click the Terms of Service checkbox
            await page.click('button[role="checkbox"]')
            await HumanBehavior.delay(1.5, 0.5)

            # Click the submit/sign-up button
            print("⚠️ Please solve the captcha manually in the browser window if auto-solve fails...")
            print("🛫 Clicking Sign up button...")
            await page.click('button[style*="view-transition-name: submit"]')
            await asyncio.sleep(2)

            # Check and solve Turnstile if it appears
            solved = await CaptchaSolver.click_turnstile_checkbox(page)
            if not solved and CAPTCHA_SOLVER_KEY:
                solved = await CaptchaSolver.solve_turnstile_via_api(page, CAPTCHA_SOLVER_KEY)
            
            # If Turnstile was solved via API or local click, try to submit again if needed
            if solved:
                print("🔄 Captcha solved, attempting to click Sign up again...")
                try:
                    await page.click('button[style*="view-transition-name: submit"]', timeout=3000)
                except:
                    pass
            
            # Wait for the URL to change (meaning the signup was successful after solving captcha)
            try:
                print("⏳ Waiting for form submission and redirection (up to 3 minutes)...")
                await page.wait_for_function("() => !window.location.href.includes('/sign-up')", timeout=180000)
                print("✅ Signup form submitted successfully.")
            except Exception as nav_e:
                print(f"⚠️ Navigation/URL change timeout: {nav_e}. Proceeding to check email anyway...")

            verify_link = await EmailService.wait_for_verification_link(email_data["token"])
            if not verify_link:
                print("Verification failed")
                return

            await page.goto(verify_link)
            await HumanBehavior.delay(8, 5)

            print("✅ Verified")

            with open(LOG_FILE, "a") as f:
                f.write(f"{email_data['email']}|{email_data['password']}\n")

        except Exception as e:
            print(f"Error: {e}")
            if 'page' in locals():
                await page.screenshot(path=f"error_{int(asyncio.get_event_loop().time())}.png")
        finally:
            if context:
                try:
                    await context.close()
                except:
                    pass
            if playwright_instance:
                try:
                    await playwright_instance.stop()
                except:
                    pass


if __name__ == "__main__":
    forge = ElevenLabsForge()
    asyncio.run(forge.run())