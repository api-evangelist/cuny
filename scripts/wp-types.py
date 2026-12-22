#!/usr/bin/env python3
"""Find where the 5 'partial' colleges keep their news in WordPress (a custom post type).

For each, GET /wp-json/wp/v2/types, then ask every public non-core type with a REST base for its
newest item. One request every 30 seconds (cuny.edu robots.txt crawl-delay); ~5-15 minutes.
Writes data/wp-types.json and changes nothing else. Read-only.
"""
import json, time, urllib.request, datetime
SLUGS = ["baruch", "bmcc", "hunter", "queens", "central-office"]
CORE = {"post", "page", "attachment", "nav_menu_item", "wp_block", "wp_template", "wp_template_part",
        "wp_navigation", "wp_global_styles", "wp_font_family", "wp_font_face"}
P = {x["slug"]: x for x in json.load(open("data/probe.json"))}
UA = {"User-Agent": "cuny.apievangelist.com WordPress type check (one request per 30s)"}


def get(url):
    time.sleep(30)
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60)
        return r.status, json.loads(r.read().decode("utf-8", "replace")), r.headers.get("X-WP-Total")
    except urllib.error.HTTPError as e:
        return e.code, None, None
    except Exception as e:
        return 0, str(e)[:120], None


out = {"checked": datetime.datetime.now().isoformat(timespec="minutes"), "colleges": {}}
for s in SLUGS:
    root = ((P.get(s) or {}).get("wordpress") or {}).get("url")
    rec = out["colleges"][s] = {"root": root, "types": []}
    if not root:
        rec["error"] = "no WordPress root in probe.json"; continue
    st, types, _ = get(root.rstrip("/") + "/wp/v2/types")
    rec["typesStatus"] = st
    if not isinstance(types, dict):
        rec["error"] = types; continue
    for k, t in types.items():
        if k in CORE or not t.get("rest_base"):
            continue
        st2, items, total = get(root.rstrip("/") + f"/wp/v2/{t['rest_base']}?per_page=1&_fields=id,date,title,link")
        first = items[0] if isinstance(items, list) and items else None
        rec["types"].append({"type": k, "name": t.get("name"), "restBase": t["rest_base"], "status": st2, "total": int(total) if total else None,
                             "newest": {"date": first.get("date"), "title": (first.get("title") or {}).get("rendered"), "link": first.get("link")} if first else None})
    print(s, rec.get("typesStatus"), [(t["type"], t["total"]) for t in rec["types"]], flush=True)
json.dump(out, open("data/wp-types.json", "w"), indent=1)
print("wrote data/wp-types.json")
