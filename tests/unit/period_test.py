from datetime import date, datetime
import unittest
from backend.periods import closed_period

class TestClosedPeriod(unittest.TestCase):
    def test_monday_cross_year(self):
        self.assertEqual(closed_period(date(2024, 1, 1), "weekly"), ("2023-12-25", "2023-12-31"))

    def test_sunday(self):
        self.assertEqual(closed_period(date(2024, 1, 14), "weekly"), ("2024-01-01", "2024-01-07"))

    def test_leap_day(self):
        self.assertEqual(closed_period(date(2024, 3, 1), "daily"), ("2024-02-29", "2024-02-29"))

    def test_invalid(self):
        bad = [(datetime(2024, 1, 1), "daily"), (date(2024, 1, 1), "monthly"),
               (date(2024, 1, 1), None), (date.min, "daily"), (date.min, "weekly")]
        for today, cadence in bad:
            with self.subTest(today=today, cadence=cadence):
                with self.assertRaises(ValueError):
                    closed_period(today, cadence)
