#!/bin/bash
# Weekly snapshot refresh (launchd: net.kinlane.cuny-refresh, Saturdays 18:00 local), ahead of
# the NYC API's Sunday 06:00 UTC sync, which re-reads the CSVs when their content changes.
# Harvests DataCite + Academic Works + OAREDA's Student Data Book, picks up the class sections the
# Thursday Global Class Search job (net.kinlane.cuny-class-search, ~30 h) left in data/course-sections.*, rebuilds the site, commits ONLY the files it owns, pushes.
# A harvest that fails or shrinks by more than 10% is retried once after 15 minutes; if it's still short,
# that source keeps last week's snapshot and the rest publish. A short harvest is a failure, not news.
set -uo pipefail
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
cd /Users/kinlane/Github/new-york/cuny || exit 1
echo "=== $(date) start"
git pull -q --rebase || { echo "pull failed"; exit 1; }
rows() { python3 -c "import json;print(json.load(open('$1'))['rows'])" 2>/dev/null || echo 0; }
oldR=$(rows data/research-datasets.json); oldA=$(rows data/academic-works.json); oldO=$(rows data/student-data-book.json); oldQ=$(rows data/air-quality.json); oldC=$(rows data/air-quality-co2.json); oldZ=$(rows data/air-quality-o3.json)
mkdir -p /tmp/cuny-refresh; cp data/research-datasets.* data/academic-works.* data/student-data-book.* data/retention-cohorts.csv data/air-quality.json data/air-quality-no2-*.csv data/air-quality-co2* data/air-quality-o3* /tmp/cuny-refresh/ 2>/dev/null
# harvest NAME SCRIPT JSON OLDROWS FILES...: run a harvest; if it fails or comes back more than 10% smaller,
# wait 15 minutes and try once more (a short response from DataCite on 2026-12-26 cost a week of updates).
# If the retry is short too, keep last week's files for THAT source only and publish the rest.
harvest() {
  local name=$1 script=$2 json=$3 old=$4 new; shift 4
  for try in 1 2; do
    if python3 "scripts/$script"; then
      new=$(rows "$json")
      if [ $((new * 10)) -ge $((old * 9)) ]; then echo "$name $old -> $new"; return 0; fi
      echo "$name shrank: $old -> $new (try $try)"
    else
      echo "$name failed (try $try)"
    fi
    [ $try = 1 ] && sleep 900
  done
  echo "$name: keeping last week's snapshot"
  for f in "$@"; do cp "/tmp/cuny-refresh/$(basename "$f")" "$f"; done
  KEPT="$KEPT $name"
}
KEPT=""
harvest "research datasets" datacite.py data/research-datasets.json "$oldR" data/research-datasets.csv data/research-datasets.json
harvest "academic works" academicworks.py data/academic-works.json "$oldA" data/academic-works.csv data/academic-works.json
harvest "ccny no2" orsl-no2.py data/air-quality.json "$oldQ" data/air-quality.json data/air-quality-no2-hourly.csv data/air-quality-no2-daily.csv
harvest "ccny co2" orsl-co2.py data/air-quality-co2.json "$oldC" data/air-quality-co2.json data/air-quality-co2-hourly.csv
harvest "ccny o3" orsl-o3.py data/air-quality-o3.json "$oldZ" data/air-quality-o3.json data/air-quality-o3-hourly.csv data/air-quality-o3-daily.csv
harvest "student data book" oareda.py data/student-data-book.json "$oldO" data/student-data-book.csv data/student-data-book.json data/retention-cohorts.csv
newR=$(rows data/research-datasets.json); newA=$(rows data/academic-works.json); newO=$(rows data/student-data-book.json)
[ -n "$KEPT" ] && echo "kept last week's:$KEPT"
# class sections come from the Thursday job; refuse a harvest that shrank by more than 10% vs the committed one
oldC=$(git show HEAD:data/course-sections.json 2>/dev/null | python3 -c "import json,sys;print(json.load(sys.stdin)['rows'])" 2>/dev/null || echo 0); newC=$(rows data/course-sections.json)
echo "class sections $oldC -> $newC"
if [ "$oldC" -gt 0 ] && [ $((newC * 10)) -lt $((oldC * 9)) ]; then echo "class sections shrank: keeping the committed harvest"; git checkout -q HEAD -- data/course-sections.csv data/course-sections.json; fi
python3 scripts/build-pilot-air.py || echo "air pilot contract not rebuilt"
python3 scripts/build.py || exit 1
git add data/research-datasets.csv data/research-datasets.json data/academic-works.csv data/academic-works.json \
  data/student-data-book.csv data/student-data-book.json data/retention-cohorts.csv data/course-sections.csv data/course-sections.json data/air-quality.json data/air-quality-no2-hourly.csv data/air-quality-no2-daily.csv data/air-quality-co2.json data/air-quality-co2-hourly.csv data/air-quality-sites.csv data/air-quality-o3.json data/air-quality-o3-hourly.csv data/air-quality-o3-daily.csv pilots/ccny-air data/manifest.json \
  index.html api/index.html sitemap.xml llms.txt commons skills */index.html */openapi.yaml */openapi.json 2>/dev/null
if git diff --cached --quiet; then echo "no change"; exit 0; fi
git commit -qm "Weekly refresh: research datasets $newR, Academic Works $newA, Student Data Book $newO, class sections $newC" && git push -q && echo "pushed $(git log --oneline -1)"
echo "=== $(date) done"
