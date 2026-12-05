"""
Test cases for GradeGoal (run with:  python -m unittest -v test_gradegoal.py)

Each test checks one rule with numbers that were calculated by hand first.
"""

import os
import tempfile
import unittest

from gradegoal_core import (
    Component, Course, GradeError, find_course, gpa, letter_grade, load_courses,
    needed_score, projected_total, risk_status, save_courses, sort_by_risk,
)


def inf106(assignments=80, quiz1=None, quiz2=None, project=None, final=None, target=80):
    """INF 106 with the real syllabus weights: 30 / 15 / 15 / 20 / 20."""
    return Course("INF 106", 5, target, [
        Component("Assignments", 30, assignments),
        Component("Quiz 1", 15, quiz1),
        Component("Quiz 2", 15, quiz2),
        Component("Research project", 20, project),
        Component("Final exam", 20, final),
    ])


class TestPoints(unittest.TestCase):
    def test_earned_points(self):
        # 80% of 30 = 24 points; 60% of 15 = 9 points  ->  33
        c = inf106(assignments=80, quiz1=60)
        self.assertAlmostEqual(c.earned_points(), 33)

    def test_remaining_weight(self):
        c = inf106(assignments=80, quiz1=60)
        self.assertEqual(c.remaining_weight(), 55)   # 15 + 20 + 20

    def test_max_possible(self):
        c = inf106(assignments=80, quiz1=60)
        self.assertAlmostEqual(c.max_possible(), 88)  # 33 + 55


class TestNeededScore(unittest.TestCase):
    def test_needed_normal_case(self):
        # target 80: (80 - 33) / 55 * 100 = 85.45... -> 85.5
        status, value = needed_score(inf106(assignments=80, quiz1=60))
        self.assertEqual(status, "needed")
        self.assertEqual(value, 85.5)

    def test_secured(self):
        c = inf106(assignments=100, quiz1=100, quiz2=100, project=100, target=70)
        self.assertEqual(needed_score(c)[0], "secured")  # 80 points already >= 70

    def test_impossible(self):
        # earned = 6 + 3 = 9, remaining 55 -> max 64 < 80
        status, value = needed_score(inf106(assignments=20, quiz1=20))
        self.assertEqual(status, "impossible")
        self.assertGreater(value, 100)

    def test_done_course(self):
        c = inf106(assignments=50, quiz1=50, quiz2=50, project=50, final=50)
        self.assertEqual(needed_score(c), ("done", 50.0))

    def test_weights_must_add_to_100(self):
        c = Course("Bad", 5, 80, [Component("Exam", 60, 70)])
        with self.assertRaises(GradeError):
            needed_score(c)


class TestValidation(unittest.TestCase):
    def test_score_above_100_is_rejected(self):
        with self.assertRaises(GradeError):
            Component("Quiz", 10, 120)

    def test_negative_weight_is_rejected(self):
        with self.assertRaises(GradeError):
            Component("Quiz", -5, 50)

    def test_empty_course_name_is_rejected(self):
        with self.assertRaises(GradeError):
            Course("   ")


class TestLetterGrades(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(letter_grade(95), ("A", 4.0))
        self.assertEqual(letter_grade(94.9), ("A-", 3.67))
        self.assertEqual(letter_grade(80), ("B", 3.0))
        self.assertEqual(letter_grade(79.99), ("B-", 2.67))
        self.assertEqual(letter_grade(50), ("D", 1.0))
        self.assertEqual(letter_grade(49), ("FX", 0.0))
        self.assertEqual(letter_grade(10), ("F", 0.0))

    def test_out_of_range_total(self):
        with self.assertRaises(GradeError):
            letter_grade(101)


class TestRiskAndProjection(unittest.TestCase):
    def test_green(self):
        self.assertEqual(risk_status(inf106(assignments=100, quiz1=100))[0], "GREEN")

    def test_yellow(self):
        # needs 85.5% -> between 75 and 90 -> YELLOW
        self.assertEqual(risk_status(inf106(assignments=80, quiz1=60))[0], "YELLOW")

    def test_red(self):
        self.assertEqual(risk_status(inf106(assignments=20, quiz1=20))[0], "RED")

    def test_projected_total_keeps_current_average(self):
        # current average = 33 / 45 = 73.3%; projected = 33 + 55 * 0.733 = 73.33
        self.assertAlmostEqual(projected_total(inf106(assignments=80, quiz1=60)), 73.33, places=2)

    def test_gpa_is_credit_weighted(self):
        a = Course("A course", 6, 80, [Component("All", 100, 96)])   # A  -> 4.00 x 6
        b = Course("B course", 4, 80, [Component("All", 100, 81)])   # B  -> 3.00 x 4
        # (24 + 12) / 10 = 3.6
        self.assertEqual(gpa([a, b]), 3.6)


class TestSortAndSearch(unittest.TestCase):
    def setUp(self):
        self.easy = Course("History", 5, 60, [Component("All", 100, 90)])      # done, high
        self.mid = inf106(assignments=80, quiz1=60)                           # needs 85.5
        self.hard = Course("Calculus", 5, 80, [Component("Mid", 50, 40),
                                               Component("Final", 50, None)])  # needs 120 -> impossible
        self.courses = [self.easy, self.mid, self.hard]

    def test_sort_most_urgent_first(self):
        ordered, comparisons = sort_by_risk(self.courses)
        self.assertEqual([c.name for c in ordered], ["Calculus", "INF 106", "History"])
        self.assertGreater(comparisons, 0)

    def test_binary_search_found(self):
        course, steps = find_course(self.courses, "inf 106")
        self.assertIs(course, self.mid)
        self.assertLessEqual(steps, 2)   # log2(3) -> at most 2 steps

    def test_binary_search_not_found(self):
        course, _ = find_course(self.courses, "Physics")
        self.assertIsNone(course)


class TestSaveLoad(unittest.TestCase):
    def test_round_trip(self):
        path = os.path.join(tempfile.mkdtemp(), "courses.json")
        save_courses([inf106(assignments=80, quiz1=60)], path)
        loaded = load_courses(path)
        self.assertEqual(loaded[0].name, "INF 106")
        self.assertAlmostEqual(loaded[0].earned_points(), 33)
        self.assertIsNone(loaded[0].components[2].score)


if __name__ == "__main__":
    unittest.main(verbosity=2)
