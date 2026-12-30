<p align="center"><img src="assets/banner.png" alt="gaza-market-bot" width="100%"></p>

# 🛒 Gaza Market Bot (Barter Hub Gaza)

**English** · [العربية](README.ar.md)

[![CI](https://github.com/abodjmal2004/gaza-market-bot/actions/workflows/ci.yml/badge.svg)](https://github.com/abodjmal2004/gaza-market-bot/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/gaza-market-bot.svg)](https://pypi.org/project/gaza-market-bot/)
[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Framework](https://img.shields.io/badge/Framework-python--telegram--bot-green.svg)](https://python-telegram-bot.org/)
[![Database](https://img.shields.io/badge/Database-SQLite3-lightgrey.svg)](https://www.sqlite.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

A Telegram bot that lets people in Gaza publish goods for **barter or for cash**,
browse listings by category and area, contact the seller with one tap, and report
abusive ads. Moderators get an in-chat admin panel for categories, reports,
broadcasts and automatic cleanup of old listings.

Everything runs on a single local **SQLite** file — no external database, no web
server, no cloud account. Data stays on your machine.

---

## 📸 Screenshots

<p align="center">
  <img src="assets/main_menu.png" width="45%" alt="Main menu">
  <img src="assets/admin_panel.png" width="45%" alt="Admin panel">
</p>

<p align="center">
  <img src="assets/subscription.png" width="45%" alt="Listing preview">
  <img src="assets/stats.png" width="45%" alt="Market statistics">
</p>

---

## ✨ Features

**For users**

- Browse listings per category with previous/next navigation.
- Publish in a guided conversation: category → area → title → description →
  barter or sale → price/requested item → optional photo → preview → publish.
- Optional photo on every listing (or skip it) and an instant preview before publishing.
- One-tap contact button that opens the seller's profile or direct chat.
- "My listings" screen to review and delete your own ads.
- Report a listing with a reason; the developer is notified immediately.
- Categories: food, household items, clothes and shoes, medicine and medical
  supplies, cleaning products (editable from the admin panel).

**For administrators** (the `DEVELOPER_ID` account, or users with the `admin` role)

- Market statistics: registered users, active listings, pending reports.
- Category management: add, enable/disable and delete categories.
- Broadcast a message to every registered user.
- Review reports, preview the reported listing, delete it or ban its author.
- Configurable auto-deletion of listings older than *N* days (checked hourly).
- Optional mirroring of every new listing into an archive channel with a hashtag.

---

## 🚀 Installation

Requires **Python 3.10+**.

### Install as a package

```bash
pip install gaza-market-bot
gaza-market-bot            # or: python -m gaza_market_bot
```

> Until the first PyPI release you can install from GitHub:
> `pip install "git+https://github.com/abodjmal2004/gaza-market-bot.git"`

### Run from source (development)

```bash
git clone https://github.com/abodjmal2004/gaza-market-bot.git
cd gaza-market-bot
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"            # or: pip install -r requirements.txt
cp .env.example .env               # then edit .env
gaza-market-bot
```

The database file (`barter_hub.db`) is created automatically on first start.
A step-by-step Arabic deployment guide (VPS + systemd) lives in
[README_BOT.md](README_BOT.md).

---

## ⚙️ Configuration

All settings are environment variables, usually provided through `.env`:

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `BOT_TOKEN` | ✅ | — | Bot token from [@BotFather](https://t.me/BotFather) |
| `DEVELOPER_ID` | ✅ | — | Telegram user ID with full admin rights |
| `ARCHIVE_CHANNEL_ID` | — | unset | Channel ID/username where published listings are mirrored; the bot must be an administrator there |
| `DB_PATH` | — | `barter_hub.db` | Location of the SQLite database file |

The bot refuses to start (with a clear message) when `BOT_TOKEN` or
`DEVELOPER_ID` is missing.

---

## 💬 Usage

Open the bot in Telegram and press **Start**.

| Action | How |
| --- | --- |
| Browse goods | `📦 تصفح الأقسام والسلع` → pick a category → `⬅️` / `➡️` |
| Publish an item | `➕ نشر سلعة جديدة` → follow the questions |
| Manage your ads | `👤 إعلاناتي` → `🗑️ حذف هذا الإعلان` |
| Contact a seller | `💬 تواصل مع البائع` on any listing |
| Report a listing | `🚨 إبلاغ عن الإعلان` → write a reason |
| Admin panel | `⚙️ لوحة الإدارة` (admins only) |
| Back to start | `/start` or `🔙 الرئيسية` |

Admin panel buttons: `📊 إحصائيات السوق`, `🚨 البلاغات الواردة`,
`📂 إدارة الأقسام`, `📢 إرسال بث`, `🕒 مدة حذف الإعلانات`.

---

## 🗂 Project structure

```
gaza-market-bot/
├── gaza_market_bot/
│   ├── app.py            # handlers, keyboards, conversations, main()
│   ├── config.py         # .env settings (Settings, load_settings)
│   ├── db.py             # SQLite schema + every query helper
│   ├── formatting.py     # HTML escaping, premium emoji, captions
│   └── __main__.py       # python -m gaza_market_bot
├── tests/                # pytest suite on temporary SQLite files
├── telegram_bot.py       # backwards-compatible entry point
├── migrate_db.py         # legacy notice (schema is created automatically)
├── README_BOT.md         # Arabic VPS/systemd deployment guide
└── pyproject.toml        # PEP 621 metadata, dependencies, ruff & pytest config
```

Data model (SQLite): `telegramUsers`, `categories`, `listings`, `reports`,
`botSettings` (`expiry_days`).

---

## 🧪 Development

```bash
pip install -e ".[dev]"
ruff check .
pytest -q
```

The tests never contact Telegram: they exercise the database helpers against a
temporary file and the formatting/settings logic directly.

---

## 🤝 Contributing

Contributions are welcome — new features, bug reports, translations and
documentation fixes. Please read [CONTRIBUTING.md](CONTRIBUTING.md) and the
[Code of Conduct](CODE_OF_CONDUCT.md) first, and report security issues privately
as described in [SECURITY.md](SECURITY.md).

---

## 🔒 Security & Privacy

`BOT_TOKEN` and other credentials live only in `.env`, which is git-ignored.
Listings and users are stored in the local SQLite file — back it up and never
commit it. **Never share your `.env` file or push it to a public repository.**

---

## 👨‍💻 Developer

**Abd Alrahman Shohada** — Software Developer & Computer Science Graduate  
Passionate about building modern applications, clean architecture, automation, and smooth user experiences. Based in Gaza, Palestine.

### 🌐 Connect With Me
[![Telegram](https://img.shields.io/badge/Telegram-Contact-blue?logo=telegram)](https://t.me/xw_25aa)
[![Instagram](https://img.shields.io/badge/Instagram-Follow-E4405F?logo=instagram&logoColor=white)](https://instagram.com/xw_.0)
[![GitHub](https://img.shields.io/badge/GitHub-abodjmal2004-black?logo=github)](https://github.com/abodjmal2004)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Abod%20Jamal-blue?logo=linkedin)](https://www.linkedin.com/in/abod-jamal-dev/)

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

<p align="center">
  Developed with ❤️ for the community in Gaza.
</p>
