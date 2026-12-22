When I launched [CUNY Exploration](https://cuny.apievangelist.com/) earlier today, the administrative side of CUNY was already live: enrollment, retention, programs, staffing and Excelsior awards for every college, served from NY Open Data. The research side wasn't. DataCite listed 2,118 datasets credited to CUNY researchers, and Academic Works held tens of thousands of theses, articles and archives, but you had to go to each source to get them.

Both are now part of the API.

## Research datasets

I took a snapshot of every dataset in DataCite with at least one creator who lists a CUNY affiliation, **2,118 of them**, and matched each one to a college using the affiliation text. 1,813 name a specific college or school. The other 305 just say "City University of New York", and they're filed under the university as a whole.

They're served at `/cuny/research-datasets`, and per college at `/cuny/colleges/<college>/research-datasets`, for the 17 colleges with at least one. You can filter by year, publisher, repository or DOI:

```
curl -H "x-api-key: $KEY" "https://api.nyc.apievangelist.com/cuny/research-datasets?college=ccny&year=2025"
```

The repositories behind them are a mix. EMSL, the national lab facility at Pacific Northwest National Laboratory, holds 932, then Zenodo with 691, Harvard Dataverse 95, figshare 89 and Dryad 81. That EMSL number is almost all one project, which makes Brooklyn College look like CUNY's biggest producer of research data. It's a good reminder that counting DOIs measures how repositories register data, not how much research a college does. I'll come back to that one.

## Academic Works

[CUNY Academic Works](https://academicworks.cuny.edu/) is the university's repository, and it has quietly had an API for years: an OAI-PMH feed, which is how libraries harvest each other's collections. I harvested all of it: **36,002 records** across 26 colleges and schools plus the Central Office.

It's more varied than I expected. There are 11,133 articles, 5,307 doctoral dissertations and 3,431 theses, but also 2,973 issues of student newspapers (1,966 of them Baruch's *The Ticker*), 2,114 sets of meeting minutes (1,759 from Bronx Community College) and 850 course syllabi.

It's served at `/cuny/scholarship`, and per college at `/cuny/colleges/<college>/scholarship`, filterable by year, type and collection. For example, here are 2025's doctoral dissertations; all 280 are from the Graduate Center:

```
curl -H "x-api-key: $KEY" "https://api.nyc.apievangelist.com/cuny/scholarship?type=doctoral_dissertation&year=2025&limit=1000"
```

## How it works

Neither source is something the [NYC API](https://nyc.apievangelist.com/api/) could mirror directly. It copies Socrata datasets, and DataCite and Academic Works aren't Socrata. So the CUNY site now publishes each snapshot as a plain CSV, [research-datasets.csv](https://cuny.apievangelist.com/data/research-datasets.csv) and [academic-works.csv](https://cuny.apievangelist.com/data/academic-works.csv), and the NYC API mirrors those files the same way it handles agency spreadsheets. Both snapshots refresh every Saturday, ahead of the Sunday sync. If a harvest comes back more than 10% smaller than the last one, it's treated as a failure and not published.

Every response says where it came from: `meta.sources` names the snapshot, when it was taken and when it was last synced.

## Where it stands

The CUNY API now has **181 live routes**, and the college APIs have **211 bound operations** out of 323. Everything that answers live is listed on one page, **[cuny.apievangelist.com/api](https://cuny.apievangelist.com/api/)**, grouped by resource, with how to get a free key.

What's still missing is mostly college news. Only 7 of the 27 college websites serve their news through an open API; most of the rest keep it somewhere the standard WordPress API doesn't reach. That's what I'm working on next.

This is also the first step of the [APIs for Academic Research](https://academic-research.apievangelist.com/) playbook in practice: before you build anything new, find what a university already publishes and make it callable.
