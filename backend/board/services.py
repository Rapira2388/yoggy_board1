import hashlib
import html
import io
import json
import random
import urllib.request

from django.conf import settings
from django.core import signing
from django.core.files.base import ContentFile
from PIL import Image, ImageOps

Image.MAX_IMAGE_PIXELS = 25_000_000

PALETTE = (
    ("#9C523B", "охра"),
    ("#4E6B66", "сланец"),
    ("#7A6848", "бронза"),
    ("#5C5675", "индиго"),
    ("#6E7B52", "мох"),
    ("#8C4F5E", "киноварь"),
    ("#4B647A", "река"),
    ("#7D6354", "глина"),
)


def make_thread_identity(scope_key: str, client_ip: str) -> tuple[str, str]:
    """Цветная точка и номер атман·XX только внутри одного треда или книги."""
    salt = getattr(settings, "ANON_SALT", settings.SECRET_KEY)
    digest = hashlib.sha256(f"{salt}:{scope_key}:{client_ip}".encode("utf-8")).digest()
    color, _ = PALETTE[digest[0] % len(PALETTE)]
    num = int.from_bytes(digest[1:3], "big") % 100
    return f"атман·{num:02d}", color


def make_captcha() -> dict:
    a = random.randint(2, 9)
    b = random.randint(1, 9)
    token = signing.dumps({"sum": a + b}, salt="trika-captcha")
    return {"question": f"{a} + {b} = ?", "token": token}


def check_captcha(token: str, answer: str) -> bool:
    if not token or not str(answer).strip():
        return False
    try:
        data = signing.loads(token, salt="trika-captcha", max_age=900)
        return int(str(answer).strip()) == int(data["sum"])
    except (signing.BadSignature, signing.SignatureExpired, ValueError, KeyError):
        return False


def process_upload_image(uploaded_file) -> tuple[ContentFile, ContentFile]:
    """Пересохраняет картинку в WebP (стирает EXIF/GPS) и делает лёгкое превью."""
    with Image.open(uploaded_file) as raw:
        img = ImageOps.exif_transpose(raw)
        if img.mode != "RGB":
            img = img.convert("RGB")

        img.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
        full_buf = io.BytesIO()
        img.save(full_buf, format="WEBP", quality=84, method=4)

        img.thumbnail((420, 420), Image.Resampling.LANCZOS)
        thumb_buf = io.BytesIO()
        img.save(thumb_buf, format="WEBP", quality=78, method=4)

    return (
        ContentFile(full_buf.getvalue(), name="image.webp"),
        ContentFile(thumb_buf.getvalue(), name="thumb.webp"),
    )


def notify_telegram_group(text_html: str) -> None:
    """Короткое уведомление в группу Telegram (тихо игнорирует сбой сети)."""
    token = getattr(settings, "TG_NOTIFY_TOKEN", "")
    chat_id = getattr(settings, "TG_NOTIFY_CHAT_ID", "")
    thread_id = getattr(settings, "TG_NOTIFY_TOPIC_ID", None)
    if not token or not chat_id:
        return

    payload: dict = {
        "chat_id": chat_id,
        "text": text_html,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    if thread_id:
        payload["message_thread_id"] = int(thread_id)

    req = urllib.request.Request(
        f"https://telegram.org{token}/sendMessage",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=4):
            pass
    except Exception:
        pass


def format_new_post_notice(
    board_slug: str, thread_id: int, post_id: int, preview: str
) -> str:
    snippet = preview.strip().replace("\n", " ")
    if len(snippet) > 140:
        snippet = snippet[:140].rstrip() + "…"
    return (
        f"<b>/{html.escape(board_slug)}/</b> · тред #{thread_id} · пост #{post_id}\n"
        f"{html.escape(snippet)}"
    )
