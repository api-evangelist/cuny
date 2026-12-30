# Changelog

All notable work on CUNY Exploration, newest first. Dates are absolute. Every entry links to what shipped; the full history is the [commit log](https://github.com/api-evangelist/cuny/commits/main). Where this is headed is on the [roadmap](/roadmap/).

## 2026-12-29: The CCNY air-quality pilot (NO2, CO2 and ozone), a nursing story, fresher research data, and a refresh that retries

### Added
- **The CCNY Air Quality API, the first research pilot served live.** City College's Optical Remote Sensing Lab measures NO2 every minute on the Administration Building roof; `scripts/orsl-no2.py` turns its public files into averages: 46,794 hourly and 1,962 daily rows from July 2018 to December 4, 2026, from 2.8 million readings. Served at `/cuny/air-quality/no2/hourly` and `/cuny/air-quality/no2/daily`, filterable by `year`, `month` and `date` or `hourUtc`, and refreshed weekly. The archive states no terms, so the API serves averages only and links the minute files rather than copying them. A third of the minutes appear in more than one file and are counted once. [The pilot](/pilots/ccny-air/).
- **Ozone, live.** The lab's 2B Technologies monitor on the same roof records ozone every minute each warm season; `scripts/orsl-o3.py` reads the 53 CCNY Shed files (2023–2026; the format is the one the archive's readme documents) into 7,451 hourly and 351 daily rows, served at `/cuny/air-quality/ozone/hourly` and `/cuny/air-quality/ozone/daily`. Daily rows carry the mean, the highest hour and the highest 8-hour average, the measure the federal standard uses (a research reading, not a regulatory one). The clock is local: the daily peak falls at 2 to 3 pm. The Long Island, Lamont and 2020 Aeronomy Lab files are other sites and are left out. `/air-quality/sites` now lists three pollutants.
- **CO2 hourly averages, live.** The lab's LI-COR LI-850 on the same roof logs CO2 and water vapour every 1 to 30 seconds; `scripts/orsl-co2.py` turns 48 files (1.8 GB, 1.36 million minutes) into 22,708 hourly rows from May 2022 to December 14, 2026, served at `/cuny/air-quality/co2/hourly` with `year`, `month` and `hourUtc` filters and refreshed weekly. The files carry no time zone; the clock is read as New York local time because the daily CO2 peak then falls at 7 am and the low at 2 to 3 pm, as expected for a city. The values are uncorrected: from about May 2024 to mid-2025 they read 20 to 40 ppm below the same months in other years, which points to calibration drift, and the page says so. 2025 has only 301 hours. Verified live the same day. `/air-quality/sites` was marked bound but never had a live route; it now has one, served from `data/air-quality-sites.csv` (one row per site and pollutant, filter by `pollutant`).

- **CUNY's own API address: `https://api.cuny.apievangelist.com`.** The same live routes, keys and limits as `api.nyc.apievangelist.com/cuny` (which keeps working), on a second name for the NYC API's front end: a CloudFront Function maps `api.cuny/<path>` to `/cuny/<path>`, so nothing new runs. Every contract, curl example, skill and the MCP server now use it; keys are still issued at `api.nyc.apievangelist.com/keys`. Responses on api.cuny link back to api.cuny too: `links.self` and `links.next` drop the `/cuny` prefix, read from the `Forwarded` host the line adds. Getting the certificate meant moving `cuny.apievangelist.com` from a CNAME to GitHub Pages' A records and adding a CAA record that allows Amazon, because GitHub's own CAA record, inherited through the CNAME, excludes it.
- **Search and a "how much you can query" chart on the home page.** One box searches 477 things on the site: the 27 colleges, every operation (by college and route), the pilots, schemas, Agent Skills, the 14 MCP tools, data files and stories, from a small index (`data/search-index.json`) loaded on first use, with arrow-key navigation. Below it, one bar per live resource shows how many records each serves, 280,183 in all, largest first, with source and route on hover and a table view. Both rebuild with the site.

### Published
- [Which CUNY Colleges Teach Nursing? One Query](/blog/which-cuny-colleges-teach-nursing/)

### Changed
- **Research pilot 5 assessed: CCNY's air-quality archive.** The Optical Remote Sensing Lab publishes plain-text files on a public server: NO2 every minute since 2018 (newest reading December 4, 2026), CO2 and water vapor every 5 seconds (uploaded December 28), ozone through September and particle counts through August. No terms are stated. It's the most API-ready research data found so far. Details on the [research data](/research/) page.
- **Research pilot 4 assessed.** The Journalism School's community media maps load their outlet directory from Airtable with credentials built into the app; there's no public file or license, and the directory site the maps link to returns 404. It needs the Center for Community Media to publish the data. Details on the [research data](/research/) page.
- **Research datasets 2,141, Academic Works 36,017 records**, up from 2,118 and 36,002. Saturday's refresh refused to publish when DataCite briefly returned 1,680 datasets; today's harvest is back to normal and is now live.
- **The weekly refresh retries before giving up.** A harvest that fails or comes back more than 10% smaller is retried once after 15 minutes. If it's still short, only that source keeps last week's snapshot and the rest publish. Before, one short source blocked every source for the week.
- **Class sections now carry real status.** The December 24 harvest read Open, Wait List and Closed correctly for all 49,494 sections.

## 2026-12-23: Class schedules for 26 colleges, three stories, and Queens news

### Added
- **Class schedules, live.** `/colleges/{college}/courses` for 26 colleges: 49,458 Spring 2027 sections from CUNY Global Class Search, mirrored as a weekly snapshot (`data/course-sections.csv`). Filter by `subject`, `catalogNumber`, `component`, `instructionMode` and `status`. `listCourses` is bound for every college that offers classes (the Central Office is a gap), taking design-only operations from 54 to 27. The `get_courses` MCP tool answers over it.
- **What went wrong on the way, fixed:** the first pass skipped every search for the career the site had just used (it marks it `selected`, which the parser didn't expect), so five community colleges had no sections and four senior colleges were missing a career. A second pass filled exactly those in. It also read every class as Open, because the site's status images all say `alt="Open"`; status now comes from the image title, and the first pass's 27,680 sections stay blank until Thursday's harvest.

### Changed
- **Research pilots 2 and 3 assessed.** CIDR's population and climate data on Harvard Dataverse is blocked: Dataverse's API redirects automated requests to an Access Denied page. John Jay's Data Collaborative for Justice: the stop-and-frisk dashboard loads public CSVs (2003–2017); the jail tracker is Streamlit and the zip-code and county maps are R Shiny, with no files behind them; no license is stated. Details on the [research data](/research/) page.
- **Queens news: live.** Its press releases are dated WordPress pages on the communications subsite; filtering the pages endpoint with `search=press release` leaves only them (29 of 30 when checked, the exception a stray auto-draft page). News now answers for 10 colleges plus the Central Office; Baruch is the one gap.

### Published
- [All of CUNY, by Degree Level](/blog/all-of-cuny-by-degree-level/)
- [CUNY Enrollment Since 1990, by College](/blog/cuny-enrollment-since-1990/)
- [The Weather Stations That Went Quiet](/blog/the-weather-stations-that-went-quiet/)

## 2026-12-22: The OAREDA Student Data Book, blog images, and a tighter API page

### Added
- **OAREDA's Student Data Book, live.** CUNY's Office of Applied Research, Evaluation and Data Analytics publishes its Student Data Book on its own Tableau Server (insights.cuny.edu, guest access), and each view downloads as CSV. Three views are now snapshotted weekly by `scripts/oareda.py`, one request every 30 seconds, and served as 53 new routes:
  - `/colleges/{college}/enrollment-by-level` and `/colleges/{college}/degrees-granted` for 25 colleges, including Law, Journalism, Public Health, Medicine and the Graduate Center, which the State datasets leave out.
  - `/enrollment-by-level`, `/degrees-granted` and `/retention-cohorts` university-wide. Retention covers first-time freshmen by fall cohort, 2010 to 2024.
- **The enrollment term is confirmed, not assumed.** The export doesn't label its term. Its CUNY total, 246,503, equals the Mayor's Management Report FY2026 CUNY headcount, whose FY2025 figure equals NY Open Data's Fall 2024 total, so it is Fall 2025. The weekly harvest keeps that label only while the total holds. Degrees granted are academic year 2024–25: the CUNY total, 44,701, and its 438 doctorates equal NY Open Data's degrees dataset (`ybg5-afvs`) for 2024–2025, and the same rule applies.
- **Three MCP tools** over the new routes: `get_enrollment_by_level`, `get_degrees`, `get_retention_cohorts` (13 tools in all).
- **Blog images: the campus constellation.** Every post gets a banner and a 1200×630 share card: each CUNY college plotted at its real location (NY Open Data `irqs-74ez`), linked into a network, with the colleges the post names lit gold. It's deliberately distinct from NYC Exploration's black-and-white line drawings. `scripts/blog-images.py`.
- **This changelog and the [roadmap](/roadmap/)**, linked from every page.

### Published
- [CUNY Publishes to the State, Not the City](/blog/cuny-publishes-to-the-state-not-the-city/)
- [One College, Five Names](/blog/one-college-five-names/)

### Changed
- **Course schedules are public after all.** CUNY Global Class Search lists every college's class sections with no login, so `listCourses` moves from design-only to a weekly harvest (`scripts/class-search.py`, Thursdays, one request every 30 seconds, about 30 hours a term). The `course` schema is now a class section: class number, section, days and times, room, instruction mode, dates and status, without instructor names. The first Spring 2027 harvest started 2026-12-22; the routes go live once it finishes. Applications stay design-only.
- **`get_courses` MCP tool** (14 tools). Until the first harvest is published it answers with the reason courses aren't live yet.
- **News feeds for three more colleges.** The four colleges whose WordPress REST API publishes no news were checked for feeds (one request every 30 seconds, `scripts/news-feeds.py`, results in `data/news-feeds.json`):
  - **Hunter: live**, from its `news-feed` taxonomy's RSS (`/news/feed/?news-feed=all-news`).
  - **BMCC: live**, from the RSS of its `news` post type, which is hidden from the REST API (`/?post_type=news&feed=rss2`).
  - **Queens: partial.** Press releases are WordPress pages on its communications subsite, and the pages endpoint mixes in other pages.
  - **Baruch: still a gap.** Its news center's posts, feed and REST API are all empty.
- **College news, resolved for the last five.** A read-only check of each site's WordPress post types (one request every 30 seconds) found that the Central Office keeps its news in a custom `news` type: 1,622 items, newest December 16. `/colleges/central-office/news` now calls it. Baruch, BMCC, Hunter and Queens publish no news through WordPress REST at all (BMCC's president's updates and both colleges' event calendars are the closest), so their news operations are now gaps with that reason, not partials. Results: `data/wp-types.json`.
- **OAREDA's Registered Programs Inventory and Wage Dashboard** export only their title panels (an extract date and a chart heading) as CSV; their data sheets aren't named publicly. Not pursued, to keep requests to CUNY's server few.
- **The five employee gaps now say why.** OAREDA's six public dashboards (Student Data Book, Registered Programs Inventory, Fast Facts, HEOA Report, Wage Dashboard, Student Experience Survey) don't cover employees. The State headcount dataset has no rows for Journalism, Public Health, Professional Studies, Labor and Urban Studies or Medicine. The first four share IPEDS id 190576 with the Graduate Center and Medicine shares 190567 with City College, so their staff are probably counted there. That's unconfirmed, so they stay gaps, with that reason on each college page.
- **The [API page](/api/)** uses the site layout and reads in one screen per section: one row per resource with its route template, filters, source and college count, plus a coverage grid of colleges against resources. It replaces a list of 234 routes.
- **18 operations marked "doesn't apply"** instead of "gap", each with its reason: the Central Office enrolls no students; Macaulay students are counted at their home colleges; graduate schools have no freshman retention cohort; the Excelsior Scholarship is for undergraduates; the School of Medicine's BS/MD years report through City College. Gaps fell from 52 to 34. Four more were added with the Student Data Book (Central Office and Macaulay).

## 2026-12-21: Launch

### Added
- **[An API for every CUNY college](/blog/an-api-for-every-cuny-college/)**: 26 colleges and schools plus the Central Office, each with an OpenAPI design built from what CUNY already publishes, shared JSON Schemas in the [commons](/commons/), Agent Skills, the [API inventory](/inventory/) and the [research data candidates](/research/).
- **The college key crosswalk**: every name each college goes by across the State's datasets, mapped to one key, with IPEDS ids, TAP codes and web hosts.
- **Live on the NYC API** at `api.nyc.apievangelist.com/cuny`: operations bound to NY Open Data (campuses, enrollment, retention, programs, employees, Excelsior awards), with the same free key as the rest of the [NYC API](https://nyc.apievangelist.com/api/).
- **[Research datasets](/blog/cuny-research-and-scholarship-api/)**: 2,118 DataCite DOIs with a CUNY-affiliated creator, matched to 17 colleges (`scripts/datacite.py`).
- **Academic Works**: 36,002 records from CUNY's institutional repository over OAI-PMH, by college (`scripts/academicworks.py`).
- **[The API page](/api/)** and an API link in the top navigation.
- **A weekly refresh** (Saturdays) of the snapshots ahead of the NYC API's Sunday sync. It refuses to publish any snapshot that shrank by more than 10%.
- **The [NY-uHMT pilot](/pilots/ny-uhmt/)**: a design-first API for City College's weather-station network, with a station-by-station quality measure. Readings stay with the network.
- **The CUNY MCP server** (`mcp/`): college names resolved offline, and when a college has no data for a tool, it says why. Not yet published to npm or the MCP registry.
- **The story queue**: two stories a weekday, re-measured from the live data each morning before they're drafted.
