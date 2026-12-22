#!/bin/bash
# Weekly snapshot refresh (launchd: net.kinlane.cuny-refresh, Saturdays 18:00 local), ahead of
# the NYC API's Sunday 06:00 UTC sync, which re-reads the CSVs when their content changes.
# Harvests DataCite + Academic Works + OAREDA's Student Data Book, picks up the class sections the
# Thursday Global Class Search job (net.kinlane.cuny-class-search, ~30 h) left in data/course-sections.*, rebuilds the site, commits ONLY the files it owns, pushes.
# Refuses to publish a snapshot that shrank by more than 10%: a short harvest is a failure, not news.
set -uo pipefail
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
cd /Users/kinlane/Github/new-york/cuny || exit 1
echo "=== $(date) start"
git pull -q --rebase || { echo "pull failed"; exit 1; }
rows() { python3 -c "import json;print(json.load(open('$1'))['rows'])" 2>/dev/null || echo 0; }
oldR=$(rows data/research-datasets.json); oldA=$(rows data/academic-works.json); oldO=$(rows data/student-data-book.json)
mkdir -p /tmp/cuny-refresh; cp data/research-datasets.* data/academic-works.* data/student-data-book.* data/retention-cohorts.csv /tmp/cuny-refresh/
python3 scripts/datacite.py || { echo "datacite failed"; cp /tmp/cuny-refresh/research-datasets.* data/; exit 1; }
python3 scripts/academicworks.py || { echo "academic works failed"; cp /tmp/cuny-refresh/academic-works.* data/; exit 1; }
python3 scripts/oareda.py || { echo "oareda failed: keeping last week's Student Data Book"; cp /tmp/cuny-refresh/student-data-book.* /tmp/cuny-refresh/retention-cohorts.csv data/; }
newR=$(rows data/research-datasets.json); newA=$(rows data/academic-works.json); newO=$(rows data/student-data-book.json)
echo "research datasets $oldR -> $newR; academic works $oldA -> $newA; student data book $oldO -> $newO"
if [ $((newR * 10)) -lt $((oldR * 9)) ] || [ $((newA * 10)) -lt $((oldA * 9)) ] || [ $((newO * 10)) -lt $((oldO * 9)) ]; then
  echo "a snapshot shrank by more than 10%: restoring the old files, not publishing"
  cp /tmp/cuny-refresh/* data/; exit 1
fi
# class sections come from the Thursday job; refuse a harvest that shrank by more than 10% vs the committed one
oldC=$(git show HEAD:data/course-sections.json 2>/dev/null | python3 -c "import json,sys;print(json.load(sys.stdin)['rows'])" 2>/dev/null || echo 0); newC=$(rows data/course-sections.json)
echo "class sections $oldC -> $newC"
if [ "$oldC" -gt 0 ] && [ $((newC * 10)) -lt $((oldC * 9)) ]; then echo "class sections shrank: keeping the committed harvest"; git checkout -q HEAD -- data/course-sections.csv data/course-sections.json; fi
python3 scripts/build.py || exit 1
git add data/research-datasets.csv data/research-datasets.json data/academic-works.csv data/academic-works.json \
  data/student-data-book.csv data/student-data-book.json data/retention-cohorts.csv data/course-sections.csv data/course-sections.json data/manifest.json \
  index.html api/index.html sitemap.xml llms.txt commons skills */index.html */openapi.yaml */openapi.json 2>/dev/null
if git diff --cached --quiet; then echo "no change"; exit 0; fi
git commit -qm "Weekly refresh: research datasets $newR, Academic Works $newA, Student Data Book $newO, class sections $newC" && git push -q && echo "pushed $(git log --oneline -1)"
echo "=== $(date) done"
