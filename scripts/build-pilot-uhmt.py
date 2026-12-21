"""Build the NY-uHMT pilot: OpenAPI contract, schemas and skill from pilots/ny-uhmt/stations.json.
Readings are never copied: observation operations point at the network's own CSV files, because
its data policy requires registration, non-commercial use and citation, and does not grant
redistribution. A served API waits for the network's agreement."""
import json, os, yaml, pathlib
os.chdir(pathlib.Path(__file__).resolve().parent.parent)
D = "pilots/ny-uhmt"
st = json.load(open(f"{D}/stations.json"))
CITE = ("NY Urban Hydro-Meteorological Testbed (NY-uHMT) weather station network, NOAA CESSRST, "
        "The City College of New York. https://datadb.noaacrest.org/public/uhmt/ (accessed <date>).")
os.makedirs(f"{D}/schemas", exist_ok=True)
S = {
 "station": {"title": "Weather station", "type": "object", "required": ["id", "name"],
   "properties": {"id": {"type": "string"}, "site": {"type": "integer"}, "code": {"type": ["string", "null"], "description": "The network's three-letter station code"},
     "name": {"type": "string"}, "type": {"enum": ["Garden", "College", "School", "Housing", None]}, "address": {"type": ["string", "null"]},
     "lat": {"type": ["number", "null"]}, "long": {"type": ["number", "null"]}, "variables": {"type": "array", "items": {"type": "string"}},
     "firstObservation": {"type": "string", "format": "date-time"}, "lastObservation": {"type": "string", "format": "date-time"},
     "completeness": {"type": "number", "description": "Share of expected 15-minute readings present between first and last observation"},
     "file": {"type": "string", "format": "uri", "description": "The network's own CSV for this station"}}},
 "observation": {"title": "Observation", "description": "One 15-minute reading, as the network publishes it.", "type": "object",
   "properties": {"station": {"type": "string"}, "timestamp": {"type": "string", "format": "date-time", "description": "TIMESTAMP, local logger time"},
     "record": {"type": "integer", "description": "RECORD, the logger's sequence number"},
     "airTemperatureF": {"type": ["number", "null"], "description": "AirTF"}, "relativeHumidity": {"type": ["number", "null"], "description": "RH, percent"},
     "rainfallIn": {"type": ["number", "null"], "description": "Rainfall_Tot over the interval"}}},
 "daily-summary": {"title": "Daily summary", "type": "object",
   "properties": {"station": {"type": "string"}, "date": {"type": "string", "format": "date"}, "airTemperatureMinF": {"type": "number"},
     "airTemperatureMaxF": {"type": "number"}, "airTemperatureMeanF": {"type": "number"}, "relativeHumidityMean": {"type": "number"},
     "rainfallTotalIn": {"type": "number"}, "readings": {"type": "integer", "description": "Out of 96 possible"}}},
 "network-status": {"title": "Network status", "type": "object",
   "properties": {"measured": {"type": "string", "format": "date"}, "stations": {"type": "integer"}, "reportingNow": {"type": "integer"},
     "lastObservation": {"type": "string", "format": "date-time"}, "citation": {"type": "string"}, "policy": {"type": "string", "format": "uri"}}},
}
for k, v in S.items():
    json.dump({"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": f"https://cuny.apievangelist.com/{D}/schemas/{k}.json", **v},
              open(f"{D}/schemas/{k}.json", "w"), indent=2)
ref = lambda k: {"$ref": f"schemas/{k}.json"}
env = lambda data: {"description": "OK", "content": {"application/json": {"schema": {"allOf": [{"$ref": "../../commons/envelope.json"}, {"properties": {"data": data}}]}}}}
nf = {"description": "Not found", "content": {"application/problem+json": {"schema": {"$ref": "../../commons/problem.json"}}}}
sid = [{"name": "stationId", "in": "path", "required": True, "schema": {"enum": [s["id"] for s in st["stations"]]}}]
api = {"openapi": "3.1.0",
 "info": {"title": "NY Urban Hydro-Meteorological Testbed API", "version": "0.1.0",
   "description": ("Design-first API for the NY-uHMT weather station network run by NOAA CESSRST at The City College of New York: "
     f"{len(st['stations'])} station files across the five boroughs, air temperature, humidity and rainfall every 15 minutes. "
     "x-status says how each operation is served today. Station metadata and quality are published by API Evangelist. Readings stay with the network: "
     "its data policy asks users to register, limits use to non-commercial purposes and requires citation, so a served observations API waits for the network's agreement. Cite: " + CITE),
   "license": {"name": "CC BY-NC-SA 4.0 (this contract and the station metadata). Readings: the network's data policy", "url": "https://crest.cuny.edu/uhmt/data.html"}},
 "servers": [{"url": "https://api.cuny.apievangelist.com/ny-uhmt", "description": "Planned, once the network agrees to an API"}],
 "security": [{"apiKey": []}],
 "components": {"securitySchemes": {"apiKey": {"type": "apiKey", "in": "header", "name": "x-api-key"}}},
 "paths": {
  "/stations": {"get": {"operationId": "listStations", "summary": "Every station, with location, coverage and completeness", "tags": ["Stations"],
     "x-status": "bound", "x-source": {"kind": "file", "url": f"https://cuny.apievangelist.com/{D}/stations.json", "note": "Station table from the network's readme, plus quality measured by API Evangelist"},
     "parameters": [{"name": "reporting", "in": "query", "schema": {"type": "boolean"}, "description": "Only stations with a reading in the last 30 days"}],
     "responses": {"200": env({"type": "array", "items": ref("station")})}}},
  "/stations/{stationId}": {"get": {"operationId": "getStation", "summary": "One station", "tags": ["Stations"], "parameters": sid,
     "x-status": "bound", "x-source": {"kind": "file", "url": f"https://cuny.apievangelist.com/{D}/stations.json"},
     "responses": {"200": env(ref("station")), "404": nf}}},
  "/stations/{stationId}/observations": {"get": {"operationId": "listObservations", "summary": "15-minute readings for a time range", "tags": ["Observations"],
     "parameters": sid + [{"name": "from", "in": "query", "schema": {"type": "string", "format": "date-time"}}, {"name": "to", "in": "query", "schema": {"type": "string", "format": "date-time"}},
                          {"name": "limit", "in": "query", "schema": {"type": "integer", "maximum": 1000, "default": 96}}],
     "x-status": "permission", "x-source": {"kind": "file", "url": "https://datadb.noaacrest.org/public/uhmt/Processed_Data/<Site>_Fifteen.csv",
       "note": "The network serves each station's full history as one CSV (up to 8.5 MB). Filtering by time needs a served API, which needs the network's agreement under its data policy."},
     "responses": {"200": env({"type": "array", "items": ref("observation")}), "404": nf}}},
  "/stations/{stationId}/daily": {"get": {"operationId": "listDailySummaries", "summary": "Daily min, max and mean temperature, humidity and rainfall", "tags": ["Observations"],
     "parameters": sid + [{"name": "from", "in": "query", "schema": {"type": "string", "format": "date"}}, {"name": "to", "in": "query", "schema": {"type": "string", "format": "date"}}],
     "x-status": "design", "x-source": {"kind": "derived", "note": "Computed from observations; the most-requested shape for heat and flood work"},
     "responses": {"200": env({"type": "array", "items": ref("daily-summary")}), "404": nf}}},
  "/status": {"get": {"operationId": "getNetworkStatus", "summary": "Which stations are reporting, and the citation to use", "tags": ["Network"],
     "x-status": "bound", "x-source": {"kind": "file", "url": f"https://cuny.apievangelist.com/{D}/stations.json"},
     "responses": {"200": env(ref("network-status"))}}},
 }}
json.dump(api, open(f"{D}/openapi.json", "w"), indent=1)
open(f"{D}/openapi.yaml", "w").write(yaml.safe_dump(api, sort_keys=False, allow_unicode=True, width=200))
os.makedirs("skills/cuny-weather-stations", exist_ok=True)
open("skills/cuny-weather-stations/SKILL.md", "w").write(f"""---
name: cuny-weather-stations
description: Air temperature, humidity and rainfall from City College's NY-uHMT weather stations across New York City. Use for neighborhood heat, rainfall or humidity questions at a NYCHA development, school or garden, 2017 to August 2024.
---

# NYC neighborhood weather stations (NY-uHMT, City College)

Part of [CUNY Exploration](https://cuny.apievangelist.com/{D}/). Read-only.

## When to use

Someone asks about temperature, humidity or rainfall at street level in a New York City neighborhood, especially at public housing or schools, between 2017 and August 2024.

## How

1. Find the station: `curl -s https://cuny.apievangelist.com/{D}/stations.json`. Each station has `lat`, `long`, `address`, `firstObservation`, `lastObservation` and its `file`.
2. Read that station's CSV from the network (columns `TIMESTAMP,RECORD,AirTF,RH,Rainfall_Tot`, every 15 minutes). Files are up to 8.5 MB; read only the rows you need.

## Rules

- **No station has reported since {max(s['lastObservation'] for s in st['stations'])[:10]}.** Never present these as current conditions.
- Ignore rows dated before 2017 or in the future; they are logger clock errors.
- The network's data policy: non-commercial, research, educational and public-service use only, and cite it every time: "{CITE}"
- Don't redistribute the readings; link to the station file.
""")
print("ok", len(api["paths"]), "paths")
