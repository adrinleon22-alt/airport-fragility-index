"""Step 1: download two Eurostat tables and store them in data/airports.db.

routes  passengers per airport pair (avia_par_de), 2019-2024
totals  official passengers per airport (avia_paoa), 2019-2025

Usage:  python src/load.py                          (downloads)
        python src/load.py routes.json totals.json  (loads saved responses)
"""
import itertools
import json
import sqlite3
import sys
import urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"

# The airports we study. Berlin-Tegel (EDDT) closed in 2020 and is counted as Berlin.
AIRPORTS = {
    "EDDF": "Frankfurt", "EDDM": "Munich", "EDDB": "Berlin", "EDDL": "Düsseldorf",
    "EDDH": "Hamburg", "EDDS": "Stuttgart", "EDDK": "Cologne/Bonn", "EDDV": "Hannover",
    "EDDN": "Nuremberg", "EDLW": "Dortmund", "EDDP": "Leipzig/Halle", "EDDW": "Bremen",
    "EDJA": "Memmingen", "EDDC": "Dresden", "EDFH": "Frankfurt-Hahn",
    "EDSB": "Karlsruhe/Baden-Baden", "EDLV": "Niederrhein (Weeze)",
    "EDDG": "Münster/Osnabrück", "EDLP": "Paderborn/Lippstadt",
}

# Cities served by several airports. Without this, an airline moving from Tegel to BER,
# or from Istanbul Atatürk to the new airport, looks like a lost destination.
CITIES = {
    "Berlin": ["EDDT", "EDDB"], "Istanbul": ["LTBA", "LTFM", "LTFJ"],
    "Moscow": ["UUEE", "UUDD", "UUWW"], "Kyiv": ["UKBB", "UKKK"],
    "London": ["EGLL", "EGKK", "EGSS", "EGGW", "EGLC"], "Paris": ["LFPG", "LFPO"],
    "Milan": ["LIMC", "LIML", "LIME"], "Rome": ["LIRF", "LIRA"], "Venice": ["LIPZ", "LIPH"],
    "Stockholm": ["ESSA", "ESKN"], "Warsaw": ["EPWA", "EPMO"],
    "Tokyo": ["RJTT", "RJAA"], "New York": ["KJFK", "KEWR"],
}
CITY_OF = {code: city for city, codes in CITIES.items() for code in codes}

# Eurostat's labels are long ("MALAGA/COSTA DEL SOL"). We keep the part before the slash,
# except where that would read badly.
NICE = {
    "EDDK": "Cologne/Bonn", "EDDL": "Düsseldorf", "EDDM": "Munich", "EDDN": "Nuremberg",
    "EDDP": "Leipzig/Halle", "EDLP": "Paderborn/Lippstadt", "EDDG": "Münster/Osnabrück",
    "EETN": "Tallinn", "EKCH": "Copenhagen", "EPGD": "Gdansk", "ESGG": "Gothenburg",
    "FAOR": "Johannesburg", "KATL": "Atlanta", "LEMD": "Madrid", "LFSB": "Basel-Mulhouse",
    "LGIR": "Heraklion", "LGKR": "Corfu", "LGRP": "Rhodes", "LIRN": "Naples", "LMML": "Malta",
    "LOWW": "Vienna", "LPPT": "Lisbon", "LROP": "Bucharest", "LYBE": "Belgrade",
    "RJGG": "Nagoya", "ULLI": "St Petersburg", "UMMS": "Minsk", "LGAV": "Athens",
    "LKPR": "Prague", "LSGG": "Geneva", "LIMF": "Turin", "LIRQ": "Florence",
    "GCTS": "Tenerife South", "GMTT": "Tangier", "MUHA": "Havana", "LFRS": "Nantes", "LTBS": "Dalaman", "LTFE": "Bodrum",
}


def city_name(code, label):
    if code in CITY_OF or code in NICE:
        return CITY_OF.get(code) or NICE[code]
    name = label.removesuffix(" airport").split("/")[0].title().strip()
    for ending in (" International Fl.", " International Ca.", " International", " Intl.", " Intl"):
        name = name.removesuffix(ending)
    return name.replace(" De ", " de ").replace(" Del ", " del ")


ROUTES_URL = API + "avia_par_de?format=JSON&freq=A&unit=PAS&tra_meas=PAS_CRD&sinceTimePeriod=2019"
TOTALS_URL = (API + "avia_paoa?format=JSON&freq=A&unit=PAS&tra_meas=PAS_CRD&sinceTimePeriod=2019"
              + "".join(f"&rep_airp=DE_{code}" for code in [*AIRPORTS, "EDDT"]))


def fetch(url, saved=None):
    if saved:
        return json.loads(Path(saved).read_text(encoding="utf-8"))
    with urllib.request.urlopen(url, timeout=180) as response:
        return json.loads(response.read())


def cells(doc):
    """Yield (codes, labels, value). JSON-stat numbers its cells like an odometer:
    the last dimension changes fastest, which is the order itertools.product uses."""
    categories = [doc["dimension"][name]["category"] for name in doc["id"]]
    codes = [sorted(c["index"], key=c["index"].get) for c in categories]
    for position, combo in enumerate(itertools.product(*codes)):
        value = doc["value"].get(str(position))
        if value is not None:
            labels = {n: c["label"][code] for n, c, code in zip(doc["id"], categories, combo)}
            yield dict(zip(doc["id"], combo)), labels, value


def merge_tegel(code):
    return "EDDB" if code == "EDDT" else code


def route_rows(doc):
    for codes, labels, passengers in cells(doc):
        _, airport, country, partner = codes["airp_pr"].split("_")
        airport = merge_tegel(airport)
        if airport not in AIRPORTS:
            continue
        yield (int(codes["time"]), airport, AIRPORTS[airport], country, partner,
               city_name(partner, labels["airp_pr"].split(" - ", 1)[1]), passengers)


def total_rows(doc):
    for codes, _, passengers in cells(doc):
        if codes["schedule"] == "TOTAL" and codes["tra_cov"] in ("TOTAL", "NAT", "INTL"):
            airport = merge_tegel(codes["rep_airp"].split("_")[1])
            yield int(codes["time"]), airport, AIRPORTS[airport], codes["tra_cov"], passengers


def main():
    saved = sys.argv[1:] or [None, None]
    routes = list(route_rows(fetch(ROUTES_URL, saved[0])))
    totals = list(total_rows(fetch(TOTALS_URL, saved[1])))
    DATA.mkdir(exist_ok=True)
    with sqlite3.connect(DATA / "airports.db") as db:
        db.executescript("""
            DROP TABLE IF EXISTS routes; DROP TABLE IF EXISTS totals;
            CREATE TABLE routes (year INT, airport TEXT, airport_name TEXT, country TEXT,
                                 partner TEXT, city TEXT, passengers INT);
            CREATE TABLE totals (year INT, airport TEXT, airport_name TEXT, coverage TEXT,
                                 passengers INT);""")
        db.executemany("INSERT INTO routes VALUES (?,?,?,?,?,?,?)", routes)
        db.executemany("INSERT INTO totals VALUES (?,?,?,?,?)", totals)
    print(f"Loaded {len(routes)} route rows and {len(totals)} airport-total rows")


if __name__ == "__main__":
    main()
