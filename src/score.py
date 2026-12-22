"""Step 2: combine three weaknesses into one fragility score and test how robust it is.

loss           % of 2019 passengers still missing in 2024 (growth counts as 0)
lost_share     % of 2019 passengers whose destination city is gone, war losses excluded
hhi            how concentrated the airport is on a few cities in 2024

Each is scaled so the best airport gets 0 and the worst 100. The score is their plain average.
"""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PARTS = ["loss", "lost_share", "hhi"]


def run_sql(db, name):
    return pd.read_sql((ROOT / "sql" / name).read_text(encoding="utf-8"), db, index_col="airport_name")


def scale(table):
    return 100 * (table - table.min()) / (table.max() - table.min())


def rank(scores):
    return scores.rank(ascending=False, method="min").astype(int)


def build():
    with sqlite3.connect(ROOT / "data" / "airports.db") as db:
        table = (run_sql(db, "01_recovery.sql")
                 .join(run_sql(db, "02_lost_destinations.sql"))
                 .join(run_sql(db, "03_concentration.sql"))
                 .join(run_sql(db, "04_domestic_vs_international.sql")))
    table["loss"] = (100 - table["recovery_2024"]).clip(lower=0)
    scaled = scale(table[PARTS])
    for part in PARTS:
        table[f"{part}_points"] = scaled[part].round(1)
    table["score"] = scaled.mean(axis=1).round(1)
    table["rank"] = rank(scaled.mean(axis=1))

    # Would a different opinion about the weights change the ranking? Try 10,000 random ones.
    rng = np.random.default_rng(42)
    weights = rng.dirichlet(np.ones(len(PARTS)), size=10_000)
    ranks = pd.DataFrame(scaled.to_numpy() @ weights.T, index=table.index).rank(ascending=False, method="min")
    table["rank_low"] = ranks.quantile(0.05, axis=1).round().astype(int)
    table["rank_high"] = ranks.quantile(0.95, axis=1).round().astype(int)
    table["first_pct"] = (100 * (ranks == 1).mean(axis=1)).round(1)
    table["top5_pct"] = (100 * (ranks <= 5).mean(axis=1)).round(1)

    # Would a different scaling change it? Use ranks instead of min-max.
    table["rank_alt_scaling"] = rank(table[PARTS].rank().mean(axis=1))
    return table.sort_values("score", ascending=False)


if __name__ == "__main__":
    result = build()
    (ROOT / "output").mkdir(exist_ok=True)
    result.to_csv(ROOT / "output" / "fragility_scores.csv", encoding="utf-8-sig")
    columns = ["score", "rank", "loss", "lost_share", "hhi", "rank_low", "rank_high",
               "first_pct", "top5_pct", "rank_alt_scaling"]
    print(result[columns].to_string())
    print("\nOverlap between the three parts (rank correlation):")
    print(result[PARTS].rank().corr().round(2).to_string())
