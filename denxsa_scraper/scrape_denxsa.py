#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
سحب منتجات متجر سلة (Salla) -> ملف Excel/CSV بتنسيق أمازون (Flat File).

الاستخدام:
    python scrape_denxsa.py                      # سحب كل المنتجات
    python scrape_denxsa.py --limit 5            # تجربة على 5 منتجات
    python scrape_denxsa.py --translate          # ترجمة الاسم للإنجليزية (تحتاج deep-translator)
    python scrape_denxsa.py --playwright         # استخدام متصفح إذا كانت الصفحات تُرسم بالـ JS

الاستراتيجية:
  1) اكتشاف روابط المنتجات من sitemap.xml (روابط سلة تنتهي بـ /p123456).
  2) إن فشل: الزحف على صفحات /products?page=N.
  3) من كل صفحة منتج: قراءة JSON-LD (الأدق) ثم meta/HTML كاحتياط.
"""
import argparse
import csv
import html
import json
import re
import sys
import time
import random
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree as ET

import requests
from bs4 import BeautifulSoup

BASE = "https://denxsa.com"
BRAND = "Denx"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "ar,en;q=0.8",
}
PRODUCT_URL_RE = re.compile(r"/p\d+/?$")
IMG_EXT_RE = re.compile(r"\.(jpe?g|png)$", re.I)
AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫٬", "0123456789..")

AMAZON_COLUMNS = (
    ["feed_product_type", "item_sku", "item_name", "brand_name", "product_description"]
    + [f"bullet_point{i}" for i in range(1, 6)]
    + ["standard_price", "sale_price", "currency", "quantity"]
    + ["main_image_url"] + [f"other_image_url{i}" for i in range(1, 5)]
)
EXTRA_COLUMNS = ["description_status", "item_name_ar", "item_name_en", "category", "subcategory",
                 "product_url", "stock_status", "image_warning"]


# ----------------------------------------------------------------- HTTP
class Fetcher:
    def __init__(self, use_playwright=False, delay=(1.0, 2.5)):
        self.delay = delay
        self.s = requests.Session()
        self.s.headers.update(HEADERS)
        self.pw = self.browser = None
        if use_playwright:
            from playwright.sync_api import sync_playwright
            self.pw = sync_playwright().start()
            self.browser = self.pw.chromium.launch()
            self.page = self.browser.new_page(extra_http_headers=HEADERS)

    def get(self, url, retries=3):
        for attempt in range(1, retries + 1):
            try:
                time.sleep(random.uniform(*self.delay))
                if self.browser:
                    self.page.goto(url, wait_until="networkidle", timeout=60000)
                    return self.page.content()
                r = self.s.get(url, timeout=30)
                if r.status_code == 429:
                    time.sleep(10 * attempt)
                    continue
                r.raise_for_status()
                return r.text
            except Exception as e:  # noqa
                print(f"  [!] {url} محاولة {attempt}/{retries}: {e}", file=sys.stderr)
                time.sleep(3 * attempt)
        return None

    def close(self):
        if self.browser:
            self.browser.close()
            self.pw.stop()


# ----------------------------------------------------------- discovery
def urls_from_sitemap(f, url, seen=None, depth=0):
    seen = seen if seen is not None else set()
    if url in seen or depth > 3:
        return []
    seen.add(url)
    text = f.get(url)
    if not text:
        return []
    try:
        root = ET.fromstring(text.encode("utf-8"))
    except ET.ParseError:
        return []
    out = []
    for loc in root.iter():
        if loc.tag.endswith("loc") and loc.text:
            u = loc.text.strip()
            if u.endswith(".xml") or "sitemap" in u.lower() and "?" in u:
                out += urls_from_sitemap(f, u, seen, depth + 1)
            elif PRODUCT_URL_RE.search(urlparse(u).path):
                out.append(u)
    return out


def urls_from_listing(f, max_pages=200):
    found, empty = [], 0
    for page in range(1, max_pages + 1):
        text = f.get(f"{BASE}/products?page={page}")
        if not text:
            break
        soup = BeautifulSoup(text, "html.parser")
        new = [urljoin(BASE, a["href"]) for a in soup.find_all("a", href=True)
               if PRODUCT_URL_RE.search(urlparse(a["href"]).path)]
        new = [u for u in dict.fromkeys(new) if u not in found]
        if not new:
            empty += 1
            if empty >= 1:
                break
        found += new
        print(f"  صفحة {page}: {len(new)} منتج جديد")
    return found


def ucp_catalog(f):
    """قراءة الكتالوج عبر واجهة search_catalog التي يوفرها المتجر نفسه للأدوات الآلية."""
    items, cursor = {}, None
    while True:
        cat = {"pagination": {"limit": 50}}
        if cursor:
            cat["pagination"]["cursor"] = cursor
        body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
            "name": "search_catalog",
            "arguments": {"catalog": cat, "meta": {"ucp-agent": {"profile": "https://example.com/p"}}}}}
        data = None
        for attempt in range(3):
            try:
                time.sleep(random.uniform(*f.delay))
                r = f.s.post(f"{BASE}/_app/ucp/mcp", json=body, timeout=60,
                             headers={"UCP-Agent": 'profile="https://example.com/p"'})
                r.raise_for_status()
                data = r.json()["result"]["structuredContent"]
                break
            except Exception as e:  # noqa
                print(f"  [!] UCP محاولة {attempt + 1}: {e}", file=sys.stderr)
                time.sleep(3 * (attempt + 1))
        if not data:
            break
        for p in data.get("products", []):
            items[p["id"]] = p
        print(f"  UCP: {len(items)} منتج حتى الآن")
        cursor = data.get("next_cursor")
        if not cursor or not data.get("products"):
            break
    return items


def discover(f):
    urls = urls_from_sitemap(f, f"{BASE}/sitemap.xml")
    if not urls:
        print("[i] لا روابط منتجات في sitemap، سأزحف على /products")
        urls = urls_from_listing(f)
    return list(dict.fromkeys(urls))


# ------------------------------------------------------------- parsing
def clean(text):
    if not text:
        return ""
    text = html.unescape(str(text))
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"[​-‏‪-‮﻿]", "", text)   # رموز اتجاه خفية
    text = re.sub(r"[^\S\n]+", " ", text)
    text = re.sub(r"\s*\n\s*", "\n", text)
    return text.strip()


def to_price(txt):
    if txt is None:
        return None
    t = str(txt).translate(AR_DIGITS).replace(",", "")
    m = re.search(r"\d+(?:\.\d+)?", t)
    return float(m.group()) if m else None


def jsonld_objects(soup):
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or tag.get_text() or "")
        except Exception:
            continue
        stack = data if isinstance(data, list) else [data]
        while stack:
            d = stack.pop()
            if isinstance(d, dict):
                if "@graph" in d:
                    stack += d["@graph"]
                yield d


def clean_image_url(u):
    """رابط مباشر بدون باراميترات تحجيم."""
    if not u:
        return ""
    u = urljoin(BASE, u.strip())
    u = u.split("?")[0]
    u = re.sub(r"-\d{3,4}x\d{3,4}-", "-1000x1000-", u)
    return u


def parse_product(text, url, extra_images=None, fallback_desc=""):
    soup = BeautifulSoup(text, "html.parser")
    p = {"product_url": url}
    product = next((d for d in jsonld_objects(soup)
                    if str(d.get("@type", "")).lower() == "product"), {})
    crumbs = next((d for d in jsonld_objects(soup)
                   if d.get("@type") == "BreadcrumbList"), None)

    # الاسم
    name = product.get("name") or (soup.find("meta", property="og:title") or {}).get("content") \
        or (soup.find("h1").get_text() if soup.find("h1") else "")
    p["item_name_ar"] = clean(name)

    # الوصف + النقاط
    desc_html = ""
    node = soup.select_one(".product__description, .product-description, "
                           "[class*='product__description'], #product-description")
    if node:
        desc_html = str(node)
    raw_desc = desc_html or product.get("description") or \
        (soup.find("meta", property="og:description") or {}).get("content", "")
    p["product_description"] = clean(raw_desc)
    if fallback_desc and (not p["product_description"] or "علامة تجارية متخصصة" in p["product_description"][:80]):
        p["product_description"] = clean(fallback_desc)
        desc_html = ""
    bullets = []
    src_html = desc_html or html.unescape(str(raw_desc))
    bullets = [clean(li.get_text()) for li in BeautifulSoup(src_html, "html.parser").find_all("li")]
    if len(bullets) < 2:
        bullets = [s.strip() for s in re.split(r"[\n.。]+", p["product_description"]) if 8 < len(s.strip()) < 250]
    p["bullets"] = [b for b in bullets if b][:5]

    # SKU
    sku = product.get("sku") or product.get("mpn") or ""
    if not sku:
        el = soup.select_one(".product-sku, [class*='sku']")
        sku = clean(el.get_text()).split(":")[-1] if el else ""
    if not sku or sku.isdigit():
        m = re.search(r"(?:الموديل|الطراز|Model)\s*[:：]?\s*(?:DEN[XV]\s*)?([A-Za-z]{1,4}-?\d{3,6}[A-Za-z]?)",
                      p["product_description"], re.I) or re.search(r"\b(DX-?\d{3,6})\b", p["item_name_ar"], re.I)
        if m:
            sku = m.group(1).upper()
    if not sku or str(sku).isdigit():
        m = re.search(r"/p(\d+)", url)
        sku = f"DENX-{m.group(1)}" if m else ""
    p["item_sku"] = clean(sku)[:40]

    # الأسعار
    offers = product.get("offers") or {}
    if isinstance(offers, list):
        offers = offers[0] if offers else {}
    price = to_price(offers.get("price"))
    if price is None:
        m = soup.find("meta", property="product:price:amount")
        price = to_price(m["content"]) if m else None
    old = None
    for sel in (".before-price", ".price-before", ".old-price", ".product-price del",
                ".product-price s", "[class*='before-price']"):
        el = soup.select_one(sel)
        if el and to_price(el.get_text()):
            old = to_price(el.get_text())
            break
    if old and price and old > price:
        p["standard_price"], p["sale_price"] = old, price
    else:
        p["standard_price"], p["sale_price"] = price, None

    # المخزون
    avail = str(offers.get("availability", ""))
    if avail:
        in_stock = "InStock" in avail
    else:
        in_stock = not re.search(r"نفذت الكمية|غير متوفر|out of stock", soup.get_text(), re.I)
    p["stock_status"] = "In Stock" if in_stock else "Out of Stock"

    # التصنيف
    cats = []
    if crumbs:
        items = sorted(crumbs.get("itemListElement", []), key=lambda x: x.get("position", 0))
        for it in items:
            n = it.get("name") or (it.get("item") or {}).get("name")
            if n:
                cats.append(clean(n))
    if not cats:
        cats = [clean(a.get_text()) for a in soup.select(".breadcrumbs a, .breadcrumb a")]
    cats = [c for c in cats if c and c not in ("الرئيسية", "Home") and c != p["item_name_ar"]]
    p["category"] = cats[0] if cats else ""
    p["subcategory"] = cats[1] if len(cats) > 1 else ""

    # الصور
    imgs = product.get("image") or []
    if isinstance(imgs, (str, dict)):
        imgs = [imgs]
    imgs = [i.get("url") if isinstance(i, dict) else i for i in imgs]
    if len(imgs) < 2:
        for im in soup.select(".product-gallery img, .s-product-gallery img, "
                              "[class*='gallery'] img, .swiper-slide img"):
            imgs.append(im.get("data-src") or im.get("data-zoom") or im.get("src"))
    og = soup.find("meta", property="og:image")
    if og and not imgs:
        imgs.insert(0, og.get("content"))
    imgs += extra_images or []
    seen_ids, clean_imgs = set(), []
    for x in imgs:
        i = clean_image_url(x)
        key = re.sub(r"-\d+x\d+-", "-", i)
        if i.startswith("http") and "placeholder" not in i and key not in seen_ids:
            seen_ids.add(key)
            clean_imgs.append(i)
    p["images"] = clean_imgs[:5]
    bad = [i for i in p["images"] if not IMG_EXT_RE.search(i)]
    p["image_warning"] = "رابط بدون امتداد jpg/png: " + "; ".join(bad) if bad else ""
    return p


# ----------------------------------------------------------- translate
def make_translator(enabled):
    if not enabled:
        return lambda s: ""
    try:
        from deep_translator import GoogleTranslator
        tr = GoogleTranslator(source="ar", target="en")
    except ImportError:
        print("[!] ثبّت: pip install deep-translator  (سيُترك الاسم الإنجليزي فارغاً)")
        return lambda s: ""

    def go(s):
        try:
            return tr.translate(s[:450]) or ""
        except Exception:
            return ""
    return go


# -------------------------------------------------------------- output
def to_amazon_row(p, title_en, qty):
    # أمازون يقبل عنواناً بالإنجليزية في Amazon.sa؛ نستخدم الإنجليزي إن وُجد وإلا العربي
    title = title_en or p["item_name_ar"]
    title = re.sub(r"[!$?_{}^¬¦~#<>*]", "", title)[:200]
    row = {
        "feed_product_type": "home",          # عدّله حسب فئتك (انظر README)
        "item_sku": p["item_sku"],
        "item_name": title,
        "brand_name": BRAND,
        "product_description": p["product_description"],
        "standard_price": p["standard_price"],
        "sale_price": p["sale_price"],
        "currency": "SAR",
        "quantity": qty if p["stock_status"] == "In Stock" else 0,
        "main_image_url": p["images"][0] if p["images"] else "",
    }
    for i in range(5):
        row[f"bullet_point{i + 1}"] = p["bullets"][i][:500] if i < len(p["bullets"]) else ""
    for i in range(4):
        row[f"other_image_url{i + 1}"] = p["images"][i + 1] if i + 1 < len(p["images"]) else ""
    row.update({k: p.get(k, "") for k in EXTRA_COLUMNS if k != "item_name_en"})
    row["item_name_en"] = title_en
    return fix_text(row)


EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2190-\u21FF\u2300-\u23FF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200d]")
GENERIC_DESC = "علامة تجارية متخصصة"


def strip_symbols(t):
    t = EMOJI_RE.sub("", t or "")
    t = re.sub(r"[™®©]", "", t)
    return re.sub(r"\s{2,}", " ", t).strip(" -–•*")


def cut_at_sentence(t, limit):
    if len(t) <= limit:
        return t
    t = t[:limit]
    m = max(t.rfind(". "), t.rfind("؛ "), t.rfind("، "))
    return (t[:m + 1] if m > limit * 0.6 else t.rsplit(" ", 1)[0]).strip()


def fix_text(r):
    """تنظيف نصوص الصف: إيموجي، وصف عام، قص عند نهاية جملة."""
    desc = strip_symbols(r.get("product_description", ""))
    generic = GENERIC_DESC in desc[:80] and len(desc) < 100
    r["description_status"] = "MISSING - المتجر لا يوفر وصفاً، يجب كتابته يدوياً" if (generic or not desc) else "OK"
    r["product_description"] = "" if generic else cut_at_sentence(desc, 2000)
    for i in range(1, 6):
        k = f"bullet_point{i}"
        b = strip_symbols(r.get(k, ""))
        r[k] = "" if (generic or GENERIC_DESC in b) else b
    r["item_name"] = strip_symbols(r.get("item_name", ""))
    return r


def dedupe_skus(rows):
    """أمازون يرفض SKU مكرراً: المكرر يأخذ رقم المنتج في سلة."""
    seen = set()
    for r in rows:
        if r["item_sku"] in seen:
            r["item_sku"] = "DENX-" + re.search(r"/p(\d+)", r["product_url"]).group(1)
        seen.add(r["item_sku"])


def save(rows, stem):
    dedupe_skus(rows)
    cols = AMAZON_COLUMNS + EXTRA_COLUMNS
    with open(f"{stem}.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Amazon_Upload"
    ws.append(cols)
    for r in rows:
        ws.append([r.get(c, "") if r.get(c) is not None else "" for c in cols])
    fill = PatternFill("solid", fgColor="FFD966")
    for i, c in enumerate(cols, 1):
        cell = ws.cell(row=1, column=i)
        cell.font = Font(bold=True)
        if c in AMAZON_COLUMNS:
            cell.fill = fill
        ws.column_dimensions[cell.column_letter].width = 40 if "image" in c or "name" in c or "desc" in c else 18
    ws.freeze_panes = "A2"
    wb.save(f"{stem}.xlsx")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--qty", type=int, default=10, help="الكمية للمنتجات المتوفرة")
    ap.add_argument("--translate", action="store_true")
    ap.add_argument("--no-ucp", action="store_true", help="تجاهل واجهة الكتالوج واستخدم sitemap")
    ap.add_argument("--playwright", action="store_true")
    ap.add_argument("--out", default="denxsa_amazon")
    a = ap.parse_args()

    f = Fetcher(a.playwright)
    tr = make_translator(a.translate)
    try:
        ucp = {} if a.no_ucp else ucp_catalog(f)
        if ucp:
            urls = [p["url"] for p in ucp.values()]
        else:
            urls = discover(f)
        ucp_by_url = {p["url"]: p for p in ucp.values()}
        if a.limit:
            urls = urls[:a.limit]
        print(f"[✓] تم العثور على {len(urls)} منتج")
        rows, failed = [], []
        for n, u in enumerate(urls, 1):
            print(f"({n}/{len(urls)}) {u}")
            text = f.get(u)
            if not text:
                failed.append(u)
                continue
            try:
                u_item = ucp_by_url.get(u, {})
                p = parse_product(text, u, [m["url"] for m in u_item.get("media", []) if m.get("url")],
                                  (u_item.get("description") or {}).get("plain", ""))
                if not p["category"] and u_item.get("category"):
                    p["category"] = clean(u_item["category"].get("name", ""))
                if not p["item_name_ar"]:
                    raise ValueError("لا يوجد اسم")
                rows.append(to_amazon_row(p, tr(p["item_name_ar"]), a.qty))
            except Exception as e:  # noqa
                print(f"  [!] فشل التحليل: {e}", file=sys.stderr)
                failed.append(u)
            if n % 25 == 0:
                save(rows, a.out)  # حفظ دوري
        save(rows, a.out)
        print(f"[✓] تم حفظ {len(rows)} منتج في {a.out}.xlsx و {a.out}.csv")
        if failed:
            with open(f"{a.out}_failed.txt", "w") as fh:
                fh.write("\n".join(failed))
            print(f"[!] فشل {len(failed)} رابط -> {a.out}_failed.txt")
    finally:
        f.close()


if __name__ == "__main__":
    main()
