# 🛒 Gaza Market Bot (Barter Hub Gaza) - Advanced Marketplace & Barter Assistant

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![Telegram](https://img.shields.io/badge/Bot-Telegram-blue.svg)](https://core.telegram.org/bots)
[![Framework](https://img.shields.io/badge/Framework-python--telegram--bot-green.svg)](https://python-telegram-bot.org/)
[![Database](https://img.shields.io/badge/Database-SQLite3-lightgrey.svg)](https://www.sqlite.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A comprehensive, high-performance Telegram bot designed for buying, selling, and bartering goods in Gaza. Built with **Python** and **SQLite**, this bot provides a seamless marketplace experience with an advanced administration system, secure user handling, and real-time notifications.

---

## 📸 Screenshots

<p align="center">
  <img src="assets/main_menu.png" width="45%" alt="Main Menu">
  <img src="assets/admin_panel.png" width="45%" alt="Admin Panel">
</p>

<p align="center">
  <img src="assets/subscription.png" width="45%" alt="Subscription System">
  <img src="assets/stats.png" width="45%" alt="Market Statistics">
</p>

---

## ✨ Key Features

### 👤 For Users
- **Multi-Category Browsing:** Easily navigate through various categories like Food, Medical, Clothes, and Houseware.
- **Flexible Posting:** Post items for direct cash sale or for direct barter/exchange.
- **Direct Communication:** One-click buttons to contact sellers instantly via Telegram ID or username.
- **Personal Dashboard:** Manage your own listings, view active ads, and delete them when sold.
- **Location-Based Filtering:** Filter and target items by area (Gaza, North, Middle, Khan Yunis, Rafah).

### 🛠 For Administrators
- **Comprehensive Control Panel:** Manage categories (Add, Edit, Toggle Active/Inactive) directly from the bot.
- **Market Analytics:** Real-time statistics on total registered users, active ads, and pending reports.
- **Broadcast System:** Send rich broadcast messages to all marketplace users instantly.
- **Robust Reporting System:** Integrated report handling with listing preview, user banning, and listing removal capabilities.
- **Auto-Maintenance:** Configurable auto-deletion of old listings to keep the marketplace fresh and up-to-date.

---

## 🚀 Tech Stack

- **Language:** Python 3.10+
- **Bot Framework:** [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) (v20.x)
- **Database:** SQLite3 (Local, lightning-fast, zero external configuration required)
- **Environment Management:** `python-dotenv` for secure credential handling
- **Background Tasks:** Asyncio-based background scheduler for automated maintenance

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

## 🔒 Security & Privacy
This project takes security seriously. All sensitive tokens and credentials are kept strictly out of version control using `.env` and `.gitignore`. Never share your `.env` file or commit it to public repositories.

---

## 👨‍💻 Developer

**Abod Jamal** — Software Developer & Computer Science Graduate  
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
