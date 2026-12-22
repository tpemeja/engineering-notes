"""Time four versions I wrote for LeetCode problems against their fixes.

Each "before" is my code as I wrote it. Each "after" is the smallest change
that removes the slow line, or for 128 a later version of mine. Inputs are
generated here, up to each problem's size limit; no LeetCode test data.

Writes src/data/slow-lines.json, which the "What a line of Python costs" note
reads:

    python3 scripts/bench/my_slow_lines.py
    python3 scripts/bench/my_slow_lines.py --only p15    # rerun one case
"""

import json
import math
import platform
import random
import string
import subprocess
import sys
import time
from collections import Counter
from datetime import date
from pathlib import Path


# --- 128 Longest Consecutive Sequence ----------------------------------------

def longest_before(nums):
    num_set = set(nums)
    start = []
    for num in nums:            # every repeat of a start walks the run again
        if (num - 1) not in num_set:
            start.append(num)

    output = 0
    for s in start:
        count = 0
        while s + count in num_set:
            count += 1
        output = max(output, count)

    return output


def longest_after(nums):
    # The starts go in a set, so each run is walked once.
    output = 0
    nums_set = set(nums)
    start = set()
    for num in nums:
        if (num - 1) not in nums_set:
            start.add(num)

    for s in start:
        sub_length = 1
        while (s + sub_length) in nums_set:
            sub_length += 1
        output = max(output, sub_length)

    return output


def longest_input(n):
    # One long run, then the same start value many times: the slow case.
    half = n // 2
    return list(range(half)) + [0] * (n - half)


# --- 15 3Sum -------------------------------------------------------------------

def three_sum_before(nums):
    nums = sorted(nums)
    output = []
    for i in range(0, len(nums) - 2):
        l, r = i + 1, len(nums) - 1
        while l < r:
            n = nums[i] + nums[l] + nums[r]
            if n == 0:
                if [nums[i], nums[l], nums[r]] not in output:   # scans output
                    output.append([nums[i], nums[l], nums[r]])
                l += 1
            elif n < 0:
                l += 1
            else:
                r -= 1
    return output


def three_sum_after(nums):
    # The same loop with a set: adding a triplet that is already there does nothing.
    nums = sorted(nums)
    found = set()
    for i in range(0, len(nums) - 2):
        l, r = i + 1, len(nums) - 1
        while l < r:
            n = nums[i] + nums[l] + nums[r]
            if n == 0:
                found.add((nums[i], nums[l], nums[r]))
                l += 1
            elif n < 0:
                l += 1
            else:
                r -= 1
    return [list(t) for t in found]


def three_sum_input(n):
    # Many repeated values: a third zeros, the rest
    # spread over the full range the problem allows.
    rng = random.Random(15)
    return [0] * (n // 3) + [rng.randint(-100_000, 100_000) for _ in range(n - n // 3)]


# --- 567 Permutation in String ------------------------------------------------------

def permutation_before(s1, s2):
    count_s1 = Counter(s1)
    for i in range(len(s1), len(s2) + 1):
        count_s2 = Counter(s2[i - len(s1):i])      # a new Counter for each window
        if count_s1 == count_s2:
            return True
    return False


def permutation_after(s1, s2):
    # Same loop, but the window's counts are updated, not rebuilt.
    m = len(s1)
    if m > len(s2):
        return False
    count_s1 = Counter(s1)
    count_s2 = Counter(s2[:m])
    if count_s1 == count_s2:
        return True
    for i in range(m, len(s2)):
        count_s2[s2[i]] += 1
        count_s2[s2[i - m]] -= 1
        if count_s1 == count_s2:
            return True
    return False


def permutation_input(n):
    # s2 of n letters, s1 of n/2 letters, no permutation of s1 in s2 (worst case).
    rng = random.Random(567)
    s2 = "".join(rng.choice(string.ascii_lowercase[:25]) for _ in range(n))
    s1 = "z" + "".join(rng.choice(string.ascii_lowercase) for _ in range(n // 2 - 1))
    return (s1, s2)


# --- 150 Evaluate Reverse Polish Notation ------------------------------------------

def _operate(num1, op, num2):
    n1, n2 = int(num1), int(num2)
    if op == "+":
        output = n1 + n2
    elif op == "-":
        output = n1 - n2
    elif op == "*":
        output = n1 * n2
    else:
        output = math.trunc(n1 / n2)
    return str(output)


def rpn_before(tokens):
    inputs = []
    for token in tokens:
        if token not in ["+", "-", "*", "/"]:
            inputs.append(token)
        else:
            calculated_value = _operate(inputs[-2], token, inputs[-1])
            inputs = inputs[:-2]                    # copies the whole stack
            inputs.append(calculated_value)
    return int(inputs[0])


def rpn_after(tokens):
    # Same code, two pop() calls in place of the slice.
    inputs = []
    for token in tokens:
        if token not in ["+", "-", "*", "/"]:
            inputs.append(token)
        else:
            right = inputs.pop()
            left = inputs.pop()
            inputs.append(_operate(left, token, right))
    return int(inputs[0])


def rpn_input(n):
    # The deepest stack: all the numbers first, then all the operators.
    numbers = n // 2 + 1
    return ["1"] * numbers + ["+"] * (numbers - 1)


# --- harness -----------------------------------------------------------------------

def best_of(fn, args, budget_s):
    """Best CPU time of up to 5 runs, in ns, and the result. One run when it is slow.

    CPU time, not wall time: the slowest runs take minutes, and a laptop that
    sleeps during one would add the sleep to it. For this single-threaded code
    the two are the same while the machine is awake.
    """
    times = []
    while True:
        t0 = time.process_time()
        result = fn(*args)
        times.append(time.process_time() - t0)
        if len(times) >= 5 or sum(times) > budget_s:
            return min(times) * 1e9, result


CASES = [
    # id, problem, sizes, limit, input, before, after
    ("p128", "128 Longest Consecutive Sequence", [1_000, 3_000, 10_000, 30_000, 100_000],
     100_000, longest_input, longest_before, longest_after),
    ("p15", "15 3Sum", [300, 1_000, 3_000],
     3_000, three_sum_input, three_sum_before, three_sum_after),
    ("p567", "567 Permutation in String", [100, 1_000, 10_000],
     10_000, permutation_input, permutation_before, permutation_after),
    ("p150", "150 Evaluate Reverse Polish Notation", [100, 1_000, 10_000],
     10_000, rpn_input, rpn_before, rpn_after),
]


def machine():
    try:
        return subprocess.run(
            ["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return platform.processor() or platform.machine()


def main():
    # --only p15,p150 reruns those cases and keeps the others from the existing file.
    only = None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))
    path = Path(__file__).resolve().parents[2] / "src" / "data" / "slow-lines.json"
    old = json.loads(path.read_text()) if only and path.exists() else {"cases": {}}
    out = {
        "python": f"{platform.python_implementation()} {platform.python_version()}",
        "machine": machine(),
        "measured": date.today().isoformat(),
        "cases": old["cases"],
    }
    for cid, problem, sizes, limit, make_input, before, after in CASES:
        if only and cid not in only:
            continue
        case = {"problem": problem, "limit": limit, "sizes": sizes, "before": [], "after": []}
        for n in sizes:
            made = make_input(n)
            args = made if isinstance(made, tuple) else (made,)
            results = []
            for key, fn in (("before", before), ("after", after)):
                ns, result = best_of(fn, args, budget_s=2.0)
                results.append(result)
                case[key].append([n, round(ns)])
                print(f"{cid:5} {key:6} n={n:>7,}  {ns / 1e6:12.2f} ms", file=sys.stderr, flush=True)
            same = [sorted(r) if isinstance(r, list) else r for r in results]
            assert same[0] == same[1], f"{cid}: before and after disagree at n={n}"
        out["cases"][cid] = case

    path.write_text(json.dumps(out, indent=2) + "\n")
    print(f"wrote {path}", file=sys.stderr)


if __name__ == "__main__":
    main()
