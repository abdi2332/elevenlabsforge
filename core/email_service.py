
import re
import asyncio
import httpx
import random
from typing import Dict, Optional

from config import TEMP_MAIL_API

class EmailService:
    @staticmethod
    async def create_temp_email() -> Dict:
        async with httpx.AsyncClient(timeout=15.0) as client:
            # Get domains
            domains_resp = await client.get(f"{TEMP_MAIL_API}/domains")
            domains = [d["domain"] for d in domains_resp.json().get("hydra:member", [])]
            domain = random.choice(domains or ["mail.tm"])

            username = f"forge{random.randint(100000,999999)}"
            email = f"{username}@{domain}"
            password = f"ForgePass{random.randint(10000,99999)}!"

            await client.post(f"{TEMP_MAIL_API}/accounts", json={"address": email, "password": password})

            token_resp = await client.post(f"{TEMP_MAIL_API}/token", json={"address": email, "password": password})
            token = token_resp.json().get("token")

            print(f"✅ Temp email: {email}")
            return {"email": email, "password": password, "token": token}

    @staticmethod
    async def wait_for_verification_link(token: str, timeout: int = 120) -> Optional[str]:
        start = asyncio.get_event_loop().time()
        async with httpx.AsyncClient(timeout=20.0) as client:
            while asyncio.get_event_loop().time() - start < timeout:
                try:
                    resp = await client.get(
                        f"{TEMP_MAIL_API}/messages",
                        headers={"Authorization": f"Bearer {token}"}
                    )
                    for msg in resp.json().get("hydra:member", []):
                        if any(k in str(msg).lower() for k in ["verify", "elevenlabs"]):
                            detail = await client.get(
                                f"{TEMP_MAIL_API}/messages/{msg['id']}",
                                headers={"Authorization": f"Bearer {token}"}
                            )
                            content = str(detail.json())
                            links = re.findall(r'https?://[^\s"<>]+verify[^\s"<>]*', content)
                            if links:
                                return links[0]
                except:
                    pass
                await asyncio.sleep(5)
        return None