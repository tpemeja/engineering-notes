"""Measure what common Python lines cost as the data grows.

Writes src/data/python-costs.json, which the "What a line of Python costs" note
reads. Run it from the repo root:

    python3 scripts/bench/python_costs.py

Every number is the best of several repeats (the least noisy estimate of the
real cost), in nanoseconds per operation.
"""

import json
import platform
import random
import subprocess
import sys
import timeit
from collections import deque
from datetime import date
from pathlib import Path

SIZES = [10, 100, 1_000, 10_000, 100_000, 1_000_000]
REPEATS = 5
TARGET_SECONDS = 0.05  # aim for about this long per repeat


def per_op_ns(stmt, setup_fn, n, ops_per_stmt=1, repeats=REPEATS):
    """Run stmt against the names setup_fn(n) returns; nanoseconds per operation."""
    env = setup_fn(n)
    timer = timeit.Timer(stmt, globals=env)
    number = 1
    while True:
        if timer.timeit(number) >= TARGET_SECONDS / 5 or number >= 10_000_000:
            break
        number *= 10
    number = max(1, int(number * TARGET_SECONDS / max(timer.timeit(number), 1e-9)))
    best = min(timer.repeat(repeat=repeats, number=number)) / number
    return best / ops_per_stmt * 1e9


# --- what each series sets up -------------------------------------------------

def plain_loop(n):
    def run():
        total = 0
        for i in range(n):
            total += i
        return total
    return {"run": run}


def a_list(n):
    return {"lst": list(range(n)), "x": -1}


def a_set(n):
    return {"s": set(range(n)), "x": -1}


def a_range(n):
    return {"r": range(n), "x": n - 1}


def a_deque(n):
    return {"dq": deque(range(n))}


def build_plus(n):
    def run():
        s = ""
        for _ in range(n):
            s += "a"
        return s
    return {"run": run}


def build_plus_shared(n):
    def run():
        s = ""
        for _ in range(n):
            t = s  # a second name on the same string
            s += "a"
        return t
    return {"run": run}


def build_join(n):
    def run():
        parts = []
        for _ in range(n):
            parts.append("a")
        return "".join(parts)
    return {"run": run}


def a_size(n):
    return {"n": n}


def sorted_input(n):
    return {"data": list(range(n))}


def shuffled_input(n):
    data = list(range(n))
    random.Random(42).shuffle(data)
    return {"data": data}


# id, label, statement, setup, divide by n (cost per item of a whole-input job), largest n
SERIES = [
    ("loop_step", "one step of a plain for loop", "run()", plain_loop, True, None),
    ("in_list", "x in a_list", "x in lst", a_list, False, None),
    ("in_set", "x in a_set", "x in s", a_set, False, None),
    ("in_range", "x in range(n)", "x in r", a_range, False, None),
    ("pop0", "lst.pop(0)", "lst.pop(0); lst.append(0)", a_list, False, None),
    ("popleft", "dq.popleft()", "dq.popleft(); dq.append(0)", a_deque, False, None),
    ("slice", "lst[:-1]", "lst[:-1]", a_list, False, None),
    ("pop_end", "lst.pop()", "lst.pop(); lst.append(0)", a_list, False, None),
    ("str_plus", "s += c", "run()", build_plus, True, None),
    ("str_plus_shared", "s += c, with a second name on s", "run()", build_plus_shared, True, 100_000),
    ("str_join", "list + \"\".join()", "run()", build_join, True, None),
    ("sort_sorted", "sorted() on sorted data", "sorted(data)", sorted_input, True, None),
    ("sort_shuffled", "sorted() on shuffled data", "sorted(data)", shuffled_input, True, None),
    ("sum_list", "sum([i * i for i in ...])", "sum([i * i for i in range(n)])", a_size, True, None),
    ("sum_gen", "sum(i * i for i in ...)", "sum(i * i for i in range(n))", a_size, True, None),
]

def machine():
    try:
        chip = subprocess.run(
            ["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        chip = platform.processor() or platform.machine()
    return chip


def main():
    # --only id,id: measure just those series and keep the rest of the file.
    only = None
    if len(sys.argv) == 3 and sys.argv[1] == "--only":
        only = set(sys.argv[2].split(","))
    path = Path(__file__).resolve().parents[2] / "src" / "data" / "python-costs.json"

    out = {
        "python": f"{platform.python_implementation()} {platform.python_version()}",
        "machine": machine(),
        "measured": date.today().isoformat(),
        "sizes": SIZES,
        "series": {},
    }
    if only:
        out = json.loads(path.read_text())
    for sid, label, stmt, setup, per_item, max_n in SERIES:
        if only and sid not in only:
            continue
        points = []
        for n in SIZES:
            if max_n is not None and n > max_n:
                break
            ns = per_op_ns(stmt, setup, n, ops_per_stmt=n if per_item else 1)
            points.append([n, round(ns, 2)])
            print(f"{sid:16} n={n:>9,}  {ns:12.1f} ns", file=sys.stderr, flush=True)
        out["series"][sid] = {"label": label, "points": points}


    path.write_text(json.dumps(out, indent=2) + "\n")
    print(f"wrote {path}", file=sys.stderr)


if __name__ == "__main__":
    main()
