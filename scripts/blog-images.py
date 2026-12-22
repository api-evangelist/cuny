#!/usr/bin/env python3
"""Blog images for CUNY Exploration: the "campus constellation".

NYC Exploration uses black-and-white line drawings of skyline and street. CUNY's are
the opposite: a deep-blue field with every CUNY college plotted at its real location
(NY Open Data irqs-74ez, data/campus-points.json), linked into a network. The colleges a post
names glow gold; the rest stay pale. Seeded by slug, so every post differs and re-runs are stable.

Writes blog/images/<slug>.svg (1200x420 banner) and blog/images/<slug>-card.png (1200x630,
with the title) for every post in blog/posts.json, and sets image/card on each entry.
Run from the repo root: python3 scripts/blog-images.py  (needs node + sharp; see svg2png below)
"""
import hashlib, html, json, math, os, random, re, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
NAVY, DEEP, GOLD, PALE, GRID = "#16306a", "#0d1f47", "#e8b22a", "#9fb8e8", "#2a4a8c"
PTS = json.load(open("data/campus-points.json"))
COLS = {c["slug"]: c for c in json.load(open("data/colleges.json"))}
SHARP = os.path.expanduser("~/Github/new-york/nyc/scripts/svg2png.mjs")


def mentioned(text):
    """College slugs a post names, by any of the names it goes by (longest names first)."""
    found = set()
    def flat(v):
        return [x for i in v for x in flat(i)] if isinstance(v, (list, tuple)) else list(v.values()) and flat(list(v.values())) if isinstance(v, dict) else [v]
    names = sorted(((n, s) for s, c in COLS.items() for n in set(flat([c["name"], c.get("names", {})])) if isinstance(n, str) and len(n) > 9 and n.upper() != n and "Office" not in n),
                   key=lambda x: -len(x[0]))
    low = text.lower()
    for n, s in names:
        if n.lower() in low:
            found.add(s)
    for s, short in [("ccny", "city college"), ("graduate-center", "graduate center"), ("medicine", "school of medicine"), ("brooklyn", "brooklyn college")]:
        if short in low:
            found.add(s)
    return found & set(PTS)


def project(w, h, pad, x_from=0):
    lats = [p[0] for p in PTS.values()]; lons = [p[1] for p in PTS.values()]
    k = math.cos(math.radians(40.72))
    x0, x1, y0, y1 = min(lons) * k, max(lons) * k, min(lats), max(lats)
    s = min((w - x_from - 2 * pad[0]) / (x1 - x0), (h - 2 * pad[1]) / (y1 - y0))
    ox = x_from + (w - x_from - (x1 - x0) * s) / 2; oy = (h - (y1 - y0) * s) / 2
    return {slug: (ox + (lon * k - x0) * s, h - oy - (lat - y0) * s) for slug, (lat, lon, _) in PTS.items()}


def art(slug, lit, w, h, pad, x_from=0):
    rnd = random.Random(int(hashlib.md5(slug.encode()).hexdigest()[:8], 16))
    P = project(w, h, pad, x_from)
    e = [f'<rect width="{w}" height="{h}" fill="{NAVY}"/>',
         f'<radialGradient id="g" cx="{rnd.uniform(.3, .7):.2f}" cy="{rnd.uniform(.3, .7):.2f}" r=".8"><stop offset="0" stop-color="{NAVY}"/><stop offset="1" stop-color="{DEEP}"/></radialGradient>',
         f'<rect width="{w}" height="{h}" fill="url(#g)"/>']
    step = 24
    for gx in range(step // 2, w, step):  # a quiet dot grid, the "data" ground
        for gy in range(step // 2, h, step):
            if rnd.random() < .55:
                e.append(f'<circle cx="{gx}" cy="{gy}" r="1" fill="{GRID}"/>')
    # network: each campus to its k nearest, k varies by post
    k = rnd.choice([2, 3, 3, 4])
    edges = set()
    for a, pa in P.items():
        near = sorted((math.dist(pa, pb), b) for b, pb in P.items() if b != a)[:k]
        for _, b in near:
            edges.add(tuple(sorted((a, b))))
    for a, b in sorted(edges):
        hot = a in lit and b in lit
        (x1, y1), (x2, y2) = P[a], P[b]
        e.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{GOLD if hot else PALE}" stroke-opacity="{.85 if hot else .28}" stroke-width="{2 if hot else 1.1}"/>')
    # rings around lit colleges, then the nodes
    for s in sorted(lit):
        x, y = P[s]
        for r, op in ((26, .12), (16, .22)):
            e.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{GOLD}" fill-opacity="{op}"/>')
    for s, (x, y) in P.items():
        kind = PTS[s][2]
        r = 7 if s in lit else (5 if "Senior" in kind or "Comprehensive" in kind else 4)
        fill = GOLD if s in lit else ("#ffffff" if "Community" not in kind else PALE)
        shape = (f'<rect x="{x - r:.1f}" y="{y - r:.1f}" width="{2 * r}" height="{2 * r}" transform="rotate(45 {x:.1f} {y:.1f})" fill="{fill}"/>'
                 if "Graduate" in kind or "Honors" in kind else f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}"/>')
        e.append(shape)
    return e


def wrap(t, n):
    out, cur = [], ""
    for wd in t.split():
        if len(cur) + len(wd) + 1 > n:
            out.append(cur); cur = wd
        else:
            cur = (cur + " " + wd).strip()
    return out + [cur]


posts = json.load(open("blog/posts.json"))
os.makedirs("blog/images", exist_ok=True)
for p in posts:
    text = open("blog/" + p["file"]).read()
    lit = mentioned(p["title"] + " " + text)
    s = p["slug"]
    banner = art(s, lit, 1200, 420, (60, 40))
    open(f"blog/images/{s}.svg", "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 420" width="1200" height="420">{"".join(banner)}</svg>')
    # card: the constellation on the right, the title on the left
    card = art(s, lit, 1200, 630, (40, 50), x_from=600)
    card = card[:3] + ['<linearGradient id="p" x1="0" x2="1"><stop offset=".75" stop-color="#0d1f47" stop-opacity=".75"/><stop offset="1" stop-color="#0d1f47" stop-opacity="0"/></linearGradient>', '<rect width="700" height="630" fill="url(#p)"/>'] + card[3:]
    lines = wrap(p["title"], 22)[:4]
    ty = 315 - (len(lines) * 62) / 2 + 40
    card.append(f'<text x="64" y="96" font-family="Helvetica, Arial, sans-serif" font-size="22" letter-spacing="3" fill="{GOLD}" font-weight="700">CUNY EXPLORATION</text>')
    card += [f'<text x="64" y="{ty + i * 62:.0f}" font-family="Helvetica, Arial, sans-serif" font-size="52" font-weight="700" fill="#ffffff">{html.escape(l)}</text>' for i, l in enumerate(lines)]
    card.append(f'<text x="64" y="566" font-family="Helvetica, Arial, sans-serif" font-size="20" fill="{PALE}">cuny.apievangelist.com · Kin Lane, API Evangelist</text>')
    svg = f"blog/images/{s}-card.svg"
    open(svg, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630" width="1200" height="630">{"".join(card)}</svg>')
    subprocess.run(["node", SHARP, svg, f"blog/images/{s}-card.png", "1200", "630"], check=True, capture_output=True)
    os.remove(svg)
    p["image"], p["card"] = f"images/{s}.svg", f"images/{s}-card.png"
    print(s, "lit:", ",".join(sorted(lit)) or "-")
json.dump(posts, open("blog/posts.json", "w"), separators=(",", ":"))
