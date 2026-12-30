"""Export the CUNY college APIs into the NYC API (api.nyc.apievangelist.com/cuny/...).

Writes, into the sibling nyc repo:
  data/bindings-cuny.json        one binding per (college, operation) bound to NY Open Data (data.ny.gov)
  cuny/openapi/cuny-colleges.yaml the same operations, schemas inlined, so the NYC route builder
                                  can read parameters, kind and record shape
Only SODA-bound operations go: Academic Works (OAI-PMH) and WordPress stay direct sources on
cuny.apievangelist.com, since the NYC mirror only copies Socrata datasets.
Run after scripts/build.py.  python3 scripts/export-nyc.py [path-to-nyc-repo]
"""
import json, os, sys, pathlib, re, yaml, datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
NYC = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "nyc")
os.chdir(ROOT)
HOST = "https://data.ny.gov"
M = json.load(open("data/manifest.json"))
COMMONS = {f.stem: json.load(open(f)) for f in pathlib.Path("commons").glob("*.json")}
DS_NAME = {"irqs-74ez": "CUNY University Campus Locations", "487n-fp4r": "CUNY Enrollment Trends by College",
           "ba86-tr5c": "CUNY Retention and Graduation Rates", "28gk-bu58": "CUNY Programs",
           "95p4-ep6e": "CUNY Employee Headcount", "c7f2-hjqd": "Excelsior Scholarship Recipients by College (HESC)"}
OWNER = {"c7f2-hjqd": "HESC"}

# designed field -> source column, per dataset (from each commons schema's x-source map)
COLLEGE_FIELDS = {"name": "campus", "type": {"$column": "college_or_institution_type", "$map": {
                      "Senior Colleges": "Senior College", "Comprehensive Colleges": "Comprehensive College",
                      "Community Colleges": "Community College", "Graduate Colleges": "Graduate and Professional School",
                      "Honors Colleges": "Honors College"}}, "website": "campus_website",
                  "address": "address", "city": "city", "zip": "zip", "lat": "lat", "long": "long"}
SCHEMA_OF = {"listEnrollment": "enrollment-record", "listRetention": "retention-record", "listPrograms": "program",
             "listEmployees": "employee-headcount", "listResearchDatasets": "research-dataset", "listScholarship": "scholarship-record", "listStateAid": "state-aid-award", "getCollege": "college",
             "listEnrollmentByLevel": "student-data-book-count", "listDegreesGranted": "student-data-book-count", "listCourses": "course"}
FILTERS = {  # query parameters each list operation accepts (exact match on a source column)
    "listEnrollment": {"fallTerm": "fall_term", "enrollmentType": "enrollment_type_description"},
    "listRetention": {"fallTerm": "fall_term", "measure": "record_type_description"},
    "listPrograms": {"cip": "cip_2020_code", "award": "award_name", "measure": "record_type", "period": "period"},
    "listEmployees": {"year": "year"},
    "listStateAid": {"academicYear": "academic_year"},
    "listScholarship": {"year": "year", "type": "type", "collection": "collection"},
    "listEnrollmentByLevel": {"level": "level", "sector": "sector"},
    "listDegreesGranted": {"level": "level", "sector": "sector"},
    "listCourses": {"subject": "subject", "catalogNumber": "catalognumber", "component": "component", "instructionMode": "instructionmode", "status": "status", "term": "term"},
    "listResearchDatasets": {"year": "year", "publisher": "publisher", "repository": "repository", "doi": "doi"},
}
RD_ID = "fruit.cuny.cuny-research-datasets-datacite"
RD_CSV = "https://cuny.apievangelist.com/data/research-datasets.csv"
DS_NAME[RD_ID] = "CUNY research datasets (DataCite)"
AW_ID = "fruit.cuny.cuny-academic-works-records"
AW_CSV = "https://cuny.apievangelist.com/data/academic-works.csv"
DS_NAME[AW_ID] = "CUNY Academic Works records"
SDB_ID, RC_ID = "fruit.cuny.cuny-oareda-student-data-book", "fruit.cuny.cuny-oareda-retention-cohorts"
SDB_CSV, RC_CSV = "https://cuny.apievangelist.com/data/student-data-book.csv", "https://cuny.apievangelist.com/data/retention-cohorts.csv"
DS_NAME[SDB_ID] = "CUNY OAREDA Student Data Book (enrollment and degrees)"
DS_NAME[RC_ID] = "CUNY OAREDA retention and graduation cohorts"
DS_NAME["fruit.cuny.cuny-global-class-search-sections"] = "CUNY Global Class Search sections"


def inline(schema):
    """The schema with no $ref and no x- keys, type first (the NYC route builder reads it as text)."""
    s = {k: v for k, v in schema.items() if not k.startswith("x-") and not k.startswith("$")}
    if "properties" in s:
        s["properties"] = {k: inline(COMMONS[v["$ref"][:-5]]) if "$ref" in v else inline(v) for k, v in s["properties"].items()}
    out = {"type": s.pop("type")} if "type" in s else {}
    out.update(s)
    return out


def camel(slug):
    return "".join(p.capitalize() for p in slug.split("-"))


bindings, paths = [], {}
for c in M["colleges"]:
    for o in c["operations"]:
        src = o["source"]
        if o["status"] != "bound" or src.get("kind") not in ("soda", "fruit") or o["method"] != "get":
            continue
        ds = src["dataset"]
        schema = COMMONS[SCHEMA_OF[o["operationId"]]]
        if o["operationId"] == "getCollege":
            fields = {"slug": {"$value": c["slug"]}, **COLLEGE_FIELDS}
        else:
            fields = dict(schema["x-source"]["map"])
        fruit = src["kind"] == "fruit"
        b = {"operationId": o["operationId"] + camel(c["slug"]), "method": "GET", "path": o["path"],
             "status": "bound", "domain": "cuny", "dataset": ds, **({} if fruit else {"host": HOST}),
             "datasetName": DS_NAME[ds], "owner": OWNER.get(ds, "CUNY"), "fields": fields,
             "filters": FILTERS.get(o["operationId"], {}), "where": src["where"],
             "note": (f"{c['name']}, from the snapshot {src['url']}." if fruit else f"{c['name']}, from NY Open Data {ds} (data.ny.gov).")
                     + f" Designed at https://cuny.apievangelist.com/{c['slug']}/"}
        bindings.append(b)
        rec = inline(schema)
        if o["many"]:
            body = {"type": "object", "properties": {"data": {"type": "array", "items": rec}, "meta": {"type": "object"}, "links": {"type": "object"}}}
            params = [{"name": k, "in": "query", "schema": {"type": "string"}} for k in FILTERS.get(o["operationId"], {})] + \
                     [{"name": "limit", "in": "query", "schema": {"type": "integer", "maximum": 1000}}, {"name": "cursor", "in": "query", "schema": {"type": "string"}}]
        else:
            body, params = {"type": "object", "properties": {"data": rec, "meta": {"type": "object"}, "links": {"type": "object"}}}, []
        paths[o["path"]] = {"get": {"operationId": b["operationId"], "summary": f"{c['name']}: {o['summary']}", "tags": [c["name"]],
                                    **({"parameters": params} if params else {}),
                                    "responses": {"200": {"description": "OK", "content": {"application/json": {"schema": body}}}}}}

# every college at once, from the campus dataset
slug_map = {c["keys"]["openDataNames"]["campus"]: c["slug"] for c in M["colleges"] if c["keys"]["openDataNames"].get("campus")}
bindings.append({"operationId": "listColleges", "method": "GET", "path": "/colleges", "status": "bound", "domain": "cuny",
                 "dataset": "irqs-74ez", "host": HOST, "datasetName": DS_NAME["irqs-74ez"], "owner": "CUNY",
                 "fields": {"slug": {"$column": "campus", "$map": slug_map}, **COLLEGE_FIELDS},
                 "filters": {"type": "college_or_institution_type", "city": "city"}, "where": None,
                 "note": "Every CUNY college and school, from NY Open Data irqs-74ez. slug is the key the per-college routes use."})
paths["/colleges"] = {"get": {"operationId": "listColleges", "summary": "Every CUNY college and school", "tags": ["CUNY"],
    "parameters": [{"name": "type", "in": "query", "schema": {"type": "string"}}, {"name": "city", "in": "query", "schema": {"type": "string"}},
                   {"name": "limit", "in": "query", "schema": {"type": "integer"}}],
    "responses": {"200": {"description": "OK", "content": {"application/json": {"schema": {"type": "object", "properties": {
        "data": {"type": "array", "items": inline(COMMONS["college"])}, "meta": {"type": "object"}, "links": {"type": "object"}}}}}}}}}

# every research dataset credited to CUNY, from the DataCite snapshot
rd = COMMONS["research-dataset"]
bindings.append({"operationId": "listResearchDatasets", "method": "GET", "path": "/research-datasets", "status": "bound", "domain": "cuny",
                 "dataset": RD_ID, "datasetName": DS_NAME[RD_ID], "owner": "CUNY", "fields": dict(rd["x-source"]["map"]),
                 "filters": {"college": "college", **FILTERS["listResearchDatasets"]}, "where": None,
                 "note": f"Every DataCite dataset with a CUNY-affiliated creator, from the snapshot {RD_CSV} (scripts/datacite.py)."})
paths["/research-datasets"] = {"get": {"operationId": "listResearchDatasets", "summary": "Every research dataset credited to CUNY (DataCite)", "tags": ["CUNY"],
    "parameters": [{"name": k, "in": "query", "schema": {"type": "string"}} for k in ["college", *FILTERS["listResearchDatasets"]]] +
                  [{"name": "limit", "in": "query", "schema": {"type": "integer", "maximum": 1000}}, {"name": "cursor", "in": "query", "schema": {"type": "string"}}],
    "responses": {"200": {"description": "OK", "content": {"application/json": {"schema": {"type": "object", "properties": {
        "data": {"type": "array", "items": inline(rd)}, "meta": {"type": "object"}, "links": {"type": "object"}}}}}}}}}

sr = COMMONS["scholarship-record"]
bindings.append({"operationId": "listScholarship", "method": "GET", "path": "/scholarship", "status": "bound", "domain": "cuny",
                 "dataset": AW_ID, "datasetName": DS_NAME[AW_ID], "owner": "CUNY", "fields": dict(sr["x-source"]["map"]),
                 "filters": {"college": "college", **FILTERS["listScholarship"]}, "where": None,
                 "note": f"Every Academic Works record, from the OAI-PMH snapshot {AW_CSV} (scripts/academicworks.py)."})
paths["/scholarship"] = {"get": {"operationId": "listScholarship", "summary": "Every work in CUNY Academic Works", "tags": ["CUNY"],
    "parameters": [{"name": k, "in": "query", "schema": {"type": "string"}} for k in ["college", *FILTERS["listScholarship"]]] +
                  [{"name": "limit", "in": "query", "schema": {"type": "integer", "maximum": 1000}}, {"name": "cursor", "in": "query", "schema": {"type": "string"}}],
    "responses": {"200": {"description": "OK", "content": {"application/json": {"schema": {"type": "object", "properties": {
        "data": {"type": "array", "items": inline(sr)}, "meta": {"type": "object"}, "links": {"type": "object"}}}}}}}}}

def wide(op, path, summary, schema_key, ds, where, filters, note):
    sc = COMMONS[schema_key]
    bindings.append({"operationId": op, "method": "GET", "path": path, "status": "bound", "domain": "cuny", "dataset": ds,
                     "datasetName": DS_NAME[ds], "owner": "CUNY", "fields": dict(sc["x-source"]["map"]), "filters": filters,
                     "where": where, "note": note})
    paths[path] = {"get": {"operationId": op, "summary": summary, "tags": ["CUNY"],
        "parameters": [{"name": k, "in": "query", "schema": {"type": "string"}} for k in filters] +
                      [{"name": "limit", "in": "query", "schema": {"type": "integer", "maximum": 1000}}, {"name": "cursor", "in": "query", "schema": {"type": "string"}}],
        "responses": {"200": {"description": "OK", "content": {"application/json": {"schema": {"type": "object", "properties": {
            "data": {"type": "array", "items": inline(sc)}, "meta": {"type": "object"}, "links": {"type": "object"}}}}}}}}}


if os.path.exists(ROOT / "data" / "student-data-book.csv"):
    f3 = {"college": "college", "level": "level", "sector": "sector"}
    wide("listEnrollmentByLevel", "/enrollment-by-level", "Enrollment by college and degree level (OAREDA Student Data Book)", "student-data-book-count",
         SDB_ID, "measure = 'enrollment'", f3, f"Every college plus the CUNY total (college=cuny), from the snapshot {SDB_CSV} (scripts/oareda.py).")
    wide("listDegreesGranted", "/degrees-granted", "Degrees granted by college and award level (OAREDA Student Data Book)", "student-data-book-count",
         SDB_ID, "measure = 'degrees'", f3, f"Every college plus the CUNY total (college=cuny), from the snapshot {SDB_CSV} (scripts/oareda.py).")
    wide("listRetentionCohorts", "/retention-cohorts", "University-wide retention, persistence and graduation of first-time freshmen by fall cohort (OAREDA)", "retention-cohort",
         RC_ID, None, {"cohort": "cohort", "outcome": "outcome", "yearsFromEntry": "yearsfromentry"}, f"From the snapshot {RC_CSV} (scripts/oareda.py).")

# research pilot: CCNY air quality (averages only), schemas from pilots/ccny-air/schemas
AQS = ROOT / "pilots" / "ccny-air" / "schemas"
if (ROOT / "data" / "air-quality-no2-hourly.csv").exists() and AQS.exists():
    for op, path, key, ds, name, filt, summ in [
        ("listNo2Hourly", "/air-quality/no2/hourly", "no2-hourly", "fruit.cuny.ccny-orsl-no2-hourly", "CCNY ORSL NO2 hourly averages",
         {"year": "year", "month": "month", "hourUtc": "hourutc"}, "NO2 hourly averages, CCNY rooftop (Optical Remote Sensing Lab)"),
        ("listNo2Daily", "/air-quality/no2/daily", "no2-daily", "fruit.cuny.ccny-orsl-no2-daily", "CCNY ORSL NO2 daily averages",
         {"year": "year", "month": "month", "date": "date"}, "NO2 daily averages, CCNY rooftop (Optical Remote Sensing Lab)"),
        ("listCo2Hourly", "/air-quality/co2/hourly", "co2-hourly", "fruit.cuny.ccny-orsl-co2-hourly", "CCNY ORSL CO2 hourly averages",
         {"year": "year", "month": "month", "hourUtc": "hourutc"}, "CO2 and water vapour hourly averages, CCNY rooftop (Optical Remote Sensing Lab)"),
        ("listOzoneHourly", "/air-quality/ozone/hourly", "o3-hourly", "fruit.cuny.ccny-orsl-o3-hourly", "CCNY ORSL ozone hourly averages",
         {"year": "year", "month": "month", "hourUtc": "hourutc"}, "Ozone hourly averages, CCNY rooftop, warm season (Optical Remote Sensing Lab)"),
        ("listOzoneDaily", "/air-quality/ozone/daily", "o3-daily", "fruit.cuny.ccny-orsl-o3-daily", "CCNY ORSL ozone daily summaries",
         {"year": "year", "month": "month", "date": "date"}, "Ozone daily mean, highest hour and highest 8-hour average, CCNY rooftop"),
        ("listAirQualitySites", "/air-quality/sites", "air-quality-site", "fruit.cuny.ccny-orsl-sites", "CCNY ORSL air-quality sites",
         {"pollutant": "pollutant"}, "Where CCNY's rooftop lab measures and what, with coverage")]:
        if not (AQS / f"{key}.json").exists():
            continue
        sc = json.load(open(AQS / f"{key}.json"))
        DS_NAME[ds] = name
        bindings.append({"operationId": op, "method": "GET", "path": path, "status": "bound", "domain": "cuny", "dataset": ds,
                         "datasetName": name, "owner": "CUNY", "fields": dict(sc["x-source"]["map"]), "filters": filt, "where": None,
                         "note": f"Averages computed from the lab's public files by cuny.apievangelist.com scripts/{ {"no2": "orsl-no2.py", "co2": "orsl-co2.py", "o3-": "orsl-o3.py"}.get(key[:3], "build-pilot-air.py") }; snapshot {sc['x-source']['snapshot']}. Designed at https://cuny.apievangelist.com/pilots/ccny-air/"})
        rec = {"type": "object", "properties": {k: {"type": "string"} for k in sc["properties"]}}
        paths[path] = {"get": {"operationId": op, "summary": summ, "tags": ["CUNY research"],
            "parameters": [{"name": k, "in": "query", "schema": {"type": "string"}} for k in filt] +
                          [{"name": "limit", "in": "query", "schema": {"type": "integer", "maximum": 1000}}, {"name": "cursor", "in": "query", "schema": {"type": "string"}}],
            "responses": {"200": {"description": "OK", "content": {"application/json": {"schema": {"type": "object", "properties": {
                "data": {"type": "array", "items": rec}, "meta": {"type": "object"}, "links": {"type": "object"}}}}}}}}}

api = {"openapi": "3.1.0", "info": {"title": "CUNY colleges (served by the NYC API)", "version": "0.1.0",
       "description": "Generated by cuny.apievangelist.com scripts/export-nyc.py. Each college's API is designed at https://cuny.apievangelist.com/<college>/; these are its operations bound to NY Open Data (data.ny.gov), served at https://api.nyc.apievangelist.com/cuny."},
       "servers": [{"url": "https://api.cuny.apievangelist.com", "description": "CUNY's own address"}, {"url": "https://api.nyc.apievangelist.com/cuny", "description": "The same routes under the NYC API"}], "paths": dict(sorted(paths.items()))}
(NYC / "cuny" / "openapi").mkdir(parents=True, exist_ok=True)
open(NYC / "cuny" / "openapi" / "cuny-colleges.yaml", "w").write(
    "# GENERATED by cuny.apievangelist.com scripts/export-nyc.py: edit the CUNY repo, not this file.\n" +
    yaml.safe_dump(api, sort_keys=False, allow_unicode=True, width=200))
json.dump({"generated": datetime.date.today().isoformat(), "source": "https://github.com/api-evangelist/cuny (scripts/export-nyc.py)",
           "operations": bindings}, open(NYC / "data" / "bindings-cuny.json", "w"), indent=1)
print(f"{len(bindings)} CUNY bindings over {len({b['dataset'] for b in bindings})} data.ny.gov datasets -> {NYC}")
