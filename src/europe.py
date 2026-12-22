"""Step 4: download route tables for 30 European countries and airport totals.

Writes data/europe.db with
routes  airport, city (partner), year, passengers   2004, 2009, 2014, 2019
totals  airport, coverage (TOTAL or NAT), year       2004 to 2024 in steps of five

Usage:  python src/europe.py            (downloads)
        python src/europe.py folder/    (loads saved responses: totals.json, be.json, ...)
"""
import json
import sqlite3
import sys
from pathlib import Path

from load import API, CITY_OF, DATA, cells, fetch

COUNTRIES = ("be bg dk de ee ie el es fr hr it lv lt lu hu mt nl at pl pt ro sk fi se no ch uk "
             "si cy is").split()
YEARS = [2004, 2009, 2014, 2019]
QUERY = "?format=JSON&freq=A&unit=PAS&tra_meas=PAS_CRD"

# Airports that replaced each other count as one, otherwise a move looks like a collapse.
MOVED = {"DE_EDDT": "DE_EDDB", "DE_EDDI": "DE_EDDB", "ES_LELC": "ES_LEMI",
         "RO_LRBS": "RO_LROP", "SE_ESGP": "SE_ESGG"}


def get(name, url, folder):
    return fetch(url, Path(folder) / f"{name}.json" if folder else None)


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else None
    years = "".join(f"&time={year}" for year in YEARS)
    totals_url = API + "avia_paoa" + QUERY + "&schedule=TOTAL&tra_cov=TOTAL&tra_cov=NAT" + years + "&time=2024"
    totals, names = [], {}
    for codes, labels, value in cells(get("totals", totals_url, folder)):
        code = MOVED.get(codes["rep_airp"], codes["rep_airp"])
        if codes["rep_airp"] not in MOVED:
            names[code] = labels["rep_airp"].removesuffix(" airport").title()
        totals.append((code, codes["tra_cov"], int(codes["time"]), value))
    routes = []
    for country in COUNTRIES:
        doc = get(country, API + f"avia_par_{country}" + QUERY + years, folder)
        for codes, _, value in cells(doc):
            home, airport, partner_country, partner = codes["airp_pr"].split("_")
            code = MOVED.get(f"{home}_{airport}", f"{home}_{airport}")
            routes.append((code, partner_country, CITY_OF.get(partner, partner), partner,
                           int(codes["time"]), value))
        print(country, end=" ", flush=True)
    DATA.mkdir(exist_ok=True)
    with sqlite3.connect(DATA / "europe.db") as db:
        db.executescript("""
            DROP TABLE IF EXISTS routes; DROP TABLE IF EXISTS totals; DROP TABLE IF EXISTS names;
            CREATE TABLE routes (airport TEXT, country TEXT, city TEXT, partner TEXT, year INT, passengers INT);
            CREATE TABLE totals (airport TEXT, coverage TEXT, year INT, passengers INT);
            CREATE TABLE names (airport TEXT, name TEXT);""")
        db.executemany("INSERT INTO routes VALUES (?,?,?,?,?,?)", routes)
        db.executemany("INSERT INTO totals VALUES (?,?,?,?)", totals)
        db.executemany("INSERT INTO names VALUES (?,?)", names.items())
    print(f"\nLoaded {len(routes)} route rows from {len(COUNTRIES)} countries")


if __name__ == "__main__":
    main()
