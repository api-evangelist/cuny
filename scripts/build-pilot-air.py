"""Build the CCNY air-quality pilot: OpenAPI contract and schemas from data/air-quality.json.

The Optical Remote Sensing Lab (ORSL) archive states no terms, so this pilot serves AVERAGES ONLY:
hourly and daily NO2 computed by scripts/orsl-no2.py, hourly CO2 by scripts/orsl-co2.py, hourly and daily ozone by scripts/orsl-o3.py. The minute readings stay with the lab and
are linked, not copied. Particle counts are design operations for now."""
import json, os, yaml, pathlib
os.chdir(pathlib.Path(__file__).resolve().parent.parent)
D = "pilots/ccny-air"
A = json.load(open("data/air-quality.json"))
C = json.load(open("data/air-quality-co2.json")) if os.path.exists("data/air-quality-co2.json") else None
O = json.load(open("data/air-quality-o3.json")) if os.path.exists("data/air-quality-o3.json") else None
os.makedirs(f"{D}/schemas", exist_ok=True)
CITE = ("Optical Remote Sensing Laboratory, NOAA CESSRST, The City College of New York. "
        "https://datadb.noaacrest.org/public/ORSL/ (accessed <date>). Averages computed by API Evangelist.")
num = {"type": "number"}
S = {
 "air-quality-site": {"title": "Air-quality site", "description": "One row per site and pollutant: where and with what the lab measures, and the coverage of the readings averaged here.",
   "type": "object", "properties": {"id": {"type": "string"}, "name": {"type": "string"}, "pollutant": {"type": "string"}, "instrument": {"type": "string"},
     "resolution": {"type": "string"}, "lat": {"type": "string"}, "lon": {"type": "string"}, "unit": {"type": "string"},
     "firstReadingUtc": {"type": "string"}, "lastReadingUtc": {"type": "string"}, "hours": {"type": "string"},
     "source": {"type": "string", "format": "uri"}, "retrieved": {"type": "string", "format": "date"}},
   "x-source": {"kind": "html", "url": A["source"], "snapshot": "https://cuny.apievangelist.com/data/air-quality-sites.csv",
                "map": {k: k.lower() for k in ["id", "name", "pollutant", "instrument", "resolution", "lat", "lon", "unit", "firstReadingUtc", "lastReadingUtc", "hours", "source", "retrieved"]}}},
 "no2-hourly": {"title": "NO2 hourly average", "description": "Mean, minimum and maximum of the lab's 1-minute NO2 readings in one UTC hour. minutes says how many readings the hour holds (60 is complete).",
   "type": "object", "properties": {"site": {"type": "string"}, "pollutant": {"const": "NO2"}, "year": {"type": "string"}, "month": {"type": "string", "description": "YYYY-MM, New York local"},
     "hourUtc": {"type": "string"}, "hourLocal": {"type": "string"}, "mean": {"type": "string"}, "min": {"type": "string"}, "max": {"type": "string"},
     "minutes": {"type": "string"}, "unit": {"const": "ppb"}, "source": {"type": "string", "format": "uri"}, "retrieved": {"type": "string", "format": "date"}},
   "x-source": {"kind": "html", "url": A["source"], "snapshot": "https://cuny.apievangelist.com/data/air-quality-no2-hourly.csv",
                "map": {k: k.lower() for k in ["site", "pollutant", "year", "month", "hourUtc", "hourLocal", "mean", "min", "max", "minutes", "unit", "source", "retrieved"]}}},
 "no2-daily": {"title": "NO2 daily average", "description": "Mean, minimum and maximum of the lab's 1-minute NO2 readings on one New York local date. completeness is minutes present / 1440.",
   "type": "object", "properties": {"site": {"type": "string"}, "pollutant": {"const": "NO2"}, "year": {"type": "string"}, "month": {"type": "string"}, "date": {"type": "string", "format": "date"},
     "mean": {"type": "string"}, "min": {"type": "string"}, "max": {"type": "string"}, "minutes": {"type": "string"}, "completeness": {"type": "string"},
     "unit": {"const": "ppb"}, "source": {"type": "string", "format": "uri"}, "retrieved": {"type": "string", "format": "date"}},
   "x-source": {"kind": "html", "url": A["source"], "snapshot": "https://cuny.apievangelist.com/data/air-quality-no2-daily.csv",
                "map": {k: k.lower() for k in ["site", "pollutant", "year", "month", "date", "mean", "min", "max", "minutes", "completeness", "unit", "source", "retrieved"]}}},
}
SITE_COLS = ["id", "name", "pollutant", "instrument", "resolution", "lat", "lon", "unit", "firstReadingUtc", "lastReadingUtc", "hours", "source", "retrieved"]
import csv
with open("data/air-quality-sites.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(SITE_COLS)
    for X in [A] + [x for x in (C, O) if x]:
        w.writerow([X["site"]["id"], X["site"]["name"], X["pollutant"], X["site"]["instrument"], X["site"]["resolution"], X["site"]["lat"], X["site"]["lon"],
                    X["unit"], X["firstReadingUtc"], X["lastReadingUtc"], X["hours"], X["source"], X["retrieved"]])
CO2_COLS = ["site", "pollutant", "year", "month", "hourUtc", "hourLocal", "mean", "min", "max", "h2oMean", "minutes", "unit", "source", "retrieved"]
if C:
    S["co2-hourly"] = {"title": "CO2 hourly average", "description": "Mean, minimum and maximum of the lab's CO2 readings (rolled up to minute means) in one UTC hour, with mean water vapour. minutes says how many minutes hold readings (60 is complete). The logger clock carries no time zone and is read as New York local time.",
   "type": "object", "properties": {"site": {"type": "string"}, "pollutant": {"const": "CO2"}, "year": {"type": "string"}, "month": {"type": "string", "description": "YYYY-MM, New York local"},
     "hourUtc": {"type": "string"}, "hourLocal": {"type": "string"}, "mean": {"type": "string"}, "min": {"type": "string"}, "max": {"type": "string"},
     "h2oMean": {"type": "string", "description": "water vapour, mmol/mol"}, "minutes": {"type": "string"}, "unit": {"const": "ppm"},
     "source": {"type": "string", "format": "uri"}, "retrieved": {"type": "string", "format": "date"}},
   "x-source": {"kind": "html", "url": C["source"], "snapshot": "https://cuny.apievangelist.com/data/air-quality-co2-hourly.csv",
                "map": {k: k.lower() for k in CO2_COLS}}}
O3H = ["site", "pollutant", "year", "month", "hourUtc", "hourLocal", "mean", "min", "max", "minutes", "unit", "source", "retrieved"]
O3D = ["site", "pollutant", "year", "month", "date", "mean", "maxHour", "max8Hour", "hours", "minutes", "completeness", "unit", "source", "retrieved"]
if O:
    st = {"type": "string"}
    S["o3-hourly"] = {"title": "Ozone hourly average", "description": "Mean, minimum and maximum of the lab's 1-minute ozone readings in one UTC hour. minutes says how many readings the hour holds (60 is complete). Warm season only.",
       "type": "object", "properties": {**{k: st for k in O3H}, "pollutant": {"const": "O3"}, "unit": {"const": "ppb"}},
       "x-source": {"kind": "html", "url": O["source"], "snapshot": "https://cuny.apievangelist.com/data/air-quality-o3-hourly.csv", "map": {k: k.lower() for k in O3H}}}
    S["o3-daily"] = {"title": "Ozone daily summary", "description": "Ozone on one New York local date: mean, highest hourly mean (maxHour), and highest 8-hour average (max8Hour, windows starting that day with at least 6 hours of 45+ minutes; blank when none qualifies), the measure the federal ozone standard uses. Not a regulatory value.",
       "type": "object", "properties": {**{k: st for k in O3D}, "pollutant": {"const": "O3"}, "unit": {"const": "ppb"}, "date": {"type": "string", "format": "date"}},
       "x-source": {"kind": "html", "url": O["source"], "snapshot": "https://cuny.apievangelist.com/data/air-quality-o3-daily.csv", "map": {k: k.lower() for k in O3D}}}
for k, v in S.items():
    json.dump({"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": f"https://cuny.apievangelist.com/{D}/schemas/{k}.json", **v},
              open(f"{D}/schemas/{k}.json", "w"), indent=1)

LIVE = "https://api.nyc.apievangelist.com/cuny"
def op(oid, summ, status, src, ref=None, params=()):
    o = {"operationId": oid, "summary": summ, "tags": ["Air quality"], "x-status": status, "x-source": src}
    if params:
        o["parameters"] = [{"name": p, "in": "query", "schema": {"type": "string"}} for p in params] + \
                          [{"name": "limit", "in": "query", "schema": {"type": "integer", "maximum": 1000}}, {"name": "cursor", "in": "query", "schema": {"type": "string"}}]
    o["responses"] = {"200": {"description": "OK", **({"content": {"application/json": {"schema": {"type": "object", "properties": {
        "data": {"type": "array", "items": {"$ref": f"schemas/{ref}.json"}}}}}}} if ref else {})}}
    return o

api = {"openapi": "3.1.0",
 "info": {"title": "CCNY Air Quality API", "version": "0.3.0",
   "description": (f"Hourly and daily NO2 and ozone averages, and hourly CO2 averages, from the Optical Remote Sensing Laboratory (NOAA CESSRST) at The City College of New York: analyzers on the "
                   f"Administration Building roof; NO2 1-minute readings from {A['firstReadingUtc'][:10]} to {A['lastReadingUtc'][:10]}" + (f", CO2 readings from {C['firstReadingUtc'][:10]} to {C['lastReadingUtc'][:10]}" if C else "") + (f", ozone each warm season from {O['firstReadingUtc'][:10]} to {O['lastReadingUtc'][:10]}" if O else "") + ". The archive states no terms, so "
                   "this API serves averages only; the minute readings stay with the lab. x-status says how each operation is served today. Cite: " + CITE),
   "license": {"name": "CC BY-NC-SA 4.0 (this contract and the computed averages). Readings: the lab's", "url": A["source"]}},
 "servers": [{"url": LIVE, "description": "Live: averages served by the NYC API with a free key"}],
 "security": [{"apiKey": []}],
 "components": {"securitySchemes": {"apiKey": {"type": "apiKey", "in": "header", "name": "x-api-key"}}},
 "paths": {
  "/air-quality/no2/hourly": {"get": op("listNo2Hourly", "NO2 hourly averages (mean, min, max ppb)", "bound",
      {"kind": "fruit", "dataset": "fruit.cuny.ccny-orsl-no2-hourly", "url": S["no2-hourly"]["x-source"]["snapshot"], "rows": A["hours"]}, "no2-hourly", ["year", "month", "hourUtc"])},
  "/air-quality/no2/daily": {"get": op("listNo2Daily", "NO2 daily averages by New York local date", "bound",
      {"kind": "fruit", "dataset": "fruit.cuny.ccny-orsl-no2-daily", "url": S["no2-daily"]["x-source"]["snapshot"], "rows": A["days"]}, "no2-daily", ["year", "month", "date"])},
  "/air-quality/sites": {"get": op("listAirQualitySites", "Where the lab measures and what, with coverage (one row per site and pollutant)", "bound",
      {"kind": "fruit", "dataset": "fruit.cuny.ccny-orsl-sites", "url": S["air-quality-site"]["x-source"]["snapshot"], "rows": 1 + bool(C) + bool(O)}, "air-quality-site", ["pollutant"])},
  "/air-quality/ozone/hourly": {"get": op("listOzoneHourly", "Ozone hourly averages (mean, min, max ppb), warm season", "bound",
      {"kind": "fruit", "dataset": "fruit.cuny.ccny-orsl-o3-hourly", "url": S["o3-hourly"]["x-source"]["snapshot"], "rows": O["hours"]}, "o3-hourly", ["year", "month", "hourUtc"])
      if O else op("listOzoneHourly", "Ozone hourly averages", "design", {"kind": "none", "note": "harvest pending"})},
  "/air-quality/ozone/daily": {"get": op("listOzoneDaily", "Ozone daily mean, highest hour and highest 8-hour average", "bound",
      {"kind": "fruit", "dataset": "fruit.cuny.ccny-orsl-o3-daily", "url": S["o3-daily"]["x-source"]["snapshot"], "rows": O["days"]}, "o3-daily", ["year", "month", "date"])
      if O else op("listOzoneDaily", "Ozone daily averages", "design", {"kind": "none", "note": "harvest pending"})},
  "/air-quality/co2/hourly": {"get": op("listCo2Hourly", "CO2 and water vapour hourly averages (mean, min, max ppm)", "bound",
      {"kind": "fruit", "dataset": "fruit.cuny.ccny-orsl-co2-hourly", "url": S["co2-hourly"]["x-source"]["snapshot"], "rows": C["hours"]}, "co2-hourly", ["year", "month", "hourUtc"])
      if C else op("listCo2Hourly", "CO2 and water vapour hourly averages", "design", {"kind": "none", "note": "harvest pending"})},
 }}
json.dump(api, open(f"{D}/openapi.json", "w"), indent=1)
open(f"{D}/openapi.yaml", "w").write(yaml.safe_dump(api, sort_keys=False, allow_unicode=True, width=200))
print(f"{D}: {len(api['paths'])} operations, {sum(1 for p in api['paths'].values() for o in p.values() if o['x-status']=='bound')} bound")
