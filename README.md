# CUNY Exploration

**[cuny.apievangelist.com](https://cuny.apievangelist.com)** maps what the City University of New York publishes for software and AI agents, college by college. It's a sister site to [NYC Exploration](https://nyc.apievangelist.com), where CUNY is one of the city's agencies. The method for turning a single research project into an API is the [APIs for Academic Research](https://academic-research.apievangelist.com) playbook.

## What's here

- **An API for every college:** 26 colleges and schools plus the Central Office, in `<slug>/openapi.yaml` (and `.json`). Every operation carries `x-status` and `x-source`, the public endpoint it is bound to.
  - **bound:** a public source answered with data
  - **partial:** the source answers but holds only part of the data
  - **gap:** no public source anywhere we found
  - **design:** a workflow, such as courses or applications, that has no API today
- **`commons/`:** 16 shared JSON Schemas that every college API `$ref`s, plus the college key crosswalk.
- **`skills/`:** 7 Agent Skills (`SKILL.md`) that call the public sources directly.
- **`inventory/` and `research/`:** the CUNY API inventory, and the research data that's ready to become an API. The sources for these are in `docs/`.
- **Live API:** every operation bound to NY Open Data is served by the NYC API at `https://api.nyc.apievangelist.com/cuny/...`. `scripts/export-nyc.py` writes the bindings and the contract into the sibling nyc repo.
- **`blog/`:** the posts are listed in `blog/posts.json`, and the Markdown sits next to it.
- **`data/`:**
  - `colleges.json`: the hand-kept registry, with every name each source uses
  - `probe.json`: what each college answered
  - `manifest.json`: everything the pages read

## Rebuild

```
python3 scripts/probe.py            # read-only GETs: WordPress REST, Academic Works sets, NY Open Data row counts
python3 scripts/build.py            # contracts, commons, skills, pages, sitemap, llms.txt
python3 scripts/verify-bindings.py  # calls every bound operation once; all should return data
```

It's static HTML with no build step to serve. GitHub Pages serves it from `main`, at the root.

Content is CC BY-NC-SA 4.0. This site is not affiliated with or endorsed by CUNY.
