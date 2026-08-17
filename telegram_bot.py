"""
بوت سوق المقايضة والبيع — Barter Hub Gaza (النسخة النهائية المُحسّنة V5.3)
========================================================================
- قاعدة بيانات محلية SQLite (سريعة جداً، لا تحتاج إعدادات خارجية معقدة).
- نظام الكاش (Memory Caching) للأقسام.
- نشر مرن (مقايضة أو بيع بفلوس) مع دعم تخطي الصورة وإرسالها اختيارياً.
- أرشفة كاملة في القناة وهاشتاق السلعة.
- زر تواصل مباشر مع البائع (عبر المعرف أو رابط المحادثة).
- نظام عرض إعلانات ذكي مع منع تعليق الواجهة (Photo Sticking / Safe Edit).
- نظام بلاغات متكامل للمشرفين مع معاينة وحظر وحذف.
- الحذف التلقائي للإعلانات القديمة بناءً على الأيام المحددة من الإدارة.
"""

import os
import html
import logging
import asyncio
import time
from datetime import datetime, timedelta
import sqlite3

from dotenv import load_dotenv
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.constants import ParseMode
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

load_dotenv()

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN")
DEVELOPER_ID = os.environ.get("DEVELOPER_ID")
ARCHIVE_CHANNEL_ID = os.environ.get("ARCHIVE_CHANNEL_ID")

if not BOT_TOKEN: raise SystemExit("❌ BOT_TOKEN غير مضبوط في ملف البيئة .env")
if not DEVELOPER_ID: raise SystemExit("❌ DEVELOPER_ID غير مضبوط في ملف البيئة .env")

DB_PATH = os.path.join(os.path.dirname(__file__), "barter_hub.db")

AREAS = ["شمال غزة", "غزة", "الوسطى", "خانيونس", "رفح"]

# ---------------------------------------------------------------------------
# طبقة قاعدة البيانات المحلية (SQLite)
# ---------------------------------------------------------------------------
def init_db():
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # جدول المستخدمين
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS telegramUsers (
            telegramUserId TEXT PRIMARY KEY,
            fullName TEXT,
            username TEXT,
            role TEXT DEFAULT 'user',
            isBanned INTEGER DEFAULT 0,
            createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # جدول الأقسام
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            slug TEXT UNIQUE,
            isActive INTEGER DEFAULT 1,
            createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # جدول الإعلانات
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            categoryId INTEGER,
            telegramUserId TEXT,
            userFullName TEXT,
            username TEXT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            exchangeFor TEXT,
            dealType TEXT DEFAULT 'barter',
            price TEXT,
            area TEXT,
            photoFileId TEXT,
            status TEXT DEFAULT 'active',
            createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # جدول البلاغات
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            listingId INTEGER,
            reporterId TEXT,
            reason TEXT,
            status TEXT DEFAULT 'pending',
            createdAt TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)
        
        # جدول الإعدادات
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS botSettings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            `key` TEXT UNIQUE,
            value TEXT
        )
        """)
        
        # إعداد افتراضي لمدة الحذف
        cursor.execute("INSERT OR IGNORE INTO botSettings (`key`, value) VALUES ('expiry_days', '7')")
        
        # إضافة أقسام افتراضية إذا كانت فارغة
        cursor.execute("SELECT COUNT(*) FROM categories")
        if cursor.fetchone()[0] == 0:
            default_cats = [
                ("مواد غذائية", "food"),
                ("أدوات منزلية", "home"),
                ("ملابس وأحذية", "clothes"),
                ("أدوية ومستلزمات طبية", "medical"),
                ("منظفات", "cleaners")
            ]
            cursor.executemany("INSERT INTO categories (name, slug, isActive) VALUES (?, ?, 1)", default_cats)
            
        conn.commit()
        conn.close()
        logger.info("تم تهيئة قاعدة البيانات المحلية SQLite بنجاح.")
    except Exception as e:
        logger.error(f"Init DB Error: {e}")

def db_query(sql: str, params: tuple = (), fetch: str = "all", commit: bool = False):
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(sql, params)
        result = None
        if fetch == "all":
            result = [dict(row) for row in cursor.fetchall()]
        elif fetch == "one":
            row = cursor.fetchone()
            result = dict(row) if row else None
        if commit:
            conn.commit()
        last_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return result, last_id
    except Exception as e:
        logger.error(f"DB Error: {e} | SQL: {sql}")
        return None, None

def esc(text) -> str:
    return html.escape(str(text or ""), quote=False)

# ---------------------------------------------------------------------------
# الكاش
# ---------------------------------------------------------------------------
MEMORY_CACHE = {"categories": {"data": None, "time": 0}}
CACHE_TTL = 30

def invalidate_cache():
    MEMORY_CACHE["categories"]["data"] = None
    MEMORY_CACHE["categories"]["time"] = 0

def get_cached_categories():
    now = time.time()
    if MEMORY_CACHE["categories"]["data"] and (now - MEMORY_CACHE["categories"]["time"] < CACHE_TTL):
        return MEMORY_CACHE["categories"]["data"]
    res, _ = db_query("SELECT * FROM categories WHERE isActive = 1 ORDER BY id DESC")
    if res is not None:
        MEMORY_CACHE["categories"]["data"] = res
        MEMORY_CACHE["categories"]["time"] = now
    return res

# ---------------------------------------------------------------------------
# إيموجي بريميوم
# ---------------------------------------------------------------------------
PREMIUM_EMOJI = {
    "duck": ("5472427507842032538", "🦆"),
    "diamond": ("4956719506027185156", "💎"),
    "baby": ("5244710038320221456", "👶"),
    "package": ("5453969572354878595", "📦"),
    "pin": ("5940384106209614352", "📍"),
    "cart": ("5431575027872958410", "🛒"),
    "verified": ("5453991217316682705", "✅"),
    "globe": ("5431932599557451478", "🌐"),
    "search": ("5431608930352229509", "🔍"),
    "sparkle": ("5431589139260787122", "✨"),
    "new": ("5431608930352229510", "🆕"),
}

def pe(key: str) -> str:
    emoji_id, fallback = PREMIUM_EMOJI.get(key, ("", ""))
    if not emoji_id: return fallback
    return f'<tg-emoji emoji-id="{emoji_id}">{fallback}</tg-emoji>'

# حالات المحادثة
(
    POST_CATEGORY, POST_AREA, POST_TITLE, POST_DESC, POST_TYPE, POST_PRICE_OR_EXCHANGE,
    POST_PHOTO, POST_CONFIRM,
    REPORT_REASON,
    BROADCAST_MSG, BROADCAST_CONFIRM,
    ADMIN_USER_SEARCH,
    ADMIN_CAT_NAME,
    ADMIN_EXPIRY_VAL,
) = range(14)

async def safe_edit(update_or_query, text: str, reply_markup=None):
    try:
        query = update_or_query if hasattr(update_or_query, "edit_message_text") else None
        if not query and hasattr(update_or_query, "callback_query"):
            query = update_or_query.callback_query
        
        if query and query.message:
            msg = query.message
            if msg.photo:
                try:
                    await msg.delete()
                except TelegramError:
                    pass
                await query.bot.send_message(chat_id=msg.chat_id, text=text, reply_markup=reply_markup, parse_mode=ParseMode.HTML)
            else:
                try:
                    await query.edit_message_text(text=text, reply_markup=reply_markup, parse_mode=ParseMode.HTML)
                except TelegramError:
                    await query.bot.send_message(chat_id=msg.chat_id, text=text, reply_markup=reply_markup, parse_mode=ParseMode.HTML)
        else:
            chat_id = update_or_query.effective_chat.id if hasattr(update_or_query, "effective_chat") else update_or_query.callback_query.message.chat_id
            await update_or_query.get_bot().send_message(chat_id=chat_id, text=text, reply_markup=reply_markup, parse_mode=ParseMode.HTML)
    except Exception as e:
        logger.error(f"Safe Edit Error: {e}")
        try:
            chat_id = update_or_query.effective_chat.id if hasattr(update_or_query, "effective_chat") else update_or_query.callback_query.message.chat_id
            await update_or_query.get_bot().send_message(chat_id=chat_id, text=text, reply_markup=reply_markup, parse_mode=ParseMode.HTML)
        except Exception:
            pass

async def cb_ack(update: Update, text: str = None, alert: bool = False):
    if not update.callback_query:
        return
    try:
        await update.callback_query.answer(text=text, show_alert=alert)
    except TelegramError as e:
        logger.debug(f"cb_ack: {e}")

# ---------------------------------------------------------------------------
# الحذف التلقائي
# ---------------------------------------------------------------------------
async def auto_delete_task(app: Application):
    while True:
        try:
            res, _ = db_query("SELECT value FROM botSettings WHERE `key` = 'expiry_days'", fetch="one")
            days = int(res["value"]) if res else 7
            limit_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
            db_query("UPDATE listings SET status = 'deleted' WHERE status = 'active' AND createdAt < ?",
                     (limit_date,), commit=True)
            logger.info(f"Auto-delete ran. Expiry days: {days}")
        except Exception as e:
            logger.error(f"Auto-delete error: {e}")
        await asyncio.sleep(3600)

# ---------------------------------------------------------------------------
# القائمة الرئيسية
# ---------------------------------------------------------------------------
def main_menu_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📦 تصفح الأقسام والسلع", callback_data="browse_cats")],
        [InlineKeyboardButton("➕ نشر سلعة جديدة", callback_data="start_post")],
        [InlineKeyboardButton("👤 إعلاناتي", callback_data="my_listings")],
        [InlineKeyboardButton("⚙️ لوحة الإدارة", callback_data="admin_panel")],
    ])

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    u = update.effective_user
    db_query("""
        INSERT INTO telegramUsers (telegramUserId, fullName, username, role) VALUES (?, ?, ?, 'user')
        ON CONFLICT(telegramUserId) DO UPDATE SET fullName=?, username=?
    """, (str(u.id), u.full_name, u.username, u.full_name, u.username), commit=True)
    
    txt = f"{pe('duck')} <b>أهلاً بك في بوت سوق غزة</b>\n\n{pe('diamond')} منصتك السريعة لتبادل وبيع السلع."
    if update.message: 
        await update.message.reply_text(txt, parse_mode=ParseMode.HTML, reply_markup=main_menu_keyboard())
    else: 
        await safe_edit(update, txt, reply_markup=main_menu_keyboard())

# ---------------------------------------------------------------------------
# تصفح السلع مع زر التواصل
# ---------------------------------------------------------------------------
async def cb_browse_cats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    cats = get_cached_categories()
    if not cats:
        await safe_edit(update, "📭 لا توجد أقسام متاحة.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة", callback_data="main_menu")]]))
        return
    kb = [[InlineKeyboardButton(f"📂 {c['name']}", callback_data=f"brwcat_{c['id']}")] for c in cats]
    kb.append([InlineKeyboardButton("🔙 الرئيسية", callback_data="main_menu")])
    await safe_edit(update, "🔍 <b>اختر القسم للتصفح:</b>", reply_markup=InlineKeyboardMarkup(kb))

async def show_item(update: Update, context: ContextTypes.DEFAULT_TYPE):
    items, idx = context.user_data.get("items", []), context.user_data.get("idx", 0)
    if not items or idx >= len(items):
        await safe_edit(update, "📭 لا توجد سلع نشطة حالياً في هذا القسم.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 الأقسام", callback_data="browse_cats")]]))
        return
    item = items[idx]
    deal = f"💵 السعر: {item['price']}" if item['dealType'] == 'sell' else f"🔄 للمقايضة بـ: {item['exchangeFor']}"
    text = (f"{pe('package')} <b>{esc(item['title'])}</b>\n\n📝 {esc(item['description'])}\n{deal}\n"
            f"📍 {esc(item['area'])}\n👤 {esc(item['userFullName'])}\n🔢 #{item['id']}\n\n📄 ({idx+1}/{len(items)})")
    
    nav = []
    if idx > 0: nav.append(InlineKeyboardButton("⬅️ السابق", callback_data="nav_prev"))
    if idx < len(items) - 1: nav.append(InlineKeyboardButton("التالي ➡️", callback_data="nav_next"))
    
    kb = [nav] if nav else []
    
    # إضافة زر التواصل مع البائع
    seller_id = item.get('telegramUserId')
    username = item.get('username')
    if username:
        kb.append([InlineKeyboardButton("💬 تواصل مع البائع", url=f"https://t.me/{username}")])
    elif seller_id:
        kb.append([InlineKeyboardButton("💬 تواصل مع البائع", url=f"tg://user?id={seller_id}")])
        
    kb.append([InlineKeyboardButton("🚨 إبلاغ عن الإعلان", callback_data=f"rep_{item['id']}")])
    kb.append([InlineKeyboardButton("🔙 الأقسام", callback_data="browse_cats")])
    
    query = update.callback_query
    chat_id = update.effective_chat.id
    
    if item.get("photoFileId"):
        try:
            if query and query.message:
                await query.message.delete()
        except TelegramError:
            pass
        try:
            await context.bot.send_photo(chat_id=chat_id, photo=item["photoFileId"], caption=text, parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(kb))
        except Exception as e:
            logger.error(f"Error sending photo item: {e}")
            await context.bot.send_message(chat_id=chat_id, text=text, parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(kb))
    else:
        await safe_edit(update, text, reply_markup=InlineKeyboardMarkup(kb))

async def cb_browse_cat_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cid = int(update.callback_query.data.split("_")[-1])
    items, _ = db_query("SELECT * FROM listings WHERE categoryId = ? AND status = 'active' ORDER BY id DESC", (cid,))
    if not items:
        await cb_ack(update, "📭 لا توجد سلع نشطة في هذا القسم حالياً.", alert=True)
        return
    await cb_ack(update)
    context.user_data["items"], context.user_data["idx"] = items, 0
    await show_item(update, context)

async def cb_nav(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    action, idx, items = update.callback_query.data, context.user_data.get("idx", 0), context.user_data.get("items", [])
    if action == "nav_next" and idx < len(items)-1: context.user_data["idx"] = idx + 1
    elif action == "nav_prev" and idx > 0: context.user_data["idx"] = idx - 1
    await show_item(update, context)

# ---------------------------------------------------------------------------
# إعلاناتي
# ---------------------------------------------------------------------------
async def cb_my_listings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = str(update.effective_user.id)
    items, _ = db_query("SELECT * FROM listings WHERE telegramUserId = ? AND status = 'active' ORDER BY id DESC", (uid,))
    if not items:
        await cb_ack(update, "📭 ليس لديك أي إعلانات نشطة حالياً.", alert=True)
        return
    await cb_ack(update)
    context.user_data["items"] = items
    context.user_data["idx"] = 0
    await show_my_item(update, context)

async def show_my_item(update: Update, context: ContextTypes.DEFAULT_TYPE):
    items, idx = context.user_data.get("items", []), context.user_data.get("idx", 0)
    if not items or idx >= len(items):
        await safe_edit(update, "📭 ليس لديك أي إعلانات نشطة.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 الرئيسية", callback_data="main_menu")]]))
        return
    item = items[idx]
    deal = f"💵 السعر: {item['price']}" if item['dealType'] == 'sell' else f"🔄 للمقايضة بـ: {item['exchangeFor']}"
    text = f"👤 <b>إعلانك رقم #{item['id']}</b>\n\n📌 <b>{esc(item['title'])}</b>\n📝 {esc(item['description'])}\n{deal}\n📍 {esc(item['area'])}\n\n📄 ({idx+1}/{len(items)})"
    nav = []
    if idx > 0: nav.append(InlineKeyboardButton("⬅️ السابق", callback_data="mynav_prev"))
    if idx < len(items) - 1: nav.append(InlineKeyboardButton("التالي ➡️", callback_data="mynav_next"))
    kb = [nav] if nav else []
    kb.append([InlineKeyboardButton("🗑️ حذف هذا الإعلان", callback_data=f"delmine_{item['id']}")])
    kb.append([InlineKeyboardButton("🔙 الرئيسية", callback_data="main_menu")])
    
    query = update.callback_query
    chat_id = update.effective_chat.id
    
    if item.get("photoFileId"):
        try:
            if query and query.message:
                await query.message.delete()
        except TelegramError:
            pass
        try:
            await context.bot.send_photo(chat_id=chat_id, photo=item["photoFileId"], caption=text, parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(kb))
        except Exception:
            await context.bot.send_message(chat_id=chat_id, text=text, parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(kb))
    else:
        await safe_edit(update, text, reply_markup=InlineKeyboardMarkup(kb))

async def cb_mynav(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    action, idx, items = update.callback_query.data, context.user_data.get("idx", 0), context.user_data.get("items", [])
    if action == "mynav_next" and idx < len(items)-1: context.user_data["idx"] = idx + 1
    elif action == "mynav_prev" and idx > 0: context.user_data["idx"] = idx - 1
    await show_my_item(update, context)

async def cb_del_mine(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lid = update.callback_query.data.split("_")[-1]
    db_query("UPDATE listings SET status = 'deleted' WHERE id = ?", (lid,), commit=True)
    await cb_ack(update, "✅ تم حذف الإعلان بنجاح.", alert=True)
    await cb_my_listings(update, context)

# ---------------------------------------------------------------------------
# نشر سلعة جديدة (مع دعم تخطي الصورة)
# ---------------------------------------------------------------------------
async def post_entry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cats = get_cached_categories()
    if not cats:
        await cb_ack(update, "❌ لا توجد أقسام متاحة للنشر.", alert=True)
        return ConversationHandler.END
    await cb_ack(update)
    kb = [[InlineKeyboardButton(c['name'], callback_data=f"pcat_{c['id']}")] for c in cats]
    kb.append([InlineKeyboardButton("❌ إلغاء", callback_data="main_menu")])
    await safe_edit(update, "📂 <b>اختر القسم المناسب لسلعتك:</b>", reply_markup=InlineKeyboardMarkup(kb))
    return POST_CATEGORY

async def post_cat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    context.user_data["p"] = {"categoryId": int(update.callback_query.data.split("_")[-1])}
    kb = [[InlineKeyboardButton(a, callback_data=f"parea_{a}")] for a in AREAS]
    await safe_edit(update, "📍 <b>اختر منطقتك الجغرافية:</b>", reply_markup=InlineKeyboardMarkup(kb))
    return POST_AREA

async def post_area(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    context.user_data["p"]["area"] = update.callback_query.data.replace("parea_", "")
    await safe_edit(update, "📌 <b>اكتب عنواناً مختصراً لسلعتك:</b>")
    return POST_TITLE

async def post_title(update: Update, context: ContextTypes.DEFAULT_TYPE):
    title = (update.message.text or "").strip()
    if not title:
        await update.message.reply_text("⚠️ العنوان مطلوب، أعد المحاولة:")
        return POST_TITLE
    context.user_data["p"]["title"] = title
    await update.message.reply_text("📝 <b>اكتب وصفاً تفصيلياً لحالة السلعة ومواصفاتها:</b>", parse_mode=ParseMode.HTML)
    return POST_DESC

async def post_desc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    desc = (update.message.text or "").strip()
    if not desc:
        await update.message.reply_text("⚠️ الوصف مطلوب، أعد المحاولة:")
        return POST_DESC
    context.user_data["p"]["description"] = desc
    kb = [[InlineKeyboardButton("🔄 مقايضة", callback_data="dtype_barter"), InlineKeyboardButton("💵 بيع بفلوس", callback_data="dtype_sell")]]
    await update.message.reply_text("❓ <b>كيف تود إتمام هذه الصفقة؟</b>", reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.HTML)
    return POST_TYPE

async def post_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    dt = update.callback_query.data.replace("dtype_", "")
    context.user_data["p"]["dealType"] = dt
    prompt = "💵 اكتب السعر المطلوب (مثال: 50 شيكل):" if dt == "sell" else "🔄 ماذا تطلب للمقايضة؟"
    await safe_edit(update, prompt)
    return POST_PRICE_OR_EXCHANGE

async def post_val(update: Update, context: ContextTypes.DEFAULT_TYPE):
    val = (update.message.text or "").strip()
    if not val:
        await update.message.reply_text("⚠️ هذا الحقل مطلوب، أعد المحاولة:")
        return POST_PRICE_OR_EXCHANGE
    p = context.user_data["p"]
    if p["dealType"] == "sell": p["price"], p["exchangeFor"] = val, "بيع نقدي"
    else: p["price"], p["exchangeFor"] = "مقايضة", val
    
    kb = [[InlineKeyboardButton("⏩ تخطي إضافة الصورة", callback_data="skipphoto")]]
    await update.message.reply_text("🖼️ <b>أرسل صورة للسلعة، أو اضغط على زر التخطي أدناه إذا لم تكن ترغب بذلك:</b>", parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(kb))
    return POST_PHOTO

async def post_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message and update.message.photo:
        fid = update.message.photo[-1].file_id
        context.user_data["p"]["photoFileId"] = fid
    else:
        context.user_data["p"]["photoFileId"] = None
        
    p = context.user_data["p"]
    kb = [[InlineKeyboardButton("✅ تأكيد ونشر الإعلان", callback_data="pconf"), InlineKeyboardButton("❌ إلغاء", callback_data="main_menu")]]
    
    deal = f"💵 السعر: {p['price']}" if p['dealType'] == 'sell' else f"🔄 للمقايضة بـ: {p['exchangeFor']}"
    preview_text = f"✅ <b>معاينة الإعلان قبل النشر:</b>\n\n📌 <b>{esc(p['title'])}</b>\n📝 {esc(p['description'])}\n{deal}\n📍 {esc(p['area'])}"
    
    if p.get("photoFileId"):
        await update.message.reply_photo(photo=p["photoFileId"], caption=preview_text, parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(kb))
    else:
        await update.message.reply_text(preview_text, parse_mode=ParseMode.HTML, reply_markup=InlineKeyboardMarkup(kb))
    return POST_CONFIRM

async def post_photo_skip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    context.user_data["p"]["photoFileId"] = None
    p = context.user_data["p"]
    kb = [[InlineKeyboardButton("✅ تأكيد ونشر الإعلان", callback_data="pconf"), InlineKeyboardButton("❌ إلغاء", callback_data="main_menu")]]
    
    deal = f"💵 السعر: {p['price']}" if p['dealType'] == 'sell' else f"🔄 للمقايضة بـ: {p['exchangeFor']}"
    preview_text = f"✅ <b>معاينة الإعلان قبل النشر (بدون صورة):</b>\n\n📌 <b>{esc(p['title'])}</b>\n📝 {esc(p['description'])}\n{deal}\n📍 {esc(p['area'])}"
    
    await safe_edit(update, preview_text, reply_markup=InlineKeyboardMarkup(kb))
    return POST_CONFIRM

async def post_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    p, u = context.user_data.get("p"), update.effective_user
    if not p: return ConversationHandler.END
    
    _, lid = db_query("""
        INSERT INTO listings (categoryId, telegramUserId, userFullName, username, title, description, exchangeFor, dealType, price, area, photoFileId, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active')
    """, (p["categoryId"], str(u.id), u.full_name, u.username, p["title"], p["description"], p["exchangeFor"], p["dealType"], p["price"], p["area"], p["photoFileId"]), commit=True)
    
    if lid:
        await cb_ack(update, "✅ تم نشر إعلانك بنجاح!", alert=True)
        if ARCHIVE_CHANNEL_ID:
            try:
                deal_text = f"💵 السعر: {p['price']}" if p['dealType'] == 'sell' else f"🔄 للمقايضة بـ: {p['exchangeFor']}"
                cap = (f"{pe('package')} <b>إعلان جديد في سوق غزة</b>\n\n"
                       f"📌 <b>{esc(p['title'])}</b>\n"
                       f"📝 {esc(p['description'])}\n"
                       f"{deal_text}\n"
                       f"📍 المنطقة: {esc(p['area'])}\n"
                       f"👤 المعلن: {esc(u.full_name)}\n\n"
                       f"#{lid} #سوق_غزة")
                if p.get("photoFileId"):
                    await context.bot.send_photo(chat_id=ARCHIVE_CHANNEL_ID, photo=p["photoFileId"], caption=cap, parse_mode=ParseMode.HTML)
                else:
                    await context.bot.send_message(chat_id=ARCHIVE_CHANNEL_ID, text=cap, parse_mode=ParseMode.HTML)
            except Exception as e:
                logger.error(f"Archive error: {e}")
                
    await start_command(update, context)
    return ConversationHandler.END

# ---------------------------------------------------------------------------
# لوحة الإدارة والبلاغات
# ---------------------------------------------------------------------------
async def is_admin(uid):
    if uid == DEVELOPER_ID: return True
    res, _ = db_query("SELECT role FROM telegramUsers WHERE telegramUserId = ?", (uid,), fetch="one")
    return bool(res and res["role"] in ("admin", "developer"))

async def cb_admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    if not await is_admin(str(update.effective_user.id)):
        await cb_ack(update, "⚠️ غير مسموح بالدخول.", alert=True); return
    kb = [
        [InlineKeyboardButton("📊 إحصائيات السوق", callback_data="astats"), InlineKeyboardButton("🚨 البلاغات الواردة", callback_data="areps")],
        [InlineKeyboardButton("📂 إدارة الأقسام", callback_data="acats"), InlineKeyboardButton("📢 إرسال بث", callback_data="abroad")],
        [InlineKeyboardButton("🕒 مدة حذف الإعلانات", callback_data="aexpiry")],
        [InlineKeyboardButton("🔙 الرئيسية", callback_data="main_menu")]
    ]
    await safe_edit(update, "⚙️ <b>لوحة تحكم المشرفين:</b>", reply_markup=InlineKeyboardMarkup(kb))

async def cb_admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    u, _ = db_query("SELECT COUNT(*) AS c FROM telegramUsers", fetch="one")
    l, _ = db_query("SELECT COUNT(*) AS c FROM listings WHERE status='active'", fetch="one")
    r, _ = db_query("SELECT COUNT(*) AS c FROM reports WHERE status='pending'", fetch="one")
    txt = f"📊 <b>إحصائيات السوق:</b>\n\n👥 إجمالي المستخدمين: {u['c'] if u else 0}\n📦 الإعلانات النشطة: {l['c'] if l else 0}\n🚨 البلاغات المعلقة: {r['c'] if r else 0}"
    await safe_edit(update, txt, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة", callback_data="admin_panel")]]))

async def cb_admin_cats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    cats, _ = db_query("SELECT * FROM categories ORDER BY id DESC")
    txt = "📂 <b>إدارة الأقسام:</b>\n\n"
    kb = []
    if cats:
        for c in cats:
            s = "✅" if c["isActive"] else "❌"
            txt += f"• {c['name']} - {s}\n"
            kb.append([InlineKeyboardButton(f"{s} {c['name']}", callback_data=f"actog_{c['id']}"), InlineKeyboardButton("🗑️ حذف", callback_data=f"acdel_{c['id']}")])
    kb.append([InlineKeyboardButton("➕ إضافة قسم جديد", callback_data="acadd")])
    kb.append([InlineKeyboardButton("🔙 عودة", callback_data="admin_panel")])
    await safe_edit(update, txt, reply_markup=InlineKeyboardMarkup(kb))

async def cb_actog(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    cid = update.callback_query.data.split("_")[-1]
    db_query("UPDATE categories SET isActive = 1 - isActive WHERE id = ?", (cid,), commit=True)
    invalidate_cache(); await cb_admin_cats(update, context)

async def cb_acdel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    cid = update.callback_query.data.split("_")[-1]
    db_query("DELETE FROM categories WHERE id = ?", (cid,), commit=True)
    invalidate_cache(); await cb_admin_cats(update, context)

async def cb_acadd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    await safe_edit(update, "📂 اكتب اسم القسم الجديد:")
    return ADMIN_CAT_NAME

async def admin_cat_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = (update.message.text or "").strip()
    if name:
        db_query("INSERT INTO categories (name, slug, isActive) VALUES (?, ?, 1)", (name, name.lower()), commit=True)
        invalidate_cache()
        await update.message.reply_text(f"✅ تم إضافة القسم '{name}' بنجاح!")
    await start_command(update, context)
    return ConversationHandler.END

async def cb_aexpiry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    res, _ = db_query("SELECT value FROM botSettings WHERE `key` = 'expiry_days'", fetch="one")
    await safe_edit(update, f"🕒 المدة الحالية لحذف الإعلانات تلقائياً: {res['value'] if res else 7} يوم.\n\nأرسل عدد الأيام الجديد:")
    return ADMIN_EXPIRY_VAL

async def admin_expiry_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    val = (update.message.text or "").strip()
    if val.isdigit():
        db_query("UPDATE botSettings SET value = ? WHERE `key` = 'expiry_days'", (val,), commit=True)
        await update.message.reply_text(f"✅ تم تحديث مدة الحذف التلقائي إلى {val} يوم.")
    await start_command(update, context)
    return ConversationHandler.END

# الإذاعة
async def cb_abroad(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    await safe_edit(update, "📢 اكتب نص الإذاعة الموجه لجميع المستخدمين:")
    return BROADCAST_MSG

async def abroad_msg(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["btxt"] = update.message.text
    kb = [[InlineKeyboardButton("✅ تأكيد الإرسال", callback_data="bconf"), InlineKeyboardButton("❌ إلغاء", callback_data="admin_panel")]]
    await update.message.reply_text(f"📢 <b>معاينة الإذاعة:</b>\n\n{esc(update.message.text)}\n\nهل تريد الإرسال؟", reply_markup=InlineKeyboardMarkup(kb), parse_mode=ParseMode.HTML)
    return BROADCAST_CONFIRM

async def abroad_conf(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update, "🚀 جاري الإرسال...", alert=True)
    txt = context.user_data.get("btxt")
    if not txt: return ConversationHandler.END
    users, _ = db_query("SELECT telegramUserId FROM telegramUsers")
    s, f = 0, 0
    if users:
        for u in users:
            try:
                await context.bot.send_message(chat_id=u["telegramUserId"], text=f"📢 {txt}")
                s += 1
            except: f += 1
            await asyncio.sleep(0.04)
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"✅ اكتمل البث:\n- نجح: {s}\n- فشل: {f}")
    await start_command(update, context)
    return ConversationHandler.END

# البلاغات
async def cb_rep_entry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    context.user_data["rid"] = update.callback_query.data.split("_")[-1]
    await safe_edit(update, "🚨 اكتب سبب الإبلاغ عن هذا الإعلان:")
    return REPORT_REASON

async def rep_reason(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lid, rsn, u = context.user_data.get("rid"), update.message.text, update.effective_user
    db_query("INSERT INTO reports (listingId, reporterId, reason) VALUES (?, ?, ?)", (lid, str(u.id), rsn), commit=True)
    await update.message.reply_text("✅ تم إرسال البلاغ للإدارة بنجاح.")
    
    kb = [[InlineKeyboardButton("👁️ معاينة السلعة", callback_data=f"aview_{lid}"), InlineKeyboardButton("🗑️ حذف السلعة", callback_data=f"adel_{lid}")]]
    try:
        await context.bot.send_message(chat_id=DEVELOPER_ID, text=f"🚨 بلاغ جديد على الإعلان #{lid}\nالسبب: {esc(rsn)}", reply_markup=InlineKeyboardMarkup(kb))
    except:
        pass
    await start_command(update, context)
    return ConversationHandler.END

async def cb_areps(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    reps, _ = db_query("SELECT r.*, l.title FROM reports r LEFT JOIN listings l ON r.listingId = l.id WHERE r.status = 'pending' ORDER BY r.id DESC LIMIT 10")
    if not reps:
        await safe_edit(update, "📭 لا توجد بلاغات معلقة حالياً.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة", callback_data="admin_panel")]]))
        return
    txt = "🚨 <b>البلاغات المعلقة الأخيرة:</b>\n\n"
    kb = []
    for r in reps:
        txt += f"• بلاغ #{r['id']} على الإعلان ({esc(r.get('title') or 'محذوف')})\n  السبب: {esc(r['reason'])}\n"
        kb.append([InlineKeyboardButton(f"🗑️ حذف الإعلان #{r['listingId']}", callback_data=f"adel_{r['listingId']}")])
    kb.append([InlineKeyboardButton("🔙 عودة", callback_data="admin_panel")])
    await safe_edit(update, txt, reply_markup=InlineKeyboardMarkup(kb))

async def cb_aview(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    lid = update.callback_query.data.split("_")[-1]
    item, _ = db_query("SELECT * FROM listings WHERE id = ?", (lid,), fetch="one")
    if not item: 
        await cb_ack(update, "❌ الإعلان غير موجود أو محذوف.", alert=True)
        return
    txt = f"👁️ معاينة الإعلان #{lid}\n\n📌 {esc(item['title'])}\n👤 صاحب الإعلان: <code>{item['telegramUserId']}</code>"
    kb = [[InlineKeyboardButton("🗑️ حذف السلعة", callback_data=f"adel_{lid}"), InlineKeyboardButton("🚫 حظر صاحب السلعة", callback_data=f"aban_{item['telegramUserId']}")]]
    kb.append([InlineKeyboardButton("🔙 عودة", callback_data="admin_panel")])
    await safe_edit(update, txt, reply_markup=InlineKeyboardMarkup(kb))

async def cb_adel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lid = update.callback_query.data.split("_")[-1]
    db_query("UPDATE listings SET status = 'deleted' WHERE id = ?", (lid,), commit=True)
    await cb_ack(update, "✅ تم حذف الإعلان بنجاح.", alert=True)
    await cb_admin_panel(update, context)

async def cb_aban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.callback_query.data.split("_")[-1]
    db_query("UPDATE telegramUsers SET isBanned = 1 WHERE telegramUserId = ?", (uid,), commit=True)
    await cb_ack(update, "🚫 تم حظر المستخدم بنجاح.", alert=True)

# ---------------------------------------------------------------------------
# تشغيل البوت
# ---------------------------------------------------------------------------
def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start_command))
    
    # حوار النشر مع دعم تخطي الصورة
    app.add_handler(ConversationHandler(
        entry_points=[CallbackQueryHandler(post_entry, pattern="^start_post$")],
        states={
            POST_CATEGORY: [CallbackQueryHandler(post_cat, pattern="^pcat_")],
            POST_AREA: [CallbackQueryHandler(post_area, pattern="^parea_")],
            POST_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, post_title)],
            POST_DESC: [MessageHandler(filters.TEXT & ~filters.COMMAND, post_desc)],
            POST_TYPE: [CallbackQueryHandler(post_type, pattern="^dtype_")],
            POST_PRICE_OR_EXCHANGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, post_val)],
            POST_PHOTO: [
                MessageHandler(filters.PHOTO, post_photo),
                CallbackQueryHandler(post_photo_skip, pattern="^skipphoto$")
            ],
            POST_CONFIRM: [CallbackQueryHandler(post_confirm, pattern="^pconf$")],
        },
        fallbacks=[CallbackQueryHandler(start_command, pattern="^main_menu$")],
        name="post_conv"
    ))
    
    app.add_handler(ConversationHandler(
        entry_points=[CallbackQueryHandler(cb_abroad, pattern="^abroad$"), CallbackQueryHandler(cb_acadd, pattern="^acadd$"), CallbackQueryHandler(cb_aexpiry, pattern="^aexpiry$")],
        states={
            BROADCAST_MSG: [MessageHandler(filters.TEXT & ~filters.COMMAND, abroad_msg)],
            BROADCAST_CONFIRM: [CallbackQueryHandler(abroad_conf, pattern="^bconf$")],
            ADMIN_CAT_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_cat_save)],
            ADMIN_EXPIRY_VAL: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_expiry_save)],
        },
        fallbacks=[CallbackQueryHandler(cb_admin_panel, pattern="^admin_panel$")],
        name="admin_conv"
    ))

    app.add_handler(ConversationHandler(
        entry_points=[CallbackQueryHandler(cb_rep_entry, pattern="^rep_")],
        states={REPORT_REASON: [MessageHandler(filters.TEXT & ~filters.COMMAND, rep_reason)]},
        fallbacks=[CallbackQueryHandler(start_command, pattern="^main_menu$")],
        name="rep_conv"
    ))

    app.add_handler(CallbackQueryHandler(start_command, pattern="^main_menu$"))
    app.add_handler(CallbackQueryHandler(cb_browse_cats, pattern="^browse_cats$"))
    app.add_handler(CallbackQueryHandler(cb_browse_cat_selected, pattern="^brwcat_"))
    app.add_handler(CallbackQueryHandler(cb_nav, pattern="^nav_"))
    app.add_handler(CallbackQueryHandler(cb_mynav, pattern="^mynav_"))
    app.add_handler(CallbackQueryHandler(cb_my_listings, pattern="^my_listings$"))
    app.add_handler(CallbackQueryHandler(cb_del_mine, pattern="^delmine_"))
    app.add_handler(CallbackQueryHandler(cb_admin_panel, pattern="^admin_panel$"))
    app.add_handler(CallbackQueryHandler(cb_admin_stats, pattern="^astats$"))
    app.add_handler(CallbackQueryHandler(cb_admin_cats, pattern="^acats$"))
    app.add_handler(CallbackQueryHandler(cb_actog, pattern="^actog_"))
    app.add_handler(CallbackQueryHandler(cb_acdel, pattern="^acdel_"))
    app.add_handler(CallbackQueryHandler(cb_areps, pattern="^areps$"))
    app.add_handler(CallbackQueryHandler(cb_aview, pattern="^aview_"))
    app.add_handler(CallbackQueryHandler(cb_adel, pattern="^adel_"))
    app.add_handler(CallbackQueryHandler(cb_aban, pattern="^aban_"))

    asyncio.get_event_loop().create_task(auto_delete_task(app))
    logger.info("Barter Hub Gaza Local DB Edition (v5.3 Fully Fixed) is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
