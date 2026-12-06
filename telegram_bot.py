"""Backwards-compatible entry point.

Prefer the installed console script ``gaza-market-bot`` or
``python -m gaza_market_bot``.
"""

from gaza_market_bot.app import main

if __name__ == "__main__":
    main()
