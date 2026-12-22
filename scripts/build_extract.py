"""Pull Bengaluru's labs, workplaces, area names and main roads out of the OpenStreetMap file for South India.

    python scripts/build_extract.py path/to/southern-zone-latest.osm.pbf

Needs DuckDB's `spatial` add-on. The rest of the project does not. No phone numbers or addresses are kept.
"""

import sys
from pathlib import Path

import duckdb
import pandas as pd

SOURCE = Path(sys.argv[1]).as_posix()
OUT = Path(__file__).resolve().parents[1] / "data"
SOUTH, WEST, NORTH, EAST = 12.80, 77.42, 13.16, 77.80
BOX = f"lat between {SOUTH} and {NORTH} and lon between {WEST} and {EAST}"
NAME = "coalesce(tags['name:en'], tags['name'])"

LAB = r"diagnos|patholog|path ?lab|\blabs?\b|laborator|\bscans?\b|imaging|thyrocare|metropolis|\bsrl\b|agilus|redcliffe|healthians|orange health"
NOT_LAB = r"dental|dent|veterin|\bpet\b|forensic|ayampyad|startup|organic"
# Kinds of office that employ people. Lawyers, accountants and architects are left out: many are one named person.
EMPLOYER = ("company", "it", "coworking", "financial", "insurance", "consulting", "research", "telecommunication", "logistics", "advertising_agency")

con = duckdb.connect()
con.execute("load spatial; set memory_limit = '1500MB'; set threads = 4; set preserve_insertion_order = false")
con.execute(f"create table nodes as select id, lat, lon from st_readosm('{SOURCE}') where kind = 'node' and {BOX}")
con.execute(f"""create table things as select kind::varchar as type, id, lat, lon, refs, tags from st_readosm('{SOURCE}')
    where tags is not null and kind in ('node', 'way') and (kind = 'way' or ({BOX}))
      and (tags['healthcare'] is not null or tags['amenity'] in ('clinic', 'hospital', 'doctors') or tags['office'] is not null
           or tags['building'] = 'office' or tags['place'] = 'suburb'
           or (kind = 'way' and (tags['highway'] in ('motorway', 'trunk', 'primary') or tags['natural'] = 'water')))""")
con.execute("""create table points as select t.id, u.i, n.lat, n.lon from things t, unnest(range(1, len(t.refs) + 1)) u(i)
    join nodes n on n.id = t.refs[u.i] where t.type = 'way'""")
con.execute(f"""create table places as select t.type, t.id, {NAME} as name, tags, round(coalesce(t.lat, w.lat), 5) as lat,
    round(coalesce(t.lon, w.lon), 5) as lon from things t left join (select id, avg(lat) lat, avg(lon) lon from points group by 1) w
    on t.type = 'way' and w.id = t.id where coalesce(t.lat, w.lat) is not null and {NAME} is not null""")


def save(name, query):
    con.sql(query).df().to_csv(OUT / name, index=False, lineterminator="\n")
    print(name, len(pd.read_csv(OUT / name)))


save("labs.csv", f"""select type, id, name, lat, lon from places
    where (tags['healthcare'] is not null or tags['amenity'] in ('clinic', 'hospital', 'doctors'))
      and (tags['healthcare'] = 'laboratory' or regexp_matches(lower(name), '{LAB}')) and not regexp_matches(lower(name), '{NOT_LAB}')
    order by name, id""")
save("workplaces.csv", f"""select type, id, name, case when tags['office'] in {EMPLOYER} then tags['office'] else 'office building' end as kind, lat, lon
    from places where tags['office'] in {EMPLOYER} or (tags['building'] = 'office' and coalesce(tags['office'], 'yes') = 'yes')
    order by name, id""")
save("areas.csv", "select name, lat, lon from places where type = 'node' and tags['place'] = 'suburb' order by name, id")


def thin(line, tolerance=0.0006):
    """Douglas-Peucker: drop points that move the line by less than about 60 m."""
    if len(line) < 3:
        return line
    (x1, y1), (x2, y2) = line[0], line[-1]
    span = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    far, at = 0, 0
    for i, (x, y) in enumerate(line[1:-1], 1):
        away = abs((x2 - x1) * (y1 - y) - (x1 - x) * (y2 - y1)) / span if span else ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
        if away > far:
            far, at = away, i
    return [line[0], line[-1]] if far < tolerance else thin(line[: at + 1], tolerance)[:-1] + thin(line[at:], tolerance)


rows = con.sql("""select t.id, case when t.tags['natural'] = 'water' then 'water' when t.tags['highway'] = 'primary' then 'road' else 'big' end as kind,
    list([p.lon, p.lat] order by p.i) as line from things t join points p using (id)
    where t.type = 'way' and (t.tags['natural'] = 'water' or t.tags['highway'] in ('motorway', 'trunk', 'primary'))
    group by all having count(*) > 1 order by 2, 1""").fetchall()
lines = []
for _, kind, line in rows:
    if kind == "water" and max(p[0] for p in line) - min(p[0] for p in line) < 0.004:
        continue
    lines.append({"kind": kind, "line": ",".join(f"{x:.4f} {y:.4f}" for x, y in thin(line))})
pd.DataFrame(lines).to_csv(OUT / "roads.csv", index=False, lineterminator="\n")
print("roads.csv", len(lines), (OUT / "roads.csv").stat().st_size)
