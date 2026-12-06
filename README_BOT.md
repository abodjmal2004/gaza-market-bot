# تشغيل بوت سوق المقايضة (Barter Hub Gaza) — نسخة SQLite

## 1. رفع المشروع للـ VPS وفك الضغط

```bash
unzip barter_hub_gaza.zip -d barter_hub_gaza
cd barter_hub_gaza
```

## 2. تثبيت المتطلبات

يفضّل داخل بيئة معزولة (venv):

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

أو مباشرة بدون venv:

```bash
pip install -r requirements.txt --break-system-packages
```

## 3. إعداد متغيرات البيئة

```bash
cp .env.example .env
nano .env
```

واملأ:
- `BOT_TOKEN` — التوكن من BotFather
- `DEVELOPER_ID` — آيديك على تيليجرام
- `ARCHIVE_CHANNEL_ID` — يوزرنيم أو آيدي قناة الأرشفة (اختياري)، والبوت لازم يكون مشرف فيها

## 4. التشغيل

```bash
python3 telegram_bot.py        # أو: python -m gaza_market_bot / gaza-market-bot
```

بديل أنظف: `pip install -e .` ثم `gaza-market-bot`.

قاعدة البيانات (`barter_hub.db`) بتتنشئ تلقائياً بأول تشغيل بنفس المجلد — ما في حاجة لأي إعداد MySQL أو خطوة migration منفصلة.

## 5. تشغيله بشكل دائم بالخلفية على VPS (systemd)

عشان يضل شغال حتى بعد ما تسكر الترمينال، وينعاد تشغيله تلقائياً لو البوت وقع أو السيرفر عمل ريستارت:

```bash
sudo nano /etc/systemd/system/barterhub.service
```

الصق فيه (عدّل المسارات حسب مكان المشروع عندك):

```ini
[Unit]
Description=Barter Hub Gaza Telegram Bot
After=network.target

[Service]
Type=simple
WorkingDirectory=/root/barter_hub_gaza
ExecStart=/root/barter_hub_gaza/venv/bin/python3 telegram_bot.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

ثم:

```bash
sudo systemctl daemon-reload
sudo systemctl enable barterhub
sudo systemctl start barterhub
sudo systemctl status barterhub   # للتأكد إنه شغال
journalctl -u barterhub -f        # لمتابعة اللوج مباشرة
```
