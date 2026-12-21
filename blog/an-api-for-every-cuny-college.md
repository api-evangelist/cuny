When I mapped New York City government for [NYC Exploration](https://nyc.apievangelist.com/), the City University of New York looked like one of the emptiest agencies in the city. There was almost nothing under its name on NYC Open Data, its course catalog and applications live inside an Oracle PeopleSoft system with no public API, and its 25 or so colleges each run their own website. I gave it the verb *federate* and moved on.

That turned out to be the wrong picture. CUNY sits between the city and the state: it's funded by both, and it publishes to the **State** open data portal rather than the city's. Once I looked there, and at what the colleges themselves publish, there was a lot more to work with. So CUNY now has its own sister site: **[CUNY Exploration](https://cuny.apievangelist.com/)**.

## What I did

I took the same approach I used for NYC, one level down. Instead of one API per city agency, there's one API per CUNY college or school: 26 of them plus the Central Office. Each API has the same operations:

- the college itself, with its location and every key it goes by
- fall enrollment since 1990
- retention and graduation rates
- registered programs, with CIP codes
- employee and faculty headcount
- Excelsior Scholarship recipients and dollars
- its collections and scholarship in CUNY Academic Works
- its latest news
- its courses, and starting an application

Every operation is designed first, in a shared shape, and then **bound to the public endpoint that already holds the data**: a NY Open Data (Socrata) dataset, the Academic Works OAI-PMH feed, or the college's own WordPress REST API.

## What I found

Across the 27 APIs there are **296 operations**. **194 of them are bound** to a public source that returned data when I checked, and 6 more are partial. 42 have no public source anywhere I could find, and 54 are designs for workflows (courses and applications) that only exist inside CUNYfirst today.

That's a much better starting point than most universities have. Eight CUNY datasets on data.ny.gov cover campuses, enrollment, retention, programs, degrees and staff. Academic Works exposes every college's theses, dissertations, articles and archives over OAI-PMH, in 280 collections. 12 of the 27 college websites answered an open WordPress REST API, though only 7 of those serve their news through it. And the CUNY AI Lab already runs a model API and an MCP server.

## The real problem is the names

The data is there. What's missing is the thing that joins it. The same college goes by different names in different datasets, sometimes in the same dataset:

- "CUNY City College", "City College" and "The City College of New York"
- "NYC College of Technology", "New York City College of Technology" and "CUNY New York City College of Technology"
- "Bronx CC" and "Bronx Community College", in the same staffing dataset in different years

The federal IPEDS id doesn't save you either: the Graduate Center and four of the schools it reports for share one. So the first piece of shared infrastructure isn't an API at all. It's a **[college key crosswalk](https://cuny.apievangelist.com/commons/)** that resolves every source's name to one key. Every college API carries it, along with 16 shared JSON Schemas so that a program or an enrollment record means the same thing everywhere.

## Agents first

I also wrote seven **[Agent Skills](https://cuny.apievangelist.com/skills/)** that let an AI agent answer questions about CUNY by calling these sources directly: resolving a college's keys, enrollment, outcomes, finding which colleges offer a program, searching Academic Works, finding research datasets, and finding an API CUNY already publishes. Which CUNY colleges offer an open nursing program is one SODA query today; 48 programs come back.

**Update, later the same day:** the operations bound to NY Open Data are now live on the [NYC API](https://nyc.apievangelist.com/api/), at `https://api.nyc.apievangelist.com/cuny/colleges/<college>/...`: 136 of them, mirrored weekly from data.ny.gov, with the same free key as the rest of New York. The Academic Works and WordPress operations still call their sources directly.

## Research, not just administration

Enrollment and programs are the easy part. The more interesting work is research data. DataCite lists **2,118 datasets** with a creator affiliated with the City University of New York, and almost none of them are available as an API. I've folded in the [CUNY API inventory](https://cuny.apievangelist.com/inventory/) and the ranked list of [research data that's ready to become an API](https://cuny.apievangelist.com/research/), like CCNY's network of NYC weather stations.

The method for turning one of those research projects into an API is the **[APIs for Academic Research](https://academic-research.apievangelist.com/)** playbook. I'm going to keep building it out from what I've learned at API Evangelist and APIs.io, using CUNY as the worked example.

CUNY is still part of [NYC Exploration](https://nyc.apievangelist.com/cuny/), since it's one of the city's agencies. This site is where it gets the attention it deserves.
