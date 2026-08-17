# Gaza Market Bot (Barter Hub Gaza) 🛒🇵🇸

A comprehensive, high-performance Telegram bot designed for buying, selling, and bartering goods in Gaza. Built with **Python** and **SQLite**, this bot provides a seamless marketplace experience with an advanced administration system.

---

## 📸 Preview

| Main Menu | Admin Panel |
|:---:|:---:|
| ![Main Menu](assets/main_menu.png) | ![Admin Panel](assets/admin_panel.png) |

| Subscription System | Market Statistics |
|:---:|:---:|
| ![Subscription](assets/subscription.png) | ![Stats](assets/stats.png) |

---

## ✨ Key Features

### 👤 For Users
- **Multi-Category Browsing:** Easily navigate through various categories like Food, Medical, Clothes, etc.
- **Flexible Posting:** Post items for direct sale (Cash) or for barter (Exchange).
- **Direct Communication:** One-click buttons to contact sellers via Telegram ID or username.
- **Personal Dashboard:** Manage your own listings, view active ads, and delete them when sold.
- **Location-Based Listings:** Filter items by area (Gaza, North, Middle, Khan Yunis, Rafah).

### 🛠 For Administrators
- **Comprehensive Control Panel:** Manage categories (Add/Edit/Toggle) directly from the bot.
- **Market Analytics:** Real-time statistics on total users, active ads, and pending reports.
- **Broadcast System:** Send messages to all users with one command.
- **Reporting System:** Integrated report handling with preview, ban, and deletion capabilities.
- **Auto-Maintenance:** Configurable auto-deletion of old listings to keep the marketplace fresh.

### 🔒 Security & Performance
- **Mandatory Subscription:** Enforce channel membership to prevent spam and grow the community.
- **Encryption:** Secure handling of user roles and sensitive interactions.
- **Optimized Caching:** Memory caching for categories to ensure lightning-fast interface response.
- **Robust Error Handling:** Safe message editing and deletion to prevent interface "sticking."

---

## 🚀 Tech Stack

- **Language:** Python 3.10+
- **Framework:** [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) (v20.x)
- **Database:** SQLite3 (Local, no external setup required)
- **Environment:** python-dotenv for secure configuration
- **Scheduling:** Asyncio-based background tasks for auto-deletion

---

## 🛠 Installation & Setup

### 1. Clone the Repository
```bash
git clone https://github.com/abodjmal2004/gaza-market-bot.git
cd gaza-market-bot
```

### 2. Install Dependencies
It is recommended to use a virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy the example environment file and fill in your credentials:
```bash
cp .env.example .env
nano .env
```
**Required Variables:**
- `BOT_TOKEN`: Your bot token from [@BotFather](https://t.me/BotFather).
- `DEVELOPER_ID`: Your Telegram User ID.
- `ARCHIVE_CHANNEL_ID`: (Optional) ID of a channel for archiving listings.

### 4. Run the Bot
```bash
python telegram_bot.py
```
*The database (`barter_hub.db`) will be initialized automatically on the first run.*

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🌍 دليل الاستخدام بالعربية
يمكنك العثور على دليل التشغيل باللغة العربية في ملف [README_BOT.md](README_BOT.md).

---
*Developed with ❤️ for the community in Gaza.*
