#!/usr/bin/env python3
import json
import re
from pathlib import Path
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "metadata" / "sources.json"
OUT = ROOT / "images" / "originals"
OUT.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; AbuAlAnoufMedia/1.0)"}

def get_image_url(article_url):
    response = requests.get(article_url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    candidates = [
        ("property", "og:image"),
        ("name", "twitter:image"),
        ("name", "twitter:image:src"),
    ]
    for attr, value in candidates:
        tag = soup.find("meta", attrs={attr: value})
        if tag and tag.get("content"):
            return urljoin(article_url, tag["content"])
    # fallback: first substantial image in article page
    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src")
        if src and not re.search(r"logo|avatar|icon|banner", src, re.I):
            return urljoin(article_url, src)
    raise RuntimeError("لم يُعثر على صورة في صفحة المصدر")

def main():
    items = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for item in items:
        target = OUT / item["filename"]
        if target.exists() and target.stat().st_size > 10_000:
            print(f"موجود مسبقاً: {target.name}")
            continue
        url = item.get("image_url") or ""
        if not url:
            try:
                url = get_image_url(item["article_url"])
            except Exception as exc:
                print(f"تعذر استخراج صورة {item['id']}: {exc}")
                continue
        try:
            r = requests.get(url, headers=HEADERS, timeout=45, stream=True)
            r.raise_for_status()
            content_type = r.headers.get("Content-Type", "")
            if not content_type.startswith("image/"):
                print(f"تجاوز رابطاً ليس صورة: {item['id']} ({content_type})")
                continue
            with target.open("wb") as f:
                for chunk in r.iter_content(1024 * 64):
                    if chunk:
                        f.write(chunk)
            print(f"تم التنزيل: {target.name} ← {url}")
        except Exception as exc:
            print(f"فشل تنزيل {item['id']}: {exc}")

if __name__ == "__main__":
    main()
