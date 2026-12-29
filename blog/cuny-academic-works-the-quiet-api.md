Kin Lane · DRAFT · December 29, 2026

When I [added CUNY's research data to the API](https://cuny.apievangelist.com/blog/cuny-research-and-scholarship-api/) on December 21, Academic Works got one paragraph: it's the university's institutional repository, it has quietly spoken OAI-PMH for years, and I harvested all of it into a snapshot the API now serves. That paragraph undersold it. A week later, with a fresh harvest in hand, I wanted to look at what's actually inside, because the contents say more about CUNY than the count does.

The repository now answers with 280 sets: the colleges as communities, and inside them the departments, centers, journals and series each college runs. The December 29 harvest returned 36,017 records, up from 36,002 on December 21, so it's growing slowly, and 35,961 of the records point at a full-text file.

What's in it isn't mostly what you'd guess. There are 11,134 articles, 5,309 doctoral dissertations, 3,434 theses, 2,973 student newspaper issues and 2,114 sets of minutes. The minutes are the part I keep coming back to. They're a public record of how CUNY governs itself, and they sit in a scholarly repository where they're far easier for a machine to read than they would be on most college websites.

Every one of the 27 units I track has something in it, but the spread is wide. The Graduate Center has 9,339 records, which makes sense for a doctoral school with a dissertation requirement. Baruch has 4,066, CCNY 3,728, Hunter 2,682, Brooklyn 2,436 and Bronx Community College 2,402. Medgar Evers has 65 and Macaulay 6. Those numbers say more about which libraries and departments have made depositing a habit than about how much scholarship each college produces, so I'd read them as adoption, not output.

Why call it an API when it's really a harvesting protocol? Because it does what I'd ask of one: it's documented by a standard, stable, open, and every record carries a persistent URL. What it can't do is search inside a set, which is why the snapshot exists. The per-college `scholarship` route on the [CUNY API](https://cuny.apievangelist.com/api/) lets you filter by type, year or collection, so "the minutes from Bronx Community College" is one call instead of a full harvest.

The lesson I take from Academic Works is that a university usually has more APIs than it thinks it does. They just weren't built by people who call them that. The librarians who chose OAI-PMH did the hard part years ago. All that's left is to tell everyone else it's there.

*Data: CUNY Academic Works OAI-PMH (`ListSets`, `ListRecords`, oai_dc), harvested December 29, 2026 with `scripts/academicworks.py` (280 sets, 36,017 records); college resolution through `data/colleges.json`.*
