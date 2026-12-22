# Story queue

These are the stories for cuny.apievangelist.com, worked **two a weekday** (morning and afternoon), oldest first. Each one ships to the blog, Kin's LinkedIn (`social/linkedin/li-post.mjs --card`) and the Kin Lane Bluesky account (`social/bluesky/bsky-post.mjs --account kinlane --card`).

The queue holds the angle, not the final figures. Every number gets re-checked against live data on the day the story is drafted. The live sources are:
- NY Open Data (`data.ny.gov`): directly, or through `api.nyc.apievangelist.com/cuny`
- Academic Works OAI-PMH
- DataCite
- `pilots/ny-uhmt/stations.json`

Status: ✅ published · 📝 drafted · ⚪ queued

| # | Slot | Status | Story | Angle + evidence |
|---|---|---|---|---|
| 1 | Dec 21 | ✅ | [An API for Every CUNY College, Built From What CUNY Already Publishes](blog/an-api-for-every-cuny-college.md) | Launch. 27 APIs, 296 operations, 194 bound; 136 now live on the NYC API. |
| 2 | Dec 22 AM | 📝 | [CUNY publishes to the State, not the city](blog/cuny-publishes-to-the-state-not-the-city.md) | On NYC Open Data, CUNY's label returns one external link. On data.ny.gov it has 8 datasets (campuses, enrollment, retention, programs, degrees, headcount). A city agency whose data lives one portal up, and why anyone searching the city's portal concludes CUNY publishes nothing. Re-count both catalogs. **Drafted Dec 22:** re-counted; city agency filter still 1 (the Lehman Bronx portal link), "CUNY" search 13 (only CUNY-specific one is OMB's community college expenditures), State agency filter 8 = 7 datasets + 1 map. |
| 3 | Dec 22 PM | 📝 | [One college, five names](blog/one-college-five-names.md) | The same college is "CUNY City College", "City College" and "The City College of New York" across the State's own datasets. "Bronx CC" vs "Bronx Community College" switches within one dataset. IPEDS 190576 is shared by the Graduate Center and four schools. The case for a published key registry. Re-run the distinct-name queries. **Drafted Dec 22:** headline college is now the Graduate Center (5 names; City College has 3). New: 69 distinct name strings across 5 datasets, IPEDS 190567 shared by City College + School of Medicine, "Fall"/"FALL" term casing flips in 2021. |
| 4 | Dec 23 AM | ⚪ | The weather stations that went quiet | NY-uHMT (City College, NOAA CESSRST): ~20 stations at NYCHA developments, schools and gardens, 15-minute readings since 2017. No reading after 2024-08-29, while the server rewrote the files in Feb 2026. Terms require registration and non-commercial use. What assessing first looks like. Re-check the directory listing and last rows. Neutral on why it stopped. |
| 5 | Dec 23 PM | ⚪ | CUNY enrollment since 1990, by college | `487n-fp4r` / `366h-mnau`: Fall 2024 total 237,671; Fall 2025 is 246,503 (+3.7%) in OAREDA's Student Data Book (confirmed against the Mayor's Management Report FY2026; /cuny/enrollment-by-level), which the State dataset doesn't have yet. The State said Oct 20, 2026 that Fall 2026 rose again, but neither source carries it yet: say so, don't estimate. Which colleges grew and shrank, and the pandemic dip and rebound. Measure the series by college before naming any trend. |
| 6 | Dec 24 AM | ⚪ | Which CUNY colleges teach nursing? One query. | `28gk-bu58`: 48 open nursing programs (Dec 21) across colleges and award levels, with CIP codes and TAP eligibility. The question students ask, answered by an API. Show the live call. |
| 7 | Dec 24 PM | ⚪ | Excelsior dollars by college | `c7f2-hjqd` (HESC): Excelsior recipients and dollars per CUNY college by year. Where free tuition lands. Mind the HESC college codes; Law, Journalism and others have none. |
| 8 | Dec 28 AM | ⚪ | Who teaches at CUNY: full-time vs part-time faculty | `95p4-ep6e`: faculty full-time vs part-time by college since 2009. Measure the ratio over time; watch the two spellings per college. |
| 9 | Dec 28 PM | ⚪ | Staying and finishing: retention and graduation by college | `ba86-tr5c`: one-year retention and graduation rates by entering cohort. Graduate schools have no rows. Compare cohorts carefully: the measures differ by college type. |
| 10 | Dec 29 AM | ⚪ | 2,118 CUNY research datasets, now one API call away | DataCite `creators.affiliation.name:"City University of New York"` (2,118 on Dec 21), now served at `/cuny/research-datasets` and per college. Which repositories hold them (EMSL 932, Zenodo 691, Harvard Dataverse 95), which colleges they credit, and which are ranked ready on /research/. Re-run `scripts/datacite.py` for the count. |
| 11 | Dec 29 PM | ⚪ | CUNY's quiet API: Academic Works | Every college's theses, dissertations, articles and archives, over OAI-PMH in 280 sets. An API nobody calls an API. Count sets and records per college. |
| 12 | Dec 30 AM | ⚪ | Twelve college websites with an open API | 12 of 27 hosts answer WordPress REST; only 7 serve their news through it (the rest use custom post types or block it). Re-probe with `scripts/probe.py`. |
| 13 | Dec 30 PM | ⚪ | A university that already runs an MCP server | The CUNY AI Lab: an OpenAI-compatible model API, the Kale Deploy MCP server (OAuth, protected-resource metadata), 47 GitHub repositories. What the rest of CUNY could reuse. Re-verify each endpoint. |
| 14 | Dec 31 AM | ⚪ | One lab, 932 datasets: why Brooklyn tops CUNY's research data | Brooklyn College is credited with 946 DataCite datasets, more than any other CUNY unit, and 932 of them are a single project: EMSL Project 50490 at the Environmental Molecular Sciences Laboratory (PNNL), registered in 2019 (615) and 2020 (317). Check what each DOI holds before describing it. The point is about counting: DOIs measure how a repository registers data, not how much research a college does. Show the per-college counts with and without EMSL. Re-run `scripts/datacite.py` and re-check the project number and years. |
| 15 | Dec 21 PM | ✅ | CUNY's research datasets and Academic Works, now one API call away | Launch post for the Dec 21 additions: DataCite (2,118 datasets, 18 routes), Academic Works (36,002 records, 27 routes), the /api/ page, the weekly refresh. Published Dec 21: [post](https://cuny.apievangelist.com/blog/cuny-research-and-scholarship-api/) · [LinkedIn](https://www.linkedin.com/feed/update/urn:li:share:7540940111048392704) · [Bluesky](https://bsky.app/profile/kinlane.bsky.social/post/3n57t4aiwgq2v). Numbers re-measured Dec 21 against the live API. Hints at #14 (EMSL) without giving it away. |

## Rules
- Measure the series before reading meaning into a change, and say which dataset and window each number comes from.
- Resolve college names through `data/colleges.json`; never join datasets on IPEDS alone.
- Stay neutral on CUNY policy and budgets. The story is what's visible, or not, in public data.
- Never mention Penn State, NutriGraph or any consulting engagement.
- NY-uHMT readings stay with the network. Link to its files, cite it, and don't republish readings.
