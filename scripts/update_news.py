#!/usr/bin/env python3
"""Merge recent source-attributed RSS discoveries into the live news.json feed.
Editorially curated items are never replaced or deleted by this job.
"""
import datetime as dt
import email.utils
import html
import json
import pathlib
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parents[1]
FEED = ROOT / "news.json"
WINDOW = dt.timedelta(hours=48)
MAX_RESOLUTIONS_PER_RUN = 8
SOURCES = {
    "العاصمة أونلاين": "al-aseema.com",
    "سهيل": "suhail.net",
    "الجزيرة": "aljazeera.net",
    "العربية": "alarabiya.net",
    "قناة اليمن": "yementv.tv",
    "قناة عدن": "aden-tv.com",
    "يمن مونيتور": "yemenmonitor.com",
    "مأرب برس": "marebpress.net",
    "وكالة الأنباء اليمنية سبأ": "sabanew.net",
    "الصحوة نت": "alsahwa-yemen.net",
    "المصدر أونلاين": "almasdaronline.com",
    "سوث24": "south24.net",
    "الحدث": "alhadath.net",
    "بلقيس": "belqees.net",
    "يمن شباب": "yemenshabab.net",
    "رؤية الإخبارية": "roayahnews.com",
    "الأناضول": "aa.com.tr",
    "رويترز": "reuters.com",
    "أسوشيتد برس": "apnews.com",
    "اليونيسف": "unicef.org",
    "المنظمة الدولية للهجرة": "iom.int",
    "مكتب الأمم المتحدة لتنسيق الشؤون الإنسانية": "unocha.org",
    "وكالة الأنباء السعودية": "spa.gov.sa",
}

YEMEN_RELEVANCE_TERMS = (
    "اليمن", "يمني", "اليمنية", "تعز", "صنعاء", "عدن", "مأرب", "حضرموت",
    "الحديدة", "إب", "شبوة", "لحج", "الضالع", "صعدة", "الجوف", "المهرة",
    "سقطرى", "ذمار", "عمران", "البيضاء", "حجة", "ريمة", "أبين",
    "الحوثي", "حوثي", "أنصار الله", "انصار الله", "رأس عيسى", "راس عيسى", "باب المندب",
    "yemen", "yemeni", "taiz", "sanaa", "aden", "marib", "hadramout", "hodeidah",
    "houthi", "ansar allah", "ras isa", "bab el-mandeb",
)

class TextOnly(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
    def handle_data(self, data):
        if data and data.strip():
            self.parts.append(data.strip())

def plain_text(value):
    parser = TextOnly()
    try:
        parser.feed(value or "")
        return re.sub(r"\s+", " ", html.unescape(" ".join(parser.parts))).strip()
    except Exception:
        return re.sub(r"\s+", " ", html.unescape(value or "")).strip()

def fetch_source(label, domain, now):
    query = urllib.parse.quote(f"site:{domain} (اليمن OR Yemen) when:2d")
    url = f"https://news.google.com/rss/search?q={query}&hl=ar&gl=YE&ceid=YE:ar"
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; AAN-NewsFeed/1.0)"})
    with urllib.request.urlopen(request, timeout=8) as response:
        raw = response.read(1_500_000)
    root = ET.fromstring(raw)
    found = []
    for entry in root.findall(".//channel/item")[:20]:
        title = " ".join((entry.findtext("title") or "").split())
        link = (entry.findtext("link") or "").strip()
        stamp = entry.findtext("pubDate") or ""
        if not title or not link or not stamp or not link.startswith(("https://", "http://")):
            continue
        published = email.utils.parsedate_to_datetime(stamp)
        if published.tzinfo is None:
            published = published.replace(tzinfo=dt.timezone.utc)
        published = published.astimezone(dt.timezone.utc)
        if published > now + dt.timedelta(minutes=5) or now - published > WINDOW:
            continue
        source_node = entry.find("source")
        publisher = (source_node.text or "").strip() if source_node is not None else ""
        description = plain_text(entry.findtext("description") or "")
        # Google News appends the publisher to many titles (for example,
        # "Unrelated product launch - Yemen TV"). Remove that suffix before
        # relevance checks so a publisher name cannot make an unrelated story
        # appear Yemen-related.
        headline = title
        if publisher:
            suffix = r"\s*[-–—|]\s*" + re.escape(publisher) + r"\s*$"
            headline = re.sub(suffix, "", headline, flags=re.IGNORECASE).strip(" -–—|")
        # A bare "Yemen" category headline is not a report and adds no useful
        # information to the live queue.
        normalized_headline = re.sub(r"[^\w]+", "", headline.casefold())
        if normalized_headline in {"اليمن", "yemen"}:
            continue
        # Require an explicit Yemen-related signal in the actual headline.
        # RSS descriptions and publisher labels are not relevance evidence.
        searchable_title = headline.casefold()
        if not any(re.search(r"(?<!\\w)" + re.escape(term.casefold()) + r"(?!\\w)", searchable_title) for term in YEMEN_RELEVANCE_TERMS):
            continue
        found.append({
            "title": headline,
            "url": link,
            "source_url": link,
            "source": publisher or label,
            "summary": description[:700],
            "section": "discovery",
            "category": "مستجدات",
            "status": "pending_image",
            "publication_gate": "awaiting_licensed_image_and_credit",
            "verification": "attributed",
            "published_at": published.isoformat().replace("+00:00", "Z"),
            "source_published_at": published.isoformat().replace("+00:00", "Z"),
            "discovered_at": now.isoformat().replace("+00:00", "Z"),
            "event_date": published.date().isoformat(),
            "date_precision": "day",
            "feed_origin": "google-news-rss",
        })
    return found

def resolve_article_url(url):
    """Resolve a Google News redirect, deferring rate-limited requests safely."""
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; AAN-NewsFeed/1.0)"},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=8) as response:
                final_url = response.geturl()
            parsed = urllib.parse.urlparse(final_url)
            host = (parsed.hostname or "").lower()
            if parsed.scheme not in ("http", "https") or not host:
                return None
            if host == "news.google.com" or host.endswith(".google.com"):
                return None
            return final_url
        except urllib.error.HTTPError as error:
            if error.code != 429:
                print(f"Article URL could not be resolved ({error}); keeping item pending.")
                return None
            retry_after = error.headers.get("Retry-After", "")
            delay = None
            if retry_after:
                try:
                    delay = max(0, int(retry_after))
                except ValueError:
                    try:
                        retry_at = email.utils.parsedate_to_datetime(retry_after)
                        if retry_at.tzinfo is None:
                            retry_at = retry_at.replace(tzinfo=dt.timezone.utc)
                        delay = max(0, int((retry_at - dt.datetime.now(dt.timezone.utc)).total_seconds()))
                    except Exception:
                        delay = None
            if attempt == 2 or (delay is not None and delay > 8):
                print(f"Article URL rate-limited (HTTP 429; Retry-After={retry_after or 'unspecified'}); deferred to a later run.")
                return None
            if delay is None:
                delay = min(2 ** (attempt + 1), 8)
            time.sleep(max(1, delay))
        except Exception as error:
            print(f"Article URL could not be resolved ({error}); keeping item pending.")
            return None
    return None

def main():
    now = dt.datetime.now(dt.timezone.utc)
    discovered = []
    successful = 0
    for label, domain in SOURCES.items():
        try:
            batch = fetch_source(label, domain, now)
            successful += 1
            discovered.extend(batch)
            print(f"{label}: {len(batch)} recent items")
        except Exception as error:
            print(f"{label}: feed unavailable ({error})")

    if successful == 0:
        raise SystemExit("All source feeds failed; existing news.json left unchanged.")

    if FEED.exists():
        data = json.loads(FEED.read_text(encoding="utf-8"))
    else:
        data = {"items": []}
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise SystemExit("news.json has an unexpected structure; refusing to overwrite it.")

    # Preserve every existing record, including RSS discoveries older than 48 hours.
    # The live/archive templates alone control the 48-hour display boundary.
    retained = list(data["items"])

    # Resolve a bounded, rotating queue. Count attempts, not successful additions.
    # Unresolved discoveries remain pending in the feed for a later scheduled retry.
    resolution_attempts = 0
    resolved_seen = set()
    for item in retained:
        if not isinstance(item, dict):
            continue
        candidate = str(item.get("url", "")).strip()
        host = (urllib.parse.urlparse(candidate).hostname or "").lower()
        if candidate and host != "news.google.com" and not host.endswith(".google.com"):
            resolved_seen.add(candidate)
    legacy_candidates = []
    for item in retained:
        if not isinstance(item, dict) or item.get("feed_origin") != "google-news-rss" or item.get("status") != "pending_image":
            continue
        candidate = str(item.get("url") or item.get("source_url") or "").strip()
        host = (urllib.parse.urlparse(candidate).hostname or "").lower()
        if host == "news.google.com" or host.endswith(".google.com"):
            legacy_candidates.append((item, candidate))
    # Reserve half the per-run resolution budget for newly discovered headlines.
    # Otherwise a full legacy queue can consume all attempts and starve fresh RSS items.
    legacy_resolution_budget = min(MAX_RESOLUTIONS_PER_RUN // 2, len(legacy_candidates))
    if legacy_candidates and legacy_resolution_budget:
        batch_start = int(now.timestamp() // 1800) % len(legacy_candidates)
        ordered_candidates = legacy_candidates[batch_start:] + legacy_candidates[:batch_start]
        for item, candidate in ordered_candidates:
            if resolution_attempts >= legacy_resolution_budget:
                break
            resolution_attempts += 1
            direct_url = resolve_article_url(candidate)
            if direct_url and direct_url not in resolved_seen:
                item["url"] = direct_url
                item["source_url"] = direct_url
                resolved_seen.add(direct_url)
                print(f"Resolved legacy pending source URL: {item.get('title', '')}")

    seen_titles = set()
    seen_urls = set()
    for item in retained:
        if not isinstance(item, dict):
            continue
        title = re.sub(r"\W+", "", str(item.get("title", "")).casefold())
        url = str(item.get("url", "")).strip()
        if title:
            seen_titles.add(title)
        if url:
            seen_urls.add(url)

    added = 0
    for item in sorted(discovered, key=lambda x: x["published_at"], reverse=True):
        title_key = re.sub(r"\W+", "", item["title"].casefold())
        if title_key in seen_titles or item["url"] in seen_urls:
            continue
        if resolution_attempts >= MAX_RESOLUTIONS_PER_RUN:
            print(f"Resolution cap reached ({MAX_RESOLUTIONS_PER_RUN}); remaining candidates were not attempted.")
            break
        resolution_attempts += 1
        direct_url = resolve_article_url(item["url"])
        if direct_url and direct_url in seen_urls:
            continue
        if direct_url:
            item["url"] = direct_url
            item["source_url"] = direct_url
        else:
            print(f"Stored unresolved candidate as pending for a later run: {item['title']}")
        retained.append(item)
        seen_titles.add(title_key)
        seen_urls.add(item["url"])
        added += 1

    def timestamp(item):
        try:
            return dt.datetime.fromisoformat(item["published_at"].replace("Z", "+00:00")).timestamp()
        except Exception:
            return 0
    retained.sort(key=timestamp, reverse=True)
    data["items"] = retained
    data["updated_at"] = now.isoformat().replace("+00:00", "Z")

    temporary = FEED.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(FEED)
    print(f"Successful feeds: {successful}/{len(SOURCES)}; discovered: {len(discovered)}; resolution attempts: {resolution_attempts}; retained pending/new records: {added}; total feed items: {len(retained)}")

if __name__ == "__main__":
    main()
