#!/usr/bin/env python3
"""Hourly and daily ozone averages from CCNY's Optical Remote Sensing Lab (ORSL) archive, CCNY Shed site.

Source: https://datadb.noaacrest.org/public/ORSL/Archived_Ozone/  (public, no login, no robots.txt)
A 2B Technologies 202/205 ozone monitor at the Shed Lab on CCNY's Administration Building roof, 1-minute
averages, warm season (roughly April/May to September) 2023-2026. Format, per the archive's
readme_coast_O3.txt: comma-separated, column 2 ozone ppb, second-to-last column date day/month/year,
last column local time (EDT). Some files carry a 5-line header block, some none; some are uploaded
twice (.csv and .txt). The Long Island (2018-19), Lamont (2023) and 2020 Aeronomy Lab files are
other sites and are not read.

AVERAGES ONLY: the archive states no terms, so the minute readings stay with the lab and are linked.
Daily rows carry the mean, the highest hourly mean, and the highest 8-hour average (the measure the
federal ozone standard uses): the max over 8-hour windows starting that day with at least 6 valid hours.

Writes data/air-quality-o3-hourly.csv, data/air-quality-o3-daily.csv, data/air-quality-o3.json.
"""
import csv, datetime, json, re, statistics, sys, time, urllib.request
from collections import defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://datadb.noaacrest.org/public/ORSL/Archived_Ozone/"
DIRS = ["2023/CCNY_Shed/", "2024/", "2025/", "2026/"]   # Shed site only; 2027/ and later are picked up below
CACHE = Path.home() / "Library" / "Caches" / "cuny-orsl" / "o3"
DELAY = 15
UA = {"User-Agent": "Mozilla/5.0 (compatible; cuny.apievangelist.com research)"}
NY = ZoneInfo("America/New_York")
SITE = {"id": "ccny-shed", "name": "Shed Lab, Administration Building roof, City College of New York",
        "lat": 40.819732, "lon": -73.948239, "instrument": "2B Technologies 202/205 ozone monitor",
        "resolution": "1-minute average, warm season"}
LO, HI = -2.0, 250.0   # ppb outside this is an instrument fault, not air
HOUR_OK = 45           # minutes for an hour to count toward the 8-hour average
_last = [0.0]


def get(url):
    wait = DELAY - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=300) as r:
        data = r.read()
    _last[0] = time.time()
    return data


def listing(url):
    t = get(url).decode("utf-8", "replace")
    return re.findall(r'<a href="([^"?][^"]*)">[^<]*</a>\s*([0-9]{4}-[0-9]{2}-[0-9]{2} [0-9:]+)\s+(\S+)', t)


def fetch():
    CACHE.mkdir(parents=True, exist_ok=True)
    manifest_p = CACHE / "manifest.json"
    manifest = json.loads(manifest_p.read_text()) if manifest_p.exists() else {}
    dirs = list(DIRS) + [h for h, _, _ in listing(BASE) if re.fullmatch(r"20[2-9]\d/", h) and int(h[:4]) > 2026]
    files = []
    for d in dirs:
        for h, mod, size in listing(BASE + d):
            if h.lower().endswith((".csv", ".txt")) and "readme" not in h.lower():
                files.append((d + h, mod, size))
    fetched = 0
    for key, mod, size in files:
        local = CACHE / key
        if manifest.get(key) == mod and local.exists():
            continue
        local.parent.mkdir(parents=True, exist_ok=True)
        local.write_bytes(get(BASE + key))
        manifest[key] = mod
        manifest_p.write_text(json.dumps(manifest, indent=1))
        fetched += 1
        print(f"  fetched {key} ({size})", flush=True)
    print(f"{len(files)} files listed, {fetched} fetched", flush=True)
    return files


def parse_dt(d, t):
    d, t = d.strip(), t.strip()
    for fmt in ("%d/%m/%Y %H:%M:%S", "%d/%m/%y %H:%M:%S"):
        try:
            return datetime.datetime.strptime(d + " " + t, fmt)
        except ValueError:
            pass
    return None


def read_minutes(files):
    """local minute -> ppb; later files (by name) win on overlap."""
    minute, bad, dup = {}, 0, 0
    for key, _, _ in sorted(files, key=lambda f: f[0].rsplit("/", 1)[-1]):
        seen = {}
        for line in (CACHE / key).read_text("utf-8", "replace").splitlines():
            p = line.split(",")
            if len(p) < 4 or not p[0].strip().isdigit():
                continue
            k = parse_dt(p[-2], p[-1])
            if k is None:
                continue
            try:
                v = float(p[1])
            except ValueError:
                continue
            if not (LO <= v <= HI):
                bad += 1
                continue
            seen[k.replace(second=0)] = v
        for k, v in seen.items():
            if k in minute:
                dup += 1
            minute[k] = v
    return minute, bad, dup


def to_utc(k):
    return k.replace(tzinfo=NY).astimezone(datetime.timezone.utc)


def main():
    files = fetch()
    if "--fetch-only" in sys.argv:
        return
    minute, bad, dup = read_minutes(files)
    if not minute:
        sys.exit("no readings parsed")
    hourly = defaultdict(list)
    for k, v in minute.items():
        hourly[to_utc(k).replace(minute=0)].append(v)
    hmean = {h: statistics.fmean(v) for h, v in hourly.items()}
    today = datetime.date.today().isoformat()

    with open(ROOT / "data" / "air-quality-o3-hourly.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["site", "pollutant", "year", "month", "hourUtc", "hourLocal", "mean", "min", "max", "minutes", "unit", "source", "retrieved"])
        for hr in sorted(hourly):
            v = hourly[hr]; loc = hr.astimezone(NY)
            w.writerow([SITE["id"], "O3", str(loc.year), loc.strftime("%Y-%m"), hr.strftime("%Y-%m-%dT%H:00Z"), loc.strftime("%Y-%m-%dT%H:00%z"),
                        round(hmean[hr], 2), round(min(v), 2), round(max(v), 2), len(v), "ppb", BASE, today])

    days = defaultdict(list)          # local date -> [(utc hour, minutes)]
    for hr, v in hourly.items():
        days[hr.astimezone(NY).date()].append(hr)
    good = {h for h, v in hourly.items() if len(v) >= HOUR_OK}
    with open(ROOT / "data" / "air-quality-o3-daily.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["site", "pollutant", "year", "month", "date", "mean", "maxHour", "max8Hour", "hours", "minutes", "completeness", "unit", "source", "retrieved"])
        for d in sorted(days):
            vals = [x for hr in days[d] for x in hourly[hr]]
            best8 = None
            for start in days[d]:
                win = [start + datetime.timedelta(hours=i) for i in range(8)]
                ok = [hmean[h] for h in win if h in good]
                if len(ok) >= 6:
                    a = statistics.fmean(ok)
                    best8 = a if best8 is None else max(best8, a)
            w.writerow([SITE["id"], "O3", str(d.year), d.strftime("%Y-%m"), d.isoformat(), round(statistics.fmean(vals), 2),
                        round(max(hmean[h] for h in days[d]), 2), "" if best8 is None else round(best8, 2),
                        len(days[d]), len(vals), round(len(vals) / 1440, 3), "ppb", BASE, today])

    first, last = to_utc(min(minute)), to_utc(max(minute))
    by_year = defaultdict(int)
    for d in days:
        by_year[d.year] += 1
    out = {"retrieved": today, "site": SITE, "pollutant": "O3", "unit": "ppb",
           "firstReadingUtc": first.strftime("%Y-%m-%dT%H:%MZ"), "lastReadingUtc": last.strftime("%Y-%m-%dT%H:%MZ"),
           "minutes": len(minute), "hours": len(hourly), "days": len(days), "daysByYear": dict(sorted(by_year.items())),
           "rows": len(hourly), "dailyRows": len(days), "files": len(files), "overlappingMinutes": dup, "outOfRange": bad,
           "source": BASE, "contact": "Yonghua Wu, CCNY (named in the archive's readme_coast_O3.txt)",
           "terms": "None stated by the archive. Averages only are published here; the minute readings stay with the lab.",
           "note": ("Warm season only (no readings October to March). The files label time EDT and are read as New York "
                    "local time. Daily max8Hour is the highest 8-hour average among windows starting that day with at "
                    "least 6 hours of 45+ minutes; blank when no window qualifies.")}
    (ROOT / "data" / "air-quality-o3.json").write_text(json.dumps(out, indent=1))
    print(f"{len(minute):,} minutes ({dup:,} overlapping, {bad:,} out of range) -> {len(hourly):,} hours, {len(days):,} days; "
          f"{first:%Y-%m-%d %H:%M} .. {last:%Y-%m-%d %H:%M} UTC")


if __name__ == "__main__":
    main()
