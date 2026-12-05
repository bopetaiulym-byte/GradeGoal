"""
GradeGoal - core logic (no user interface here).

This module answers one question for a university student:
"I already have some scores in a course. What do I need on the
remaining work to reach my target grade?"

It also converts totals to letter grades, computes a GPA, gives each
course a traffic-light risk status, sorts courses by risk and saves
everything to a JSON file.

The user interface (app.py) only calls the functions below, so all the
logic can be tested without opening a window (see test_gradegoal.py).
"""

import json

# ---------------------------------------------------------------------------
# 1. Letter-grade scale (100-point scale of the Kazakhstan credit system).
#    Each row: (lowest total for this letter, letter, GPA points).
#    The list is ordered from the highest grade to the lowest.
#    Edit this table if your university uses a different scale.
# ---------------------------------------------------------------------------
GRADE_SCALE = [
    (95, "A", 4.00),
    (90, "A-", 3.67),
    (85, "B+", 3.33),
    (80, "B", 3.00),
    (75, "B-", 2.67),
    (70, "C+", 2.33),
    (65, "C", 2.00),
    (60, "C-", 1.67),
    (55, "D+", 1.33),
    (50, "D", 1.00),
    (25, "FX", 0.00),
    (0, "F", 0.00),
]

# Traffic-light thresholds (percent needed on the remaining work).
GREEN_LIMIT = 75    # needing 75% or less on what is left is comfortable
YELLOW_LIMIT = 90   # needing 75-90% is risky; above 90% is red


class GradeError(ValueError):
    """Raised when the user enters data that cannot be correct."""


# ---------------------------------------------------------------------------
# 2. Data classes
# ---------------------------------------------------------------------------
class Component:
    """One graded part of a course, e.g. 'Final exam', weight 20%.

    score is the student's result in percent (0-100),
    or None if this part has not been graded yet.
    """

    def __init__(self, name, weight, score=None):
        self.name = str(name).strip()
        self.weight = float(weight)
        self.score = None if score is None else float(score)
        self.validate()

    def validate(self):
        if not self.name:
            raise GradeError("Each component needs a name.")
        if not 0 < self.weight <= 100:
            raise GradeError(f"The weight of '{self.name}' must be between 0 and 100.")
        if self.score is not None and not 0 <= self.score <= 100:
            raise GradeError(f"The score of '{self.name}' must be between 0 and 100.")

    def is_graded(self):
        return self.score is not None

    def to_dict(self):
        return {"name": self.name, "weight": self.weight, "score": self.score}

    @staticmethod
    def from_dict(d):
        return Component(d["name"], d["weight"], d.get("score"))


class Course:
    """A course with a name, credits, a target total and its components."""

    def __init__(self, name, credits=5, target=80, components=None):
        self.name = str(name).strip()
        self.credits = int(credits)
        self.target = float(target)
        self.components = list(components or [])
        if not self.name:
            raise GradeError("The course needs a name.")
        if self.credits <= 0:
            raise GradeError("Credits must be a positive number.")
        if not 0 <= self.target <= 100:
            raise GradeError("The target must be between 0 and 100.")

    # --- weights ----------------------------------------------------------
    def total_weight(self):
        return sum(c.weight for c in self.components)

    def check_weights(self):
        """The weights of a course must add up to exactly 100%."""
        total = self.total_weight()
        if abs(total - 100) > 0.01:
            raise GradeError(
                f"The weights of '{self.name}' add up to {total:g}%, but they must add up to 100%."
            )

    # --- points -----------------------------------------------------------
    def earned_points(self):
        """Points already earned, out of 100. Example: 80% on a 30% part = 24 points."""
        return sum(c.weight * c.score / 100 for c in self.components if c.is_graded())

    def remaining_weight(self):
        """Weight (in %) of the parts that are not graded yet."""
        return sum(c.weight for c in self.components if not c.is_graded())

    def max_possible(self):
        """Best total still possible: earned points + 100% on everything left."""
        return self.earned_points() + self.remaining_weight()

    def to_dict(self):
        return {
            "name": self.name,
            "credits": self.credits,
            "target": self.target,
            "components": [c.to_dict() for c in self.components],
        }

    @staticmethod
    def from_dict(d):
        comps = [Component.from_dict(c) for c in d.get("components", [])]
        return Course(d["name"], d.get("credits", 5), d.get("target", 80), comps)


# ---------------------------------------------------------------------------
# 3. Calculations
# ---------------------------------------------------------------------------
def needed_score(course):
    """Average score (in %) needed on ALL remaining parts to reach the target.

    Returns a tuple (status, value):
      ("secured", 0)      - the target is already reached, whatever happens next
      ("done", total)     - nothing is left to grade; value is the final total
      ("impossible", x)   - you would need x% (> 100), so the target cannot be reached
      ("needed", x)       - you need an average of x% on what is left
    """
    course.check_weights()
    earned = course.earned_points()
    remaining = course.remaining_weight()
    if earned >= course.target:
        return ("secured", 0.0)
    if remaining == 0:
        return ("done", round(earned, 2))
    # target = earned + remaining * x / 100   ->   x = (target - earned) / remaining * 100
    x = (course.target - earned) / remaining * 100
    if x > 100:
        return ("impossible", round(x, 1))
    return ("needed", round(x, 1))


def letter_grade(total):
    """Convert a total (0-100) to (letter, GPA points)."""
    if not 0 <= total <= 100:
        raise GradeError("A total must be between 0 and 100.")
    for lowest, letter, points in GRADE_SCALE:
        if total >= lowest:
            return letter, points
    return "F", 0.0  # never reached, kept for safety


def risk_status(course):
    """Traffic light: 'GREEN', 'YELLOW' or 'RED', with a plain-language message."""
    status, value = needed_score(course)
    if status == "secured":
        return "GREEN", "Target already reached"
    if status == "done":
        if value >= course.target:
            return "GREEN", f"Final total {value:g} - target reached"
        return "RED", f"Final total {value:g} - target missed"
    if status == "impossible":
        return "RED", f"Target not reachable (would need {value:g}%)"
    if value <= GREEN_LIMIT:
        return "GREEN", f"Need {value:g}% on the rest - on track"
    if value <= YELLOW_LIMIT:
        return "YELLOW", f"Need {value:g}% on the rest - work harder"
    return "RED", f"Need {value:g}% on the rest - high risk"


def projected_total(course):
    """Total if the student keeps the same average on the remaining parts.

    With no graded parts yet, the projection is simply the target.
    """
    course.check_weights()
    graded_weight = 100 - course.remaining_weight()
    if graded_weight == 0:
        return course.target
    average = course.earned_points() / graded_weight * 100   # current average in %
    return round(course.earned_points() + course.remaining_weight() * average / 100, 2)


def gpa(courses):
    """Credit-weighted GPA of the projected totals.

    GPA = sum(points x credits) / sum(credits)
    """
    if not courses:
        return 0.0
    total_credits = sum(c.credits for c in courses)
    total_points = sum(letter_grade(projected_total(c))[1] * c.credits for c in courses)
    return round(total_points / total_credits, 2)


# ---------------------------------------------------------------------------
# 4. Sorting and searching (Week 5 algorithms)
# ---------------------------------------------------------------------------
def risk_key(course):
    """A number for sorting: the higher it is, the more urgent the course."""
    status, value = needed_score(course)
    if status in ("secured",):
        return -1.0
    if status == "done":
        return -0.5
    return value  # 'needed' or 'impossible' (over 100)


def sort_by_risk(courses):
    """Insertion sort: most urgent course first. Returns (new_list, comparisons)."""
    items = list(courses)
    comparisons = 0
    for i in range(1, len(items)):
        current = items[i]
        j = i - 1
        while j >= 0:
            comparisons += 1
            if risk_key(items[j]) < risk_key(current):
                items[j + 1] = items[j]   # shift the less urgent course right
                j -= 1
            else:
                break
        items[j + 1] = current
    return items, comparisons


def find_course(courses, name):
    """Binary search by name in a list sorted alphabetically. Returns (course or None, steps)."""
    ordered = sorted(courses, key=lambda c: c.name.lower())
    low, high, steps = 0, len(ordered) - 1, 0
    target = name.strip().lower()
    while low <= high:
        steps += 1
        mid = (low + high) // 2
        mid_name = ordered[mid].name.lower()
        if mid_name == target:
            return ordered[mid], steps
        if mid_name < target:
            low = mid + 1
        else:
            high = mid - 1
    return None, steps


# ---------------------------------------------------------------------------
# 5. Saving and loading (JSON file)
# ---------------------------------------------------------------------------
def save_courses(courses, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump([c.to_dict() for c in courses], f, ensure_ascii=False, indent=2)


def load_courses(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return [Course.from_dict(d) for d in data]
