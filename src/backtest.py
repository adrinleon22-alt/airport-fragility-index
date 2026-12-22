"""Step 5: does the fragility score predict which airports lose ground? See RULES.md."""
import json
import sqlite3

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

from load import AIRPORTS
from score import ROOT, scale

WINDOWS = [2009, 2014, 2019]
PARTS = ["loss_before", "lost_before", "hhi"]
SIGNALS = {"loss_before": "Losing passengers", "lost_before": "Losing cities", "hhi": "Few cities dominate",
           "domestic": "High domestic share", "small": "Small airport"}
WAR = ["RU", "UA", "BY"]
NAMES = {**{f"DE_{code}": name for code, name in AIRPORTS.items()},
         "SE_ESMS": "Malmö", "IT_LIEA": "Alghero", "FR_LFST": "Strasbourg", "IT_LIPQ": "Trieste",
         "SE_ESSB": "Stockholm-Bromma", "NO_ENZV": "Stavanger", "IT_LIMJ": "Genoa", "IT_LIMF": "Turin",
         "NO_ENBR": "Bergen", "NO_ENCN": "Kristiansand"}


def lost_share(routes, before, now):
    """Same rule as sql/02: only judge cities that had twice what could be hidden now."""
    old = (routes[routes.year == before].groupby(["airport", "country", "city"])
           .agg(pax=("passengers", "sum"), partners=("partner", "nunique")).reset_index())
    current = routes[routes.year == now]
    old["cutoff"] = old["airport"].map(current.groupby("airport")["passengers"].min())
    still = set(zip(current.airport, current.country, current.city))
    old["lost"] = [key not in still for key in zip(old.airport, old.country, old.city)]
    old = old[old.pax >= 2 * old.cutoff * old.partners]
    old["lost_pax"] = old.pax.where(old.lost & ~old.country.isin(WAR), 0)
    sums = old.groupby("airport")[["lost_pax", "pax"]].sum()
    return 100 * sums.lost_pax / sums.pax


def window(routes, totals, start):
    """One row per airport: what was known at the start, and what happened by the end."""
    total = totals["TOTAL"]
    before, end = start - 5, start + 5
    t = pd.DataFrame({"pax": total[start], "pax_before": total[before], "pax_end": total[end],
                      "domestic": 100 * totals["NAT"][start] / total[start]})
    t["country"] = t.index.str[:2]
    reporting = t[t.pax_end.notna()].country.unique()
    t.loc[t.pax_end.isna() & t.country.isin(reporting), "pax_end"] = 0  # closed
    listed = routes.groupby(["airport", "year"])["passengers"].sum().unstack()
    t = t[(t.pax >= 500_000) & t.pax_end.notna() & t.pax_before.notna()
          & (listed[start].reindex(t.index) >= .7 * t.pax)
          & (listed[before].reindex(t.index) >= .7 * t.pax_before)].copy()
    t["growth"] = np.log(t.pax / t.pax_before)
    t["size"] = np.log(t.pax)
    t["small"] = -t["size"]
    t["loss_before"] = (100 - 100 * t.pax / t.pax_before).clip(lower=0)
    t["lost_before"] = lost_share(routes, before, start).reindex(t.index)
    city = routes[routes.year == start].groupby(["airport", "country", "city"])["passengers"].sum()
    share = 100 * city / t.pax.reindex(city.index.get_level_values("airport")).to_numpy()
    t["hhi"] = (share ** 2).groupby("airport").sum().reindex(t.index)
    t["domestic"] = t["domestic"].fillna(0)
    t = t.dropna(subset=PARTS)
    t["score"] = scale(t[PARTS]).mean(axis=1)
    t["recovery"] = 100 * t.pax_end / t.pax
    t["failed"] = t.recovery <= t.recovery.quantile(.25)
    t["window"] = start
    return t


def fit_predict(train, test, columns):
    def standard(frame):  # within each window, so a crisis year isn't compared with a boom
        by = frame.groupby("window")[columns]
        return (frame[columns] - by.transform("mean")) / by.transform("std")
    model = LogisticRegression().fit(standard(train), train.failed)
    return model.predict_proba(standard(test))[:, 1]


def add_models(data):
    for name, columns in {"simple": ["size", "growth"], "both": ["size", "growth", "score"]}.items():
        for start in WINDOWS:
            test = data.window == start
            data.loc[test, name] = fit_predict(data[~test], data[test], columns)


def auc(data, column):
    return [roc_auc_score(d.failed, d[column]) for _, d in data.groupby("window")]


def interval(data, better, worse, draws=2000):
    """95% interval of the average AUC difference, redrawing whole countries.

    AUC is the share of (failed, not failed) pairs in the right order. Counting those pairs per
    country combination once means each redraw only has to reweight the counts, which is fast."""
    rng = np.random.default_rng(42)
    countries = sorted(data.country.unique())
    draw = rng.multinomial(len(countries), [1 / len(countries)] * len(countries), size=draws)
    difference = np.zeros(draws)
    for _, d in data.groupby("window"):
        member = (d.country.to_numpy()[:, None] == np.array(countries)).astype(float)
        bad, good = d.failed.to_numpy(), ~d.failed.to_numpy()
        pairs = member[bad].sum(0)[:, None] * member[good].sum(0)
        for column, sign in ((better, 1), (worse, -1)):
            x = d[column].to_numpy()
            right = (x[bad][:, None] > x[good]) + .5 * (x[bad][:, None] == x[good])
            wins = member[bad].T @ right @ member[good]
            difference += sign * np.einsum("ni,ij,nj->n", draw, wins, draw) / np.einsum("ni,ij,nj->n", draw, pairs, draw) / data.window.nunique()
    return np.nanpercentile(difference, [2.5, 97.5])


def caught(data, column):
    """Flag the riskiest quarter of each window. How many of the flagged really failed?"""
    flagged = data[column] >= data.groupby("window")[column].transform(lambda s: s.quantile(.75))
    return 100 * data.failed[flagged].mean()


def twins(data, airport="DE_EDDC", count=10):
    now = data[data.window == 2019]
    columns = ["size", "domestic", "growth", "hhi"]
    z = (now[columns] - now[columns].mean()) / now[columns].std()
    distance = ((z - z.loc[airport]) ** 2).sum(axis=1) ** .5
    abroad = distance[now.country != "DE"].nsmallest(count)
    return now.loc[[airport, *abroad.index]].assign(distance=distance)


def main():
    with sqlite3.connect(ROOT / "data" / "europe.db") as db:
        routes = pd.read_sql("SELECT * FROM routes", db)
        totals = pd.read_sql("""SELECT airport, coverage, year, SUM(passengers) AS passengers
                                FROM totals GROUP BY 1, 2, 3""", db)
        names = pd.read_sql("SELECT * FROM names", db, index_col="airport")["name"]
    totals = totals.pivot(index="airport", columns=["coverage", "year"], values="passengers")
    data = pd.concat([window(routes, totals, start) for start in WINDOWS])
    data["name"] = [NAMES.get(code, names[code]) for code in data.index]
    add_models(data)

    print("Airports per window:", data.groupby("window").size().to_dict(),
          "| failed if at or below:", data[data.failed].groupby("window").recovery.max().round(1).to_dict())
    rows = {"Fragility score": "score", "Size and past growth": "simple", "Both together": "both",
            **{label: column for column, label in SIGNALS.items()}}
    result = pd.DataFrame({label: [*auc(data, c), np.mean(auc(data, c)), caught(data, c) / 100]
                           for label, c in rows.items()},
                          index=[*map(str, WINDOWS), "average", "flagged_that_failed"]).T
    print((100 * result).round(1).to_string())
    tests = {"score minus simple": interval(data, "score", "simple"),
             "both minus simple": interval(data, "both", "simple")}
    for label, (low, high) in tests.items():
        print(f"{label}: 95% interval {100 * low:.1f} to {100 * high:.1f} points")
    pair = twins(data)
    print(pair[["name", "pax", "domestic", "growth", "hhi", "recovery", "distance"]].round(2).to_string())

    # Not in RULES.md: looked at afterwards, so treat these two as ideas, not proof.
    now = data[data.window == 2019]
    german = []
    for airport in now.index[now.country == "DE"]:
        pair_de = twins(data, airport)
        german.append([now.name[airport], round(now.recovery[airport], 1),
                       round(pair_de.recovery.iloc[1:].median(), 1)])
    print("German airports behind their twins abroad:", sum(a < b for _, a, b in german), "of", len(german))
    print("German airports in Europe's worst quarter:", int(now.failed[now.country == "DE"].sum()))

    out = ROOT / "output"
    out.mkdir(exist_ok=True)
    data.drop(columns=["small"]).round(3).to_csv(out / "backtest_airports.csv", encoding="utf-8-sig")
    (out / "backtest.json").write_text(json.dumps({
        "auc": {k: [round(100 * x, 1) for x in v] for k, v in result.T.to_dict("list").items()},
        "intervals": {k: [round(100 * x, 1) for x in v] for k, v in tests.items()},
        "airports": data.groupby("window").size().tolist(),
        "german": sorted(german, key=lambda row: row[1] - row[2]),
        "twins": [[r.name_, int(r.pax), round(r.domestic, 1), round(r.recovery, 1)] for r in
                  pair.rename(columns={"name": "name_"}).itertuples()],
    }, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
