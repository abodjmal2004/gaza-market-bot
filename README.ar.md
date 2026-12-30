<p align="center"><img src="assets/banner.png" alt="بوت سوق المقايضة في غزة" width="100%"></p>

# 🛒 بوت سوق المقايضة في غزة (Barter Hub Gaza)

[English](README.md) · **العربية**

[![CI](https://github.com/abodjmal2004/gaza-market-bot/actions/workflows/ci.yml/badge.svg)](https://github.com/abodjmal2004/gaza-market-bot/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/gaza-market-bot.svg)](https://pypi.org/project/gaza-market-bot/)
[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Framework](https://img.shields.io/badge/Framework-python--telegram--bot-green.svg)](https://python-telegram-bot.org/)
[![Database](https://img.shields.io/badge/Database-SQLite3-lightgrey.svg)](https://www.sqlite.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

يتيح هذا البوت لأهالي غزة عرض سلعهم على تيليجرام **للمقايضة أو للبيع نقدًا**.
يمكنك تصفّح الإعلانات حسب القسم، ومعرفة المنطقة التي تتوفر فيها السلعة،
والتواصل مع البائع بضغطة واحدة، والإبلاغ عن الإعلانات المسيئة.
ومن داخل المحادثة، يستطيع المشرفون إدارة الأقسام ومراجعة البلاغات وإرسال
رسائل جماعية وضبط موعد حذف الإعلانات القديمة تلقائيًا.

يُخزّن البوت بيانات السوق في ملف **SQLite** واحد على جهازك، ولا يحتاج إلى
قاعدة بيانات خارجية أو خادم ويب أو حساب سحابي.

---

## 📸 لقطات من البوت

<p align="center">
  <img src="assets/main_menu.png" width="45%" alt="القائمة الرئيسية">
  <img src="assets/admin_panel.png" width="45%" alt="لوحة الإدارة">
</p>

<p align="center">
  <img src="assets/subscription.png" width="45%" alt="معاينة الإعلان">
  <img src="assets/stats.png" width="45%" alt="إحصائيات السوق">
</p>

---

## ✨ المزايا

**للمستخدمين**

- تصفّح إعلانات كل قسم والتنقّل بين الصفحات بأزرار السابق والتالي.
- نشر سلعة خطوة بخطوة. اختر القسم والمنطقة، واكتب العنوان والوصف، ثم اختر
  المقايضة أو البيع وحدّد ما تطلبه في المقابل أو السعر المطلوب.
- أضف صورة إن شئت، ثم عاين الإعلان قبل نشره.
- افتح الملف الشخصي للبائع أو ابدأ محادثة مباشرة معه بضغطة واحدة.
- راجع إعلاناتك واحذف ما تريد منها من شاشة «إعلاناتي».
- أبلغ عن إعلان مع ذكر السبب ليصل إشعار فوري إلى المطوّر.
- تشمل الأقسام الافتراضية مواد غذائية، وأدوات منزلية، وملابس وأحذية،
  وأدوية ومستلزمات طبية، ومنظفات. ويمكن تعديلها من لوحة الإدارة.

**للمشرفين** (صاحب الحساب المحدّد في `DEVELOPER_ID` وكل من يحمل دور `admin`)

- الاطّلاع على عدد المستخدمين المسجّلين والإعلانات النشطة والبلاغات التي تنتظر المراجعة.
- إضافة الأقسام أو تفعيلها أو تعطيلها أو حذفها.
- إرسال رسالة جماعية إلى جميع المستخدمين المسجّلين.
- مراجعة البلاغات ومعاينة الإعلان المُبلّغ عنه وحذفه أو حظر صاحبه.
- تحديد عدد الأيام التي يبقى فيها الإعلان منشورًا. يتحقّق البوت كل ساعة من الإعلانات التي حان موعد حذفها.
- إرسال نسخة من كل إعلان جديد إلى قناة أرشيف مع وسم، عند تفعيل هذا الخيار.

---

## 🚀 التثبيت

يتطلب البوت **Python 3.10** أو إصدارًا أحدث.

### التثبيت كحزمة

```bash
pip install gaza-market-bot
gaza-market-bot            # أو python -m gaza_market_bot
```

> قبل نشر أول إصدار على PyPI، يمكنك تثبيت البوت مباشرةً من GitHub بالأمر
> `pip install "git+https://github.com/abodjmal2004/gaza-market-bot.git"`

### التشغيل من الشيفرة المصدرية للتطوير

```bash
git clone https://github.com/abodjmal2004/gaza-market-bot.git
cd gaza-market-bot
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"            # أو pip install -r requirements.txt
cp .env.example .env               # عدّل الملف قبل التشغيل
gaza-market-bot
```

يُنشئ البوت ملف قاعدة البيانات `barter_hub.db` تلقائيًا عند التشغيل لأول مرة.
للتشغيل على خادم افتراضي خاص (VPS) باستخدام `systemd`، اتبع الخطوات الواردة
في [دليل النشر بالعربية](README_BOT.md).

---

## ⚙️ الإعدادات

يقرأ البوت إعداداته من متغيرات البيئة، ويمكنك ضبطها في ملف `.env`.

| المتغير | مطلوب | القيمة الافتراضية | الوصف |
| --- | --- | --- | --- |
| `BOT_TOKEN` | نعم | — | رمز البوت الذي تحصل عليه من [@BotFather](https://t.me/BotFather) |
| `DEVELOPER_ID` | نعم | — | المعرّف الرقمي لحساب تيليجرام الذي سيحصل على جميع صلاحيات الإدارة |
| `ARCHIVE_CHANNEL_ID` | لا | غير محدّد | معرّف قناة الأرشيف أو اسم المستخدم الخاص بها. يرسل البوت إليها نسخة من كل إعلان منشور، ويجب أن يكون مشرفًا فيها |
| `DB_PATH` | لا | `barter_hub.db` | مسار ملف قاعدة بيانات SQLite |

إذا لم تضبط `BOT_TOKEN` أو `DEVELOPER_ID`، يتوقف البوت عند بدء التشغيل
ويعرض أسماء المتغيرات الناقصة.

---

## 💬 طريقة الاستخدام

افتح البوت في تيليجرام واضغط على **بدء** (Start).

| الإجراء | الخطوات |
| --- | --- |
| تصفّح السلع | اضغط على `📦 تصفح الأقسام والسلع` ثم اختر قسمًا. تعرض كل صفحة حتى خمس سلع. تنقّل بين الصفحات باستخدام `⬅️` و`➡️`، واضغط على عنوان السلعة لعرض تفاصيلها. |
| نشر سلعة | اختر `➕ نشر سلعة جديدة` وأجب عن الأسئلة التي يطرحها البوت. |
| إدارة إعلاناتك | افتح `👤 إعلاناتي` واختر الإعلان، ثم اضغط على `🗑️ حذف هذا الإعلان` لحذفه. |
| التواصل مع البائع | اضغط على `💬 تواصل مع البائع` في الإعلان. |
| الإبلاغ عن إعلان | اضغط على `🚨 إبلاغ عن الإعلان` واكتب سبب البلاغ. |
| فتح لوحة الإدارة | اختر `⚙️ لوحة الإدارة` (للمشرفين فقط). |
| العودة إلى القائمة الرئيسية | أرسل `/start` أو اضغط على `🔙 الرئيسية`. |

تضم لوحة الإدارة أزرار `📊 إحصائيات السوق` و`🚨 البلاغات الواردة`
و`📂 إدارة الأقسام` و`📢 إرسال بث` و`🕒 مدة حذف الإعلانات`.

---

## 🗂 بنية المشروع

```
gaza-market-bot/
├── gaza_market_bot/
│   ├── app.py            # معالجات الرسائل ولوحات الأزرار والمحادثات ودالة main()
│   ├── config.py         # إعدادات .env عبر Settings وload_settings
│   ├── db.py             # مخطط قاعدة SQLite ودوال الاستعلام
│   ├── formatting.py     # التعامل مع محارف HTML الخاصة والرموز التعبيرية المميزة ونصوص الإعلانات
│   └── __main__.py       # python -m gaza_market_bot
├── tests/                # اختبارات pytest باستخدام ملفات SQLite مؤقتة
├── telegram_bot.py       # نقطة تشغيل للتوافق مع الإصدارات السابقة
├── migrate_db.py         # تنبيه لمستخدمي النسخ القديمة، إذ يُنشأ المخطط تلقائيًا
├── README_BOT.md         # دليل النشر بالعربية على VPS باستخدام systemd
└── pyproject.toml        # بيانات الحزمة وفق PEP 621 والاعتماديات وإعدادات ruff وpytest
```

تتضمن قاعدة SQLite جداول `telegramUsers` و`categories` و`listings`
و`reports` و`botSettings`، وفي الجدول الأخير إعداد مدة بقاء الإعلان
(`expiry_days`).

---

## 🧪 التطوير والاختبار

```bash
pip install -e ".[dev]"
ruff check .
pytest -q
```

تعمل الاختبارات دون الاتصال بتيليجرام. فهي تختبر دوال قاعدة البيانات على
ملف مؤقت، وتختبر دوال التنسيق وقراءة الإعدادات مباشرةً.

---

## 🤝 المساهمة

نرحّب بإضافة مزايا جديدة وإصلاح الأخطاء والترجمة وتحسين التوثيق.
يرجى قراءة [دليل المساهمة](CONTRIBUTING.md) و[مدوّنة السلوك](CODE_OF_CONDUCT.md)
أولًا. أبلغ عن المشكلات الأمنية عبر قناة خاصة باتّباع
[إرشادات الإبلاغ](SECURITY.md).

---

## 🔒 الأمان والخصوصية

احتفظ برمز البوت `BOT_TOKEN` وبقية بيانات الاعتماد في ملف `.env` فقط.
يتجاهل Git هذا الملف. يحتفظ البوت ببيانات المستخدمين والإعلانات في ملف
SQLite محلي. احتفظ بنسخة احتياطية منه ولا تُضِفه إلى المستودع.
**لا تشارك ملف `.env` مع أحد ولا ترفعه إلى مستودع عام.**

---

## 👨‍💻 المطوّر

**Abd Alrahman Shohada** مطوّر برمجيات وخرّيج علوم الحاسوب من غزة، فلسطين.
يهتم ببناء تطبيقات حديثة، وتنظيم الشيفرة وفق مبادئ المعمارية النظيفة،
وأتمتة المهام، وتقديم تجربة استخدام سلسة.

### 🌐 تواصل معي

[![Telegram](https://img.shields.io/badge/Telegram-Contact-blue?logo=telegram)](https://t.me/xw_25aa)
[![Instagram](https://img.shields.io/badge/Instagram-Follow-E4405F?logo=instagram&logoColor=white)](https://instagram.com/xw_.0)
[![GitHub](https://img.shields.io/badge/GitHub-abodjmal2004-black?logo=github)](https://github.com/abodjmal2004)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Abod%20Jamal-blue?logo=linkedin)](https://www.linkedin.com/in/abod-jamal-dev/)

---

## 📄 الترخيص

يخضع هذا المشروع لرخصة MIT. راجع [ملف الترخيص](LICENSE) للاطّلاع على التفاصيل.

---

<p align="center">
  طُوّر بكل ❤️ لخدمة أهل غزة.
</p>
