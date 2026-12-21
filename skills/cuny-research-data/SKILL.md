---
name: cuny-research-data
description: Find research datasets credited to CUNY. Use when someone wants data produced by CUNY researchers, not administrative statistics.
---

# Find research datasets credited to CUNY

Part of [CUNY Exploration](https://cuny.apievangelist.com/skills/). Read-only. Calls public CUNY sources directly; no key needed. The NY Open Data parts are also served in the designed shape at `https://api.nyc.apievangelist.com/cuny/colleges/<slug>/<enrollment|retention|programs|employees|state-aid>` with a free key from https://api.nyc.apievangelist.com/keys, sent as `x-api-key`.

## When to use

Use when someone wants data produced by CUNY researchers, not administrative statistics.

## How

The NYC API serves them by college, from a snapshot of DataCite (key in the `x-api-key` header, 1 call a second):

```
curl -s -H "x-api-key: $KEY" "https://api.nyc.apievangelist.com/cuny/colleges/hunter/research-datasets?limit=25"
curl -s -H "x-api-key: $KEY" "https://api.nyc.apievangelist.com/cuny/research-datasets?year=2025&publisher=Zenodo"
```

The snapshot is also a plain file: https://cuny.apievangelist.com/data/research-datasets.csv. `college` is the first CUNY unit a creator names; `colleges` lists every one, and `cuny` means only "City University of New York" was given.

For the current count, ask DataCite directly, which registers each dataset with its creators' affiliations:

```
curl -sg "https://api.datacite.org/dois?query=creators.affiliation.name:%22City%20University%20of%20New%20York%22&resource-type-id=dataset&page[size]=25"
```

That returned 2,118 datasets when checked on 2026-12-21; `meta.total` gives the current count.

For the ranked shortlist of research data that is ready to become an API, read https://cuny.apievangelist.com/research/. Always give the DOI.

## Rules

- Answer from what the source returns. If a college has no rows, say the data isn't published; don't estimate.
- Give the source URL with every number.
