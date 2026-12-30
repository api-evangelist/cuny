"""Build the CUNY Exploration site from data/colleges.json + data/probe.json.

Generates, for each of the 26 colleges and schools plus the Central Office:
  <slug>/openapi.yaml   — an OpenAPI 3.1 contract that $refs the shared commons schemas,
                          each operation carrying x-source (the public endpoint it is bound to)
  <slug>/index.html     — the college page
and university-wide:
  commons/*.json        — the shared JSON Schemas (one per object)
  skills/<id>/SKILL.md  — Agent Skills that call the public sources directly
  data/manifest.json    — everything the pages read
Run after scripts/probe.py.  python3 scripts/build.py
"""
import re, json, os, html, datetime, subprocess, collections, pathlib, yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
os.chdir(ROOT)
SITE = "https://cuny.apievangelist.com"
NYC = "https://nyc.apievangelist.com"
PLAYBOOK = "https://academic-research.apievangelist.com"
TODAY = datetime.date.today().isoformat()

C = json.load(open("data/colleges.json"))
P = {p["slug"]: p for p in json.load(open("data/probe.json"))}
SETS = json.load(open("data/academicworks-sets.json"))

# Academic Works OAI-PMH set prefix per college (from ListSets)
AW = {"baruch": "bb", "brooklyn": "bc", "ccny": "cc", "hunter": "hc", "john-jay": "jj", "lehman": "le",
      "queens": "qc", "york": "yc", "medgar-evers": "me", "city-tech": "ny", "csi": "si", "bmcc": "bm",
      "bronx-cc": "bx", "guttman": "nc", "hostos": "ho", "kingsborough": "kb", "laguardia": "lg",
      "queensborough": "qb", "graduate-center": "gc", "law": "cl", "journalism": "gj", "public-health": "sph",
      "sps": "sps", "labor-urban": "slu", "macaulay": "mhc", "central-office": "al", "medicine": None}

DATASETS = {
    "campus":     {"id": "irqs-74ez", "col": "campus", "title": "CUNY University Campus Locations"},
    "enrollment": {"id": "487n-fp4r", "col": "college_name", "title": "CUNY Enrollment Trends by College: Beginning Fall 1990"},
    "retention":  {"id": "ba86-tr5c", "col": "college", "title": "CUNY Retention and Graduation Rates: Beginning 1990"},
    "programs":   {"id": "28gk-bu58", "col": "college", "title": "CUNY Programs: Beginning Fall 2008"},
    "headcount":  {"id": "95p4-ep6e", "col": "cuny_institution", "title": "CUNY Employee Headcount by Function and Employment Status: Beginning 2009"},
    "stateaid":   {"id": "c7f2-hjqd", "col": "tap_college_code", "title": "Excelsior Scholarship Recipients and Dollars by College Code: Beginning 2017 (HESC)"},
}
SODA = "https://data.ny.gov/resource/{id}.json"


def soda_where(key, c):
    d = DATASETS[key]
    if key == "stateaid":
        return f"{d['col']}='{c['tap']}'" if c.get("tap") else None
    v = c["names"].get(key)
    vals = [x for x in (v if isinstance(v, list) else [v]) if x]
    if not vals:
        return None
    return " OR ".join(f"{d['col']}='{x}'" for x in vals)


# ---------------------------------------------------------------- commons schemas
COMMONS = {
 "college": {"title": "College", "description": "A CUNY college, school or unit. The slug is this project's key; every other identifier is in keys.",
   "type": "object", "required": ["slug", "name", "type"],
   "properties": {"slug": {"type": "string"}, "name": {"type": "string"},
     "type": {"enum": ["Senior College", "Comprehensive College", "Community College", "Graduate and Professional School", "Honors College", "University-wide"]},
     "website": {"type": "string", "format": "uri"}, "address": {"type": "string"}, "city": {"type": "string"},
     "zip": {"type": "string"}, "lat": {"type": "number"}, "long": {"type": "number"},
     "keys": {"$ref": "college-keys.json"}}},
 "college-keys": {"title": "College keys", "description": "The same college under every name and code the public sources use. NY Open Data alone spells most colleges four or five different ways; this crosswalk is what lets a single API join them.",
   "type": "object", "properties": {"ipeds": {"type": ["string", "null"], "description": "IPEDS unit id (shared by the Graduate Center and four schools it reports for)"},
     "tapCollegeCode": {"type": ["string", "null"], "description": "NYS HESC TAP college code"},
     "academicWorksSet": {"type": ["string", "null"], "description": "OAI-PMH setSpec on academicworks.cuny.edu"},
     "openDataNames": {"type": "object", "additionalProperties": {"type": ["string", "array", "null"]}, "description": "The literal value used for this college in each NY Open Data dataset"}}},
 "enrollment-record": {"title": "Enrollment record", "type": "object",
   "properties": {"college": {"type": "string"}, "ipeds": {"type": "string"}, "fallTerm": {"type": "string"},
     "enrollmentType": {"type": "string"}, "headCount": {"type": "integer"}, "fte": {"type": "number"}},
   "x-source": {"dataset": "487n-fp4r", "map": {"college": "college_name", "ipeds": "college_ipeds_id", "fallTerm": "fall_term", "enrollmentType": "enrollment_type_description", "headCount": "head_count", "fte": "full_time_equivalent_fte_enrollment"}}},
 "retention-record": {"title": "Retention and graduation record", "type": "object",
   "properties": {"college": {"type": "string"}, "fallTerm": {"type": "string"}, "measure": {"type": "string"},
     "headCount": {"type": "integer"}, "percentage": {"type": "number"}},
   "x-source": {"dataset": "ba86-tr5c", "map": {"college": "college", "fallTerm": "fall_term", "measure": "record_type_description", "headCount": "head_count", "percentage": "percentage"}}},
 "program": {"title": "Academic program", "type": "object",
   "properties": {"irpCode": {"type": "string", "description": "NYSED inventory of registered programs code"}, "college": {"type": "string"},
     "name": {"type": "string"}, "award": {"type": "string"}, "cip": {"type": "string"}, "cipTitle": {"type": "string"},
     "firstRegistered": {"type": "string"}, "closed": {"type": ["string", "null"]},
     "tapEligible": {"type": "boolean"}, "aptsEligible": {"type": "boolean"}, "period": {"type": "string"},
     "measure": {"type": "string"}, "count": {"type": "integer"}},
   "x-source": {"dataset": "28gk-bu58", "map": {"irpCode": "irp_code", "college": "college", "name": "program_name", "award": "award_name", "cip": "cip_2020_code", "cipTitle": "cip_2020_title_short", "firstRegistered": "date_first_registered", "closed": "date_closed", "tapEligible": "tap_eligible", "aptsEligible": "apts_eligible", "period": "period", "measure": "record_type", "count": "count"}}},
 "employee-headcount": {"title": "Employee headcount", "type": "object",
   "properties": {"institution": {"type": "string"}, "sector": {"type": "string"}, "year": {"type": "string"},
     "employees": {"type": "integer"}, "faculty": {"type": "integer"}, "facultyFullTime": {"type": "integer"},
     "facultyPartTime": {"type": "integer"}, "staff": {"type": "integer"}},
   "x-source": {"dataset": "95p4-ep6e", "map": {"institution": "cuny_institution", "sector": "sector", "year": "year", "employees": "all_employees_total", "faculty": "faculty_total", "facultyFullTime": "faculty_full_time", "facultyPartTime": "faculty_part_time", "staff": "staff_total"}}},
 "state-aid-award": {"title": "State aid award", "type": "object",
   "properties": {"academicYear": {"type": "string"}, "program": {"type": "string"}, "tapCollegeCode": {"type": "string"},
     "recipients": {"type": "integer"}, "dollars": {"type": "number"}},
   "x-source": {"dataset": "c7f2-hjqd", "map": {"academicYear": "academic_year", "program": "scholarship_name", "tapCollegeCode": "tap_college_code", "recipients": "scholarship_headcount", "dollars": "scholarship_dollars"}}},
 "student-data-book-count": {"title": "Student Data Book count", "description": "One college x level cell of OAREDA's Student Data Book (insights.cuny.edu): measure is enrollment (students enrolled) or degrees (degrees granted). college cuny is CUNY as a whole; level and sector All are totals, so read them before summing. The export doesn't state the term: enrollment was confirmed as Fall 2025 on 2026-12-22 (see data/student-data-book.json enrollmentTerm); degrees are academic year 2024-25 (confirmed against NY Open Data ybg5-afvs). retrieved says when it was read.",
   "type": "object", "properties": {"measure": {"enum": ["enrollment", "degrees"]}, "college": {"type": "string"}, "oaredaName": {"type": "string"},
     "sector": {"type": "string"}, "level": {"type": "string"}, "value": {"type": "string", "description": "Count; empty where OAREDA shows no value"},
     "source": {"type": "string", "format": "uri"}, "retrieved": {"type": "string", "format": "date"}},
   "x-source": {"kind": "tableau", "url": "https://insights.cuny.edu/t/CUNYGuest/views/StudentDataBook/Enrollment", "snapshot": "https://cuny.apievangelist.com/data/student-data-book.csv",
                "map": {"measure": "measure", "college": "college", "oaredaName": "oaredaname", "sector": "sector", "level": "level", "value": "value", "source": "source", "retrieved": "retrieved"}}},
 "retention-cohort": {"title": "Retention cohort", "description": "University-wide retention, persistence and graduation of first-time freshmen by fall cohort, from OAREDA's Student Data Book. rate is a percent; empty where the cohort hasn't reached that year.",
   "type": "object", "properties": {"cohort": {"type": "string"}, "studentType": {"type": "string"}, "outcome": {"type": "string"}, "yearsFromEntry": {"type": "string"},
     "cohortCount": {"type": "string"}, "rate": {"type": "string"}, "footnote": {"type": "string"}, "source": {"type": "string", "format": "uri"}, "retrieved": {"type": "string", "format": "date"}},
   "x-source": {"kind": "tableau", "url": "https://insights.cuny.edu/t/CUNYGuest/views/StudentDataBook/RetentionandGraduation", "snapshot": "https://cuny.apievangelist.com/data/retention-cohorts.csv",
                "map": {"cohort": "cohort", "studentType": "studenttype", "outcome": "outcome", "yearsFromEntry": "yearsfromentry", "cohortCount": "cohortcount", "rate": "rate", "footnote": "footnote", "source": "source", "retrieved": "retrieved"}}},
 "scholarship-record": {"title": "Scholarship record", "description": "A work in CUNY Academic Works (article, thesis, dissertation, report, archival item), from OAI-PMH Dublin Core. college is the college community it sits in; cuny means a university-wide collection.",
   "type": "object", "properties": {"identifier": {"type": "string"}, "title": {"type": "string"}, "creators": {"type": "string", "description": "Semicolon-separated"},
     "date": {"type": "string"}, "year": {"type": "string"}, "type": {"type": "string"}, "college": {"type": "string"}, "collection": {"type": "string"},
     "collectionName": {"type": "string"}, "subjects": {"type": "string"}, "url": {"type": "string", "format": "uri"}, "pdf": {"type": "string"}, "datestamp": {"type": "string"}},
   "x-source": {"kind": "oai-pmh", "url": "https://academicworks.cuny.edu/do/oai/", "snapshot": "https://cuny.apievangelist.com/data/academic-works.csv",
                "map": {"identifier": "identifier", "title": "title", "creators": "creators", "date": "date", "year": "year", "type": "type", "college": "college",
                        "collection": "collection", "collectionName": "collectionname", "subjects": "subjects", "url": "url", "pdf": "pdf", "datestamp": "datestamp"}}},
 "collection": {"title": "Collection", "description": "A named collection in a college's Academic Works community (an OAI-PMH set).",
   "type": "object", "properties": {"setSpec": {"type": "string"}, "name": {"type": "string"}}},
 "news-post": {"title": "News post", "type": "object",
   "properties": {"id": {"type": "integer"}, "date": {"type": "string"}, "title": {"type": "string"}, "link": {"type": "string", "format": "uri"}, "excerpt": {"type": "string"}},
   "x-source": {"kind": "wordpress", "path": "/wp-json/wp/v2/posts"}},
 "course": {"title": "Course section", "description": "One class section of the current term, from CUNY Global Class Search (globalsearch.cuny.edu, public, no login), harvested weekly by scripts/class-search.py. A course is subject + catalogNumber; each section has its own classNumber. daysTimes, room and meetingDates hold one value per meeting pattern, separated by ' | '. status is Open, Closed or Wait List as of retrieved. Instructor names are left out on purpose.",
   "type": "object", "properties": {"term": {"type": "string"}, "termName": {"type": "string"}, "college": {"type": "string"}, "institution": {"type": "string"}, "subject": {"type": "string"}, "subjectName": {"type": "string"}, "catalogNumber": {"type": "string"}, "courseTitle": {"type": "string"}, "classNumber": {"type": "string"}, "section": {"type": "string"}, "component": {"type": "string"}, "session": {"type": "string"}, "daysTimes": {"type": "string"}, "room": {"type": "string"}, "instructionMode": {"type": "string"}, "meetingDates": {"type": "string"}, "startDate": {"type": "string"}, "endDate": {"type": "string"}, "status": {"type": "string"}, "courseTopic": {"type": "string"}, "retrieved": {"type": "string"}},
   "x-source": {"kind": "html", "url": "https://globalsearch.cuny.edu/CFGlobalSearchTool/search.jsp", "snapshot": "https://cuny.apievangelist.com/data/course-sections.csv",
                "map": {"term": "term", "termName": "termname", "college": "college", "institution": "institution", "subject": "subject", "subjectName": "subjectname", "catalogNumber": "catalognumber", "courseTitle": "coursetitle", "classNumber": "classnumber", "section": "section", "component": "component", "session": "session", "daysTimes": "daystimes", "room": "room", "instructionMode": "instructionmode", "meetingDates": "meetingdates", "startDate": "startdate", "endDate": "enddate", "status": "status", "courseTopic": "coursetopic", "retrieved": "retrieved"}}},
 "admissions-application": {"title": "Admissions application", "description": "Design only: a net-new write. Applications go through the CUNY Application today.", "type": "object",
   "properties": {"college": {"type": "string"}, "programIrpCode": {"type": "string"}, "term": {"type": "string"}, "status": {"enum": ["draft", "submitted", "in-review", "decided"]}}},
 "research-dataset": {"title": "Research dataset", "description": "A research dataset credited to CUNY: one of its creators lists a CUNY affiliation in DataCite. college is the first CUNY unit named; colleges lists every one.", "type": "object",
   "properties": {"doi": {"type": "string"}, "title": {"type": "string"}, "year": {"type": "string"}, "publisher": {"type": "string"},
                  "repository": {"type": "string", "description": "The DataCite client (repository) that registered the DOI"},
                  "college": {"type": "string"}, "colleges": {"type": "string", "description": "Semicolon-separated college slugs"},
                  "cunyCreators": {"type": "string"}, "creatorCount": {"type": "string"}, "cunyAffiliations": {"type": "string"},
                  "subjects": {"type": "string"}, "license": {"type": "string"}, "url": {"type": "string", "format": "uri"},
                  "doiUrl": {"type": "string", "format": "uri"}, "registered": {"type": "string"}},
   "x-source": {"kind": "datacite", "url": "https://api.datacite.org/dois", "snapshot": "https://cuny.apievangelist.com/data/research-datasets.csv",
                "map": {"doi": "doi", "title": "title", "year": "year", "publisher": "publisher", "repository": "repository", "college": "college",
                        "colleges": "colleges", "cunyCreators": "cunycreators", "creatorCount": "creatorcount", "cunyAffiliations": "cunyaffiliations",
                        "subjects": "subjects", "license": "license", "url": "url", "doiUrl": "doiurl", "registered": "registered"}}},
 "api-surface": {"title": "API surface", "description": "An API CUNY already publishes, from the CUNY API inventory.", "type": "object",
   "properties": {"name": {"type": "string"}, "unit": {"type": "string"}, "kind": {"type": "string"}, "access": {"type": "string"}, "url": {"type": "string", "format": "uri"}, "verified": {"type": "string", "format": "date"}}},
 "envelope": {"title": "Response envelope", "type": "object", "properties": {"data": {}, "meta": {"type": "object"}, "links": {"type": "object", "properties": {"next": {"type": ["string", "null"]}, "source": {"type": "string"}}}}},
 "problem": {"title": "Problem details (RFC 9457)", "type": "object", "properties": {"type": {"type": "string"}, "title": {"type": "string"}, "status": {"type": "integer"}, "detail": {"type": "string"}}},
}
os.makedirs("commons", exist_ok=True)
for k, s in COMMONS.items():
    doc = {"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": f"{SITE}/commons/{k}.json", **s}
    json.dump(doc, open(f"commons/{k}.json", "w"), indent=2)


# ---------------------------------------------------------------- per-college OpenAPI
RD = json.load(open("data/research-datasets.json")) if os.path.exists("data/research-datasets.json") else {}
RD_ID = "fruit.cuny.cuny-research-datasets-datacite"
AWS = json.load(open("data/academic-works.json")) if os.path.exists("data/academic-works.json") else {}
AW_ID = "fruit.cuny.cuny-academic-works-records"
AW_CSV = "https://cuny.apievangelist.com/data/academic-works.csv"
RD_CSV = "https://cuny.apievangelist.com/data/research-datasets.csv"
SDB = json.load(open("data/student-data-book.json")) if os.path.exists("data/student-data-book.json") else {}
SDB_ID = "fruit.cuny.cuny-oareda-student-data-book"
SDB_CSV = "https://cuny.apievangelist.com/data/student-data-book.csv"
RC_ID = "fruit.cuny.cuny-oareda-retention-cohorts"
RC_CSV = "https://cuny.apievangelist.com/data/retention-cohorts.csv"
CS = json.load(open("data/course-sections.json")) if os.path.exists("data/course-sections.json") else {}
CS_ID = "fruit.cuny.cuny-global-class-search-sections"
CS_CSV = "https://cuny.apievangelist.com/data/course-sections.csv"


# Operations that can't apply to a college: not a missing source, so not a gap. Checked against
# OAREDA's Student Data Book (insights.cuny.edu, CUNYGuest), whose retention cohorts are
# first-time freshmen only, and against HESC's Excelsior rules (undergraduates only).
NO_FRESHMEN = "No first-time freshmen, so no retention cohort: CUNY's retention and graduation rates (State dataset and OAREDA Student Data Book) track entering freshmen only"
GRAD_ONLY = "Graduate and professional students only: the Excelsior Scholarship is for undergraduates"
NA = {
    **{("central-office", k): "The Central Office enrolls no students" for k in ("enrollment", "programs", "retention", "stateaid")},
    **{("macaulay", k): "Macaulay students enroll through a home senior college, so they're counted there" for k in ("enrollment", "programs", "retention", "stateaid")},
    ("macaulay", "headcount"): "Macaulay's staff aren't reported separately in the State headcount dataset; they're counted with the senior colleges and the Central Office",
    **{(s, "retention"): NO_FRESHMEN for s in ("graduate-center", "law", "journalism", "public-health", "medicine")},
    **{(s, "stateaid"): GRAD_ONLY for s in ("law", "journalism", "public-health")},
    ("medicine", "stateaid"): "The BS/MD program's undergraduate years are reported through City College, which is where its Excelsior awards appear",
}


# Real gaps, with what was checked. Not "doesn't apply": the data exists somewhere, but no public source breaks it out.
SHARED_GC = "Not reported separately: the State headcount dataset (95p4-ep6e) has no rows for this school, and it shares IPEDS id 190576 with the Graduate Center, so its staff are probably inside the Graduate Center's counts. Unconfirmed; OAREDA's six public dashboards don't cover employees either (checked 2026-12-22)"
GAPNOTE = {**{(s_, "headcount"): SHARED_GC for s_ in ("journalism", "public-health", "sps", "labor-urban")},
           ("medicine", "headcount"): SHARED_GC.replace("IPEDS id 190576 with the Graduate Center", "IPEDS id 190567 with City College").replace("inside the Graduate Center's", "inside City College's")}


NF_RAW = json.load(open("data/news-feeds.json")) if os.path.exists("data/news-feeds.json") else {}
NF = NF_RAW.get("colleges", {})
NF_DATE = (NF_RAW.get("checked") or "")[:10]
WPT_RAW = json.load(open("data/wp-types.json")) if os.path.exists("data/wp-types.json") else {}
WPT, WPT_DATE = WPT_RAW.get("colleges", {}), (WPT_RAW.get("checked") or "")[:10]


def ops_for(c):
    pr = P.get(c["slug"], {})
    od = pr.get("opendata", {})
    wp = pr.get("wordpress")
    aw = AW.get(c["slug"])
    S = c["slug"]
    ops = []

    def add(op, method, path, summary, schema, status, source, many=True):
        ops.append({"operationId": op, "method": method, "path": path, "summary": summary, "schema": schema,
                    "status": status, "source": source, "many": many})

    w = soda_where("campus", c)
    add("getCollege", "get", f"/colleges/{S}", "The college, its location and every key it goes by", "college",
        "bound" if w and od.get("campus") else "partial",
        {"kind": "soda", "dataset": "irqs-74ez", "url": SODA.format(id="irqs-74ez"), "where": w} if w else {"kind": "registry", "note": "From this project's college registry; no campus row in NY Open Data"}, many=False)
    for key, op, path, summ, schema in [
        ("enrollment", "listEnrollment", "enrollment", "Fall enrollment by type, since 1990", "enrollment-record"),
        ("retention", "listRetention", "retention", "Retention and graduation rates by entering cohort", "retention-record"),
        ("programs", "listPrograms", "programs", "Registered programs, with CIP codes and enrollment/degree counts", "program"),
        ("headcount", "listEmployees", "employees", "Employee and faculty headcount by year", "employee-headcount"),
        ("stateaid", "listStateAid", "state-aid", "Excelsior Scholarship recipients and dollars", "state-aid-award")]:
        w = soda_where(key, c)
        n = od.get(key) if key != "stateaid" else (1 if c.get("tap") else 0)
        if w and n:
            add(op, "get", f"/colleges/{S}/{path}", summ, schema, "bound",
                {"kind": "soda", "dataset": DATASETS[key]["id"], "url": SODA.format(id=DATASETS[key]["id"]), "where": w, "rows": n if key != "stateaid" else None})
        elif (S, key) in NA:
            add(op, "get", f"/colleges/{S}/{path}", summ, schema, "not-applicable", {"kind": "none", "note": NA[(S, key)]})
        else:
            add(op, "get", f"/colleges/{S}/{path}", summ, schema, "gap",
                {"kind": "none", "note": GAPNOTE.get((S, key)) or f"{DATASETS[key]['title']} has no rows for this college"})
    if aw:
        n = len([s for s in SETS if s[0] == f"publication:{aw}" or s[0].startswith(f"publication:{aw}_")])
        add("listCollections", "get", f"/colleges/{S}/collections", "Academic Works collections (OAI-PMH sets)", "collection", "bound",
            {"kind": "oai-pmh", "url": "https://academicworks.cuny.edu/do/oai/", "params": {"verb": "ListSets"}, "filter": f"setSpec starts with publication:{aw}", "rows": n})
        n = AWS.get("byCollege", {}).get(S, 0)
        add("listScholarship", "get", f"/colleges/{S}/scholarship", "Works in the college's Academic Works community", "scholarship-record", "bound" if n else "partial",
            {"kind": "fruit", "dataset": AW_ID, "url": AW_CSV, "where": f"college = '{S}'", "rows": n,
             "note": "Academic Works OAI-PMH (set publication:" + aw + "), snapshotted by scripts/academicworks.py"} if n else
            {"kind": "oai-pmh", "url": "https://academicworks.cuny.edu/do/oai/", "params": {"verb": "ListRecords", "metadataPrefix": "oai_dc", "set": f"publication:{aw}"}})
    else:
        add("listScholarship", "get", f"/colleges/{S}/scholarship", "Works in the college's Academic Works community", "scholarship-record", "gap",
            {"kind": "none", "note": "No Academic Works community of its own"})
    wt = {t["type"]: t for t in WPT.get(S, {}).get("types", [])}
    if wp and not wp.get("posts") and (wt.get("news") or {}).get("total"):
        t = wt["news"]
        add("listNews", "get", f"/colleges/{S}/news", "Latest news posts from the college website", "news-post", "bound",
            {"kind": "wordpress", "url": wp["url"].rstrip("/") + f"/wp/v2/{t['restBase']}", "params": {"per_page": 10, "_fields": "id,date,title,link,excerpt"},
             "rows": t["total"], "note": f"News is the custom post type '{t['type']}' ({t['total']:,} items; checked {WPT_DATE}), not WordPress posts"})
    elif S in NF and NF[S]["status"] in ("bound", "partial"):
        f = NF[S]
        src = {"kind": f["kind"], "url": f["url"], "note": f"{f['note']} (newest {f['newest']}; checked {NF_DATE})"}
        if f.get("params"):
            src["params"] = f["params"]
        add("listNews", "get", f"/colleges/{S}/news", "Latest news posts from the college website", "news-post", f["status"], src)
    elif S in NF:
        add("listNews", "get", f"/colleges/{S}/news", "Latest news posts from the college website", "news-post", "gap", {"kind": "none", "note": NF[S]["note"]})
    elif wp and not wp.get("posts") and S in WPT:
        others = ", ".join(f"{t['name'] or t['type']} ({t['total']})" for t in wt.values() if t.get("total") and not t["type"].startswith(("tribe_rsvp", "tec_", "wpb_", "aam_", "ppwp")))
        add("listNews", "get", f"/colleges/{S}/news", "Latest news posts from the college website", "news-post", "gap",
            {"kind": "none", "note": f"The college's WordPress REST API publishes no news: posts are empty and no news post type exists (checked {WPT_DATE})."
                                      + (f" Public types it does publish: {others}." if others else "") + " News is likely on another system"})
    elif wp and not wp.get("posts"):
        add("listNews", "get", f"/colleges/{S}/news", "Latest news posts from the college website", "news-post", "partial",
            {"kind": "wordpress", "url": wp["url"].rstrip("/") + "/wp/v2/posts", "note": f"WordPress REST answers, but the posts collection returned {'HTTP ' + str(wp.get('postsStatus')) if wp.get('postsStatus') != 200 else 'no posts'}; news is likely a custom post type"})
    elif wp:
        add("listNews", "get", f"/colleges/{S}/news", "Latest news posts from the college website", "news-post", "bound",
            {"kind": "wordpress", "url": wp["url"].rstrip("/") + "/wp/v2/posts", "params": {"per_page": 10, "_fields": "id,date,title,link,excerpt"}})
    else:
        add("listNews", "get", f"/colleges/{S}/news", "Latest news posts from the college website", "news-post", "gap",
            {"kind": "none", "note": "No open WordPress REST API answered on the college host when checked"})
    n = RD.get("anyCollege", {}).get(S, 0)
    if n:
        add("listResearchDatasets", "get", f"/colleges/{S}/research-datasets", "Research datasets credited to the college's researchers (DataCite)", "research-dataset", "bound",
            {"kind": "fruit", "dataset": RD_ID, "url": RD_CSV, "where": f"';' || colleges || ';' LIKE '%;{S};%'", "rows": n,
             "note": "DataCite DOIs whose creators list this college as an affiliation, snapshotted by scripts/datacite.py"})
    else:
        add("listResearchDatasets", "get", f"/colleges/{S}/research-datasets", "Research datasets credited to the college's researchers (DataCite)", "research-dataset", "gap",
            {"kind": "none", "note": "No DataCite dataset names this college in a creator affiliation"})
    for m, op, path, summ in [("enrollment", "listEnrollmentByLevel", "enrollment-by-level", "Enrollment by degree level (OAREDA Student Data Book)"),
                              ("degrees", "listDegreesGranted", "degrees-granted", "Degrees granted by award level (OAREDA Student Data Book)")]:
        n = SDB.get("byCollege", {}).get(m, {}).get(S, 0)
        if n:
            add(op, "get", f"/colleges/{S}/{path}", summ, "student-data-book-count", "bound",
                {"kind": "fruit", "dataset": SDB_ID, "url": SDB_CSV, "where": f"measure = '{m}' AND college = '{S}'", "rows": n,
                 "note": "OAREDA Student Data Book on insights.cuny.edu (Tableau, guest), snapshotted by scripts/oareda.py"})
        elif (S, "enrollment") in NA:
            add(op, "get", f"/colleges/{S}/{path}", summ, "student-data-book-count", "not-applicable", {"kind": "none", "note": NA[(S, "enrollment")]})
        else:
            add(op, "get", f"/colleges/{S}/{path}", summ, "student-data-book-count", "gap", {"kind": "none", "note": "Not in OAREDA's Student Data Book"})
    n = CS.get("byCollege", {}).get(S, 0)
    if n:
        add("listCourses", "get", f"/colleges/{S}/courses", f"Class sections, {CS['termName']} (Global Class Search)", "course", "bound",
            {"kind": "fruit", "dataset": CS_ID, "url": CS_CSV, "where": f"college = '{S}'", "rows": n,
             "note": "CUNY Global Class Search (public HTML on CUNYfirst), harvested weekly by scripts/class-search.py"})
    elif CS:
        add("listCourses", "get", f"/colleges/{S}/courses", "Class sections (Global Class Search)", "course", "gap",
            {"kind": "none", "note": f"Global Class Search lists no {CS['termName']} sections for this school"})
    else:
        add("listCourses", "get", f"/colleges/{S}/courses", "Course catalog by term", "course", "design",
            {"kind": "none", "note": "Public in CUNY Global Class Search (HTML only); first harvest in progress"})
    add("createApplication", "post", f"/colleges/{S}/applications", "Start an admissions application", "admissions-application", "design",
        {"kind": "none", "note": "Write design. Applications go through the CUNY Application today"})
    return ops


def yaml_dump(o, ind=0):
    sp = "  " * ind
    out = []
    if isinstance(o, dict):
        for k, v in o.items():
            key = json.dumps(k) if (not str(k).replace("-", "").replace("_", "").replace("$", "").replace("/", "").replace("{", "").replace("}", "").replace(".", "").isalnum()) or str(k)[0] in "/$" else k
            if isinstance(v, (dict, list)) and v:
                out.append(f"{sp}{key}:")
                out.append(yaml_dump(v, ind + 1))
            else:
                out.append(f"{sp}{key}: {json.dumps(v) if not isinstance(v, (dict, list)) else ('{}' if isinstance(v, dict) else '[]')}")
    elif isinstance(o, list):
        for v in o:
            if isinstance(v, (dict, list)) and v:
                inner = yaml_dump(v, ind + 1).lstrip()
                out.append(f"{sp}- {inner}")
            else:
                out.append(f"{sp}- {json.dumps(v)}")
    return "\n".join(out)


def openapi(c, ops):
    paths = collections.OrderedDict()
    for o in ops:
        item = {"operationId": o["operationId"], "summary": o["summary"], "tags": [c["name"]],
                "x-status": o["status"], "x-source": o["source"]}
        ref = {"$ref": f"../commons/{o['schema']}.json"}
        if o["method"] == "post":
            item["requestBody"] = {"required": True, "content": {"application/json": {"schema": ref}}}
            item["responses"] = {"201": {"description": "Created", "content": {"application/json": {"schema": ref}}},
                                 "400": {"description": "Invalid application", "content": {"application/problem+json": {"schema": {"$ref": "../commons/problem.json"}}}}}
        else:
            if o["many"]:
                item["parameters"] = [{"name": "limit", "in": "query", "schema": {"type": "integer", "maximum": 1000, "default": 100}},
                                      {"name": "offset", "in": "query", "schema": {"type": "integer", "default": 0}}]
            data = {"type": "array", "items": ref} if o["many"] else ref
            item["responses"] = {"200": {"description": "OK", "content": {"application/json": {"schema": {"allOf": [{"$ref": "../commons/envelope.json"}, {"properties": {"data": data}}]}}}},
                                 "404": {"description": "Not found", "content": {"application/problem+json": {"schema": {"$ref": "../commons/problem.json"}}}}}
        paths.setdefault(o["path"], {})[o["method"]] = item
    return {"openapi": "3.1.0",
            "info": {"title": f"{c['name']} API", "version": "0.1.0",
                     "description": f"Design-first API for {c['name']} (CUNY). Each operation names the public source it is bound to in x-source; x-status is bound (a public source answers), partial, gap (no public source holds it), design (a workflow with no API today) or not-applicable (the operation can't apply to this college; x-source says why).",
                     "license": {"name": "CC BY-NC-SA 4.0", "url": "https://creativecommons.org/licenses/by-nc-sa/4.0/"}},
            "servers": [{"url": "https://api.nyc.apievangelist.com/cuny", "description": "Live for every operation bound to NY Open Data (x-source kind soda) or to a snapshot this site publishes (kind fruit: DataCite, Academic Works, OAREDA Student Data Book), from a weekly mirror. Others: call x-source directly."}],
            "security": [{"apiKey": []}],
            "components": {"securitySchemes": {"apiKey": {"type": "apiKey", "in": "header", "name": "x-api-key", "description": "A free key from https://api.nyc.apievangelist.com/keys (GitHub sign-in; 1,000 calls a day)."}}},
            "paths": paths}


manifest = {"generated": TODAY, "colleges": []}
for c in C:
    ops = ops_for(c)
    os.makedirs(c["slug"], exist_ok=True)
    open(f"{c['slug']}/openapi.yaml", "w").write(yaml.safe_dump(json.loads(json.dumps(openapi(c, ops))), sort_keys=False, allow_unicode=True, width=200))
    json.dump(openapi(c, ops), open(f"{c['slug']}/openapi.json", "w"), indent=1)
    pr = P.get(c["slug"], {})
    keys = {"ipeds": c["ipeds"], "tapCollegeCode": c["tap"], "academicWorksSet": f"publication:{AW[c['slug']]}" if AW.get(c["slug"]) else None,
            "openDataNames": c["names"]}
    cnt = collections.Counter(o["status"] for o in ops)
    manifest["colleges"].append({**{k: c[k] for k in ("slug", "name", "type", "host")}, "keys": keys,
        "wordpress": (pr.get("wordpress") or {}).get("url"), "opendataRows": pr.get("opendata", {}),
        "checked": pr.get("checked"), "operations": ops, "counts": dict(cnt)})
json.dump(manifest, open("data/manifest.json", "w"), indent=1)

# ---------------------------------------------------------------- page chrome
def nav():
    return f"""<div class="nav"><div class="wrap" style="display:flex;align-items:center;gap:14px;height:58px;flex-wrap:nowrap;white-space:nowrap;overflow-x:auto">
<a class="brand" href="/"><span class="dot"></span>CUNY Exploration</a>
<a class="link" href="/#colleges">Colleges</a><a class="link" href="/api/">API</a><a class="link" href="/inventory/">API inventory</a>
<a class="link" href="/research/">Research data</a><a class="link" href="/pilots/ny-uhmt/">Pilot</a><a class="link" href="/commons/">Commons</a>
<a class="link" href="/skills/">Skills</a><a class="link" href="/blog/">Blog</a><a class="link" href="/roadmap/">Roadmap</a><a class="link" href="/changelog/">Changelog</a>
<span style="flex:1"></span><a class="link ghost" href="{NYC}/">NYC Exploration ↗</a></div></div>"""


def footer():
    return f"""<footer><div class="wrap">A sister site to <a href="{NYC}/">NYC Exploration</a>, where CUNY is one of the
city's agencies (<a href="{NYC}/cuny/">its NYC page</a>). The method for turning research into APIs is the
<a href="{PLAYBOOK}/">APIs for Academic Research</a> playbook. By <a href="https://apievangelist.com">API Evangelist</a>.
Content CC BY-NC-SA 4.0. Not affiliated with or endorsed by CUNY. <a href="/roadmap/">Roadmap</a> · <a href="/changelog/">Changelog</a> · <a href="https://github.com/api-evangelist/cuny">Repository</a>.</div></footer>"""


def page(title, desc, body, path, extra_head=""):
    canon = f"{SITE}{path}"
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}"><link rel="canonical" href="{canon}">
<meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{canon}"><meta property="og:site_name" content="CUNY Exploration">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Ccircle cx='50' cy='50' r='46' fill='%232f5bb7'/%3E%3C/svg%3E">
<link rel="stylesheet" href="/assets/style.css">{extra_head}</head><body>{nav()}{body}{footer()}</body></html>"""


def md(path):
    return subprocess.run(["pandoc", "-f", "gfm", "-t", "html", path], capture_output=True, text=True, check=True).stdout


BADGE = {"bound": ("ok", "bound"), "partial": ("partial", "partial"), "gap": ("gap", "no source"), "design": ("write", "design"), "not-applicable": ("neutral", "doesn't apply")}
TYPE_ORDER = ["University-wide", "Senior College", "Comprehensive College", "Community College", "Graduate and Professional School", "Honors College"]

# ---------------------------------------------------------------- college pages
for c in manifest["colleges"]:
    rows = []
    for o in c["operations"]:
        b = BADGE[o["status"]]
        s = o["source"]
        if s["kind"] == "soda":
            src = f'<a href="https://data.ny.gov/d/{s["dataset"]}">NY Open Data {s["dataset"]}</a>' + (f' · {s["rows"]:,} rows' if s.get("rows") else "") + (f' · <b><a href="https://api.nyc.apievangelist.com/cuny{o["path"]}">live</a></b>' if o["status"] == "bound" else "")
        elif s["kind"] == "fruit":
            label = "Academic Works snapshot" if "academic-works" in s["url"] else "OAREDA Student Data Book snapshot" if "student-data-book" in s["url"] else "DataCite snapshot"
            src = f'<a href="{s["url"]}">{label}</a>' + (f' · {s["rows"]:,} rows' if s.get("rows") else "") + f' · <b><a href="https://api.nyc.apievangelist.com/cuny{o["path"]}">live</a></b>'
        elif s["kind"] == "oai-pmh":
            src = f'<a href="{s["url"]}?verb=ListSets">Academic Works OAI-PMH</a> <code>{s["params"].get("set") or s.get("filter")}</code>'
        elif s["kind"] == "rss":
            src = f'<a href="{s["url"]}">News feed (RSS)</a>' + (f' · {html.escape(s["note"])}' if s.get("note") else "")
        elif s["kind"] == "wordpress":
            src = f'<a href="{s["url"]}?per_page=3">WordPress REST</a>' + (f' · {html.escape(s["note"])}' if s.get("note") else "")
        else:
            src = html.escape(s.get("note", ""))
        rows.append(f'<tr><td><code>{o["method"].upper()} {o["path"]}</code><div class="small muted">{html.escape(o["summary"])}</div></td>'
                    f'<td><span class="badge {b[0]}">{b[1]}</span></td><td><a href="/commons/#{o["schema"]}">{o["schema"]}</a></td><td class="small">{src}</td></tr>')
    k = c["keys"]
    names = "".join(f"<tr><td>{html.escape(ds)}</td><td>{html.escape(', '.join(v) if isinstance(v, list) else (v or '—'))}</td></tr>" for ds, v in k["openDataNames"].items())
    cnt = c["counts"]
    body = f"""<div class="dhead"><div class="wrap"><span class="eyebrow muted small">{c['type']}</span>
<h1>{html.escape(c['name'])}</h1><div class="dom">{c['host']}</div>
<div class="stats" style="margin-top:22px"><div class="stat"><b>{len(c['operations'])}</b><span>operations</span></div>
<div class="stat"><b>{cnt.get('bound',0)}</b><span>bound to a public source</span></div>
<div class="stat"><b>{cnt.get('partial',0)}</b><span>partial</span></div>
<div class="stat"><b>{cnt.get('gap',0)}</b><span>no public source</span></div>
<div class="stat"><b>{cnt.get('design',0)}</b><span>design only</span></div>
<div class="stat"><b>{cnt.get('not-applicable',0)}</b><span>doesn't apply</span></div></div></div></div>
<section><div class="wrap"><div class="section-head"><div class="k">The API</div><h2>{html.escape(c['name'])} API</h2>
<p class="muted">Each operation is designed in the shared shape and bound to the public endpoint that already holds the data.
Every operation bound to NY Open Data, DataCite or Academic Works answers live on the <a href="https://nyc.apievangelist.com/api/">NYC API</a> at <code>https://api.nyc.apievangelist.com/cuny/colleges/…</code>, from a weekly mirror, with a free key. The others link to their source.
Contract: <a href="openapi.yaml">openapi.yaml</a> · <a href="openapi.json">openapi.json</a>.</p></div>
<div class="tablewrap"><table><thead><tr><th>Operation</th><th>Status</th><th>Schema</th><th>Source</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div></div></section>
<section><div class="wrap"><div class="section-head"><div class="k">Keys</div><h2>One college, many names</h2>
<p class="muted">How the public sources identify this college. A shared API has to carry all of these. See the <a href="/commons/#college-keys">college keys</a> schema.</p></div>
<div class="grid cols-2"><div class="tablewrap"><table><tbody><tr><td>IPEDS</td><td>{k['ipeds'] or '—'}</td></tr><tr><td>TAP college code</td><td>{k['tapCollegeCode'] or '—'}</td></tr>
<tr><td>Academic Works set</td><td>{k['academicWorksSet'] or '—'}</td></tr><tr><td>WordPress REST</td><td>{('<a href="'+c['wordpress']+'">'+c['wordpress']+'</a>') if c['wordpress'] else 'none answered'}</td></tr></tbody></table></div>
<div class="tablewrap"><table><thead><tr><th>NY Open Data dataset</th><th>Value used</th></tr></thead><tbody>{names}</tbody></table></div></div>
<p class="small muted" style="margin-top:14px">Checked {c['checked']} with read-only requests.</p></div></section>"""
    open(f"{c['slug']}/index.html", "w").write(page(f"{c['name']} API · CUNY Exploration", f"The design-first API for {c['name']}: what CUNY already publishes about it, bound to the public source, and what is missing.", body, f"/{c['slug']}/"))

# ---------------------------------------------------------------- home
tot = collections.Counter()
for c in manifest["colleges"]:
    tot.update(c["counts"])
cards = []
for t in TYPE_ORDER:
    group = [c for c in manifest["colleges"] if c["type"] == t]
    if not group:
        continue
    cards.append(f'<h3 style="margin-top:26px">{t}{"s" if t not in ("University-wide",) and not t.endswith("s") else ""}</h3><div class="grid cols-3">')
    for c in group:
        cn = c["counts"]
        cards.append(f'<a class="card" href="/{c["slug"]}/"><h3>{html.escape(c["name"])}</h3><div class="dom">{c["host"]}</div>'
                     f'<div class="metrics"><div class="m"><b>{cn.get("bound",0)}</b>bound</div><div class="m"><b>{cn.get("partial",0)}</b>partial</div><div class="m"><b>{cn.get("gap",0)}</b>no source</div><div class="m"><b>{cn.get("design",0)}</b>design</div>' + (f'<div class="m"><b>{cn["not-applicable"]}</b>n/a</div>' if cn.get("not-applicable") else "") + '</div></a>')
    cards.append("</div>")
nops = sum(tot.values())
body = f"""<div class="hero"><div class="wrap"><div class="eyebrow">API Evangelist · City University of New York</div>
<h1>CUNY Exploration</h1><p class="lead">An outside-in map of what the City University of New York publishes for software and AI agents,
college by college, and a design-first API for each of its {len(manifest['colleges'])-1} colleges and schools plus the Central Office. It's built from what CUNY already publishes.</p>
<div class="cta"><a class="btn" href="#colleges">Explore the colleges</a><a class="btn sec" href="/inventory/">API inventory</a>
<a class="btn sec" href="/skills/">Agent Skills</a><a class="btn sec" href="{NYC}/">NYC Exploration</a></div>
<div class="stats" style="margin-top:34px"><div class="stat"><b>{len(manifest['colleges'])}</b><span>APIs designed</span></div>
<div class="stat"><b>{nops}</b><span>operations</span></div><div class="stat"><b>{tot['bound']}</b><span>bound to a public source</span></div>
<div class="stat"><b>{len(COMMONS)}</b><span>shared schemas</span></div><div class="stat"><b>{len(SKILLS) if 'SKILLS' in globals() else 7}</b><span>Agent Skills</span></div></div></div></div>
<section class="plain"><div class="wrap"><div class="callout"><h2>CUNY is a New York agency, and it publishes more than it looks</h2>
<p class="muted" style="margin-bottom:0">On <a href="{NYC}/cuny/">NYC Exploration</a>, CUNY looked empty: almost nothing under its name on NYC Open Data.
That's because CUNY publishes to the <em>State</em> portal. Eight datasets on data.ny.gov cover campuses, enrollment, retention, programs, degrees and staff.
Academic Works exposes every college's scholarship over OAI-PMH. Many college websites answer a WordPress REST API, and the CUNY AI Lab runs a model API and an MCP server.
What's missing is the layer that joins them: one key per college, one shape per object, and one place that lists it all. The same college goes by up to five names across
the state datasets alone. This site is that layer, designed first and bound to the sources that already exist.</p></div></div></section>
<section id="colleges"><div class="wrap"><div class="section-head"><div class="k">{len(manifest['colleges'])} APIs</div><h2>An API for every college</h2>
<p class="muted">Each one has the same operations, bound wherever a public source answers. "No source" means the data isn't public anywhere we could find; "design" means a workflow, like courses or applications, that today lives only inside CUNYfirst.</p></div>{''.join(cards)}</div></section>
<section><div class="wrap"><div class="grid cols-3">
<a class="card" href="/inventory/"><h3>CUNY API inventory</h3><p class="muted small">Everything CUNY already publishes as an API: AI Lab, open data, scholarship, library, and website APIs.</p></a>
<a class="card" href="/research/"><h3>Research data ready for an API</h3><p class="muted small">CUNY research datasets published for people that are one step from being APIs, ranked.</p></a>
<a class="card" href="{PLAYBOOK}/"><h3>The playbook</h3><p class="muted small">APIs for Academic Research: the method for turning a research project into an API, step by step.</p></a>
</div></div></section>"""

# ---------------------------------------------------------------- skills
SKILLS = [
 ("cuny-college-keys", "Resolve a CUNY college to every name and code it goes by", "Use when a question names a CUNY college in any form (\"Hunter\", \"BMCC\", \"CUNY City College\", an IPEDS id or TAP code) and you need the exact value each public source uses before querying it.",
  f"""Fetch the registry, then match the user's words against `name`, `slug`, and every value in `keys.openDataNames`.

```
curl -s {SITE}/data/manifest.json
```

Each college carries `keys.ipeds`, `keys.tapCollegeCode`, `keys.academicWorksSet` and `keys.openDataNames` (the literal string per NY Open Data dataset). Use those exact strings in the other CUNY skills. Note that IPEDS 190576 is shared by the Graduate Center and the schools it reports for, so never join on IPEDS alone."""),
 ("cuny-enrollment", "Fall enrollment for a CUNY college or the whole university", "Use for questions about how many students a CUNY college enrolls, trends since 1990, full-time vs part-time, or FTE.",
  """By college (use the `enrollment` name from cuny-college-keys):

```
curl -s "https://data.ny.gov/resource/487n-fp4r.json?college_name=CUNY%20Hunter%20College&$order=fall_term%20DESC&$limit=50"
```

University-wide: `https://data.ny.gov/resource/366h-mnau.json`. Fields: `fall_term`, `enrollment_type_description`, `head_count`, `full_time_equivalent_fte_enrollment`. Read the enrollment type before summing: the rows include totals and their parts."""),
 ("cuny-outcomes", "Retention and graduation rates for a CUNY college", "Use for questions about how many students stay or graduate at a CUNY college, by entering cohort.",
  """```
curl -s "https://data.ny.gov/resource/ba86-tr5c.json?college=CUNY%20Baruch%20College&$order=fall_term%20DESC&$limit=100"
```

Group by `record_type_description` (the measure, such as a one-year retention or a six-year graduation rate) and report `percentage` with its `fall_term` cohort. Graduate and professional schools have no rows here; say so rather than estimating."""),
 ("cuny-find-a-program", "Find which CUNY colleges offer a program", "Use when someone asks which CUNY colleges offer a degree in a field (nursing, computer science, social work), at what level, and whether it is TAP-eligible.",
  """Search by name or by CIP code across all colleges:

```
curl -s "https://data.ny.gov/resource/28gk-bu58.json?$where=upper(program_name)%20like%20'%25NURSING%25'%20AND%20date_closed%20IS%20NULL&$select=college,program_name,award_name,cip_2020_code,tap_eligible,irp_code&$group=college,program_name,award_name,cip_2020_code,tap_eligible,irp_code"
```

Each program repeats across `period` and `record_type` (enrollment and degree counts), so group as shown to list programs once. `irp_code` is the NYSED registered-program code. Applying happens through the CUNY Application; no API accepts an application."""),
 ("cuny-scholarship", "Search what a CUNY college has published in Academic Works", "Use for theses, dissertations, faculty articles, reports and archival collections from a CUNY college.",
  """List a college's collections, then harvest one (use `academicWorksSet` from cuny-college-keys):

```
curl -s "https://academicworks.cuny.edu/do/oai/?verb=ListSets"
curl -s "https://academicworks.cuny.edu/do/oai/?verb=ListRecords&metadataPrefix=oai_dc&set=publication:gc_etds_all"
```

Records are Dublin Core XML; follow `resumptionToken` to page. Cite each work by its `dc:identifier` URL."""),
 ("cuny-research-data", "Find research datasets credited to CUNY", "Use when someone wants data produced by CUNY researchers, not administrative statistics.",
  f"""The NYC API serves them by college, from a snapshot of DataCite (key in the `x-api-key` header, 1 call a second):

```
curl -s -H "x-api-key: $KEY" "https://api.nyc.apievangelist.com/cuny/colleges/hunter/research-datasets?limit=25"
curl -s -H "x-api-key: $KEY" "https://api.nyc.apievangelist.com/cuny/research-datasets?year=2025&publisher=Zenodo"
```

The snapshot is also a plain file: {SITE}/data/research-datasets.csv. `college` is the first CUNY unit a creator names; `colleges` lists every one, and `cuny` means only "City University of New York" was given.

For the current count, ask DataCite directly, which registers each dataset with its creators' affiliations:

```
curl -sg "https://api.datacite.org/dois?query=creators.affiliation.name:%22City%20University%20of%20New%20York%22&resource-type-id=dataset&page[size]=25"
```

That returned 2,118 datasets when checked on 2026-12-21; `meta.total` gives the current count.

For the ranked shortlist of research data that is ready to become an API, read {SITE}/research/. Always give the DOI."""),
 ("cuny-api-directory", "Find an API CUNY already publishes", "Use when someone asks whether CUNY has an API for something: AI models, the learning management system, the library, open data, publications or a college website.",
  f"""Read the inventory at {SITE}/inventory/ and answer from it, with its access notes (many need a CUNY sign-in). Open APIs you can call without a key:

- NY Open Data (SODA): `https://data.ny.gov/resource/<id>.json`
- Academic Works (OAI-PMH): `https://academicworks.cuny.edu/do/oai/?verb=Identify`
- CUNY Manifold (JSON:API): `https://cuny.manifoldapp.org/api/v1/projects`
- College websites (WordPress REST): `https://<host>/wp-json/wp/v2/posts`

Never present a CUNY sign-in API as open."""),
]
os.makedirs("skills", exist_ok=True)
sk_cards = []
for sid, title, when, howto in SKILLS:
    os.makedirs(f"skills/{sid}", exist_ok=True)
    text = f"""---
name: {sid}
description: {title}. {when}
---

# {title}

Part of [CUNY Exploration]({SITE}/skills/). Read-only. Calls public CUNY sources directly; no key needed. The NY Open Data parts are also served in the designed shape at `https://api.nyc.apievangelist.com/cuny/colleges/<slug>/<enrollment|retention|programs|employees|state-aid>` with a free key from https://api.nyc.apievangelist.com/keys, sent as `x-api-key`.

## When to use

{when}

## How

{howto}

## Rules

- Answer from what the source returns. If a college has no rows, say the data isn't published; don't estimate.
- Give the source URL with every number.
"""
    open(f"skills/{sid}/SKILL.md", "w").write(text)
    sk_cards.append(f'<a class="card" href="/skills/{sid}/SKILL.md"><h3>{title}</h3><div class="dom">{sid}</div><p class="muted small">{html.escape(when)}</p></a>')
# ---------------------------------------------------------------- home: search + "how much data" chart
def _rows(p, k="rows"):
    try: return json.load(open(p)).get(k) or 0
    except Exception: return 0
_od = collections.defaultdict(int)
for _c in manifest["colleges"]:
    for _k, _v in (_c.get("opendataRows") or {}).items(): _od[_k] += _v or 0
def _csvrows(p):
    try: return sum(1 for _ in open(p)) - 1
    except Exception: return 0
# (group, label, records, unit, live route, source)
WEALTH = [
 ("Academic programs", "Registered programs by college", _od["programs"], "program rows", "/colleges/{college}/programs", "NY Open Data"),
 ("Courses", "Class sections, current term", _rows("data/course-sections.json"), "sections", "/colleges/{college}/courses", "CUNY Global Class Search"),
 ("Air quality", "NO2 hourly averages", _rows("data/air-quality.json", "hours"), "hours", "/air-quality/no2/hourly", "CCNY Optical Remote Sensing Lab"),
 ("Scholarship", "Academic Works records", _rows("data/academic-works.json"), "records", "/colleges/{college}/scholarship", "Academic Works (OAI-PMH)"),
 ("Air quality", "CO2 hourly averages", _rows("data/air-quality-co2.json", "hours"), "hours", "/air-quality/co2/hourly", "CCNY Optical Remote Sensing Lab"),
 ("Air quality", "Ozone hourly averages", _rows("data/air-quality-o3.json", "hours"), "hours", "/air-quality/ozone/hourly", "CCNY Optical Remote Sensing Lab"),
 ("Students", "Enrollment by term", _od["enrollment"], "rows", "/colleges/{college}/enrollment", "NY Open Data"),
 ("Research", "Research datasets (DataCite)", _rows("data/research-datasets.json"), "datasets", "/research-datasets", "DataCite"),
 ("Air quality", "NO2 daily averages", _rows("data/air-quality.json", "days"), "days", "/air-quality/no2/daily", "CCNY Optical Remote Sensing Lab"),
 ("Students", "Retention by cohort, per college", _od["retention"], "rows", "/colleges/{college}/retention", "NY Open Data"),
 ("Students", "Enrollment and degrees by level", _rows("data/student-data-book.json"), "rows", "/colleges/{college}/enrollment-by-level", "OAREDA Student Data Book"),
 ("Students", "University-wide retention cohorts", _csvrows("data/retention-cohorts.csv"), "rows", "/retention-cohorts", "OAREDA"),
 ("Air quality", "Ozone daily summaries", _rows("data/air-quality-o3.json", "days"), "days", "/air-quality/ozone/daily", "CCNY Optical Remote Sensing Lab"),
 ("Staff", "Employee headcount", _od["headcount"], "rows", "/colleges/{college}/employees", "NY Open Data"),
]
WEALTH = sorted([w for w in WEALTH if w[2]], key=lambda w: -w[2])
_wtot = sum(w[2] for w in WEALTH); _wmax = WEALTH[0][2]
_bars = "".join(
    f'<div class="wb" tabindex="0" data-tip="{html.escape(lab)}: {n:,} {unit} · {html.escape(src)} · GET /cuny{html.escape(rt)}">'
    f'<div class="wl"><span class="wg">{html.escape(g)}</span>{html.escape(lab)}</div>'
    f'<div class="wt"><div class="wf" style="width:{max(n/_wmax*100, 0.4):.2f}%"></div><span class="wn">{n:,}</span></div></div>'
    for g, lab, n, unit, rt, src in WEALTH)
_wtable = "".join(f"<tr><td>{html.escape(g)}</td><td>{html.escape(lab)}</td><td class='num'>{n:,}</td><td>{unit}</td><td><code>/cuny{html.escape(rt)}</code></td><td>{html.escape(src)}</td></tr>" for g, lab, n, unit, rt, src in WEALTH)

# search index: everything a visitor might look for, one small JSON loaded on first focus
SIDX = []
def _ix(kind, title, url, text=""):
    SIDX.append({"k": kind, "t": title, "u": url, "x": text})
for _c in manifest["colleges"]:
    _names = " ".join(_c.get("keys", {}).get("openDataNames", []) if isinstance(_c.get("keys"), dict) else [])
    _ix("College", _c["name"], f"/{_c['slug']}/", f"{_c['type']} {_c['host']} {_c['slug']} {_names}")
    for _o in _c["operations"]:
        _ix("Operation", f"{_c['name']}: {_o['summary']}", f"/{_c['slug']}/", f"{_o['method'].upper()} {_o['path']} {_o['operationId']} {_o['status']}")
for _pd, _pname in [("pilots/ccny-air", "CCNY Air Quality API"), ("pilots/ny-uhmt", "NY-uHMT pilot")]:
    if os.path.exists(f"{_pd}/openapi.json"):
        _ix("Pilot", _pname, f"/{_pd}/", json.load(open(f"{_pd}/openapi.json"))["info"].get("description", "")[:300])
        for _pth, _it in json.load(open(f"{_pd}/openapi.json"))["paths"].items():
            for _m, _o in _it.items():
                _ix("Operation", f"{_pname}: {_o.get('summary', _pth)}", f"/{_pd}/", f"{_m.upper()} {_pth} {_o.get('operationId','')} {_o.get('x-status','')}")
for _k in COMMONS:
    _ix("Schema", _k, "/commons/", "JSON Schema shared by every college API")
for _sid, _st, _sw, _ in SKILLS:
    _ix("Skill", _st, f"/skills/{_sid}/SKILL.md", _sw)
if os.path.exists("mcp/index.mjs"):
    _mjs = open("mcp/index.mjs").read()
    for _n, _d in re.findall(r'name: "([a-z_]+)", description: "([^"]+)"', _mjs) + re.findall(r'^\s+([a-z_]+): \{ res: "[^"]+", desc: "([^"]+)"', _mjs, re.M):
        _ix("MCP tool", _n, "/api/#mcp", _d)
for _p in json.load(open("blog/posts.json")):
    _ix("Story", _p["title"], f"/blog/{_p['slug']}/", _p.get("summary", ""))
for _f in sorted(os.listdir("data")):
    if _f.endswith(".csv"):
        _ix("Data file", _f, f"/data/{_f}", f"{_csvrows('data/' + _f):,} rows")
for _t, _u, _x in [("API reference", "/api/", "every live route, keys, curl examples, MCP server"), ("API inventory", "/inventory/", "APIs CUNY already publishes: AI Lab, open data, library, WordPress"),
                   ("Research data", "/research/", "research datasets and the pilot shortlist"), ("Roadmap", "/roadmap/", "what's next"), ("Changelog", "/changelog/", "what shipped"),
                   ("Commons", "/commons/", "shared JSON Schemas"), ("Agent Skills", "/skills/", "skills for AI agents"), ("Blog", "/blog/", "stories from the data")]:
    _ix("Page", _t, _u, _x)
json.dump(SIDX, open("data/search-index.json", "w"), separators=(",", ":"))

HOME_EXTRA = f"""<style>
.hsearch{{position:relative;max-width:760px;margin:30px 0 0}} .hsearch input{{width:100%;font:inherit;font-size:18px;padding:14px 18px;border-radius:var(--radius);border:1px solid var(--border);background:var(--bg-card);color:var(--fg);box-shadow:var(--shadow)}}
.hsearch input:focus{{outline:2px solid var(--brand);outline-offset:1px}} .sres{{list-style:none;margin:8px 0 0;padding:0;background:var(--bg-card);border:1px solid var(--border);border-radius:var(--radius);box-shadow:var(--shadow);max-height:430px;overflow:auto}}
.sres:empty{{display:none}} .sres li a{{display:flex;gap:12px;align-items:baseline;padding:9px 14px;color:var(--fg);text-decoration:none;border-bottom:1px solid var(--border)}} .sres li a:hover,.sres li a.on{{background:var(--bg-soft)}}
.sres .sk{{flex:0 0 86px;font-size:12px;color:var(--fg-soft);text-transform:uppercase;letter-spacing:.04em}} .sres .sx{{display:block;font-size:13px;color:var(--fg-soft)}} .sres .more{{padding:9px 14px;font-size:13px;color:var(--fg-soft)}}
.wealth{{max-width:980px}} .wb{{display:grid;grid-template-columns:minmax(180px,300px) 1fr;gap:14px;align-items:center;padding:5px 0;border-radius:6px}} .wb:hover,.wb:focus{{background:var(--bg-soft);outline:none}}
.wl{{font-size:14px;text-align:right;line-height:1.25}} .wg{{display:block;font-size:11px;color:var(--fg-soft);text-transform:uppercase;letter-spacing:.05em}}
.wt{{display:flex;align-items:center;gap:8px;min-width:0}} .wf{{height:14px;background:var(--brand);border-radius:0 4px 4px 0;min-width:2px}} .wn{{font-size:13px;color:var(--fg);font-variant-numeric:tabular-nums;white-space:nowrap}}
.wtip{{position:fixed;pointer-events:none;z-index:50;background:var(--fg);color:var(--bg);font-size:13px;padding:7px 10px;border-radius:8px;max-width:340px;display:none}}
@media (max-width:640px){{.wb{{grid-template-columns:1fr}} .wl{{text-align:left}}}}
</style>
<section><div class="wrap"><div class="wealth"><div class="section-head"><div class="k">{_wtot:,} records</div><h2>How much you can query</h2>
<p class="muted">Every bar is a live API route over data CUNY or its labs already publish: {_wtot:,} records across {len(WEALTH)} resources, {len(manifest['colleges'])} colleges and schools. Hover a bar for its source and route; all of it is also one <a href="/api/">API key</a> away.</p></div>
<div role="img" aria-label="Records available by resource, largest first; table below">{_bars}</div>
<details style="margin-top:14px"><summary class="small muted">Show as a table</summary><div class="tablewrap"><table><thead><tr><th>Area</th><th>Resource</th><th>Records</th><th>Unit</th><th>Route</th><th>Source</th></tr></thead><tbody>{_wtable}</tbody></table></div></details>
<p class="small muted">Counts from the snapshots this site was built from; programs, enrollment, retention and headcount are the rows NY Open Data returns for each college.</p></div></div></section>
<div class="wtip" id="wtip"></div>
<script>
(function(){{
 var tip=document.getElementById('wtip');
 document.querySelectorAll('.wb').forEach(function(b){{
  function show(e){{tip.textContent=b.dataset.tip;tip.style.display='block';var r=b.getBoundingClientRect();
   var x=e&&e.clientX?e.clientX+14:r.left+40, y=e&&e.clientY?e.clientY+14:r.bottom+6; tip.style.left=Math.min(x,innerWidth-tip.offsetWidth-10)+'px'; tip.style.top=y+'px';}}
  b.addEventListener('mousemove',show); b.addEventListener('focus',show);
  b.addEventListener('mouseleave',function(){{tip.style.display='none'}}); b.addEventListener('blur',function(){{tip.style.display='none'}});
 }});
 var q=document.getElementById('q'), out=document.getElementById('sres'), idx=null, sel=-1;
 function esc(s){{return s.replace(/[&<>"]/g,function(c){{return {{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]}})}}
 function load(){{ if(idx) return Promise.resolve(idx); return fetch('/data/search-index.json').then(function(r){{return r.json()}}).then(function(j){{idx=j.map(function(e){{e.h=(e.t+' '+e.k+' '+e.x).toLowerCase();e.tl=e.t.toLowerCase();return e}});return idx}}) }}
 var W={{'College':6,'Page':5,'Pilot':5,'Data file':3,'Skill':3,'MCP tool':3,'Story':2,'Schema':2,'Operation':1}};
 function run(){{
  var s=q.value.trim().toLowerCase(); sel=-1; if(!s){{out.innerHTML='';return}}
  load().then(function(ix){{
   var terms=s.split(/\\s+/), hits=[];
   ix.forEach(function(e){{ var sc=0; for(var i=0;i<terms.length;i++){{ var t=terms[i]; if(e.h.indexOf(t)<0) return; sc+= e.tl.indexOf(t)>=0 ? 3 : 1; }} hits.push([sc*10+(W[e.k]||1),e]); }});
   hits.sort(function(a,b){{return b[0]-a[0]}});
   var top=hits.slice(0,30);
   out.innerHTML = top.map(function(h){{var e=h[1];return '<li><a href="'+e.u+'"><span class="sk">'+esc(e.k)+'</span><span>'+esc(e.t)+'<span class="sx">'+esc(e.x.slice(0,140))+'</span></span></a></li>'}}).join('')
     + (hits.length>30?'<li class="more">'+hits.length+' matches; add a word to narrow it</li>':'') + (hits.length?'':'<li class="more">Nothing matches. Try a college, a topic (enrollment, ozone, courses) or a route.</li>');
  }});
 }}
 q.addEventListener('focus',load); q.addEventListener('input',run);
 q.addEventListener('keydown',function(e){{ var a=out.querySelectorAll('a'); if(!a.length) return;
  if(e.key==='ArrowDown'||e.key==='ArrowUp'){{e.preventDefault(); if(sel>=0) a[sel].classList.remove('on'); sel=(sel+(e.key==='ArrowDown'?1:-1)+a.length)%a.length; a[sel].classList.add('on'); a[sel].scrollIntoView({{block:'nearest'}});}}
  else if(e.key==='Enter'){{ location.href=a[sel>=0?sel:0].href; }} else if(e.key==='Escape'){{ out.innerHTML=''; }} }});
}})();
</script>"""
SEARCH_BOX = """<div class="hsearch"><label for="q" class="small" style="display:block;margin-bottom:6px;opacity:.85">Search colleges, operations, routes, schemas, skills, MCP tools, data files and stories</label>
<input id="q" type="search" autocomplete="off" placeholder="Try: hunter enrollment, ozone, courses, scholarship, retention" aria-controls="sres"><ul class="sres" id="sres" role="listbox"></ul></div>"""
body = body.replace('<div class="stats" style="margin-top:34px">', SEARCH_BOX + '<div class="stats" style="margin-top:34px">', 1)
body = body.replace('<section class="plain"><div class="wrap"><div class="callout"><h2>CUNY is a New York agency', HOME_EXTRA + '<section class="plain"><div class="wrap"><div class="callout"><h2>CUNY is a New York agency', 1)
body = body.replace(f"<b>7</b><span>Agent Skills", f"<b>{len(SKILLS)+1}</b><span>Agent Skills")
open("index.html", "w").write(page("CUNY Exploration · API Evangelist", "A design-first API for every CUNY college and school, bound to what CUNY already publishes, with shared schemas and Agent Skills.", body, "/"))

sk_cards.append('<a class="card" href="/skills/cuny-weather-stations/SKILL.md"><h3>NYC neighborhood weather stations</h3><div class="dom">cuny-weather-stations</div><p class="muted small">Air temperature, humidity and rainfall from City College\'s NY-uHMT stations at NYCHA developments, schools and gardens, 2017 to August 2024.</p></a>')
skbody = f"""<div class="dhead"><div class="wrap"><h1>Agent Skills</h1><p class="lead muted">{len(SKILLS)+1} skills that let an AI agent answer questions about CUNY by calling the public sources directly.
Each is a <code>SKILL.md</code> you can drop into Claude or any agent that reads the Agent Skills format.</p></div></div>
<section class="plain"><div class="wrap"><div class="grid cols-2">{''.join(sk_cards)}</div></div></section>"""
open("skills/index.html", "w").write(page("Agent Skills · CUNY Exploration", "Agent Skills for answering questions about CUNY from its public data.", skbody, "/skills/"))

# ---------------------------------------------------------------- commons page
crows = []
for k, s in COMMONS.items():
    src = s.get("x-source", {})
    src_s = f'NY Open Data {src["dataset"]}' if "dataset" in src else (src.get("kind", "") or "—")
    used = sum(1 for c in manifest["colleges"] for o in c["operations"] if o["schema"] == k)
    crows.append(f'<tr id="{k}"><td><a href="/commons/{k}.json"><code>{k}</code></a></td><td>{html.escape(s.get("description", s["title"]))}</td><td>{src_s}</td><td>{used}</td></tr>')
xw = "".join(f'<tr><td><a href="/{c["slug"]}/">{html.escape(c["name"])}</a></td>' + "".join(
    f'<td class="small">{html.escape(", ".join(v) if isinstance(v, list) else (v or "—"))}</td>' for v in c["keys"]["openDataNames"].values()) +
    f'<td>{c["keys"]["ipeds"] or "—"}</td><td>{c["keys"]["tapCollegeCode"] or "—"}</td></tr>' for c in manifest["colleges"])
cbody = f"""<div class="dhead"><div class="wrap"><h1>CUNY commons</h1><p class="lead muted">{len(COMMONS)} shared JSON Schemas. Every college API <code>$ref</code>s these, so a program, an enrollment record or a college means the same thing everywhere.</p></div></div>
<section class="plain"><div class="wrap"><div class="tablewrap"><table><thead><tr><th>Schema</th><th>What it is</th><th>Bound to</th><th>Operations using it</th></tr></thead><tbody>{''.join(crows)}</tbody></table></div></div></section>
<section><div class="wrap"><div class="section-head"><div class="k">The key problem</div><h2>The college key crosswalk</h2>
<p class="muted">Each NY Open Data dataset names CUNY's colleges its own way: "CUNY Hunter College", "Hunter College", "NYC College of Technology", "Bronx CC". Some datasets use two spellings for the same college in different years.
Before anything can be joined, every source's name has to resolve to one key. This table is that crosswalk, and it's the <a href="/commons/college-keys.json">college-keys</a> schema in practice.</p></div>
<div class="tablewrap"><table><thead><tr><th>College</th><th>Campus</th><th>Retention</th><th>Programs</th><th>Enrollment</th><th>Headcount</th><th>IPEDS</th><th>TAP</th></tr></thead><tbody>{xw}</tbody></table></div></div></section>"""
open("commons/index.html", "w").write(page("Commons · CUNY Exploration", "The shared JSON Schemas and the college key crosswalk behind every CUNY college API.", cbody, "/commons/"))

# ---------------------------------------------------------------- doc pages
for src, path, title, desc in [("docs/cuny-api-inventory.md", "inventory", "CUNY API Inventory", "What CUNY already publishes as APIs, across its colleges, research centers and shared systems."),
                               ("CHANGELOG.md", "changelog", "Changelog", "Everything that has shipped on CUNY Exploration, newest first."),
                               ("ROADMAP.md", "roadmap", "Roadmap", "Where CUNY Exploration is headed: what's in progress, what's next, and what isn't planned."),
                               ("docs/cuny-research-data-candidates.md", "research", "CUNY Research Data Ready for an API", "CUNY research datasets already published for people, ranked by how little work it would take to make each an API.")]:
    os.makedirs(path, exist_ok=True)
    b = f'<div class="dhead"><div class="wrap" style="max-width:860px"><h1>{title}</h1><p class="lead muted">{desc}</p></div></div><section class="plain"><div class="wrap md" style="max-width:860px">{re.sub(r"^<h1[^>]*>.*?</h1>\s*", "", md(src), count=1, flags=re.S)}</div></section>'
    b = b.replace('href="/cuny-api-inventory/"', 'href="/inventory/"').replace('href="/cuny-research-data-candidates/"', 'href="/research/"').replace('href="/"', f'href="{PLAYBOOK}/"')
    open(f"{path}/index.html", "w").write(page(f"{title} · CUNY Exploration", desc, b, f"/{path}/"))

# ---------------------------------------------------------------- pilot: NY-uHMT
U = json.load(open("pilots/ny-uhmt/stations.json"))
UA = json.load(open("pilots/ny-uhmt/openapi.json"))
last = max(x["lastObservation"] for x in U["stations"])
srows = "".join(f'<tr><td>{x["site"]}</td><td>{x["code"] or "—"}</td><td>{html.escape(x["name"])}<div class="small muted">{html.escape(x["address"] or "location not in the network readme")}</div></td><td>{x["type"] or "—"}</td>'
    f'<td>{x["firstObservation"][:10]}</td><td>{x["lastObservation"][:10]}</td><td>{round((x["completeness"] or 0)*100)}%</td><td>{x["rowsOutsidePlausibleDates"] or ""}</td><td><a href="{x["file"]}">CSV</a></td></tr>'
    for x in sorted(U["stations"], key=lambda x: (x["site"], x["firstObservation"])))
orows = "".join(f'<tr><td><code>{m.upper()} {pth}</code><div class="small muted">{html.escape(o["summary"])}</div></td><td><span class="badge {dict(bound="ok",permission="partial",design="write").get(o["x-status"],"gap")}">{o["x-status"]}</span></td><td class="small">{html.escape(o["x-source"].get("note",""))}</td></tr>'
    for pth, it in UA["paths"].items() for m, o in it.items())
ub = f"""<div class="dhead"><div class="wrap"><span class="eyebrow muted small">Research pilot · The City College of New York · NOAA CESSRST</span>
<h1>NY Urban Hydro-Meteorological Testbed API</h1><p class="lead muted">The first CUNY research dataset taken through the <a href="{PLAYBOOK}/">APIs for Academic Research</a> playbook: street-level weather at public housing, schools and gardens across the five boroughs, every 15 minutes.</p>
<div class="stats" style="margin-top:22px"><div class="stat"><b>{len(U['stations'])}</b><span>station files</span></div><div class="stat"><b>{sum(x['rows'] for x in U['stations']):,}</b><span>readings</span></div>
<div class="stat"><b>2017</b><span>first reading</span></div><div class="stat"><b>{last[:10]}</b><span>last reading anywhere</span></div></div></div></div>
<section class="plain"><div class="wrap"><div class="callout"><h2>What the assessment found</h2>
<p class="muted">This was ranked the most API-ready research dataset at CUNY. Taking it through the playbook's first stage changed that picture:</p><ul class="muted">
<li><b>It stopped reporting.</b> No station has a reading after {last[:10]}. The files were last rewritten on 2026-02-05, so the server is alive while the stations are not, or their data isn't flowing.</li>
<li><b>The data is good but uneven.</b> Most stations captured 60 to 72% of their expected 15-minute readings; a few logger clocks wrote rows dated 1990 and 2031, which an API must filter.</li>
<li><b>The terms come first.</b> The network's <a href="{U['policy']}">data policy</a> asks users to register, limits use to non-commercial research, education and public service, and requires citation. It doesn't grant redistribution, so this API serves station metadata and quality now, and readings only once the network agrees.</li>
<li><b>The metadata was hiding in a Word file.</b> Station codes, addresses and coordinates live in <a href="https://datadb.noaacrest.org/public/uhmt/readme.docx">readme.docx</a>. Two station files don't match its table.</li></ul>
<p class="muted" style="margin-bottom:0">That's the point of assessing first. The next step for this pilot is a conversation with the network about status, terms and whether it wants an API.</p></div></div></section>
<section><div class="wrap"><div class="section-head"><div class="k">The API</div><h2>Five operations</h2><p class="muted">Contract: <a href="openapi.yaml">openapi.yaml</a> · <a href="openapi.json">openapi.json</a> · data: <a href="stations.json">stations.json</a> · skill: <a href="/skills/cuny-weather-stations/SKILL.md">cuny-weather-stations</a></p></div>
<div class="tablewrap"><table><thead><tr><th>Operation</th><th>Status</th><th>Source</th></tr></thead><tbody>{orows}</tbody></table></div></div></section>
<section><div class="wrap"><div class="section-head"><div class="k">Stations</div><h2>Every station file, measured</h2><p class="muted">Locations from the network's readme. Coverage and completeness measured by API Evangelist on {U['measured']}. Completeness is the share of expected 15-minute readings between the first and last one.</p></div>
<div class="tablewrap"><table><thead><tr><th>Site</th><th>Code</th><th>Station</th><th>Type</th><th>First</th><th>Last</th><th>Complete</th><th>Bad dates</th><th>File</th></tr></thead><tbody>{srows}</tbody></table></div>
<p class="small muted" style="margin-top:14px">Cite: NY Urban Hydro-Meteorological Testbed (NY-uHMT) weather station network, NOAA CESSRST, The City College of New York. https://datadb.noaacrest.org/public/uhmt/</p></div></section>"""
open("pilots/ny-uhmt/index.html", "w").write(page("NY-uHMT Weather Station API · CUNY Exploration", "A design-first API for City College's NYC weather station network, and what assessing it found.", ub, "/pilots/ny-uhmt/"))

# ---------------------------------------------------------------- pilot: CCNY air quality (averages only)
if os.path.exists("pilots/ccny-air/openapi.json") and os.path.exists("data/air-quality.json"):
    AQ = json.load(open("data/air-quality.json")); AQA = json.load(open("pilots/ccny-air/openapi.json"))
    CQ = json.load(open("data/air-quality-co2.json")) if os.path.exists("data/air-quality-co2.json") else {"hoursByYear": {}}
    OQ = json.load(open("data/air-quality-o3.json")) if os.path.exists("data/air-quality-o3.json") else {"daysByYear": {}}
    yrows = "".join(f"<tr><td>{y}</td><td>{AQ['daysByYear'].get(y, '—')}</td><td>{CQ['hoursByYear'].get(y, '—')}</td><td>{OQ['daysByYear'].get(y, '—')}</td></tr>"
                    for y in sorted({str(k) for k in AQ["daysByYear"]} | {str(k) for k in CQ["hoursByYear"]} | {str(k) for k in OQ["daysByYear"]}))
    o3li = (f"""<li><b>Ozone, summers.</b> A {OQ['site']['instrument']} on the same roof records ozone every minute in the warm season, about April or May to September, from {OQ['firstReadingUtc'][:4]} on: {OQ['days']:,} days and {OQ['hours']:,} hours. Each daily row carries the highest 8-hour average, the measure the federal ozone standard uses; it is a research reading, not a regulatory one. The lab's readme documents the format; the Long Island, Lamont and 2020 Aeronomy Lab files are other sites and are left out.</li>""" if "site" in OQ else "")
    co2li = (f"""<li><b>CO2 too.</b> A {CQ['site']['instrument']} on the same roof has logged CO2 and water vapour every 1 to 30 seconds since {CQ['firstReadingUtc'][:10]}: {CQ['hours']:,} hours so far. {CQ['outOfRange']:,} readings outside 350 to 1,500 ppm were dropped as faults. Its clock carries no time zone; it is read as New York local time, which puts the daily CO2 peak in the early morning, as expected for a city.</li><li><b>One stretch reads low.</b> {html.escape(CQ.get('caveat',''))}</li>""" if "site" in CQ else "")
    aorows = "".join(f'<tr><td><code>GET {pth}</code><div class="small muted">{html.escape(o["summary"])}</div></td><td><span class="badge {dict(bound="ok",design="write").get(o["x-status"],"gap")}">{o["x-status"]}</span></td><td class="small">{html.escape(o["x-source"].get("note") or o["x-source"].get("url",""))}</td></tr>'
        for pth, it in AQA["paths"].items() for m, o in it.items())
    ab = f"""<div class="dhead"><div class="wrap"><span class="eyebrow muted small">Research pilot · The City College of New York · NOAA CESSRST</span>
<h1>CCNY Air Quality API</h1><p class="lead muted">The second CUNY research dataset taken through the <a href="{PLAYBOOK}/">APIs for Academic Research</a> playbook, and the first served live: nitrogen dioxide measured every minute on City College's roof since 2018, as hourly and daily averages, carbon dioxide since 2022, as hourly averages, and ozone each summer since 2023.</p>
<div class="stats" style="margin-top:22px"><div class="stat"><b>{AQ['minutes']:,}</b><span>minute readings averaged</span></div><div class="stat"><b>{AQ['hours']:,}</b><span>hours</span></div>
<div class="stat"><b>{AQ['days']:,}</b><span>days</span></div><div class="stat"><b>{AQ['lastReadingUtc'][:10]}</b><span>latest reading</span></div></div></div></div>
<section class="plain"><div class="wrap"><div class="callout"><h2>What the assessment found</h2><ul class="muted">
<li><b>It's current.</b> The lab's <a href="{AQ['source']}">NO2 archive</a> is plain text on a public server, downloaded from the analyzer about monthly. The latest reading is {AQ['lastReadingUtc'][:16].replace('T',' ')} UTC.</li>
<li><b>One instrument, one place.</b> A {AQ['site']['instrument']} at the {AQ['site']['name']} ({AQ['site']['lat']}, {AQ['site']['lon']}). This is one rooftop, not a citywide network.</li>
<li><b>Files overlap.</b> {AQ['overlappingMinutes']:,} minutes appear in more than one file, so the harvest keeps one reading per minute. {AQ['outOfRange']:,} readings outside −5 to 500 ppb were dropped as instrument faults.</li>
<li><b>No terms are stated.</b> Nothing restricts use and nothing grants redistribution, so this API serves averages only, links the minute files rather than copying them, and credits the lab. The archive names {html.escape(AQ['contact'])}.</li>
<li><b>There are gaps.</b> Days with readings by year are below; completeness on each daily row says how much of the day the analyzer recorded.</li>{co2li}{o3li}</ul></div></div></section>
<section><div class="wrap"><div class="section-head"><div class="k">The API</div><h2>Live operations</h2><p class="muted">Contract: <a href="openapi.yaml">openapi.yaml</a> · <a href="openapi.json">openapi.json</a> · averages: <a href="/data/air-quality-no2-daily.csv">daily CSV</a> · <a href="/data/air-quality-no2-hourly.csv">hourly CSV</a> · <a href="/data/air-quality-co2-hourly.csv">CO2 hourly CSV</a> · ozone <a href="/data/air-quality-o3-daily.csv">daily</a> and <a href="/data/air-quality-o3-hourly.csv">hourly</a> CSV · summary: <a href="/data/air-quality.json">air-quality.json</a></p></div>
<div class="tablewrap"><table><thead><tr><th>Operation</th><th>Status</th><th>Source</th></tr></thead><tbody>{aorows}</tbody></table></div>
<pre class="small"><code>curl -H "x-api-key: $KEY" "https://api.nyc.apievangelist.com/cuny/air-quality/no2/daily?month=2026-11"</code></pre></div></section>
<section><div class="wrap"><div class="section-head"><div class="k">Coverage</div><h2>Readings by year</h2></div>
<div class="tablewrap" style="max-width:520px"><table><thead><tr><th>Year</th><th>NO2 days</th><th>CO2 hours</th><th>Ozone days</th></tr></thead><tbody>{yrows}</tbody></table></div>
<p class="small muted" style="margin-top:14px">Cite: Optical Remote Sensing Laboratory, NOAA CESSRST, The City College of New York. {AQ['source']}. Averages computed by API Evangelist, refreshed weekly.</p></div></section>"""
    open("pilots/ccny-air/index.html", "w").write(page("CCNY Air Quality API · CUNY Exploration", "NO2, CO2 and ozone averages from City College's rooftop air-quality lab, served live.", ab, "/pilots/ccny-air/"))

# ---------------------------------------------------------------- blog
posts = json.load(open("blog/posts.json"))
items = []
for p in posts:
    os.makedirs(f"blog/{p['slug']}", exist_ok=True)
    ban = f'<img src="/blog/{p["image"]}" alt="Every CUNY college plotted at its real location and linked into a network; the colleges this post names are lit in gold" style="width:100%;border-radius:12px;margin:0 0 1.4em;display:block">' if p.get("image") else ""
    og = (f'<meta property="og:image" content="{SITE}/blog/{p["card"]}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
          f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{SITE}/blog/{p["card"]}">') if p.get("card") else ""
    b = f'<div class="dhead"><div class="wrap" style="max-width:760px"><div class="small muted">{p["date"]} · {p["author"]}</div><h1>{html.escape(p["title"])}</h1></div></div><section class="plain"><div class="wrap md" style="max-width:760px">{ban}{md("blog/" + p["file"])}</div></section>'
    open(f"blog/{p['slug']}/index.html", "w").write(page(f"{p['title']} · CUNY Exploration", p["summary"], b, f"/blog/{p['slug']}/", og))
    items.append(f'<a class="card" href="/blog/{p["slug"]}/">' + (f'<img src="/blog/{p["image"]}" alt="" style="width:100%;border-radius:8px;margin-bottom:10px;display:block">' if p.get("image") else "") + f'<div class="small muted">{p["date"]}</div><h3>{html.escape(p["title"])}</h3><p class="muted small">{html.escape(p["summary"])}</p></a>')
open("blog/index.html", "w").write(page("Blog · CUNY Exploration", "Stories from mapping CUNY's public data and APIs.", f'<div class="dhead"><div class="wrap"><h1>Blog</h1></div></div><section class="plain"><div class="wrap grid cols-2">{"".join(items)}</div></section>', "/blog/"))
rss = "".join(f"<item><title>{html.escape(p['title'])}</title><link>{SITE}/blog/{p['slug']}/</link><guid>{SITE}/blog/{p['slug']}/</guid><pubDate>{datetime.datetime.fromisoformat(p['date']).strftime('%a, %d %b %Y 00:00:00 +0000')}</pubDate><description>{html.escape(p['summary'])}</description></item>" for p in posts)
open("blog/feed.xml", "w").write(f'<?xml version="1.0"?><rss version="2.0"><channel><title>CUNY Exploration</title><link>{SITE}/blog/</link><description>API Evangelist on CUNY</description>{rss}</channel></rss>')

# ---------------------------------------------------------------- sitemap, llms.txt
# /api/: every operation that answers live on the NYC API, grouped by resource
API = "https://api.nyc.apievangelist.com/cuny"
live = [(c, o) for c in manifest["colleges"] for o in c["operations"] if o["status"] == "bound" and o["source"]["kind"] in ("soda", "fruit") and o["method"] == "get"]
groups = collections.OrderedDict()
for c, o in live:
    groups.setdefault(o["path"].split("/")[-1] if o["path"].count("/") > 2 else "college", []).append((c, o))
LABEL = {"college": "College", "enrollment": "Enrollment", "retention": "Retention and graduation", "programs": "Programs",
         "employees": "Employees", "state-aid": "Excelsior Scholarship", "research-datasets": "Research datasets", "scholarship": "Academic Works",
         "enrollment-by-level": "Enrollment by degree level", "degrees-granted": "Degrees granted"}
SRC = lambda o: ("NY Open Data " + o["source"]["dataset"]) if o["source"]["kind"] == "soda" else ("Academic Works snapshot" if "academic-works" in o["source"]["url"] else "OAREDA Student Data Book" if "student-data-book" in o["source"]["url"] else "DataCite snapshot")
FILT = {"enrollment": "fallTerm, enrollmentType", "retention": "fallTerm, measure", "programs": "cip, award, measure, period",
        "employees": "year", "state-aid": "academicYear", "research-datasets": "year, publisher, repository, doi",
        "scholarship": "year, type, collection", "enrollment-by-level": "level, sector", "degrees-granted": "level, sector", "college": ""}
rrows = "".join(f'<tr><td><code>/colleges/{{college}}{"" if g == "college" else "/" + g}</code></td><td>{LABEL.get(g, g)}</td>'
                f'<td class="small muted">{FILT.get(g, "")}</td><td class="small muted">{SRC(items[0][1])}</td><td class="num">{len(items)}</td></tr>' for g, items in groups.items())
have = {(c["slug"], g) for g, items in groups.items() for c, _ in items}
SHORT = {"college": "Profile", "enrollment": "Enroll.", "retention": "Retention", "programs": "Programs", "employees": "Staff", "state-aid": "Excelsior",
         "research-datasets": "Datasets", "scholarship": "Works", "enrollment-by-level": "By level", "degrees-granted": "Degrees"}
cov_head = "".join(f'<th class="c">{SHORT.get(g, g)}</th>' for g in groups)
cov = "".join(f'<tr><td><a href="/{c["slug"]}/" title="{c["slug"]}">{html.escape(c["name"])}</a></td>'
              + "".join(f'<td class="c">{"●" if (c["slug"], g) in have else "<span class=muted>·</span>"}</td>' for g in groups) + "</tr>"
              for c in manifest["colleges"])
wide = [("/colleges", "Every college and school, with the slug each per-college route uses", "type, city"),
        ("/research-datasets", "Every DataCite dataset with a CUNY-affiliated creator", "college, year, publisher, repository, doi")]
if SDB:
    wide += [("/enrollment-by-level", "Enrollment by college and degree level, CUNY total included (OAREDA)", "college, level, sector"),
             ("/degrees-granted", "Degrees granted by college and award level (OAREDA)", "college, level, sector"),
             ("/retention-cohorts", f"Retention, persistence and graduation of first-time freshmen, fall {SDB['cohorts'][0]} to {SDB['cohorts'][1]} (OAREDA)", "cohort, outcome, yearsFromEntry")]
if AWS:
    wide.append(("/scholarship", "Every work in Academic Works", "college, year, type, collection"))
wrows = "".join(f'<tr><td><code>GET /cuny{pth}</code></td><td class="small">{d}</td><td class="small muted">{f}</td></tr>' for pth, d, f in wide)
abody = f"""<style>.apiw{{max-width:980px}} .apiw pre{{overflow-x:auto;font-size:13px}} .apiw td.c,.apiw th.c{{text-align:center;padding-left:6px;padding-right:6px}} .apiw td.num{{text-align:right}} .apiw .cov td,.apiw .cov th{{font-size:13px;padding-top:4px;padding-bottom:4px}} .apiw .cov th.c{{font-weight:500}} .apiw td code{{white-space:nowrap}} .apiw .cov td:first-child{{white-space:nowrap}}</style>
<div class="dhead"><div class="wrap apiw"><span class="eyebrow muted small">Live · read-only · free key</span><h1>The CUNY API</h1>
<p class="lead muted">{len(live) + len(wide)} routes at <code>{API}</code>, served by the <a href="{NYC}/api/">NYC API</a> from a weekly mirror of NY Open Data, DataCite, Academic Works and OAREDA's Student Data Book.</p></div></div>
<section class="plain"><div class="wrap apiw"><div class="section-head"><div class="k">Start</div><h2>Three steps</h2></div>
<ol class="muted"><li>Get a free key at <a href="https://api.nyc.apievangelist.com/keys">api.nyc.apievangelist.com/keys</a> (GitHub sign-in; 1 call a second, 1,000 a day).</li><li>Send it in the <code>x-api-key</code> header.</li><li>Lists return <code>{{data, meta, links}}</code>. Page with <code>limit</code> (up to 1,000) and <code>links.next</code>; <code>meta.sources</code> names the source and last sync.</li></ol>
<pre>curl -H "x-api-key: $KEY" "{API}/colleges?limit=3"
curl -H "x-api-key: $KEY" "{API}/colleges/hunter/enrollment?fallTerm=Fall%202024"
curl -H "x-api-key: $KEY" "{API}/enrollment-by-level?college=cuny&amp;level=All"</pre>
<p class="muted small">Contract: <a href="{NYC}/cuny/openapi/cuny-colleges.yaml">cuny-colleges.yaml</a> (OpenAPI 3.1). Each college page has its full design, including operations with no public source yet.</p></div></section>
<section><div class="wrap apiw"><div class="section-head"><div class="k">University-wide</div><h2>All of CUNY at once</h2></div>
<div class="tablewrap"><table><thead><tr><th>Route</th><th>What</th><th>Filters</th></tr></thead><tbody>{wrows}</tbody></table></div></div></section>
<section><div class="wrap apiw"><div class="section-head"><div class="k">Per college</div><h2>One route per resource</h2><p class="muted">Swap <code>{{college}}</code> for a slug from <code>/colleges</code> or the table below.</p></div>
<div class="tablewrap"><table><thead><tr><th>Route</th><th>Resource</th><th>Filters</th><th>Source</th><th class="num">Colleges</th></tr></thead><tbody>{rrows}</tbody></table></div>
<h3 style="margin-top:1.6em">Coverage</h3><p class="muted small">● answers live. A gap means no public source has the data, or it doesn't apply; each college page says which.</p>
<div class="tablewrap"><table class="cov"><thead><tr><th>College</th>{cov_head}</tr></thead><tbody>{cov}</tbody></table></div></div></section>
<section id="mcp"><div class="wrap apiw"><div class="section-head"><div class="k">For agents</div><h2>MCP server</h2><p class="muted">The same data as fourteen tools for any MCP client (Claude, Cursor, VS Code), calling these routes with your key. It resolves any name a college goes by, and when a college has no data for a tool, it says why. <a href="https://github.com/api-evangelist/cuny/tree/main/mcp">Source and setup →</a></p></div>
<pre>git clone https://github.com/api-evangelist/cuny &amp;&amp; cd cuny/mcp &amp;&amp; npm install
{{ "mcpServers": {{ "cuny": {{ "command": "node", "args": ["/path/to/cuny/mcp/index.mjs"],
                         "env": {{ "CUNY_API_KEY": "&lt;your key&gt;" }} }} }} }}</pre>
<p class="muted small">Tools: <code>resolve_college</code>, <code>list_colleges</code>, <code>get_college</code>, <code>get_enrollment</code>, <code>get_enrollment_by_level</code>, <code>get_degrees</code>, <code>get_retention</code>, <code>get_retention_cohorts</code>, <code>find_programs</code>, <code>get_courses</code>, <code>get_employees</code>, <code>get_excelsior_awards</code>, <code>find_research_datasets</code>, <code>find_scholarship</code>.</p></div></section>"""
os.makedirs("api", exist_ok=True)
open("api/index.html", "w").write(page("The CUNY API · CUNY Exploration", "Read-only CUNY data, live: enrollment, retention, programs, employees, Excelsior awards, research datasets and Academic Works for every college, with a free key.", abody, "/api/"))

urls = ["/", "/api/", "/inventory/", "/research/", "/pilots/ny-uhmt/", "/pilots/ccny-air/", "/commons/", "/skills/", "/blog/", "/roadmap/", "/changelog/"] + [f"/{c['slug']}/" for c in manifest["colleges"]] + [f"/blog/{p['slug']}/" for p in posts]
open("sitemap.xml", "w").write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{SITE}{u}</loc><lastmod>{TODAY}</lastmod></url>" for u in urls) + "</urlset>")
open("robots.txt", "w").write(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
open("llms.txt", "w").write(f"# CUNY Exploration\n\n> A design-first API for each CUNY college and school, bound to the public sources CUNY already publishes (NY Open Data, Academic Works OAI-PMH, WordPress REST), with shared JSON Schemas and Agent Skills. Sister site to {NYC}.\n\n## Data\n- [Manifest]({SITE}/data/manifest.json): every college, its keys and its operations with sources\n- [Commons]({SITE}/commons/): shared schemas\n\n## Skills\n" + "".join(f"- [{t}]({SITE}/skills/{s}/SKILL.md)\n" for s, t, _, _ in SKILLS) + "\n## APIs\n" + "".join(f"- [{c['name']}]({SITE}/{c['slug']}/openapi.yaml)\n" for c in manifest["colleges"]))
print(f"{len(manifest['colleges'])} colleges, {nops} operations, {dict(tot)}; {len(COMMONS)} schemas; {len(SKILLS)} skills; {len(posts)} posts")
