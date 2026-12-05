"""
GradeGoal - desktop interface (tkinter, included with Python).

Run:  python app.py

Left:   your courses, each with a traffic-light status written in words.
Right:  the parts of the selected course (weight and score) and the results:
        points earned, what is still open, and the average you need on the rest.
Bottom: projected GPA, open/save buttons and a status line.
"""

import os
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from gradegoal_core import (
    Component, Course, GradeError, find_course, gpa, letter_grade, load_courses,
    needed_score, projected_total, risk_status, save_courses, sort_by_risk,
)

COLOURS = {"GREEN": "#2e7d32", "YELLOW": "#9a5b00", "RED": "#c62828", "GREY": "#555555"}
TEMPLATE = [("Assignments", 30), ("Quiz 1", 15), ("Quiz 2", 15),
            ("Research project", 20), ("Final exam", 20)]
HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(HERE, "sample_courses.json")


class GradeGoalApp:
    def __init__(self, root):
        self.root = root
        self.root.title("GradeGoal - reach your target grade")
        self.root.geometry("1120x660")
        self.root.minsize(900, 560)
        self.courses = []
        self.current = None          # index of the selected course
        self.file_path = None

        style = ttk.Style()
        style.configure("Title.TLabel", font=("Segoe UI", 16, "bold"))
        style.configure("Head.TLabel", font=("Segoe UI", 11, "bold"))
        style.configure("Big.TLabel", font=("Segoe UI", 12))

        self.build_layout()
        if os.path.exists(SAMPLE):
            self.open_file(SAMPLE, quiet=True)
        self.refresh_list()

    # ------------------------------------------------------------------ layout
    def build_layout(self):
        top = ttk.Frame(self.root, padding=(12, 10, 12, 0))
        top.pack(fill="x")
        ttk.Label(top, text="GradeGoal", style="Title.TLabel").pack(side="left")
        ttk.Label(top, text="  What do I need on the rest of the course to reach my target?",
                  style="Big.TLabel").pack(side="left")

        body = ttk.Frame(self.root, padding=12)
        body.pack(fill="both", expand=True)

        # ---- left: course list
        left = ttk.Frame(body)
        left.pack(side="left", fill="y")
        ttk.Label(left, text="My courses", style="Head.TLabel").pack(anchor="w")
        self.course_list = tk.Listbox(left, width=30, height=18, font=("Segoe UI", 11),
                                      activestyle="none", exportselection=False)
        self.course_list.pack(fill="y", expand=True, pady=(4, 6))
        self.course_list.bind("<<ListboxSelect>>", self.on_select_course)

        row = ttk.Frame(left)
        row.pack(fill="x")
        ttk.Button(row, text="Add course", command=self.add_course).pack(side="left")
        ttk.Button(row, text="Delete course", command=self.delete_course).pack(side="left", padx=4)
        ttk.Button(row, text="Sort by risk", command=self.sort_courses).pack(side="left")

        find = ttk.Frame(left)
        find.pack(fill="x", pady=(8, 0))
        self.find_var = tk.StringVar()
        ttk.Entry(find, textvariable=self.find_var, width=22).pack(side="left")
        ttk.Button(find, text="Find course", command=self.find).pack(side="left", padx=4)

        # ---- right: course editor
        right = ttk.Frame(body, padding=(16, 0, 0, 0))
        right.pack(side="left", fill="both", expand=True)

        details = ttk.Frame(right)
        details.pack(fill="x")
        self.name_var, self.credits_var, self.target_var = tk.StringVar(), tk.StringVar(), tk.StringVar()
        for col, (label, var, width) in enumerate([("Course", self.name_var, 18),
                                                   ("Credits", self.credits_var, 5),
                                                   ("Target total", self.target_var, 6)]):
            ttk.Label(details, text=label).grid(row=0, column=col * 2, sticky="w", padx=(0, 4))
            ttk.Entry(details, textvariable=var, width=width).grid(row=0, column=col * 2 + 1, padx=(0, 12))
        ttk.Button(details, text="Save details", command=self.save_details).grid(row=0, column=6)

        ttk.Label(right, text="Graded parts (leave the score empty if it is not graded yet)",
                  style="Head.TLabel").pack(anchor="w", pady=(12, 4))
        self.table = ttk.Treeview(right, columns=("name", "weight", "score"), show="headings", height=7)
        for col, text, width in [("name", "Part", 220), ("weight", "Weight %", 90), ("score", "Score %", 90)]:
            self.table.heading(col, text=text)
            self.table.column(col, width=width, anchor="w" if col == "name" else "center")
        self.table.pack(fill="x")
        self.table.bind("<<TreeviewSelect>>", self.on_select_part)

        edit = ttk.Frame(right)
        edit.pack(fill="x", pady=6)
        self.part_name, self.part_weight, self.part_score = tk.StringVar(), tk.StringVar(), tk.StringVar()
        for col, (label, var, width) in enumerate([("Part", self.part_name, 16),
                                                   ("Weight %", self.part_weight, 6),
                                                   ("Score %", self.part_score, 6)]):
            ttk.Label(edit, text=label).grid(row=0, column=col * 2, sticky="w", padx=(0, 4))
            ttk.Entry(edit, textvariable=var, width=width).grid(row=0, column=col * 2 + 1, padx=(0, 10))
        buttons = ttk.Frame(right)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Add / update part", command=self.save_part).pack(side="left")
        ttk.Button(buttons, text="Remove part", command=self.remove_part).pack(side="left", padx=4)

        # ---- results
        box = ttk.LabelFrame(right, text=" Result ", padding=10)
        box.pack(fill="both", expand=True, pady=(8, 0))
        self.result_vars = {}
        for r, key in enumerate(["Points earned", "Still to be graded", "Best possible total",
                                 "Needed on the rest", "Projected total"]):
            ttk.Label(box, text=key + ":", style="Big.TLabel").grid(row=r, column=0, sticky="w", pady=2)
            var = tk.StringVar(value="-")
            ttk.Label(box, textvariable=var, style="Big.TLabel").grid(row=r, column=1, sticky="w", padx=12)
            self.result_vars[key] = var
        self.status_label = tk.Label(box, text="Select or add a course", font=("Segoe UI", 12, "bold"),
                                     fg="white", bg=COLOURS["GREY"], padx=10, pady=6, anchor="w")
        self.status_label.grid(row=5, column=0, columnspan=2, sticky="we", pady=(10, 0))
        box.columnconfigure(1, weight=1)

        # ---- bottom bar
        bottom = ttk.Frame(self.root, padding=(12, 0, 12, 10))
        bottom.pack(fill="x")
        self.gpa_var = tk.StringVar(value="Projected GPA: -")
        ttk.Label(bottom, textvariable=self.gpa_var, style="Head.TLabel").pack(side="left")
        ttk.Button(bottom, text="Save to file", command=self.save_file).pack(side="right")
        ttk.Button(bottom, text="Open file", command=lambda: self.open_file(None)).pack(side="right", padx=4)
        self.message_var = tk.StringVar(value="Ready.")
        ttk.Label(bottom, textvariable=self.message_var, foreground="#444").pack(side="left", padx=20)

    # ------------------------------------------------------------------ helpers
    def course(self):
        if self.current is None or self.current >= len(self.courses):
            return None
        return self.courses[self.current]

    def say(self, text):
        self.message_var.set(text)

    def error(self, text):
        messagebox.showerror("Please check", text)

    @staticmethod
    def parse_number(text, field):
        try:
            return float(text.replace(",", "."))
        except ValueError:
            raise GradeError(f"{field} must be a number, for example 80 or 72.5.")

    # ------------------------------------------------------------------ refresh
    def refresh_list(self):
        self.course_list.delete(0, "end")
        for i, c in enumerate(self.courses):
            try:
                colour, _ = risk_status(c)
            except GradeError:
                colour = "GREY"
            word = {"GREY": "CHECK"}.get(colour, colour)
            self.course_list.insert("end", f"[{word}]  {c.name}")
            self.course_list.itemconfig(i, foreground=COLOURS[colour])
        if self.current is not None and self.current < len(self.courses):
            self.course_list.selection_set(self.current)
        self.refresh_gpa()
        self.refresh_editor()

    def refresh_gpa(self):
        valid = []
        for c in self.courses:
            try:
                c.check_weights()
                valid.append(c)
            except GradeError:
                pass
        if valid:
            self.gpa_var.set(f"Projected GPA: {gpa(valid):.2f}  ({len(valid)} courses)")
        else:
            self.gpa_var.set("Projected GPA: -")

    def refresh_editor(self):
        c = self.course()
        self.table.delete(*self.table.get_children())
        if c is None:
            for var in (self.name_var, self.credits_var, self.target_var):
                var.set("")
            for var in self.result_vars.values():
                var.set("-")
            self.status_label.config(text="Select or add a course", bg=COLOURS["GREY"])
            return
        self.name_var.set(c.name)
        self.credits_var.set(str(c.credits))
        self.target_var.set(f"{c.target:g}")
        for p in c.components:
            self.table.insert("", "end", values=(p.name, f"{p.weight:g}",
                                                 "" if p.score is None else f"{p.score:g}"))
        self.refresh_results(c)

    def refresh_results(self, c):
        v = self.result_vars
        v["Points earned"].set(f"{c.earned_points():.1f} out of 100")
        v["Still to be graded"].set(f"{c.remaining_weight():g}% of the course")
        v["Best possible total"].set(f"{c.max_possible():.1f}  (if you get 100% on everything left)")
        try:
            status, value = needed_score(c)
            if status == "needed":
                v["Needed on the rest"].set(f"{value:g}% average on the remaining parts")
            elif status == "impossible":
                v["Needed on the rest"].set(f"{value:g}% - more than 100%, not reachable")
            elif status == "secured":
                v["Needed on the rest"].set("Nothing - your target is already reached")
            else:
                v["Needed on the rest"].set("Course finished")
            total = projected_total(c)
            letter, points = letter_grade(total)
            v["Projected total"].set(f"{total:.1f}  ->  {letter} ({points:.2f}) at your current average")
            colour, text = risk_status(c)
            self.status_label.config(text=f"{colour}:  {text}", bg=COLOURS[colour])
        except GradeError as e:
            v["Needed on the rest"].set("-")
            v["Projected total"].set("-")
            self.status_label.config(text=str(e), bg=COLOURS["GREY"])

    # ------------------------------------------------------------------ courses
    def on_select_course(self, _event=None):
        sel = self.course_list.curselection()
        if sel:
            self.current = sel[0]
            self.refresh_editor()

    def add_course(self):
        name = simpledialog.askstring("New course", "Course name (for example, INF 106):", parent=self.root)
        if not name or not name.strip():
            return
        use_template = messagebox.askyesno(
            "Template", "Fill in the usual parts?\n\nAssignments 30, Quiz 1 15, Quiz 2 15,\n"
                        "Research project 20, Final exam 20")
        parts = [Component(n, w) for n, w in TEMPLATE] if use_template else []
        self.courses.append(Course(name, 5, 80, parts))
        self.current = len(self.courses) - 1
        self.refresh_list()
        self.say(f"Added {name.strip()}. Type your scores in the parts below.")

    def delete_course(self):
        c = self.course()
        if c and messagebox.askyesno("Delete course", f"Delete '{c.name}'? This cannot be undone."):
            del self.courses[self.current]
            self.current = None
            self.refresh_list()
            self.say(f"Deleted {c.name}.")

    def save_details(self):
        c = self.course()
        if c is None:
            return self.error("Select a course first.")
        try:
            credits = int(self.parse_number(self.credits_var.get(), "Credits"))
            target = self.parse_number(self.target_var.get(), "Target total")
            new = Course(self.name_var.get(), credits, target, c.components)
        except GradeError as e:
            return self.error(str(e))
        self.courses[self.current] = new
        self.refresh_list()
        self.say("Course details saved.")

    def sort_courses(self):
        valid = []
        for c in self.courses:
            try:
                c.check_weights()
                valid.append(c)
            except GradeError:
                return self.error(f"Fix the weights of '{c.name}' first (they must add up to 100%).")
        self.courses, comparisons = sort_by_risk(valid)
        self.current = 0 if self.courses else None
        self.refresh_list()
        self.say(f"Sorted: most urgent course first (insertion sort, {comparisons} comparisons).")

    def find(self):
        course, steps = find_course(self.courses, self.find_var.get())
        if course is None:
            return self.say(f"No course called '{self.find_var.get()}' (binary search, {steps} steps).")
        self.current = self.courses.index(course)
        self.refresh_list()
        self.say(f"Found {course.name} in {steps} step(s) with binary search.")

    # ------------------------------------------------------------------ parts
    def on_select_part(self, _event=None):
        sel = self.table.selection()
        if sel:
            name, weight, score = self.table.item(sel[0], "values")
            self.part_name.set(name)
            self.part_weight.set(weight)
            self.part_score.set(score)

    def save_part(self):
        c = self.course()
        if c is None:
            return self.error("Select a course first.")
        try:
            weight = self.parse_number(self.part_weight.get(), "Weight")
            score_text = self.part_score.get().strip()
            score = None if score_text == "" else self.parse_number(score_text, "Score")
            part = Component(self.part_name.get(), weight, score)
        except GradeError as e:
            return self.error(str(e))
        others = [p for p in c.components if p.name.lower() != part.name.lower()]
        if sum(p.weight for p in others) + part.weight > 100.001:
            return self.error("With this part the weights would be more than 100%. Lower a weight first.")
        for i, p in enumerate(c.components):
            if p.name.lower() == part.name.lower():
                c.components[i] = part
                break
        else:
            c.components.append(part)
        self.refresh_list()
        self.say(f"Saved '{part.name}'.")

    def remove_part(self):
        c = self.course()
        if c is None:
            return
        name = self.part_name.get().strip().lower()
        before = len(c.components)
        c.components = [p for p in c.components if p.name.lower() != name]
        if len(c.components) == before:
            return self.error("Select the part you want to remove in the table.")
        self.refresh_list()
        self.say("Part removed.")

    # ------------------------------------------------------------------ files
    def open_file(self, path=None, quiet=False):
        if path is None:
            path = filedialog.askopenfilename(filetypes=[("GradeGoal files", "*.json")])
            if not path:
                return
        try:
            self.courses = load_courses(path)
        except (OSError, ValueError, KeyError) as e:
            return self.error(f"Could not open this file: {e}")
        self.file_path = path
        self.current = 0 if self.courses else None
        if not quiet:
            self.refresh_list()
        self.say(f"Opened {os.path.basename(path)} ({len(self.courses)} courses).")

    def save_file(self):
        path = self.file_path if self.file_path and self.file_path != SAMPLE else None
        if path is None:
            path = filedialog.asksaveasfilename(defaultextension=".json",
                                                initialfile="my_courses.json",
                                                filetypes=[("GradeGoal files", "*.json")])
            if not path:
                return
        save_courses(self.courses, path)
        self.file_path = path
        self.say(f"Saved to {os.path.basename(path)}.")


if __name__ == "__main__":
    root = tk.Tk()
    GradeGoalApp(root)
    root.mainloop()
