# Contributing to Gaza Market Bot

Thanks for wanting to help! This guide explains how to set up the project, the
conventions we follow and how to get a change merged.

## Code of Conduct

By participating you agree to follow our [Code of Conduct](CODE_OF_CONDUCT.md).
Please report unacceptable behaviour as described in [SECURITY.md](SECURITY.md).

## Getting started

```bash
git clone https://github.com/abodjmal2004/gaza-market-bot.git
cd gaza-market-bot
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env               # set BOT_TOKEN and DEVELOPER_ID
```

Run the checks before pushing:

```bash
ruff check .
pytest -q
python -m build                    # optional, verifies packaging
```

## Project layout

| Path | Purpose |
| --- | --- |
| `gaza_market_bot/app.py` | Handlers, keyboards, conversations and `main()` |
| `gaza_market_bot/config.py` | `.env` based settings (`Settings`, `load_settings`) |
| `gaza_market_bot/db.py` | SQLite schema and every database helper |
| `gaza_market_bot/formatting.py` | Escaping, premium emoji, listing captions |
| `gaza_market_bot/__main__.py` | `python -m gaza_market_bot` |
| `telegram_bot.py` | Backwards-compatible entry point |
| `tests/` | pytest suite using temporary SQLite files |

## Coding guidelines

- Target Python 3.10+ (CI runs 3.10, 3.11 and 3.12).
- `ruff check .` must pass.
- Keep SQL inside `db.py`. Handlers should call helpers such as
  `db.get_active_listings()` instead of writing new queries inline.
- Escape every dynamic string with `formatting.esc()` before it is rendered with
  `parse_mode=HTML`.
- New logic needs a test. Tests must not contact Telegram or a real database —
  use the `db_path` fixture from `tests/conftest.py`.
- Keep user-facing text in Arabic consistent with the existing wording.

## Commit messages

We follow [Conventional Commits](https://www.conventionalcommits.org/):

```
feat(listings): let sellers edit a published listing
fix(db): close connections when a query fails
docs: document the DB_PATH variable
test(formatting): cover barter captions
```

## Pull requests

1. Fork the repository and create a branch: `git checkout -b feat/short-name`.
2. Keep one logical change per PR and link the issue it closes.
3. Make sure `ruff check .` and `pytest -q` pass locally.
4. Fill in the pull request template; CI must be green before merge.

## Reporting bugs and requesting features

Use the GitHub issue forms. For bugs include your Python version, the command you
ran, the traceback and your `.env` with secrets removed.

## Security issues

Never open a public issue for a vulnerability — follow [SECURITY.md](SECURITY.md).
