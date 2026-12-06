"""Pure text helpers: HTML escaping, premium emoji and listing captions.

Everything here is synchronous and free of Telegram objects, which makes it
easy to test.
"""
from __future__ import annotations

import html
from typing import Any, Mapping, Optional

#: Telegram custom-emoji ids mapped to their plain fallback characters.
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


def esc(text: Any) -> str:
    """Escape user/Moodle supplied text for ``parse_mode=HTML``."""
    return html.escape(str(text or ""), quote=False)


def pe(key: str) -> str:
    """Return a ``<tg-emoji>`` tag for ``key``, or the plain emoji fallback."""
    emoji_id, fallback = PREMIUM_EMOJI.get(key, ("", ""))
    if not emoji_id:
        return fallback
    return f'<tg-emoji emoji-id="{emoji_id}">{fallback}</tg-emoji>'


def format_deal(deal_type: Optional[str], price: Optional[str], exchange_for: Optional[str]) -> str:
    """Human readable deal line for a listing."""
    if deal_type == "sell":
        return f"💵 السعر: {price}"
    return f"🔄 للمقايضة بـ: {exchange_for}"


def parse_id(data: Optional[str], prefix: str = "") -> str:
    """Extract the numeric id from callback data such as ``brwcat_12``."""
    data = data or ""
    if prefix and data.startswith(prefix):
        data = data[len(prefix):]
    return data.rsplit("_", 1)[-1]


def listing_caption(item: Mapping[str, Any], index: int, total: int) -> str:
    """Caption shown while browsing another user's listing."""
    deal = format_deal(item["dealType"], item.get("price"), item.get("exchangeFor"))
    return (
        f"{pe('package')} <b>{esc(item['title'])}</b>\n\n"
        f"📝 {esc(item['description'])}\n{deal}\n"
        f"📍 {esc(item['area'])}\n👤 {esc(item['userFullName'])}\n🔢 #{item['id']}\n\n"
        f"📄 ({index + 1}/{total})"
    )


def own_listing_caption(item: Mapping[str, Any], index: int, total: int) -> str:
    """Caption shown in the "my listings" section."""
    deal = format_deal(item["dealType"], item.get("price"), item.get("exchangeFor"))
    return (
        f"👤 <b>إعلانك رقم #{item['id']}</b>\n\n"
        f"📌 <b>{esc(item['title'])}</b>\n📝 {esc(item['description'])}\n{deal}\n"
        f"📍 {esc(item['area'])}\n\n📄 ({index + 1}/{total})"
    )


def preview_caption(draft: Mapping[str, Any], without_photo: bool = False) -> str:
    """Preview shown before a new listing is published."""
    deal = format_deal(draft["dealType"], draft.get("price"), draft.get("exchangeFor"))
    suffix = " (بدون صورة)" if without_photo else ""
    return (
        f"✅ <b>معاينة الإعلان قبل النشر{suffix}:</b>\n\n"
        f"📌 <b>{esc(draft['title'])}</b>\n📝 {esc(draft['description'])}\n{deal}\n"
        f"📍 {esc(draft['area'])}"
    )


def archive_caption(draft: Mapping[str, Any], listing_id: Any, author: Optional[str]) -> str:
    """Caption used when mirroring a new listing into the archive channel."""
    deal = format_deal(draft["dealType"], draft.get("price"), draft.get("exchangeFor"))
    return (
        f"{pe('package')} <b>إعلان جديد في سوق غزة</b>\n\n"
        f"📌 <b>{esc(draft['title'])}</b>\n"
        f"📝 {esc(draft['description'])}\n"
        f"{deal}\n"
        f"📍 المنطقة: {esc(draft['area'])}\n"
        f"👤 المعلن: {esc(author)}\n\n"
        f"#{listing_id} #سوق_غزة"
    )
