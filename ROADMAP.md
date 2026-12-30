# Roadmap

Where CUNY Exploration is headed. Status: 🟢 done · 🟡 in progress · ⚪ planned · ⏸ paused · 📋 backlog (not being worked). What already shipped is in the [changelog](/changelog/).

## Now

### 🟡 Close the remaining gaps
36 operations have no public source yet and 27 are design-only: admissions applications, a write that goes through the CUNY Application.
- ⚪ **Employee counts** for Journalism, Public Health, Professional Studies, Labor and Urban Studies and Medicine. OAREDA's public dashboards don't cover employees (checked 2026-12-22), and the State headcount dataset has no rows for them; they're probably counted with the Graduate Center or City College. Closing this needs CUNY to confirm it, or to publish the split.
- ⚪ **Retention** for Professional Studies, and **Excelsior awards** for Professional Studies and Labor and Urban Studies.
- ⚪ **Medicine's scholarship**: the School of Medicine has no Academic Works community of its own.
- 🟢 **The year behind degrees granted**: 2024–25, confirmed 2026-12-22 against NY Open Data `ybg5-afvs`.

### 🟢 Class schedules for every college
`/colleges/{college}/courses` answers for 26 colleges: 49,458 Spring 2027 class sections from CUNY Global Class Search (globalsearch.cuny.edu), public with no login. Each has the class number, course, section, days and times, room, mode, dates and open/closed status. It's an HTML form on CUNYfirst, not an API, so `scripts/class-search.py` harvests it every Thursday, one request every 30 seconds (about 2,700 searches, roughly a day). Instructor names are left out on purpose. Status is blank for the first pass's 27,680 sections until the next harvest. The Central Office offers no classes.

### 🟢 College news
News answers live for 10 colleges plus the Central Office: seven through WordPress REST posts, Hunter and BMCC through RSS feeds, Queens through its press-release pages (filtered with `search=press release`, checked 2026-12-23), and the Central Office through its custom `news` type. Baruch is the one gap: its news center publishes no feed or API (checked 2026-12-22).

### 🟢 Home page search and data overview
- 🟢 **Search across the site** and a **chart of how many records each live route serves**, on the home page (shipped 2026-12-29). Next, if wanted: include research dataset titles and Academic Works records in search, which would mean querying the API rather than a static index.

### 🟡 Stories
Two stories a weekday from the [story queue](https://github.com/api-evangelist/cuny/blob/main/STORIES.md), each re-measured from the live data the morning it's drafted. Next: CUNY enrollment since 1990 by college (Dec 23), and a first look at all 25 units side by side from the Student Data Book.

## Next

- ⏸ **More of OAREDA's public dashboards**: the Registered Programs Inventory and the Wage Dashboard export only title panels as CSV; their data sheets aren't publicly named. Revisit if OAREDA documents them. Fast Facts and the HEOA Report export no data rows.
- 🟡 **Research center APIs**, from the [research data](/research/) shortlist. Assessed 2026-12-23: CIDR's Dataverse datasets are blocked by a bot wall on Dataverse's API; John Jay's Data Collaborative for Justice has one file-backed dashboard (stop-and-frisk, 2003–2017) and no stated license, so it needs the center's agreement. The Journalism School's community media directory (assessed 2026-12-29) loads its data from Airtable with credentials built into the app and publishes no file, so it needs the school to publish it. CCNY's Optical Remote Sensing Lab archive (assessed 2026-12-29) is the strongest so far: public plain-text files, NO2 every minute since 2018 through 2026-12-04 and CO2 every 5 seconds uploaded 2026-12-28, no terms stated either way. It's now [a live pilot](/pilots/ccny-air/): hourly and daily NO2 averages, hourly CO2 averages and hourly and daily ozone (both added 2026-12-29), refreshed weekly, averages only. Next on it: the 2020 Aeronomy Lab ozone files, and asking the lab about the 2024–25 CO2 calibration.
- 🟢 **A CUNY address for the API**: `api.cuny.apievangelist.com`, live 2026-12-29 alongside the NYC path. Response links follow the host the caller used (2026-12-29); shared pages such as `/keys` and the sync log stay on api.nyc.
- 📋 **The MCP server on npm and the MCP registry**, as `@apicommons/cuny-mcp` / `com.apievangelist/cuny-mcp`. Built and tested; publishing is paused.
- 📋 **NY-uHMT**: the pilot's API binds to the network's data only with the network's agreement. Outreach is on the backlog.

## Not planned

- **Anything that needs a sign-in.** Every source here is public, read-only, and fetched at the pace its host asks for.
- **Opinions on CUNY policy or budgets.** The stories describe the data and how it's published.
