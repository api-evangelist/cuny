---
name: cuny-api-directory
description: Find an API CUNY already publishes. Use when someone asks whether CUNY has an API for something: AI models, the learning management system, the library, open data, publications or a college website.
---

# Find an API CUNY already publishes

Part of [CUNY Exploration](https://cuny.apievangelist.com/skills/). Read-only. Calls public CUNY sources directly; no key needed. The NY Open Data parts are also served in the designed shape at `https://api.nyc.apievangelist.com/cuny/colleges/<slug>/<enrollment|retention|programs|employees|state-aid>` with a free key from https://api.nyc.apievangelist.com/keys, sent as `x-api-key`.

## When to use

Use when someone asks whether CUNY has an API for something: AI models, the learning management system, the library, open data, publications or a college website.

## How

Read the inventory at https://cuny.apievangelist.com/inventory/ and answer from it, with its access notes (many need a CUNY sign-in). Open APIs you can call without a key:

- NY Open Data (SODA): `https://data.ny.gov/resource/<id>.json`
- Academic Works (OAI-PMH): `https://academicworks.cuny.edu/do/oai/?verb=Identify`
- CUNY Manifold (JSON:API): `https://cuny.manifoldapp.org/api/v1/projects`
- College websites (WordPress REST): `https://<host>/wp-json/wp/v2/posts`

Never present a CUNY sign-in API as open.

## Rules

- Answer from what the source returns. If a college has no rows, say the data isn't published; don't estimate.
- Give the source URL with every number.
