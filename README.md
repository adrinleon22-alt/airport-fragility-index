# Germany's Airport Fragility Index

Which German airports are most at risk, and why? This project compares 19 airports on passengers lost since 2019, destinations lost, and dependence on a few cities.

## Findings

1. **Dresden is the most fragile of 19 German airports.** It had 55.4% of its 2019 passengers in 2024, and it ranks first in 88% of 10,000 random weightings of the score.
2. **Domestic flying is what collapsed.** Across the 19 airports it reached 51.7% of 2019, against 92.2% for international traffic.
3. **Dresden's type of airport doesn't explain it alone.** The 10 most similar airports abroad reached a median of 95% of 2019.
4. **The score describes weakness, but doesn't predict it.** In a backtest on 171 to 195 European airports per window, it did no better than simply knowing an airport's size and past growth.

Below Dresden, the exact order depends on the weights and should not be quoted.

- [Memo for Dresden Airport](MEMO.md)
- [Decisions and their trade-offs](DECISIONS.md)
- [Backtest rules, fixed before the results](RULES.md)
- [Live dashboard](https://adrinleon22-alt.github.io/airport-fragility-index/)

## Run it

Needs Python 3.10 or newer.

```
pip install -r requirements.txt
python src/load.py
python src/score.py
python src/europe.py
python src/backtest.py
python src/dashboard.py
```

To run a single query: `python src/query.py sql/01_recovery.sql`

## Limits

- Eurostat hides small routes, so small lost destinations are not counted.
- Route data ends in 2024. Airport totals run to 2025.
- There is no airline in the data, so dependence on one airline is not measured.
- The data shows what happened, not why.
- The backtest leaves out Czechia and some smaller countries (no route table), and the UK after 2019 (no data).

Data: Eurostat [`avia_paoa`](https://ec.europa.eu/eurostat/databrowser/view/avia_paoa/default/table) and [`avia_par_de`](https://ec.europa.eu/eurostat/databrowser/view/avia_par_de/default/table).
