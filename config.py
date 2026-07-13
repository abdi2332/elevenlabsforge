from pathlib import Path

TEMP_MAIL_API = "https://api.mail.tm"
PROXY = None  # "http://user:pass@ip:port" or None
HEADLESS = False
PROFILES_DIR = Path("./browser_profiles")
LOG_FILE = Path("accounts.log")
CAPTCHA_SOLVER_KEY = None  # Add 2Captcha API key here if needed