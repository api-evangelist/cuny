#!/usr/bin/env python3
"""Harvest class sections from CUNY Global Class Search (globalsearch.cuny.edu).

Public, no login, every college. It is an HTML form on CUNYfirst, not an API, and a
search needs one subject, so a search needs a subject AND a
career ("at least 2 search criteria"), so a full term is ~3,500 requests. We wait DELAY seconds
between every request (the 30 s rule we keep for cuny.edu), so a term takes ~30 hours.
Resumable: progress is kept in data/course-sections.partial.csv plus a done-list, so
an interrupted run picks up where it stopped.

Instructor names are deliberately NOT kept.

  python3 scripts/class-search.py                 # current term, all colleges
  python3 scripts/class-search.py --term 1272     # a given term code
  python3 scripts/class-search.py --college HTR01 --limit 2   # quick test
"""
import argparse, csv, datetime, html, http.cookiejar, json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://globalsearch.cuny.edu/CFGlobalSearchTool/"
DELAY = 30
OUT = ROOT / "data" / "course-sections.csv"
PART = ROOT / "data" / "course-sections.partial.csv"
DONE = ROOT / "data" / "course-sections.done.json"
META = ROOT / "data" / "course-sections.json"

# Global Class Search institution code -> project slug
INST = {"BAR01": "baruch", "BMC01": "bmcc", "BCC01": "bronx-cc", "BKL01": "brooklyn", "CTY01": "ccny",
        "CSI01": "csi", "GRD01": "graduate-center", "NCC01": "guttman", "HOS01": "hostos", "HTR01": "hunter",
        "JJC01": "john-jay", "KCC01": "kingsborough", "LAG01": "laguardia", "LEH01": "lehman", "MHC01": "macaulay",
        "MEC01": "medgar-evers", "NYT01": "city-tech", "QNS01": "queens", "QCC01": "queensborough",
        "SOJ01": "journalism", "SLU01": "labor-urban", "LAW01": "law", "MED01": "medicine", "SPS01": "sps",
        "SPH01": "public-health", "YRK01": "york"}
COLS = ["term", "termName", "college", "institution", "subject", "subjectName", "catalogNumber", "courseTitle",
        "classNumber", "section", "component", "session", "daysTimes", "room", "instructionMode",
        "meetingDates", "startDate", "endDate", "status", "courseTopic", "retrieved"]

cj = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
op.addheaders = [("User-Agent", "Mozilla/5.0 (compatible; cuny.apievangelist.com class-search harvester)")]
_last = [0.0]


def req(path, data=None):
    wait = DELAY - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    for attempt in range(3):
        try:
            r = op.open(BASE + path, urllib.parse.urlencode(data).encode() if data else None, timeout=120)
            _last[0] = time.time()
            return r.read().decode("latin1")
        except Exception as e:  # noqa: BLE001
            _last[0] = time.time()
            print(f"  ! {e} (attempt {attempt + 1})", file=sys.stderr)
            time.sleep(DELAY * (attempt + 2))
    raise RuntimeError(f"failed: {path}")


def text(s):
    s = re.sub(r"<br\s*/?>", " | ", s, flags=re.I)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return " | ".join(p for p in (re.sub(r"\s+", " ", x).strip() for x in s.split(" | ")) if p)


def form_fields(page, name):
    f = re.search(r'<form name="' + name + r'".*?</form>', page, re.S)
    if not f:
        return None
    f = f.group(0)
    d = {}
    for m in re.finditer(r"<input([^>]*)>", f, re.I):
        a = m.group(1)
        n = re.search(r'name=["\']([^"\']+)', a)
        v = re.search(r'value=["\']([^"\']*)', a)
        if n and re.search(r'type=["\']?hidden', a, re.I):
            d[n.group(1)] = v.group(1) if v else ""
    for m in re.finditer(r'<select[^>]*name="([^"]+)"(.*?)</select>', f, re.S):
        sel = re.search(r'<option value=["\']([^"\']*)["\']\s*selected', m.group(2))
        d.setdefault(m.group(1), sel.group(1) if sel else "")
    d.update(instructorName="", meetingStartText="", meetingEndText="", AndMeetingStartText="", AndMeetingEndText="")
    return d


def options(page, name):
    s = re.search(r'name="' + name + r'".*?</select>', page, re.S)
    return [(v, html.unescape(t).strip()) for v, t in re.findall(r"<option value='([^']+)'[^>]*>([^<]*)", s.group(0))] if s else []


def terms():
    p = req("search.jsp")
    return p, options(p, "term_value")


def open_college(code, iname, term, tname):
    req("search.jsp")
    p = req("CFSearchToolController", {"inst_selection": code, "selectedInstName": iname + " | ",
                                       "term_value": term, "selectedTermName": tname, "next_btn": "Next"})
    return p


def parse(page):
    rows = []
    parts = re.split(r'<div class="testing_msg">', page)
    for chunk in parts[1:]:
        head = re.search(r"</a>&nbsp;(.*?)</span>", chunk, re.S)
        if not head:
            continue
        h = html.unescape(head.group(1).replace("&nbsp;", " ")).strip()
        m = re.match(r"(\S+)\s+(\S+)\s+-\s+(.*)", h)
        if not m:
            continue
        subj, num, title = m.groups()
        for tr in re.split(r'(?=<td data-label="Class")', chunk)[1:]:
            tr = re.split(r"</tr>", tr)[0]
            cells = {html.unescape(lab): c for lab, c in re.findall(r'<td data-label="([^"]+)"[^>]*>(.*?)</td>', tr, re.S)}
            if not cells:
                continue
            sec = text(cells.get("Section", ""))
            sm = re.match(r"(\S+)-(\w+)\s*(.*)", sec)
            st = re.search(r'title\s*=\s*"([^"]+)"', cells.get("Status", ""))  # alt is "Open" on every image; title is real
            dates = text(cells.get("Meeting Dates", ""))
            dd = re.findall(r"\d{2}/\d{2}/\d{4}", dates)
            iso = lambda x: f"{x[6:]}-{x[:2]}-{x[3:5]}"
            rows.append({"subject": subj, "catalogNumber": num, "courseTitle": title,
                         "classNumber": text(cells.get("Class", "")),
                         "section": sm.group(1) if sm else sec, "component": sm.group(2) if sm else "",
                         "session": sm.group(3) if sm else "",
                         "daysTimes": text(cells.get("DaysAndTimes", "")), "room": text(cells.get("Room", "")),
                         "instructionMode": text(cells.get("Instruction Mode", "")),
                         "meetingDates": dates, "startDate": iso(dd[0]) if dd else "", "endDate": iso(dd[-1]) if dd else "",
                         "status": (st.group(1) if st else text(cells.get("Status", ""))),
                         "courseTopic": text(cells.get("Course Topic", ""))})
    return rows


def pick_term(opts):
    # the current/upcoming fall or spring term: the newest non-summer term listed
    regular = [o for o in opts if "Summer" not in o[1] and "Winter" not in o[1]]
    return max(regular or opts, key=lambda o: int(o[0]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--term")
    ap.add_argument("--college", action="append")
    ap.add_argument("--limit", type=int, default=0, help="subjects per college (testing)")
    ap.add_argument("--delay", type=int, default=DELAY)
    a = ap.parse_args()
    import fcntl
    lock = open(ROOT / "data" / ".class-search.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("another class-search harvest is running; leaving it be")
    globals()["DELAY"] = a.delay
    _, topts = terms()
    term, tname = next((o for o in topts if o[0] == a.term), None) if a.term else pick_term(topts)
    print(f"term {term} {tname}; terms offered: {topts}")
    done = json.loads(DONE.read_text()) if DONE.exists() else {}
    if done.get("term") != term:
        done = {"term": term, "keys": []}
        PART.unlink(missing_ok=True)
    keys = set(done["keys"])
    new = not PART.exists()
    fh = PART.open("a", newline="")
    w = csv.DictWriter(fh, COLS)
    if new:
        w.writeheader()
    today = datetime.date.today().isoformat()
    first = json.loads(META.read_text()).get("started") if META.exists() else None
    for code in (a.college or list(INST)):
        slug = INST[code]
        p = open_college(code, code, term, tname)
        subs = options(p, "subject_name")
        if a.limit:
            subs = subs[: a.limit]
        print(f"{code} {slug}: {len(subs)} subjects", flush=True)
        careers = options(p, "courseCareer")
        print(f"  careers: {careers}", flush=True)
        for (sv, sn), (cv, cn) in [(x, c) for x in subs for c in careers]:
            k = f"{code}:{sv}:{cv}"
            if k in keys:
                continue
            f = form_fields(p, "class_search_form")
            if f is None:  # session lost; reopen the college
                p = open_college(code, code, term, tname)
                f = form_fields(p, "class_search_form")
            f.update(subject_name=sv, selectedSubjectName=sn, courseCareer=cv, selectedCCareerName=cn,
                     search_btn_search="Search")
            r = req("CFSearchToolController", f)
            if "Oops" in r:
                print(f"  ! error page for {k}; reopening", file=sys.stderr)
                p = open_college(code, code, term, tname)
                continue
            rows = parse(r)
            for row in rows:
                row.update(term=term, termName=tname, college=slug, institution=code, subjectName=sn, retrieved=today)
                w.writerow(row)
            fh.flush()
            keys.add(k)
            done["keys"] = sorted(keys)
            DONE.write_text(json.dumps(done))
            print(f"  {sv:6} {cv:4} {len(rows):4} sections", flush=True)
    fh.close()
    if a.limit or a.college:
        print("test run: partial file kept, not promoted")
        return
    PART.replace(OUT)
    rs = list(csv.DictReader(OUT.open()))
    n, by = len(rs), {}
    for r in rs:
        by[r["college"]] = by.get(r["college"], 0) + 1
    META.write_text(json.dumps({"term": term, "termName": tname, "retrieved": today, "rows": n, "byCollege": by, "statusKnown": True,
                                "source": BASE + "search.jsp", "note": "Instructor names omitted by design."}, indent=1))
    DONE.unlink(missing_ok=True)
    print(f"wrote {OUT} ({n} sections)")


if __name__ == "__main__":
    main()
