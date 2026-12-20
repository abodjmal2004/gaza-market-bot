"""Gaza Market Bot - Telegram handlers, keyboards and application wiring.

The bot is a small marketplace: users publish listings for barter or for sale,
browse categories, report abusive listings, and administrators moderate
everything from inside Telegram.
"""
from __future__ import annotations

import asyncio
import logging
import time
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from . import db
from .config import settings
from .formatting import (
    archive_caption,
    esc,
    listing_caption,
    own_listing_caption,
    parse_id,
    pe,
    preview_caption,
)

logger = logging.getLogger(__name__)

BOT_TOKEN = settings.bot_token
DEVELOPER_ID = settings.developer_id
ARCHIVE_CHANNEL_ID = settings.archive_channel_id
# ---------------------------------------------------------------------------
# الكاش
# ---------------------------------------------------------------------------
MEMORY_CACHE = {"categories": {"data": None, "time": 0}}
CACHE_TTL = 30
PAGE_SIZE = 5  # listings per page

def invalidate_cache():
    MEMORY_CACHE["categories"]["data"] = None
    MEMORY_CACHE["categories"]["time"] = 0

def get_cached_categories():
    now = time.time()
    if MEMORY_CACHE["categories"]["data"] and (now - MEMORY_CACHE["categories"]["time"] < CACHE_TTL):
        return MEMORY_CACHE["categories"]["data"]
    cats = db.list_categories(active_only=True)
    MEMORY_CACHE["categories"]["data"] = cats
    MEMORY_CACHE["categories"]["time"] = now
    return cats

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
            days = db.get_expiry_days()
            db.expire_old_listings(days)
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
    db.upsert_user(str(u.id), u.full_name, u.username)
    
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
    text = listing_caption(item, idx, len(items))
    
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

async def show_page(update: Update, context: ContextTypes.DEFAULT_TYPE):
    browse = context.user_data.get("browse") or {"cid": None, "page": 0}
    page = browse.get("page", 0)
    items, total = db.get_active_listings_page(browse.get("cid"), page=page, page_size=PAGE_SIZE)
    pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    if total and page >= pages:
        page = pages - 1
        browse["page"] = page
        items, total = db.get_active_listings_page(browse.get("cid"), page=page, page_size=PAGE_SIZE)
    browse["total"] = total
    context.user_data["browse"] = browse
    context.user_data["items"], context.user_data["idx"] = items, 0
    lines = [f"📄 {page + 1}/{pages}"]
    kb = []
    for item in items:
        title = str(item.get("title") or "")
        lines.append(f"• <b>{esc(title)}</b> — {esc(item.get('price') or '')} 📍{esc(item.get('area') or '')}")
        kb.append([InlineKeyboardButton(title[:40] or "…", callback_data=f"browse_item:{item['id']}")])
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️", callback_data="browse_page:prev"))
    if page < pages - 1:
        nav.append(InlineKeyboardButton("➡️", callback_data="browse_page:next"))
    if nav:
        kb.append(nav)
    kb.append([InlineKeyboardButton("🔙 الأقسام", callback_data="browse_cats")])
    await safe_edit(update, "\n".join(lines), reply_markup=InlineKeyboardMarkup(kb))


async def cb_browse_page(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    browse = context.user_data.get("browse")
    if not browse:
        await query.answer()
        return
    browse["page"] = max(0, browse.get("page", 0) + (1 if query.data.endswith(":next") else -1))
    await query.answer()
    await show_page(update, context)


async def cb_browse_item(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    item_id = query.data.split(":", 1)[1]
    items = context.user_data.get("items") or []
    for idx, item in enumerate(items):
        if str(item.get("id")) == item_id:
            context.user_data["idx"] = idx
            break
    await query.answer()
    await show_item(update, context)


async def cb_browse_cat_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    cid = int(parse_id(update.callback_query.data))
    items, total = db.get_active_listings_page(cid, page=0, page_size=PAGE_SIZE)
    context.user_data["browse"] = {"cid": cid, "page": 0, "total": total}
    if not items:
        await cb_ack(update, "📭 لا توجد سلع نشطة في هذا القسم حالياً.", alert=True)
        return
    await cb_ack(update)
    context.user_data["items"], context.user_data["idx"] = items, 0
    await show_page(update, context)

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
    items = db.get_user_listings(uid)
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
    text = own_listing_caption(item, idx, len(items))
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
    lid = parse_id(update.callback_query.data)
    db.delete_listing(lid)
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
    context.user_data["p"] = {"categoryId": int(parse_id(update.callback_query.data))}
    kb = [[InlineKeyboardButton(a, callback_data=f"parea_{a}")] for a in settings.areas]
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
    
    preview_text = preview_caption(p)
    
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
    
    preview_text = preview_caption(p, without_photo=True)
    
    await safe_edit(update, preview_text, reply_markup=InlineKeyboardMarkup(kb))
    return POST_CONFIRM

async def post_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    p, u = context.user_data.get("p"), update.effective_user
    if not p: return ConversationHandler.END
    
    lid = db.add_listing(
        p["categoryId"], str(u.id), u.full_name, u.username, p["title"],
        p["description"], p["exchangeFor"], p["dealType"], p["price"],
        p["area"], p.get("photoFileId"),
    )
    
    if lid:
        await cb_ack(update, "✅ تم نشر إعلانك بنجاح!", alert=True)
        if ARCHIVE_CHANNEL_ID:
            try:
                cap = archive_caption(p, lid, u.full_name)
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
    return db.is_admin(str(uid), DEVELOPER_ID)

async def cb_admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    if not await is_admin(str(update.effective_user.id)):
        await cb_ack(update, "⚠️ غير مسموح بالدخول.", alert=True)
        return
    kb = [
        [InlineKeyboardButton("📊 إحصائيات السوق", callback_data="astats"), InlineKeyboardButton("🚨 البلاغات الواردة", callback_data="areps")],
        [InlineKeyboardButton("📂 إدارة الأقسام", callback_data="acats"), InlineKeyboardButton("📢 إرسال بث", callback_data="abroad")],
        [InlineKeyboardButton("🕒 مدة حذف الإعلانات", callback_data="aexpiry")],
        [InlineKeyboardButton("🔙 الرئيسية", callback_data="main_menu")]
    ]
    await safe_edit(update, "⚙️ <b>لوحة تحكم المشرفين:</b>", reply_markup=InlineKeyboardMarkup(kb))

async def cb_admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    stats = db.get_stats()
    txt = (f"📊 <b>إحصائيات السوق:</b>\n\n👥 إجمالي المستخدمين: {stats['users']}\n"
           f"📦 الإعلانات النشطة: {stats['listings']}\n🚨 البلاغات المعلقة: {stats['reports']}")
    await safe_edit(update, txt, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 عودة", callback_data="admin_panel")]]))

async def cb_admin_cats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    cats = db.list_categories()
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
    cid = parse_id(update.callback_query.data)
    db.toggle_category(cid)
    invalidate_cache()
    await cb_admin_cats(update, context)

async def cb_acdel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    cid = parse_id(update.callback_query.data)
    db.delete_category(cid)
    invalidate_cache()
    await cb_admin_cats(update, context)

async def cb_acadd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    await safe_edit(update, "📂 اكتب اسم القسم الجديد:")
    return ADMIN_CAT_NAME

async def admin_cat_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = (update.message.text or "").strip()
    if name:
        db.add_category(name)
        invalidate_cache()
        await update.message.reply_text(f"✅ تم إضافة القسم '{name}' بنجاح!")
    await start_command(update, context)
    return ConversationHandler.END

async def cb_aexpiry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    days = db.get_expiry_days()
    await safe_edit(update, f"🕒 المدة الحالية لحذف الإعلانات تلقائياً: {days} يوم.\n\nأرسل عدد الأيام الجديد:")
    return ADMIN_EXPIRY_VAL

async def admin_expiry_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    val = (update.message.text or "").strip()
    if val.isdigit():
        db.set_expiry_days(int(val))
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
    users = db.all_user_ids()
    s, f = 0, 0
    if users:
        for uid in users:
            try:
                await context.bot.send_message(chat_id=uid, text=f"📢 {txt}")
                s += 1
            except: f += 1
            await asyncio.sleep(0.04)
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"✅ اكتمل البث:\n- نجح: {s}\n- فشل: {f}")
    await start_command(update, context)
    return ConversationHandler.END

# البلاغات
async def cb_rep_entry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await cb_ack(update)
    context.user_data["rid"] = parse_id(update.callback_query.data)
    await safe_edit(update, "🚨 اكتب سبب الإبلاغ عن هذا الإعلان:")
    return REPORT_REASON

async def rep_reason(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lid, rsn, u = context.user_data.get("rid"), update.message.text, update.effective_user
    db.add_report(lid, str(u.id), rsn)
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
    reps = db.pending_reports(10)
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
    lid = parse_id(update.callback_query.data)
    item = db.get_listing(lid)
    if not item: 
        await cb_ack(update, "❌ الإعلان غير موجود أو محذوف.", alert=True)
        return
    txt = f"👁️ معاينة الإعلان #{lid}\n\n📌 {esc(item['title'])}\n👤 صاحب الإعلان: <code>{item['telegramUserId']}</code>"
    kb = [[InlineKeyboardButton("🗑️ حذف السلعة", callback_data=f"adel_{lid}"), InlineKeyboardButton("🚫 حظر صاحب السلعة", callback_data=f"aban_{item['telegramUserId']}")]]
    kb.append([InlineKeyboardButton("🔙 عودة", callback_data="admin_panel")])
    await safe_edit(update, txt, reply_markup=InlineKeyboardMarkup(kb))

async def cb_adel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lid = parse_id(update.callback_query.data)
    db.delete_listing(lid)
    await cb_ack(update, "✅ تم حذف الإعلان بنجاح.", alert=True)
    await cb_admin_panel(update, context)

async def cb_aban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = parse_id(update.callback_query.data)
    db.set_banned(uid)
    await cb_ack(update, "🚫 تم حظر المستخدم بنجاح.", alert=True)

# ---------------------------------------------------------------------------
# تشغيل البوت
# ---------------------------------------------------------------------------
async def post_init(application: Application) -> None:
    """Start the hourly background job that expires old listings."""
    application.create_task(auto_delete_task(application))


def main():
    """Validate configuration, prepare the database and start polling."""
    settings.validate()
    db.init_db()
    app = Application.builder().token(BOT_TOKEN).post_init(post_init).build()
    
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
    app.add_handler(CallbackQueryHandler(cb_browse_page, pattern="^browse_page:"))
    app.add_handler(CallbackQueryHandler(cb_browse_item, pattern="^browse_item:"))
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

    logger.info("Gaza Market Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
