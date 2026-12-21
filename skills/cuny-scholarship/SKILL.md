---
name: cuny-scholarship
description: Search what a CUNY college has published in Academic Works. Use for theses, dissertations, faculty articles, reports and archival collections from a CUNY college.
---

# Search what a CUNY college has published in Academic Works

Part of [CUNY Exploration](https://cuny.apievangelist.com/skills/). Read-only. Calls public CUNY sources directly; no key needed.

## When to use

Use for theses, dissertations, faculty articles, reports and archival collections from a CUNY college.

## How

List a college's collections, then harvest one (use `academicWorksSet` from cuny-college-keys):

```
curl -s "https://academicworks.cuny.edu/do/oai/?verb=ListSets"
curl -s "https://academicworks.cuny.edu/do/oai/?verb=ListRecords&metadataPrefix=oai_dc&set=publication:gc_etds_all"
```

Records are Dublin Core XML; follow `resumptionToken` to page. Cite each work by its `dc:identifier` URL.

## Rules

- Answer from what the source returns. If a college has no rows, say the data isn't published; don't estimate.
- Give the source URL with every number.
