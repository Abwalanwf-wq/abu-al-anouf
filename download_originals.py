#!/usr/bin/env python3
"""Download explicitly identified source images after editorial rights approval.

The script deliberately does not scrape arbitrary page images: that can select
logos, avatars, or unrelated archive photographs.
"""
import json
import mimetypes
import os
import pathlib
import tempfile
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
MANIFEST = ROOT / "metadata" / "sources.json"
OUT = ROOT / "assets" / "images" / "originals"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; AbuAlAnoufMedia/1.0)"}
MAX_BYTES = 20 * 1024 * 1024


def download(item):
    if item.get("approved_for_republication") is not True:
        return "معلّق: لم تُعتمد حقوق إعادة النشر"
    url = (item.get("image_url") or "").strip()
    filename = pathlib.Path(item.get("filename", "")).name
    if not url.startswith(("https://", "http://")) or not filename:
        return "معلّق: رابط الصورة أو اسم الملف غير صالح"

    request = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            content_type = response.headers.get("Content-Type", "").split(";", 1)[0].lower()
            if not content_type.startswith("image/"):
                return f"تجاوز: نوع المحتوى ليس صورة ({content_type or 'غير معروف'})"
            data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            return "تجاوز: حجم الصورة أكبر من 20 ميغابايت"
        if len(data) < 1024:
            return "تجاوز: ملف الصورة صغير أو غير مكتمل"

        OUT.mkdir(parents=True, exist_ok=True)
        target = OUT / filename
        fd, temp_name = tempfile.mkstemp(prefix=filename + ".", dir=str(OUT))
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
            os.replace(temp_name, target)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)
        return f"تم التنزيل: {target.relative_to(ROOT)} ({len(data)} bytes)"
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return f"فشل التنزيل: {exc}"


def main():
    if not MANIFEST.is_file():
        raise SystemExit(f"ملف البيانات غير موجود: {MANIFEST}")
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise SystemExit("بنية metadata/sources.json غير صحيحة: items يجب أن تكون قائمة")

    for item in items:
        if not isinstance(item, dict):
            continue
        print(f"{item.get('id', 'بدون معرّف')}: {download(item)}")


if __name__ == "__main__":
    main()
