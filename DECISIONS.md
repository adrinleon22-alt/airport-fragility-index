# Decisions, and how to defend them

| # | Decision | Why | What it costs |
|---|---|---|---|
| 1 | Compare 2024 with 2019 | 2019 is the last normal year before Covid, and route data ends in 2024 | One year can be unusual. 2025 totals are used as a check |
| 2 | Study 19 airports with over 500,000 passengers in 2019 | At tiny airports one airline decision swings everything | Says nothing about very small airports |
| 3 | Count Tegel as Berlin | Tegel closed in 2020 and its flights moved to BER | None that matters |
| 4 | Count cities, not airports | Otherwise moving from Istanbul Atatürk to the new airport looks like a lost destination | Losing Gatwick but keeping Heathrow doesn't count as a loss |
| 5 | Take recovery from official airport totals | Listed routes covered 75% of Cologne/Bonn in 2019 but 91% in 2024, which made its recovery look like 98% instead of 81% | None that matters |
| 6 | Only judge a city if its 2019 traffic was at least twice what could be hidden in 2024 | Eurostat hides small routes, and the cutoff differs by airport (about 20,000, 40,000 or 75,000) | Small lost routes are not counted |
| 7 | Leave Russia, Ukraine and Belarus out of the lost share | Those routes ended because of the war, not because an airport is weak | They still lower the recovery figure |
| 8 | Growth counts as zero loss, not as a bonus | The score measures weakness. Growth shouldn't hide dependence on a few cities | Growing airports aren't told apart on this part |
| 9 | Equal weights | Nothing in the data says one part matters more | It is still a choice, so decision 10 tests it |
| 10 | Test 10,000 random weightings | Shows which results depend on my opinion | Doesn't test whether these three parts are the right ones |

### Backtest

| # | Decision | Why | What it costs |
|---|---|---|---|
| 11 | Write the rules in `RULES.md` before seeing results | Otherwise I could keep changing them until the score looks good | No fixing the score afterwards and calling it tested |
| 12 | Score each window using only the years before it | Using 2019 to 2024 losses to predict 2019 to 2024 losses would be circular | The score in the test isn't identical to the one in the ranking |
| 13 | "Failed" means the worst quarter of each window | Works in booms and crises | Someone always fails. In 2014 to 2019 even 14% growth counted as failing |
| 14 | Compare against size and past growth | Anyone can look those up. A score that can't beat them isn't needed | A hard test |
| 15 | Count closed airports as failed | Dropping them would hide the worst cases (survivorship bias) | None that matters |
| 16 | Redraw whole countries for the interval | Airports in one country share the same shocks, so they aren't independent | Wider, more honest interval |

## Questions you should be able to answer

**What does the project show?**
Dresden is the most fragile of 19 German airports. It has only 55% of its 2019 passengers, lost four larger destinations, and has 62% of its traffic on three cities.

**What is the HHI?**
Take each city's share of passengers, square it, and add the squares. Squaring makes big shares count much more. Three cities with 33% each give about 3,300. A hundred cities with 1% each give 100.

**Why min-max scaling?**
The three parts have different units, so they can't be averaged directly. Scaling puts the best airport at 0 and the worst at 100. The weak point is that one extreme airport stretches the scale, so I repeated the ranking using ranks instead. Dresden stays first.

**How sure are you?**
Dresden is first in 88% of random weightings and in the top 5 in all of them. Below Dresden the order isn't reliable: Nuremberg falls between 1st and 14th in 90% of the weightings.

**Why is Nuremberg second if it recovered to 98%?**
It swapped its network. It lost cities such as Munich, Hamburg and Düsseldorf, and domestic traffic is at 35% of 2019, while international traffic grew to 111%. The score sees the lost cities, not that they were replaced. That's a real limit of the score.

**Did high fees cause Dresden's decline?**
This data can't prove causes. The memo quotes DLR and the airport operator as explanations, and labels them that way.

**What would you improve?**
Add airline data to measure dependence on one airline, monthly data for seasonality, and new destinations as a counterweight to lost ones.

**Does your score predict which airports will fail?**
No. Its AUC is 62%, against 64% for size and past growth. The 95% interval of the difference runs from -9.7 to +3.8 points, so there is no sign that it's better.

**What is AUC?**
Pick one airport that failed and one that didn't. AUC is how often the score rates the failed one as riskier. 50% is a coin toss, 100% is perfect.

**What did you get wrong?**
I bet that airports already losing cities would fail next. That signal scored 49%, no better than a coin toss. Airports swap destinations all the time, so losing some is normal.

**Then what is the score good for?**
Describing who is weak right now. It shouldn't be used as a forecast.

**How did you choose Dresden's twins?**
The 10 airports outside Germany closest on size, domestic share, past growth and concentration in 2019, each put on the same scale first. They are similar on those four things only, not on income, location or airlines.

**Is it a German problem?**
Partly, it seems. 12 of 19 German airports did worse than their own twins abroad, and 11 were in Europe's worst quarter. I looked at this after seeing the results, so it's an idea to test, not proof.

**What would you try next?**
Airline data. Several of the worst cases depended heavily on one low-cost airline, as far as I know, and this data can't show that.

## The code in one minute

- `load.py` downloads two Eurostat tables, fixes names and cities, and writes them to SQLite.
- `sql/` holds five queries. The interesting parts are the `LEFT JOIN` that finds missing cities (`02`) and the window functions that calculate shares (`03`).
- `score.py` runs the queries with pandas, scales the three parts, averages them and tests random weights.
- `europe.py` downloads the same data for 30 countries.
- `backtest.py` rebuilds the score for three past windows, tests it against the simple model and finds the twins.
- `dashboard.py` puts the results into an HTML template.
