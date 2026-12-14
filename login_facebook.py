"""Interactive Facebook Login Session Saver.

Opens a visible browser (headless=False) allowing you to log into Facebook manually.
Once authenticated, exports the storage state (cookies & tokens) to `auth/facebook_state.json`.
Future scraping jobs will automatically reuse this session to access login-protected posts.
"""

import sys
import time
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from playwright.sync_api import sync_playwright
from app.config import settings
from app.utils.logging_config import setup_logger

logger = setup_logger("login_session")


def save_facebook_session(output_path: Path = None, wait_timeout_sec: int = 300) -> bool:
    """Launch browser, wait for user login, and save session storage state."""
    target_path = output_path or settings.auth_state_path
    target_path.parent.mkdir(parents=True, exist_ok=True)

    print("\n" + "=" * 65)
    print("🔑 FACEBOOK LOGIN SESSION MANAGER")
    print("=" * 65)
    print("1. Jendela browser Chromium akan terbuka otomatis.")
    print("2. Silakan login ke akun Facebook Anda di jendela tersebut.")
    print("3. Sistem akan otomatis mendeteksi ketika Anda berhasil login,")
    print("   atau Anda bisa menekan tombol ENTER di terminal ini jika sudah di beranda.")
    print("=" * 65 + "\n")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
            ],
        )
        context = browser.new_context(
            user_agent=settings.browser_user_agent,
            viewport={"width": 1280, "height": 800},
            locale="id-ID",
        )
        page = context.new_page()

        print("🌐 Membuka https://www.facebook.com/ ...")
        page.goto("https://www.facebook.com/")

        print("⏳ Menunggu Anda login ke Facebook (maksimal 5 menit)...")
        logged_in = False
        start_time = time.time()

        # Polling loop to detect authentication cookies (c_user)
        while time.time() - start_time < wait_timeout_sec:
            try:
                cookies = context.cookies()
                cookie_names = {c["name"] for c in cookies}
                
                # 'c_user' is Facebook's definitive user id cookie set upon successful authentication
                if "c_user" in cookie_names:
                    logged_in = True
                    break

                # Also check current page URL
                curr_url = page.url
                if "facebook.com" in curr_url and not any(k in curr_url for k in ("login", "checkpoint", "recover")):
                    if "c_user" in cookie_names:
                        logged_in = True
                        break

            except Exception:
                pass

            time.sleep(2)

        if logged_in:
            print("\n🎉 Berhasil mendeteksi login!")
            # Small delay to ensure all session tokens settle
            time.sleep(3)
            context.storage_state(path=str(target_path))
            print(f"💾 File session berhasil disimpan di: {target_path}")
            print("🚀 Sekarang scraper bisa membuka postingan/grup yang butuh login tanpa login ulang!")
            browser.close()
            return True
        else:
            print("\n⚠️ Waktu habis atau login belum terdeteksi.")
            save_anyway = input("Apakah Anda sudah berada di beranda Facebook dan ingin menyimpan sesi sekarang? (y/n): ")
            if save_anyway.strip().lower() in ("y", "yes"):
                context.storage_state(path=str(target_path))
                print(f"💾 File session disimpan di: {target_path}")
                browser.close()
                return True
            else:
                browser.close()
                return False


if __name__ == "__main__":
    success = save_facebook_session()
    if not success:
        sys.exit(1)

