# Where the data comes from

| File | What it holds |
|---|---|
| `labs.csv` | 183 labs, scan centres and clinics with a lab in Bengaluru. Three are second pins of the same branch, which leaves 180 |
| `workplaces.csv` | 2,430 named company offices, coworking spaces and office buildings. Walk-in outlets such as loan shops, and repeated pins, are dropped later, which leaves 2,283 |
| `areas.csv` | 101 suburb names, used to say where a workplace is |
| `roads.csv` | Main roads and lakes, only for drawing the map |
| `prices.csv` | List prices in rupees for five packages: 24 walk-in price lists and 5 for home collection |

## Map

The first four files are extracts of OpenStreetMap, from the South India file at
[Geofabrik](https://download.geofabrik.de/asia/india/southern-zone.html), December 2026.

© OpenStreetMap contributors. This data is available under the
[Open Database Licence (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/), not the MIT licence of the code.

To rebuild them: `pip install -e ".[extract]"`, then `python scripts/build_extract.py path/to/southern-zone-latest.osm.pbf`.

Lawyers, accountants and architects are left out, because many of those offices are one named person.

## Prices

Copied by hand on 22 December 2026 from the "All Packages" table on
[Bajaj Finserv Health's Bengaluru page](https://www.bajajfinservhealth.in/lab-tests/bangalore/pathology-category/full-body-checkup/all-packages).
The packages are "Total Wellbeing Full Body" Bronze, Classic, Premium, Silver and Supreme. An empty cell means that lab does not list the package.

`chain` links a price list to a chain on the map. Apollo Diagnostics uses the walk-in prices of Apollo Clinic, which belongs to the same company.

Prices change. Check them before you use them.
