#!/usr/bin/env python3
"""mcp/data.json: what the CUNY MCP server needs offline: every college, every name it goes
by (the crosswalk), and which resources answer live for it on the NYC API.
Run after scripts/build.py and scripts/export-nyc.py.  python3 scripts/build-mcp.py [nyc-repo]"""
import json, sys, pathlib, datetime
ROOT = pathlib.Path(__file__).resolve().parent.parent
NYC = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "nyc")
M = json.load(open(ROOT / "data/manifest.json"))
B = json.load(open(NYC / "data/bindings-cuny.json"))["operations"]
live = {b["path"] for b in B}
RES = ["enrollment", "retention", "programs", "employees", "state-aid", "research-datasets", "scholarship", "enrollment-by-level", "degrees-granted", "courses"]
cols = []
for c in M["colleges"]:
    names = {c["name"], c["slug"], c["host"]}
    for v in (c["keys"].get("openDataNames") or {}).values():
        names.update(v if isinstance(v, list) else [v])
    why = {o["path"].split("/")[-1]: o["source"].get("note") for o in c["operations"] if o["status"] in ("gap", "partial", "not-applicable", "design")}
    cols.append({"slug": c["slug"], "name": c["name"], "type": c["type"], "host": c["host"],
                 "ipeds": c["keys"].get("ipeds"), "names": sorted(n for n in names if n),
                 "profile": f"/colleges/{c['slug']}" in live,
                 "live": [r for r in RES if f"/colleges/{c['slug']}/{r}" in live],
                 "missing": {r: why.get(r) or "no public source" for r in RES if f"/colleges/{c['slug']}/{r}" not in live}})
out = {"generated": datetime.date.today().isoformat(), "api": "https://api.nyc.apievangelist.com/cuny",
       "site": "https://cuny.apievangelist.com", "routes": len(live), "colleges": cols}
json.dump(out, open(ROOT / "mcp/data.json", "w"), indent=1)
print(f"{len(cols)} colleges, {len(live)} live routes -> mcp/data.json")
