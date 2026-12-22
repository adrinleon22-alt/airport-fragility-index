"""Last step: write docs/index.html, a self-contained dashboard (no server, no libraries)."""
import json
import sqlite3
from pathlib import Path

from score import PARTS, ROOT, build


def main():
    table = build()
    with sqlite3.connect(ROOT / "data" / "airports.db") as db:
        history = db.execute("""SELECT airport_name, coverage, year, SUM(passengers) FROM totals
                                WHERE coverage != 'TOTAL' GROUP BY 1, 2, 3 ORDER BY 3""").fetchall()
        cities = db.execute("""SELECT airport_name, city, SUM(passengers) FROM routes
                               WHERE year = 2024 GROUP BY 1, 2 ORDER BY 3 DESC""").fetchall()
    airports = []
    for name, row in table.iterrows():
        airports.append({
            "name": name, "score": row["score"], "low": int(row["rank_low"]), "high": int(row["rank_high"]),
            "points": [row[f"{part}_points"] for part in PARTS],
            "recovery": row["recovery_2024"], "lost": row["lost_share"], "hhi": row["hhi"],
            "top3": row["top3_share"], "domestic": row["domestic_recovery"],
            "domesticShare": row["domestic_share_2019"],
            "international": row["international_recovery"], "pax": int(row["pax_2024"]),
            "lostList": row["lost_list"] if isinstance(row["lost_list"], str) else "",
            "years": sorted({y for a, _, y, _ in history if a == name}),
            "nat": [p for a, c, _, p in history if a == name and c == "NAT"],
            "intl": [p for a, c, _, p in history if a == name and c == "INTL"],
            "cities": [[c, p] for a, c, p in cities if a == name][:6],
        })
    total = {(c, y): sum(p for _, cc, yy, p in history if (cc, yy) == (c, y))
             for c in ("NAT", "INTL") for y in (2019, 2024)}
    summary = {
        "all": 100 * (total["NAT", 2024] + total["INTL", 2024]) / (total["NAT", 2019] + total["INTL", 2019]),
        "nat": 100 * total["NAT", 2024] / total["NAT", 2019],
        "intl": 100 * total["INTL", 2024] / total["INTL", 2019],
        "first": table["first_pct"].iloc[0],
    }
    backtest = json.loads((ROOT / "output" / "backtest.json").read_text(encoding="utf-8"))
    payload = json.dumps({"airports": airports, "summary": summary, "backtest": backtest}, ensure_ascii=False).replace("</", "<\\/")
    template = (Path(__file__).parent / "dashboard_template.html").read_text(encoding="utf-8")
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "index.html").write_text(template.replace("__DATA__", payload), encoding="utf-8")
    print("Wrote docs/index.html")


if __name__ == "__main__":
    main()
