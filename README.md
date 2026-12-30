# Turnkeep

**Where do a few extra ground minutes stop the most knock-on delay?**

**Live:** https://roshanzameer-ds.github.io/turnkeep/

![The network screen](network.png)

A late aircraft passes its delay to the next flight. Turnkeep chains each aircraft's flights, ranks the turnarounds where extra ground time would absorb the most passed-on delay, and checks those picks on later flights.

## Result (simulated)
Turnarounds chosen on 1-15 October 2026 and scored on 16-31 October 2026, 10 extra minutes each:

| 500 turnarounds | Late arrivals avoided |
|---|---|
| Ranked by Turnkeep | 503 |
| Picked at random (average of 20 draws) | 140 |

A [2-minute narrated walkthrough](walkthrough.mp4) shows the screens.

## How it works
1. Link each flight to the same aircraft's previous flight.
2. Estimate the shortest workable turn from the picking period.
3. Treat the delay the ground time could not absorb as passed on.
4. Add minutes to a repeating turnaround and replay the chain.

## Run it
Python with pandas and numpy. Download the October 2026 "Reporting Carrier On-Time Performance" file from US BTS as `data/ontime_2026_10.zip`, and [OurAirports](https://ourairports.com/data/) `airports.csv` into `data/`.

    python -m pytest -q
    python export.py     # writes ui/data.js
    python study.py

Open `ui/index.html`.

Independent demo, not affiliated with any company. No airline is named. All results are simulated.
