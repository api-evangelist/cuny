#!/usr/bin/env python3
"""Hourly CO2 (and water vapour) averages from CCNY's Optical Remote Sensing Lab (ORSL) archive.

Source: https://datadb.noaacrest.org/public/ORSL/Archived_CO2+H2O/<year>/[data/]  (public, no login, no robots.txt)
One LI-COR LI-850 gas analyzer at the Shed Lab on CCNY's Administration Building roof, readings every
1-30 seconds since May 2022, tab-separated: logger date, logger time, CO2 umol/mol, H2O mmol/mol, ...

AVERAGES ONLY: the archive states no terms, so the raw readings stay with the lab and are linked.
Readings are rolled up to minute means first (overlapping files: the later file wins), then to hours.
Files are cached outside the repo; only new or changed files are fetched, one request every DELAY s.

The files carry no time zone. CLOCK says how the logger clock is read; it was set from the shape of
the daily CO2 cycle (see the note written into data/air-quality-co2.json).

Writes data/air-quality-co2-hourly.csv and data/air-quality-co2.json.
"""
import csv, datetime, json, re, statistics, sys, time, urllib.request
from collections import defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://datadb.noaacrest.org/public/ORSL/Archived_CO2+H2O/"
CACHE = Path.home() / "Library" / "Caches" / "cuny-orsl" / "co2"
DELAY = 15
UA = {"User-Agent": "Mozilla/5.0 (compatible; cuny.apievangelist.com research)"}
NY = ZoneInfo("America/New_York")
CLOCK = "local"   # "local" = America/New_York wall clock, "utc" = UTC; set after checking the diurnal cycle
SITE = {"id": "ccny-shed", "name": "Shed Lab, Administration Building roof, City College of New York",
        "lat": 40.819732, "lon": -73.948239, "instrument": "LI-COR LI-850 CO2/H2O gas analyzer",
        "resolution": "1 to 30 second readings, averaged here to the hour"}
CO2_LO, CO2_HI = 350.0, 1500.0   # umol/mol; outside this is an instrument fault, not air
H2O_LO, H2O_HI = 0.0, 60.0       # mmol/mol
_last = [0.0]


def get(url):
    wait = DELAY - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=600) as r:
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
    files = []
    for y, _, _ in listing(BASE):
        if not re.fullmatch(r"\d{4}/", y):
            continue
        for h, mod, size in listing(BASE + y):
            if h == "data/":
                for h2, mod2, size2 in listing(BASE + y + h):
                    if h2.lower().endswith(".txt"):
                        files.append((y + h + h2, mod2, size2))
            elif h.lower().endswith(".txt"):
                files.append((y + h, mod, size))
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


def read_minutes(files):
    """logger-clock minute -> (co2 mean, h2o mean, samples); later files (by name) win on overlap."""
    minute, bad, dup = {}, 0, 0
    for key, _, _ in sorted(files, key=lambda f: f[0].rsplit("/", 1)[-1]):
        acc = defaultdict(lambda: [0.0, 0.0, 0])
        with open(CACHE / key, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                p = line.split("\t")
                if len(p) < 4 or not p[0][:1].isdigit():
                    continue
                try:
                    d = datetime.datetime.strptime(p[0].strip() + " " + p[1].strip(), "%Y-%m-%d %H:%M:%S")
                    c, w = float(p[2]), float(p[3])
                except ValueError:
                    continue
                if not (CO2_LO <= c <= CO2_HI and H2O_LO <= w <= H2O_HI):
                    bad += 1
                    continue
                a = acc[d.replace(second=0)]
                a[0] += c; a[1] += w; a[2] += 1
        for k, (c, w, n) in acc.items():
            if k in minute:
                dup += 1
            minute[k] = (c / n, w / n, n)
    return minute, bad, dup


def to_utc(k):
    if CLOCK == "utc":
        return k.replace(tzinfo=datetime.timezone.utc)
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
    today = datetime.date.today().isoformat()

    with open(ROOT / "data" / "air-quality-co2-hourly.csv", "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["site", "pollutant", "year", "month", "hourUtc", "hourLocal", "mean", "min", "max",
                     "h2oMean", "minutes", "unit", "source", "retrieved"])
        for hr in sorted(hourly):
            vals = hourly[hr]
            co2 = [v[0] for v in vals]
            loc = hr.astimezone(NY)
            wr.writerow([SITE["id"], "CO2", str(loc.year), loc.strftime("%Y-%m"), hr.strftime("%Y-%m-%dT%H:00Z"),
                         loc.strftime("%Y-%m-%dT%H:00%z"), round(statistics.fmean(co2), 2), round(min(co2), 2),
                         round(max(co2), 2), round(statistics.fmean(v[1] for v in vals), 3), len(vals),
                         "ppm", BASE, today])

    first, last = to_utc(min(minute)), to_utc(max(minute))
    by_year = defaultdict(int)
    for hr in hourly:
        by_year[hr.astimezone(NY).year] += 1
    out = {"retrieved": today, "site": SITE, "pollutant": "CO2", "unit": "ppm",
           "firstReadingUtc": first.strftime("%Y-%m-%dT%H:%MZ"), "lastReadingUtc": last.strftime("%Y-%m-%dT%H:%MZ"),
           "minutes": len(minute), "hours": len(hourly), "hoursByYear": dict(sorted(by_year.items())),
           "rows": len(hourly), "files": len(files), "overlappingMinutes": dup, "outOfRange": bad,
           "source": BASE, "contact": "CCNY Optical Remote Sensing Lab (NOAA CESSRST)",
           "terms": "None stated by the archive. Averages only are published here; the raw readings stay with the lab.",
           "clock": CLOCK,
           "note": ("The files carry no time zone; the logger clock is read as New York local time, because the "
                    "daily CO2 cycle peaks in the early morning and bottoms out mid-afternoon local time when read "
                    "that way. mean/min/max are over minute means; minutes = minutes with readings (of 60). "
                    "h2oMean is water vapour in mmol/mol."),
           "caveat": ("Uncorrected: values are as the analyzer recorded them. From about May 2024 to mid-2025 they read "
                      "20 to 40 ppm lower than the same months in 2022-23 and 2026, with summer minimums below the global "
                      "background (~420 ppm), which points to calibration drift. The archive does not document a "
                      "calibration, so treat that period with care.")}
    (ROOT / "data" / "air-quality-co2.json").write_text(json.dumps(out, indent=1))
    print(f"{len(minute):,} minutes ({dup:,} overlapping, {bad:,} out of range) -> {len(hourly):,} hours; "
          f"{first:%Y-%m-%d %H:%M} .. {last:%Y-%m-%d %H:%M} UTC")


if __name__ == "__main__":
    main()
