#!/usr/bin/env python3
"""Hourly and daily NO2 averages from CCNY's Optical Remote Sensing Lab (ORSL) archive.

Source: https://datadb.noaacrest.org/public/ORSL/Archived_NO2/<year>/  (public, no login, no robots.txt)
One Teledyne T500U analyzer at the Shed Lab / NYSDEC site on CCNY's Administration Building roof,
1-minute averages since 2018, plain text: local time, UTC time, NO2 ppb.

We publish AVERAGES ONLY, not the minute readings: the archive states no terms, so the raw files
stay with the lab and are linked, not copied. Files are cached outside the repo and only new or
changed files are downloaded, one request every DELAY seconds.

Writes data/air-quality-no2-hourly.csv, data/air-quality-no2-daily.csv, data/air-quality.json.
"""
import csv, datetime, json, re, statistics, sys, time, urllib.request
from collections import defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://datadb.noaacrest.org/public/ORSL/Archived_NO2/"
CACHE = Path.home() / "Library" / "Caches" / "cuny-orsl" / "no2"
DELAY = 15
UA = {"User-Agent": "Mozilla/5.0 (compatible; cuny.apievangelist.com research)"}
NY = ZoneInfo("America/New_York")
SITE = {"id": "ccny-shed", "name": "Shed Lab / NYSDEC site, Administration Building roof, City College of New York",
        "lat": 40.819732, "lon": -73.948239, "instrument": "Teledyne T500U (CAPS NO2)", "resolution": "1-minute average"}
LO, HI = -5.0, 500.0   # ppb outside this is an instrument fault, not air
_last = [0.0]


def get(url, rng=None):
    wait = DELAY - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=300) as r:
        _last[0] = time.time()
        return r.read()


def listing(url):
    t = get(url).decode("utf-8", "replace")
    return re.findall(r'<a href="([^"?][^"]*)">[^<]*</a>\s*([0-9]{4}-[0-9]{2}-[0-9]{2} [0-9:]+)\s+(\S+)', t)


def parse_ts(s):
    s = s.strip()
    for fmt in ("%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M"):
        try:
            return datetime.datetime.strptime(s, fmt)
        except ValueError:
            pass
    return None


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    manifest_p = CACHE / "manifest.json"
    manifest = json.loads(manifest_p.read_text()) if manifest_p.exists() else {}
    files = []
    years = [h.rstrip("/") for h, _, _ in listing(BASE) if re.fullmatch(r"\d{4}/", h)]
    for y in years:
        for h, mod, size in listing(BASE + y + "/"):
            if h.lower().endswith((".txt", ".csv", ".dat")):
                files.append((y, h, mod, size))
    fetched = 0
    for y, h, mod, size in files:
        key = f"{y}/{h}"
        local = CACHE / y / h
        if manifest.get(key) == mod and local.exists():
            continue
        local.parent.mkdir(parents=True, exist_ok=True)
        local.write_bytes(get(BASE + key))
        manifest[key] = mod
        fetched += 1
        print(f"  fetched {key} ({size})", flush=True)
    manifest_p.write_text(json.dumps(manifest, indent=1))
    print(f"{len(files)} files listed, {fetched} fetched", flush=True)

    minute = {}           # UTC minute -> ppb (last file wins on overlap)
    bad = dup = 0
    for y, h, mod, size in sorted(files):
        for line in (CACHE / y / h).read_text("utf-8", "replace").splitlines():
            parts = [p.strip() for p in line.split(",")]
            if len(parts) < 3:
                continue
            utc = parse_ts(parts[1])
            if utc is None:
                continue
            try:
                v = float(parts[2])
            except ValueError:
                continue
            if not (LO <= v <= HI):
                bad += 1
                continue
            k = utc.replace(second=0)
            if k in minute:
                dup += 1
            minute[k] = v
    if not minute:
        sys.exit("no readings parsed")

    hourly, daily = defaultdict(list), defaultdict(list)
    for k, v in minute.items():
        u = k.replace(tzinfo=datetime.timezone.utc)
        hourly[u.replace(minute=0)].append(v)
        daily[u.astimezone(NY).date()].append(v)
    today = datetime.date.today().isoformat()
    src = BASE

    def stats(vals):
        return round(statistics.fmean(vals), 2), round(min(vals), 2), round(max(vals), 2), len(vals)

    with open(ROOT / "data" / "air-quality-no2-hourly.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["site", "pollutant", "year", "month", "hourUtc", "hourLocal", "mean", "min", "max", "minutes", "unit", "source", "retrieved"])
        for hr in sorted(hourly):
            m, lo, hi, n = stats(hourly[hr])
            loc = hr.astimezone(NY)
            w.writerow([SITE["id"], "NO2", str(loc.year), loc.strftime("%Y-%m"), hr.strftime("%Y-%m-%dT%H:00Z"), hr.astimezone(NY).strftime("%Y-%m-%dT%H:00%z"),
                        m, lo, hi, n, "ppb", src, today])
    with open(ROOT / "data" / "air-quality-no2-daily.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["site", "pollutant", "year", "month", "date", "mean", "min", "max", "minutes", "completeness", "unit", "source", "retrieved"])
        for d in sorted(daily):
            m, lo, hi, n = stats(daily[d])
            w.writerow([SITE["id"], "NO2", str(d.year), d.strftime("%Y-%m"), d.isoformat(), m, lo, hi, n, round(n / 1440, 3), "ppb", src, today])

    first, last = min(minute), max(minute)
    years_n = defaultdict(int)
    for d in daily:
        years_n[d.year] += 1
    out = {"retrieved": today, "site": SITE, "pollutant": "NO2", "unit": "ppb",
           "firstReadingUtc": first.isoformat() + "Z", "lastReadingUtc": last.isoformat() + "Z",
           "minutes": len(minute), "hours": len(hourly), "days": len(daily), "daysByYear": dict(sorted(years_n.items())),
           "rows": len(hourly), "dailyRows": len(daily), "files": len(files), "overlappingMinutes": dup, "outOfRange": bad,
           "source": src, "contact": "Yonghua Wu, CCNY (named in the archive's readme_NO2data.txt)",
           "terms": "None stated by the archive. Averages only are published here; the minute readings stay with the lab.",
           "note": "Hourly in UTC; daily by New York local date. completeness = minutes present / 1440."}
    (ROOT / "data" / "air-quality.json").write_text(json.dumps(out, indent=1))
    print(f"{len(minute):,} minutes ({dup:,} overlapping, {bad} out of range) -> {len(hourly):,} hours, {len(daily):,} days; "
          f"{first} .. {last} UTC")


if __name__ == "__main__":
    main()
