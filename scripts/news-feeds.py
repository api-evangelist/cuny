#!/usr/bin/env python3
"""Look for a news feed at the colleges whose WordPress REST API publishes no news.

For each college: fetch the home page, find its news link and any RSS/Atom <link rel=alternate>;
fetch the news page and do the same; then try <news>/feed/. One request every 30 seconds
(cuny.edu robots.txt crawl-delay). Read-only. Writes data/news-feeds-probe.json; confirmed results are kept by hand in data/news-feeds.json, which the build reads.
"""
import datetime, json, re, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

HOSTS = {"baruch": "https://www.baruch.cuny.edu/", "bmcc": "https://www.bmcc.cuny.edu/",
         "hunter": "https://hunter.cuny.edu/", "queens": "https://www.qc.cuny.edu/"}
UA = {"User-Agent": "Mozilla/5.0 (cuny.apievangelist.com news feed check; one request per 30s)"}
first = True


def get(url):
    global first
    if not first:
        time.sleep(30)
    first = False
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45)
        return r.status, r.geturl(), r.headers.get("Content-Type", ""), r.read(2_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, url, "", ""
    except Exception as e:
        return 0, url, "", str(e)[:120]


def alternates(base, page):
    out = []
    for tag in re.findall(r"<link[^>]+>", page, re.I):
        if re.search(r"application/(rss|atom)\+xml", tag, re.I):
            m = re.search(r'href="([^"]+)"', tag)
            t = re.search(r'title="([^"]*)"', tag)
            if m:
                out.append({"url": urllib.parse.urljoin(base, m.group(1)), "title": t.group(1) if t else None})
    return out


def news_link(base, page):
    for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', page, re.I | re.S):
        href, text = m.group(1), re.sub(r"<[^>]+>|\s+", " ", m.group(2)).strip().lower()
        if text in ("news", "newsroom", "news center", "latest news", "college news", "all news") or re.search(r"/(news|newsroom|newscenter|news-center)/?$", href):
            return urllib.parse.urljoin(base, href)
    return None


def feed_items(text):
    try:
        root = ET.fromstring(text.encode())
    except ET.ParseError:
        return None
    items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
    def g(e, *names):
        for n in names:
            x = e.find(n)
            if x is not None:
                return (x.text or x.get("href") or "").strip()
    return [{"title": g(i, "title", "{http://www.w3.org/2005/Atom}title"), "date": g(i, "pubDate", "{http://www.w3.org/2005/Atom}updated"),
             "link": g(i, "link", "{http://www.w3.org/2005/Atom}link")} for i in items]


out = {"checked": datetime.datetime.now().isoformat(timespec="minutes"), "colleges": {}}
for slug, home in HOSTS.items():
    rec = out["colleges"][slug] = {"home": home, "tried": []}
    st, final, ct, page = get(home)
    rec["tried"].append([home, st])
    cands = alternates(final, page)
    news = news_link(final, page)
    rec["newsPage"] = news
    if news:
        st, nfinal, ct, npage = get(news)
        rec["tried"].append([news, st])
        rec["newsPage"] = nfinal
        cands = alternates(nfinal, npage) + cands
        cands.append({"url": nfinal.rstrip("/") + "/feed/", "title": "guessed WordPress feed"})
    seen, rec["feeds"] = set(), []
    for c in cands:
        if c["url"] in seen or "comments" in c["url"]:
            continue
        seen.add(c["url"])
        st, ffinal, ct, text = get(c["url"])
        rec["tried"].append([c["url"], st])
        items = feed_items(text) if st == 200 else None
        rec["feeds"].append({**c, "status": st, "items": len(items) if items is not None else None,
                             "newest": items[0] if items else None})
        if items and len(rec["feeds"]) >= 3:
            break
    print(slug, rec["newsPage"], [(f["url"], f["status"], f["items"]) for f in rec["feeds"]], flush=True)
json.dump(out, open("data/news-feeds-probe.json", "w"), indent=1)
print("wrote data/news-feeds-probe.json")
