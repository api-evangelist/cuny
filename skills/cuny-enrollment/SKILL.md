---
name: cuny-enrollment
description: Fall enrollment for a CUNY college or the whole university. Use for questions about how many students a CUNY college enrolls, trends since 1990, full-time vs part-time, or FTE.
---

# Fall enrollment for a CUNY college or the whole university

Part of [CUNY Exploration](https://cuny.apievangelist.com/skills/). Read-only. Calls public CUNY sources directly; no key needed. The NY Open Data parts are also served in the designed shape at `https://api.nyc.apievangelist.com/cuny/colleges/<slug>/<enrollment|retention|programs|employees|state-aid>` with a free key from https://api.nyc.apievangelist.com/keys, sent as `x-api-key`.

## When to use

Use for questions about how many students a CUNY college enrolls, trends since 1990, full-time vs part-time, or FTE.

## How

By college (use the `enrollment` name from cuny-college-keys):

```
curl -s "https://data.ny.gov/resource/487n-fp4r.json?college_name=CUNY%20Hunter%20College&$order=fall_term%20DESC&$limit=50"
```

University-wide: `https://data.ny.gov/resource/366h-mnau.json`. Fields: `fall_term`, `enrollment_type_description`, `head_count`, `full_time_equivalent_fte_enrollment`. Read the enrollment type before summing: the rows include totals and their parts.

## Rules

- Answer from what the source returns. If a college has no rows, say the data isn't published; don't estimate.
- Give the source URL with every number.
