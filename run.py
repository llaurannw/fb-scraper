"""Convenience entrypoint to launch Facebook Scraper Streamlit app."""

import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

if __name__ == "__main__":
    from streamlit.web import cli as stcli
    # Launch Streamlit pointing to app.py
    sys.argv = ["streamlit", "run", str(PROJECT_ROOT / "app.py")]
    sys.exit(stcli.main())

