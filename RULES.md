# Backtest rules, fixed before the results were known

Written on 22 December 2026. When these rules were set, only the German 2019 to 2024 results were known (19 airports). Results for the rest of Europe and for earlier windows had not been looked at.

**Question:** does the fragility score spot airports that go on to lose ground?

1. **Windows.** 2009 to 2014, 2014 to 2019, 2019 to 2024. The score for each window uses only the five years before it starts.
2. **Airports.** At least 500,000 passengers at the start, totals at the start and five years before, and listed routes covering at least 70% of passengers in both of those years.
3. **Failed** means being in the worst quarter of its window, by passengers at the end divided by passengers at the start.
4. **Score.** The same three parts as before, moved back in time: passengers lost in the previous five years, share of traffic whose city disappeared in those years, and concentration (HHI) at the start.
5. **Measure.** AUC: pick one airport that failed and one that didn't; how often does the score rate the failed one as riskier? 50% is guessing, 100% is perfect.
6. **What it must beat.** A model that knows only the airport's size and past growth. It is trained on the other two windows and tested on the third.
7. **When the score wins.** Its average AUC is higher, and the 95% interval of the difference stays above zero. The interval comes from redrawing whole countries 2,000 times, because airports in one country share the same shocks.
8. **The bet.** Adrin's prediction: of the single signals, *already losing cities* will predict failure best.
9. **Dresden's twins.** The 10 airports outside Germany closest to Dresden in 2019 on size, domestic share, past growth and concentration.
10. **Closures.** (Added after checking which airports had no end value, before any result was calculated.) An airport that closed during a window counts as failed (Forlì, Moss/Rygge). If its traffic moved to another airport of the same city, the two are counted as one from the start (Berlin, Bucharest, Gothenburg, Murcia).
