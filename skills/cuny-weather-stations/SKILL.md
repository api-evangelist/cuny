---
name: cuny-weather-stations
description: Air temperature, humidity and rainfall from City College's NY-uHMT weather stations across New York City. Use for neighborhood heat, rainfall or humidity questions at a NYCHA development, school or garden, 2017 to August 2024.
---

# NYC neighborhood weather stations (NY-uHMT, City College)

Part of [CUNY Exploration](https://cuny.apievangelist.com/pilots/ny-uhmt/). Read-only.

## When to use

Someone asks about temperature, humidity or rainfall at street level in a New York City neighborhood, especially at public housing or schools, between 2017 and August 2024.

## How

1. Find the station: `curl -s https://cuny.apievangelist.com/pilots/ny-uhmt/stations.json`. Each station has `lat`, `long`, `address`, `firstObservation`, `lastObservation` and its `file`.
2. Read that station's CSV from the network (columns `TIMESTAMP,RECORD,AirTF,RH,Rainfall_Tot`, every 15 minutes). Files are up to 8.5 MB; read only the rows you need.

## Rules

- **No station has reported since 2024-08-29.** Never present these as current conditions.
- Ignore rows dated before 2017 or in the future; they are logger clock errors.
- The network's data policy: non-commercial, research, educational and public-service use only, and cite it every time: "NY Urban Hydro-Meteorological Testbed (NY-uHMT) weather station network, NOAA CESSRST, The City College of New York. https://datadb.noaacrest.org/public/uhmt/ (accessed <date>)."
- Don't redistribute the readings; link to the station file.
