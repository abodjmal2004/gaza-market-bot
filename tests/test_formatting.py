"""Tests for escaping, premium emoji and caption builders."""
from gaza_market_bot.formatting import (
    PREMIUM_EMOJI,
    archive_caption,
    esc,
    format_deal,
    listing_caption,
    own_listing_caption,
    parse_id,
    pe,
    preview_caption,
)

LISTING = {
    "id": 7,
    "title": "زيت <زيتون>",
    "description": "علبة & جديدة",
    "dealType": "sell",
    "price": "50 شيكل",
    "exchangeFor": "بيع نقدي",
    "area": "غزة",
    "userFullName": "أحمد",
}


def test_esc_escapes_html_but_keeps_quotes():
    assert esc("<b>&'\"") == "&lt;b&gt;&amp;'\""
    assert esc(None) == ""


def test_pe_returns_tg_emoji_for_known_keys_and_fallback_for_unknown():
    tag = pe("package")
    assert tag.startswith('<tg-emoji emoji-id="')
    assert tag.endswith("📦</tg-emoji>")
    assert pe("nope") == ""
    assert pe("duck").count(PREMIUM_EMOJI["duck"][0]) == 1


def test_format_deal_handles_both_deal_types():
    assert format_deal("sell", "30", "بيع نقدي") == "💵 السعر: 30"
    assert format_deal("barter", "مقايضة", "أرز") == "🔄 للمقايضة بـ: أرز"


def test_parse_id_extracts_trailing_number():
    assert parse_id("brwcat_12") == "12"
    assert parse_id("rep_5", prefix="rep_") == "5"
    assert parse_id("aview_9") == "9"
    assert parse_id(None) == ""


def test_listing_caption_escapes_and_numbers_items():
    text = listing_caption(LISTING, 0, 3)
    assert "زيت &lt;زيتون&gt;" in text
    assert "علبة &amp; جديدة" in text
    assert "💵 السعر: 50 شيكل" in text
    assert "#7" in text
    assert "(1/3)" in text


def test_own_listing_caption_uses_owner_wording():
    text = own_listing_caption(LISTING, 1, 2)
    assert "إعلانك رقم #7" in text
    assert "(2/2)" in text


def test_preview_caption_mentions_skipped_photo():
    draft = dict(LISTING, dealType="barter", exchangeFor="سكر")
    assert "(بدون صورة)" not in preview_caption(draft)
    assert "(بدون صورة)" in preview_caption(draft, without_photo=True)
    assert "للمقايضة بـ: سكر" in preview_caption(draft)


def test_archive_caption_contains_hashtag_and_author():
    caption = archive_caption(LISTING, 7, "أحمد")
    assert "#7 #سوق_غزة" in caption
    assert "المعلن: أحمد" in caption
