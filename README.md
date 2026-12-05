# GradeGoal: reach your target grade

**INF 106 Research Project · Track 2 (Software Development) · Topic S5**
*A Python tool for a real student problem.*

**Team:** Bopetaiuly Miras · Nurbakyt Meiir · Baite Muslim (SDU, Fall 2026)

![GradeGoal main window](screenshots/main_window.png)

## The problem

Every course at university is split into weighted parts (for example, in INF 106: assignments 30%, two quizzes 15% each, research project 20%, final exam 20%). In the middle of the semester a student has some scores but not all, and does not know:

* how many points they already have,
* the best total they can still reach,
* **what average they need on the remaining work to reach their target** (for example, 80 for a B),
* which course needs attention first.

Students usually do this by hand on paper and often get it wrong. GradeGoal does it in one window.

## What the program does

| Feature | How it works |
|---|---|
| Points earned | sum of `weight × score / 100` for every graded part |
| Needed on the rest | `(target − earned) / remaining weight × 100` |
| Best possible total | earned points + all remaining weight |
| Traffic-light status | **GREEN** (need ≤ 75%), **YELLOW** (75–90%), **RED** (over 90% or not reachable), always written in words, not shown by colour alone |
| Letter grade and GPA | 100-point letter scale of the Kazakhstan credit system (A = 95–100 … F); GPA is credit-weighted |
| Sort by risk | **insertion sort**, most urgent course first, shows the number of comparisons |
| Find a course | **binary search** by name, shows the number of steps |
| Save / open | courses are stored in a JSON file |
| Input checks | weights must add up to 100%, scores must be 0–100; errors are explained in plain language |

## How to run it (Windows, macOS or Linux)

1. Install Python 3.10 or newer from https://www.python.org (tkinter is included).
2. Download this repository (green **Code** button → **Download ZIP**) and unzip it.
3. Open a terminal in the folder and run:

```
python app.py
```

The example courses in `sample_courses.json` open automatically.

## How to run the tests

```
python -m unittest -v test_gradegoal.py
```

22 test cases check the calculations with numbers worked out by hand first, plus input validation, letter-grade boundaries, GPA, sorting, searching and saving. The latest run is in `test_results.txt` (**22 tests, all passed**).

## Files

| File | What it contains |
|---|---|
| `gradegoal_core.py` | all calculations, sorting, searching and saving (no interface) |
| `app.py` | the window (tkinter) that calls the core functions |
| `test_gradegoal.py` | unit tests (`unittest`) |
| `sample_courses.json` | four example courses |
| `test_results.txt` | output of the last test run |
| `screenshots/` | pictures of the program |

The logic is kept separate from the interface so that it can be tested automatically without opening a window.

## Course concepts used

* **Week 2:** the program runs on the CPU through the Python interpreter; data is saved from RAM to a file on disk.
* **Week 4:** structured data stored in JSON; data quality checks (impossible values, weights not adding to 100).
* **Week 5:** Python (classes, functions, loops, conditions), algorithms (insertion sort, binary search, comparison counting), testing, and version control with GitHub.
* **Week 13:** usability (plain-language errors, visible status) and accessibility (status written in words, not colour only).

## Note on the grade scale

The letter scale is in `GRADE_SCALE` at the top of `gradegoal_core.py`. Check it against your university's academic policy and edit the table if needed.
