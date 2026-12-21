---
name: cuny-college-keys
description: Resolve a CUNY college to every name and code it goes by. Use when a question names a CUNY college in any form ("Hunter", "BMCC", "CUNY City College", an IPEDS id or TAP code) and you need the exact value each public source uses before querying it.
---

# Resolve a CUNY college to every name and code it goes by

Part of [CUNY Exploration](https://cuny.apievangelist.com/skills/). Read-only. Calls public CUNY sources directly; no key needed. The NY Open Data parts are also served in the designed shape at `https://api.nyc.apievangelist.com/cuny/colleges/<slug>/<enrollment|retention|programs|employees|state-aid>` with a free key from https://api.nyc.apievangelist.com/keys, sent as `x-api-key`.

## When to use

Use when a question names a CUNY college in any form ("Hunter", "BMCC", "CUNY City College", an IPEDS id or TAP code) and you need the exact value each public source uses before querying it.

## How

Fetch the registry, then match the user's words against `name`, `slug`, and every value in `keys.openDataNames`.

```
curl -s https://cuny.apievangelist.com/data/manifest.json
```

Each college carries `keys.ipeds`, `keys.tapCollegeCode`, `keys.academicWorksSet` and `keys.openDataNames` (the literal string per NY Open Data dataset). Use those exact strings in the other CUNY skills. Note that IPEDS 190576 is shared by the Graduate Center and the schools it reports for, so never join on IPEDS alone.

## Rules

- Answer from what the source returns. If a college has no rows, say the data isn't published; don't estimate.
- Give the source URL with every number.
