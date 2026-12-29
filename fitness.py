"""Fitness Tracker — Day 8 of a 99-projects series.

An original, dependency-free Python implementation. Log workouts by
activity, duration, calories and distance; summarise totals, streaks
and personal bests; save/load as JSON.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta
from pathlib import Path

ACTIVITIES = (
    "running", "cycling", "swimming", "walking", "strength",
    "yoga", "rowing", "other",
)
INTENSITIES = ("low", "moderate", "high")


@dataclass
class Workout:
    activity: str
    duration_min: float
    calories: int = 0
    distance_km: float = 0.0
    intensity: str = "moderate"
    day: str = field(default_factory=lambda: date.today().isoformat())
    note: str = ""

    def __post_init__(self) -> None:
        self.activity = self.activity.strip().lower()
        if self.activity not in ACTIVITIES:
            raise ValueError(f"unknown activity: {self.activity}")
        if self.duration_min <= 0:
            raise ValueError("duration_min must be positive")
        if self.calories < 0 or self.distance_km < 0:
            raise ValueError("calories and distance_km must not be negative")
        self.intensity = self.intensity.strip().lower()
        if self.intensity not in INTENSITIES:
            raise ValueError(f"unknown intensity: {self.intensity}")
        date.fromisoformat(self.day)  # raises ValueError on a bad date

    @property
    def pace_min_per_km(self) -> float | None:
        """Minutes per kilometre, or None when no distance was logged."""
        if self.distance_km <= 0:
            return None
        return round(self.duration_min / self.distance_km, 2)


class FitnessTracker:
    def __init__(self) -> None:
        self.workouts: list[Workout] = []
        self.weekly_goal_min: float | None = None
        self.weekly_goal_workouts: int | None = None

    def set_weekly_goals(self, minutes=None, workouts=None) -> None:
        if minutes is not None and minutes <= 0:
            raise ValueError("weekly minutes goal must be positive")
        if workouts is not None and workouts <= 0:
            raise ValueError("weekly workouts goal must be positive")
        self.weekly_goal_min = minutes
        self.weekly_goal_workouts = workouts

    def weekly_progress(self, day: str | None = None) -> dict:
        """Progress in the ISO week (Mon-Sun) containing `day`."""
        anchor = date.fromisoformat(day) if day else date.today()
        monday = anchor - timedelta(days=anchor.weekday())
        sunday = monday + timedelta(days=6)
        done = self.totals(since=monday.isoformat(), until=sunday.isoformat())

        def part(value, goal):
            if goal is None:
                return None
            return {"done": value, "goal": goal,
                    "percent": round(100 * value / goal, 1),
                    "remaining": max(0, round(goal - value, 1)),
                    "met": value >= goal}

        return {"week_start": monday.isoformat(),
                "week_end": sunday.isoformat(),
                "minutes": part(done["duration_min"], self.weekly_goal_min),
                "workouts": part(done["workouts"],
                                 self.weekly_goal_workouts)}

    def add(self, workout: Workout) -> Workout:
        self.workouts.append(workout)
        return workout

    def log(self, activity, duration_min, calories=0, distance_km=0.0,
            intensity="moderate", day=None, note=""):
        return self.add(Workout(
            activity, duration_min, calories, distance_km, intensity,
            day or date.today().isoformat(), note))

    def _filter(self, activity=None, since=None, until=None):
        rows = self.workouts
        if activity:
            rows = [w for w in rows if w.activity == activity.lower()]
        if since:
            rows = [w for w in rows if w.day >= since]
        if until:
            rows = [w for w in rows if w.day <= until]
        return rows

    def totals(self, activity=None, since=None, until=None) -> dict:
        rows = self._filter(activity, since, until)
        return {
            "workouts": len(rows),
            "duration_min": round(sum(w.duration_min for w in rows), 1),
            "calories": sum(w.calories for w in rows),
            "distance_km": round(sum(w.distance_km for w in rows), 2),
        }

    def by_activity(self) -> dict[str, dict]:
        return {a: self.totals(activity=a)
                for a in ACTIVITIES if self._filter(activity=a)}

    def active_days(self) -> list[str]:
        return sorted({w.day for w in self.workouts})

    def current_streak(self, today: str | None = None) -> int:
        """Consecutive active days ending today (or yesterday)."""
        days = {date.fromisoformat(d) for d in self.active_days()}
        cursor = date.fromisoformat(today) if today else date.today()
        if cursor not in days:
            cursor -= timedelta(days=1)
        streak = 0
        while cursor in days:
            streak += 1
            cursor -= timedelta(days=1)
        return streak

    def longest_streak(self) -> int:
        days = sorted(date.fromisoformat(d) for d in self.active_days())
        best = run = 0
        previous = None
        for day in days:
            run = run + 1 if previous and day - previous == timedelta(days=1) else 1
            best = max(best, run)
            previous = day
        return best

    def personal_bests(self) -> dict:
        if not self.workouts:
            return {}
        return {
            "longest_min": max(w.duration_min for w in self.workouts),
            "most_calories": max(w.calories for w in self.workouts),
            "farthest_km": max(w.distance_km for w in self.workouts),
        }

    def summary(self) -> str:
        t = self.totals()
        lines = [
            (f"{t['workouts']} workouts · {t['duration_min']} min · "
             f"{t['calories']} kcal · {t['distance_km']} km"),
            (f"Active days: {len(self.active_days())} · "
             f"longest streak: {self.longest_streak()} day(s)"),
        ]
        for activity, row in sorted(self.by_activity().items()):
            lines.append(
                f"- {activity}: {row['workouts']}x, "
                f"{row['duration_min']} min, {row['calories']} kcal")
        return "\n".join(lines)

    def save(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps({
            "workouts": [asdict(w) for w in self.workouts],
            "weekly_goal_min": self.weekly_goal_min,
            "weekly_goal_workouts": self.weekly_goal_workouts,
        }, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> FitnessTracker:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        tracker = cls()
        for row in data.get("workouts", []):
            tracker.add(Workout(**row))
        tracker.set_weekly_goals(data.get("weekly_goal_min"),
                                 data.get("weekly_goal_workouts"))
        return tracker


def demo() -> FitnessTracker:
    tracker = FitnessTracker()
    tracker.log("running", 30, calories=320, distance_km=5.0,
                intensity="high", day="2026-12-27")
    tracker.log("strength", 55, calories=280, day="2026-12-28",
                note="Chest + back")
    tracker.log("running", 42, calories=455, distance_km=7.2,
                intensity="high", day="2026-12-29")
    tracker.log("yoga", 20, calories=70, intensity="low", day="2026-12-29")
    return tracker


if __name__ == "__main__":
    print(demo().summary())
