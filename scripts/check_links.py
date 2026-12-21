"""Fetch every corpus URL and check whether it resolves to the story named.

Usage: .venv/bin/python check_links.py ITEMS_JSONL OUT_RAW_JSON
Network only, no model calls. Reads the corpus read-only.
"""
import asyncio
import html
import json
import re
import sys
import time
import zlib
from datetime import date
from urllib.parse import urlparse

import httpx

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36")
HEADERS = {
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Upgrade-Insecure-Requests": "1",
}
TIMEOUT = 20.0
PARALLEL = 6
MAX_BYTES = 3_000_000
HEAD_BYTES = 50_000

STOP = set("""a an the and or but nor of in on at to for from by with as into onto over under
after before about above below between through during without within against amid among
is are was were be been being has have had do does did will would shall should can could may might must
it its it's this that these those there their they them he she his her we our you your i
not no yes than then so such too very just also more most less least up down out off new says said say
who what when where which why how all any both each few other some own same only via vs per
s t""".split())

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]

WORD_RE = re.compile(r"[^\W_]+", re.UNICODE)


def tokens(text):
    return [t.lower() for t in WORD_RE.findall(text)]


def content_words(headline):
    out = []
    for t in tokens(headline):
        if t in STOP:
            continue
        if t.isascii() and len(t) < 2:
            continue
        if t not in out:
            out.append(t)
    return out


def headline_share(headline, haystack):
    words = content_words(headline)
    if not words:
        return None, [], []
    hay_tokens = set(tokens(haystack))
    hay_lower = haystack.lower()
    found, missing = [], []
    for w in words:
        hit = False
        if w.isascii():
            cands = {w}
            if w.endswith("es") and len(w) > 4:
                cands.add(w[:-2])
            if w.endswith("s") and len(w) > 3:
                cands.add(w[:-1])
            cands |= {w + "s", w + "es"}
            hit = bool(cands & hay_tokens)
        else:
            hit = w in hay_lower
        (found if hit else missing).append(w)
    return round(len(found) / len(words), 3), found, missing


def date_patterns(iso):
    d = date.fromisoformat(iso)
    y, m, dd = d.year, d.month, d.day
    mon = MONTHS[m - 1]
    ab = mon[:3]
    pats = [
        rf"{y}-{m:02d}-{dd:02d}",
        rf"{y}/{m:02d}/{dd:02d}",
        rf"{y}\.{m:02d}\.{dd:02d}",
        rf"{y}{m:02d}{dd:02d}",
        rf"{y}年\s*{m}月\s*{dd}日",
        rf"{y}년\s*{m}월\s*{dd}일",
        rf"\b0?{dd}(?:st|nd|rd|th)?\s+(?:{mon}|{ab}\.?)\s*,?\s+{y}\b",
        rf"\b(?:{mon}|{ab}\.?)\s+0?{dd}(?:st|nd|rd|th)?\s*,?\s+{y}\b",
        rf"\b0?{dd}[./]0?{m}[./]{y}\b",
        rf"\b0?{m}/0?{dd}/{y}\b",
    ]
    if mon == "September":
        pats.append(rf"\b(?:Sept\.?)\s+0?{dd}\s*,?\s+{y}\b")
        pats.append(rf"\b0?{dd}\s+Sept\.?\s*,?\s+{y}\b")
    return [re.compile(p, re.IGNORECASE) for p in pats]


def find_date(iso, text):
    for p in date_patterns(iso):
        m = p.search(text)
        if m:
            return True, m.group(0)
    return False, None


TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
META_CHARSET_RE = re.compile(rb"<meta[^>]+charset=[\"']?([A-Za-z0-9_\-]+)", re.IGNORECASE)


def decode(body, resp):
    enc = None
    ct = resp.headers.get("content-type", "")
    m = re.search(r"charset=([\w\-]+)", ct, re.IGNORECASE)
    if m:
        enc = m.group(1)
    else:
        m2 = META_CHARSET_RE.search(body[:5000])
        if m2:
            enc = m2.group(1).decode("ascii", "ignore")
    for e in (enc, "utf-8"):
        if not e:
            continue
        try:
            return body.decode(e, errors="replace")
        except LookupError:
            continue
    return body.decode("utf-8", errors="replace")


def visible_text(page):
    t = re.sub(r"(?is)<(script|style|noscript|svg|template)[^>]*>.*?</\1>", " ", page)
    t = re.sub(r"(?s)<[^>]+>", " ", t)
    t = html.unescape(t)
    return re.sub(r"\s+", " ", t).strip()


WALL_PATTERNS = [
    ("cloudflare challenge", r"just a moment\.\.\.|cf-browser-verification|challenge-platform|cf_chl_opt|attention required! \| cloudflare"),
    ("captcha/bot check", r"are you a robot|px-captcha|captcha-delivery\.com|geo\.captcha-delivery|verify you are human|unusual traffic from your computer|please verify you are a human|bot detection|perimeterx|distil_r_captcha|_incapsula_resource|incapsula incident"),
    ("access denied", r"<title>\s*access denied\s*</title>|you don't have permission to access|request blocked|the requested url was rejected"),
    ("aws waf", r"awswaf|aws-waf-token"),
    ("consent wall", r"consent\.yahoo\.com|guce\.yahoo|consent\.google|we value your privacy.{0,300}(?:accept|agree)"),
    ("paywall/login", r"subscribe to continue reading|please log in to continue"),
]
JS_ONLY_PAT = re.compile(r"enable javascript|javascript is (?:disabled|required)|requires javascript|you need to enable javascript|turn on javascript", re.IGNORECASE)
SOFT404_PAT = re.compile(r"\b(?:404|page not found|not found|page (?:does not|doesn't) exist|no longer available|cannot be found|can't be found|error 404|seite nicht gefunden|página no encontrada)\b", re.IGNORECASE)


def detect_wall(page, title, vis_len, final_url):
    low = page[:200_000].lower()
    host = urlparse(final_url).netloc.lower()
    if "consent." in host or "guce." in host:
        return "consent wall (redirect to %s)" % host
    for name, pat in WALL_PATTERNS:
        if re.search(pat, low, re.IGNORECASE | re.DOTALL):
            if name in ("consent wall", "paywall/login") and vis_len > 3000:
                continue  # banner on a real article page, not a wall
            return name
    if vis_len < 400 and JS_ONLY_PAT.search(page[:200_000]):
        return "js-only page"
    if vis_len < 150:
        return "js-only or empty page (visible text %d chars)" % vis_len
    return None


def is_homepage(orig, final):
    po, pf = urlparse(orig), urlparse(final)
    path = pf.path.rstrip("/").lower()
    home_paths = {"", "/index.html", "/index.htm", "/index.php", "/home", "/en", "/us", "/uk",
                  "/en-us", "/en-gb", "/en/home", "/news", "/en/news", "/default.aspx", "/index.aspx"}
    orig_path = po.path.rstrip("/").lower()
    return path in home_paths and orig_path not in home_paths and not pf.query


def pdf_title(body):
    m = re.search(rb"/Title\s*\((.*?)\)", body[:200_000], re.DOTALL)
    if m:
        try:
            return m.group(1).decode("latin-1")
        except Exception:
            return None
    return None


def pdf_text(body):
    """Very rough: inflate Flate streams and pull text from Tj/TJ operators."""
    out = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", body, re.DOTALL):
        try:
            data = zlib.decompress(m.group(1))
        except Exception:
            continue
        for s in re.findall(rb"\(((?:\\.|[^\\)])*)\)", data):
            out.append(s.decode("latin-1", "ignore"))
        if sum(len(x) for x in out) > 200_000:
            break
    return " ".join(out)


async def fetch(client, item, sem):
    url = item["url"]
    rec = {"id": item["id"], "date": item["date"], "source": item.get("source"), "url": url,
           "headline": item["headline"], "status": None, "final_url": None, "redirects": 0,
           "content_type": None, "title": None, "share": None, "words_found": [],
           "words_missing": [], "date_found": False, "date_match": None, "wall": None,
           "soft404": False, "homepage_redirect": False, "error": None, "elapsed_s": None,
           "attempts": 0}
    async with sem:
        t0 = time.time()
        for attempt in (1, 2):
            rec["attempts"] = attempt
            try:
                async with client.stream("GET", url) as resp:
                    body = b""
                    async for chunk in resp.aiter_bytes():
                        body += chunk
                        if len(body) >= MAX_BYTES:
                            break
                rec["status"] = resp.status_code
                rec["final_url"] = str(resp.url)
                rec["redirects"] = len(resp.history)
                rec["content_type"] = resp.headers.get("content-type")
                rec["error"] = None
                break
            except httpx.ConnectError as e:
                msg = str(e) or e.__class__.__name__
                rec["error"] = "ConnectError: " + msg[:200]
                if "nodename nor servname" in msg or "Name or service not known" in msg or "getaddrinfo" in msg:
                    rec["error"] = "DNS failure: " + msg[:200]
                    break
            except httpx.TooManyRedirects as e:
                rec["error"] = "TooManyRedirects: " + str(e)[:200]
                break
            except (httpx.TimeoutException, httpx.RemoteProtocolError, httpx.ReadError) as e:
                rec["error"] = "%s: %s" % (e.__class__.__name__, str(e)[:200])
            except Exception as e:  # noqa: BLE001
                rec["error"] = "%s: %s" % (e.__class__.__name__, str(e)[:200])
                break
            await asyncio.sleep(2)
        rec["elapsed_s"] = round(time.time() - t0, 1)
    if rec["status"] is None:
        return rec

    ct = (rec["content_type"] or "").lower()
    if "pdf" in ct or body[:5] == b"%PDF-":
        title = pdf_title(body) or ""
        rec["title"] = title or None
        text = title + " " + urlparse(rec["final_url"]).path.replace("-", " ").replace("_", " ") + " " + pdf_text(body)
        head = text[:HEAD_BYTES]
        rec["share"], rec["words_found"], rec["words_missing"] = headline_share(item["headline"], title + " " + head)
        rec["date_found"], rec["date_match"] = find_date(item["date"], text + " " + rec["final_url"])
        rec["note"] = "pdf; matched on title, file name and rough text extraction"
        return rec

    page = decode(body, resp)
    m = TITLE_RE.search(page)
    title = html.unescape(re.sub(r"\s+", " ", m.group(1))).strip() if m else ""
    rec["title"] = title or None
    head = html.unescape(decode(body[:HEAD_BYTES], resp))
    rec["share"], rec["words_found"], rec["words_missing"] = headline_share(item["headline"], title + " " + head)
    full = html.unescape(page)
    rec["date_found"], rec["date_match"] = find_date(item["date"], full)
    vis = visible_text(page)
    rec["visible_chars"] = len(vis)
    rec["wall"] = detect_wall(page, title, len(vis), rec["final_url"])
    rec["homepage_redirect"] = rec["redirects"] > 0 and is_homepage(url, rec["final_url"])
    if title and SOFT404_PAT.search(title):
        rec["soft404"] = True
    return rec


def classify(r):
    st = r["status"]
    if st is None:
        err = r["error"] or ""
        if err.startswith("DNS failure"):
            return "gone", "dns failure"
        return "error", err.split(":")[0]
    if st in (401, 403, 429):
        return "blocked", "http %d" % st
    if st in (404, 410):
        return "gone", "http %d" % st
    if 200 <= st < 300:
        if r.get("homepage_redirect"):
            return "gone", "redirect to homepage"
        if r.get("soft404") and (r["share"] or 0) < 0.6:
            return "gone", "soft 404 (title: %s)" % (r["title"] or "")[:60]
        if r["share"] is not None and r["share"] >= 0.6:
            return "ok", ""
        if r.get("wall"):
            return "blocked", r["wall"]
        return "weak", ""
    # other statuses: a bot wall behind a 5xx/4xx is still blocked
    if r.get("wall") and r["wall"] in ("cloudflare challenge", "captcha/bot check", "access denied", "aws waf"):
        return "blocked", "http %d, %s" % (st, r["wall"])
    return "error", "http %d" % st


async def main(items_path, out_path, ids=None, http2=True, parallel=PARALLEL):
    items = [json.loads(l) for l in open(items_path, encoding="utf-8") if l.strip()]
    if ids:
        items = [it for it in items if it["id"] in ids]
    sem = asyncio.Semaphore(parallel)
    limits = httpx.Limits(max_connections=parallel, max_keepalive_connections=parallel)
    async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True, timeout=TIMEOUT,
                                 http2=http2, limits=limits, max_redirects=15) as client:
        tasks = [fetch(client, it, sem) for it in items]
        results = []
        for i, coro in enumerate(asyncio.as_completed(tasks), 1):
            r = await coro
            results.append(r)
            print(f"[{i}/{len(items)}] {r['id']} {r['status']} {r['share']} {r['error'] or ''}", flush=True)
    order = {it["id"]: n for n, it in enumerate(items)}
    results.sort(key=lambda r: order[r["id"]])
    for r in results:
        r["class"], r["reason"] = classify(r)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    # optional: --ids A,B,C  --http1  --parallel N  (used for the retry pass)
    args = sys.argv[1:]
    ids, http2, par = None, True, PARALLEL
    if "--ids" in args:
        ids = set(args[args.index("--ids") + 1].split(","))
    if "--http1" in args:
        http2 = False
    if "--parallel" in args:
        par = int(args[args.index("--parallel") + 1])
    asyncio.run(main(args[0], args[1], ids=ids, http2=http2, parallel=par))
