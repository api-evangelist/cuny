# Roadmap

Where CUNY Exploration is headed. Status: 🟢 done · 🟡 in progress · ⚪ planned · ⏸ paused · 📋 backlog (not being worked). What already shipped is in the [changelog](/changelog/).

## Now

### 🟡 Close the remaining gaps
35 operations have no public source yet and 54 are design-only. Course schedules turned out to be public (below); admissions applications stay design-only because they're a write that goes through the CUNY Application.
- ⚪ **Employee counts** for Journalism, Public Health, Professional Studies, Labor and Urban Studies and Medicine. OAREDA's public dashboards don't cover employees (checked 2026-12-22), and the State headcount dataset has no rows for them; they're probably counted with the Graduate Center or City College. Closing this needs CUNY to confirm it, or to publish the split.
- ⚪ **Retention** for Professional Studies, and **Excelsior awards** for Professional Studies and Labor and Urban Studies.
- ⚪ **Medicine's scholarship**: the School of Medicine has no Academic Works community of its own.
- 🟢 **The year behind degrees granted**: 2024–25, confirmed 2026-12-22 against NY Open Data `ybg5-afvs`.

### 🟡 Class schedules for every college
CUNY Global Class Search (globalsearch.cuny.edu) shows every college's class sections, public and with no login: class number, section, days and times, room, mode, dates and open/closed status. It's an HTML form on CUNYfirst, not an API, and every search needs a subject and a career, so one term is about 3,500 requests. At one request every 30 seconds that's roughly 30 hours. `scripts/class-search.py` harvests the current term (Spring 2027) every Thursday; the Saturday refresh publishes it, and `/colleges/{college}/courses` goes live for all 27 colleges after the first full run. Instructor names are left out on purpose. First harvest started 2026-12-22.

### 🟢 College news
News answers live for 10 colleges plus the Central Office: seven through WordPress REST posts, Hunter and BMCC through RSS feeds, Queens through its press-release pages (filtered with `search=press release`, checked 2026-12-23), and the Central Office through its custom `news` type. Baruch is the one gap: its news center publishes no feed or API (checked 2026-12-22).

### 🟡 Stories
Two stories a weekday from the [story queue](https://github.com/api-evangelist/cuny/blob/main/STORIES.md), each re-measured from the live data the morning it's drafted. Next: CUNY enrollment since 1990 by college (Dec 23), and a first look at all 25 units side by side from the Student Data Book.

## Next

- ⏸ **More of OAREDA's public dashboards**: the Registered Programs Inventory and the Wage Dashboard export only title panels as CSV; their data sheets aren't publicly named. Revisit if OAREDA documents them. Fast Facts and the HEOA Report export no data rows.
- ⚪ **Research center APIs**: the centers that already publish data for people, ranked on the [research data](/research/) page by how little work each needs.
- ⚪ **A CUNY address for the API**: `api.cuny.apievangelist.com` alongside the NYC path.
- 📋 **The MCP server on npm and the MCP registry**, as `@apicommons/cuny-mcp` / `com.apievangelist/cuny-mcp`. Built and tested; publishing is paused.
- 📋 **NY-uHMT**: the pilot's API binds to the network's data only with the network's agreement. Outreach is on the backlog.

## Not planned

- **Anything that needs a sign-in.** Every source here is public, read-only, and fetched at the pace its host asks for.
- **Opinions on CUNY policy or budgets.** The stories describe the data and how it's published.
