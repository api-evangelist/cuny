---
name: cuny-find-a-program
description: Find which CUNY colleges offer a program. Use when someone asks which CUNY colleges offer a degree in a field (nursing, computer science, social work), at what level, and whether it is TAP-eligible.
---

# Find which CUNY colleges offer a program

Part of [CUNY Exploration](https://cuny.apievangelist.com/skills/). Read-only. Calls public CUNY sources directly; no key needed. The NY Open Data parts are also served in the designed shape at `https://api.nyc.apievangelist.com/cuny/colleges/<slug>/<enrollment|retention|programs|employees|state-aid>` with a free key from https://api.nyc.apievangelist.com/keys, sent as `x-api-key`.

## When to use

Use when someone asks which CUNY colleges offer a degree in a field (nursing, computer science, social work), at what level, and whether it is TAP-eligible.

## How

Search by name or by CIP code across all colleges:

```
curl -s "https://data.ny.gov/resource/28gk-bu58.json?$where=upper(program_name)%20like%20'%25NURSING%25'%20AND%20date_closed%20IS%20NULL&$select=college,program_name,award_name,cip_2020_code,tap_eligible,irp_code&$group=college,program_name,award_name,cip_2020_code,tap_eligible,irp_code"
```

Each program repeats across `period` and `record_type` (enrollment and degree counts), so group as shown to list programs once. `irp_code` is the NYSED registered-program code. Applying happens through the CUNY Application; no API accepts an application.

## Rules

- Answer from what the source returns. If a college has no rows, say the data isn't published; don't estimate.
- Give the source URL with every number.
