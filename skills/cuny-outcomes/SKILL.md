---
name: cuny-outcomes
description: Retention and graduation rates for a CUNY college. Use for questions about how many students stay or graduate at a CUNY college, by entering cohort.
---

# Retention and graduation rates for a CUNY college

Part of [CUNY Exploration](https://cuny.apievangelist.com/skills/). Read-only. Calls public CUNY sources directly; no key needed. The NY Open Data parts are also served in the designed shape at `https://api.nyc.apievangelist.com/cuny/colleges/<slug>/<enrollment|retention|programs|employees|state-aid>` with a free key from https://api.nyc.apievangelist.com/keys, sent as `x-api-key`.

## When to use

Use for questions about how many students stay or graduate at a CUNY college, by entering cohort.

## How

```
curl -s "https://data.ny.gov/resource/ba86-tr5c.json?college=CUNY%20Baruch%20College&$order=fall_term%20DESC&$limit=100"
```

Group by `record_type_description` (the measure, such as a one-year retention or a six-year graduation rate) and report `percentage` with its `fall_term` cohort. Graduate and professional schools have no rows here; say so rather than estimating.

## Rules

- Answer from what the source returns. If a college has no rows, say the data isn't published; don't estimate.
- Give the source URL with every number.
