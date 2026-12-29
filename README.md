# Fitness Tracker

Day 8 of a 99-projects series — an original, dependency-free Python
implementation of a fitness tracker. No code copied from any reference
repository; the project list was inspiration only.

## Features

- Log workouts by activity, duration, calories, distance and intensity
- Totals overall, per activity, and filtered by date range
- Pace (min/km) when a distance is logged
- Active days, current streak and longest streak
- Personal bests: longest session, most calories, farthest distance
- Weekly goals (minutes and/or workouts) with ISO-week progress: percent, remaining, met
- Save/load the whole tracker as JSON

## Run

```bash
python3 fitness.py
python3 -m unittest discover -s tests -v
```

Example output:

```text
4 workouts · 147 min · 1125 kcal · 12.2 km
Active days: 3 · longest streak: 3 day(s)
- running: 2x, 72 min, 775 kcal
```

See `examples/sample_workouts.json` for the JSON format.
