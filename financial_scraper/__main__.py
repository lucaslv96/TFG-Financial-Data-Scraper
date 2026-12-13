"""Permite ejecutar ``python -m financial_scraper <TICKER>``."""
import sys

from financial_scraper.cli import main

sys.exit(main())
