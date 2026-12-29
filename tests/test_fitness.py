import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fitness import FitnessTracker, Workout, demo  # noqa: E402


class TestWorkout(unittest.TestCase):
    def test_pace(self):
        w = Workout("running", 30, distance_km=5.0, day="2026-12-29")
        self.assertEqual(w.pace_min_per_km, 6.0)

    def test_pace_none_without_distance(self):
        self.assertIsNone(Workout("yoga", 20).pace_min_per_km)

    def test_rejects_bad_activity_and_duration(self):
        with self.assertRaises(ValueError):
            Workout("skydiving", 10)
        with self.assertRaises(ValueError):
            Workout("running", 0)
        with self.assertRaises(ValueError):
            Workout("running", 10, intensity="extreme")
        with self.assertRaises(ValueError):
            Workout("running", 10, day="29-12-2026")


class TestTracker(unittest.TestCase):
    def setUp(self):
        self.tracker = demo()

    def test_totals(self):
        t = self.tracker.totals()
        self.assertEqual(t["workouts"], 4)
        self.assertEqual(t["calories"], 1125)
        self.assertEqual(t["distance_km"], 12.2)

    def test_filter_by_activity_and_date(self):
        self.assertEqual(self.tracker.totals(activity="running")["workouts"], 2)
        self.assertEqual(
            self.tracker.totals(since="2026-12-29")["workouts"], 2)

    def test_by_activity(self):
        rows = self.tracker.by_activity()
        self.assertEqual(set(rows), {"running", "strength", "yoga"})

    def test_streaks(self):
        self.assertEqual(self.tracker.longest_streak(), 3)
        self.assertEqual(self.tracker.current_streak("2026-12-29"), 3)
        self.assertEqual(self.tracker.current_streak("2026-12-30"), 3)
        self.assertEqual(self.tracker.current_streak("2026-12-31"), 0)

    def test_personal_bests_and_empty(self):
        bests = self.tracker.personal_bests()
        self.assertEqual(bests["farthest_km"], 7.2)
        self.assertEqual(FitnessTracker().personal_bests(), {})

    def test_json_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fitness.json"
            self.tracker.save(path)
            loaded = FitnessTracker.load(path)
        self.assertEqual(loaded.totals(), self.tracker.totals())


class TestWeeklyGoals(unittest.TestCase):
    def test_progress_in_iso_week(self):
        tracker = demo()  # 27-29 Dec 2026; 28 Dec 2026 is a Monday
        tracker.set_weekly_goals(minutes=150, workouts=3)
        progress = tracker.weekly_progress("2026-12-29")
        self.assertEqual(progress["week_start"], "2026-12-28")
        self.assertEqual(progress["minutes"]["done"], 117)
        self.assertEqual(progress["minutes"]["remaining"], 33)
        self.assertFalse(progress["minutes"]["met"])
        self.assertTrue(progress["workouts"]["met"])

    def test_goals_validate_and_persist(self):
        tracker = demo()
        with self.assertRaises(ValueError):
            tracker.set_weekly_goals(minutes=0)
        tracker.set_weekly_goals(minutes=150, workouts=3)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fitness.json"
            tracker.save(path)
            loaded = FitnessTracker.load(path)
        self.assertEqual(loaded.weekly_goal_min, 150)
        self.assertEqual(loaded.weekly_goal_workouts, 3)


if __name__ == "__main__":
    unittest.main()
