"""Independent solutions for the code set, written from the task statements only.

verify_task_sets.py uses them to check every task of kod.jsonl three ways:
  1. the independent solution passes the tests;
  2. other reasonable readings of the statement pass them too;
  3. the reference solution from the dataset agrees with the independent one on
     random inputs from the tested domain (float tolerance 0.1%, as in the tests).
A task of kod.jsonl without an independent solution here fails verification.
"""

import json
import random
import subprocess
import sys

from code_checker import run_solution, tested_function_name

SAMPLES = 60
# The tests compare this result after set(), so the comparison ignores order and repeats.
AS_SET = {140}

SOLUTIONS = {
    11: "def remove_Occ(s, ch):\n    i = s.find(ch)\n    if i != -1:\n        s = s[:i] + s[i + 1:]\n    j = s.rfind(ch)\n    if j != -1:\n        s = s[:j] + s[j + 1:]\n    return s\n",
    17: "def square_perimeter(a):\n    return 4 * a\n",
    20: "def is_woodall(x):\n    n = 1\n    while n * 2 ** n - 1 < x:\n        n += 1\n    return n * 2 ** n - 1 == x\n",
    56: "def check(n):\n    return 2 * int(str(n)[::-1]) == n + 1\n",
    61: "def count_Substrings(s):\n    count = 0\n    for i in range(len(s)):\n        for j in range(i + 1, len(s) + 1):\n            sub = s[i:j]\n            if sum(int(c) for c in sub) == len(sub):\n                count += 1\n    return count\n",
    64: "def subject_marks(subjectmarks):\n    return sorted(subjectmarks, key=lambda t: t[1])\n",
    67: "def bell_number(n):\n    S = [[0] * (n + 1) for _ in range(n + 1)]\n    for i in range(n + 1):\n        S[i][0] = 1 if i == 0 else 0\n        for k in range(1, i + 1):\n            S[i][k] = k * S[i - 1][k] + S[i - 1][k - 1]\n    return sum(S[n])\n",
    68: "def is_Monotonic(A):\n    return (all(A[i] <= A[i + 1] for i in range(len(A) - 1))\n            or all(A[i] >= A[i + 1] for i in range(len(A) - 1)))\n",
    74: "def is_samepatterns(colors, patterns):\n    if len(colors) != len(patterns):\n        return False\n    forward, backward = {}, {}\n    for c, p in zip(colors, patterns):\n        if forward.setdefault(p, c) != c or backward.setdefault(c, p) != p:\n            return False\n    return True\n",
    75: "def find_tuples(test_list, K):\n    return [t for t in test_list if all(e % K == 0 for e in t)]\n",
    84: "from functools import lru_cache\n@lru_cache(None)\ndef sequence(n):\n    if n <= 2:\n        return 1\n    return sequence(sequence(n - 1)) + sequence(n - sequence(n - 1))\n",
    89: "def closest_num(N):\n    return N - 1\n",
    93: "def power(a, b):\n    return a ** b\n",
    96: "def divisor(n):\n    return len([d for d in range(1, n + 1) if n % d == 0])\n",
    97: "from collections import Counter\ndef frequency_lists(list1):\n    return dict(Counter(x for sub in list1 for x in sub))\n",
    103: "from math import comb\ndef eulerian_num(n, m):\n    return sum((-1) ** k * comb(n + 1, k) * (m + 1 - k) ** n for k in range(m + 2))\n",
    105: "def count(lst):\n    return sum(1 for x in lst if x is True)\n",
    115: "def empty_dit(list1):\n    return all(not d for d in list1)\n",
    118: "def string_to_list(string):\n    return string.split(' ')\n",
    123: "def amicable_numbers_sum(limit):\n    def proper(n):\n        return sum(d for d in range(1, n) if n % d == 0)\n    return sum(n for n in range(2, limit + 1) if proper(n) != n and proper(proper(n)) == n)\n",
    127: "def multiply_int(x, y):\n    return x * y\n",
    131: "def reverse_vowels(s):\n    vowels = [c for c in s if c in 'aeiouAEIOU']\n    return ''.join(vowels.pop() if c in 'aeiouAEIOU' else c for c in s)\n",
    137: "def zero_count(nums):\n    zeros = nums.count(0)\n    return zeros / (len(nums) - zeros) if zeros < len(nums) else 0\n",
    140: "def extract_singly(test_list):\n    out = []\n    for inner in test_list:\n        out.extend(inner)\n    return out\n",
    141: "def pancake_sort(nums):\n    return sorted(nums)\n",
    165: "def count_char_position(s):\n    s = s.lower()\n    return sum(1 for i, c in enumerate(s) if ord(c) - ord('a') == i)\n",
    171: "def perimeter_pentagon(a):\n    return 5 * a\n",
    172: "def count_occurance(s):\n    return s.count('std')\n",
    223: "def is_majority(arr, n, x):\n    return arr.count(x) > n / 2\n",
    224: "def count_Set_Bits(n):\n    return bin(n).count('1')\n",
    226: "def odd_values_string(s):\n    return s[::2]\n",
    230: "def replace_blank(str1, char):\n    return str1.replace(' ', char)\n",
    238: "def number_of_substrings(s):\n    return len(s) * (len(s) + 1) // 2\n",
    240: "def replace_list(list1, list2):\n    return list1[:-1] + list2\n",
    242: "def count_charac(str1):\n    return len(str1)\n",
    252: "import cmath\ndef convert(numbers):\n    return (abs(numbers), cmath.phase(numbers))\n",
    253: "def count_integer(list1):\n    return sum(1 for x in list1 if type(x) is int)\n",
    256: "def count_Primes_nums(n):\n    def is_prime(k):\n        return k > 1 and all(k % d for d in range(2, int(k ** 0.5) + 1))\n    return sum(1 for k in range(n) if is_prime(k))\n",
    262: "def split_two_parts(list1, L):\n    return (list1[:L], list1[L:])\n",
    271: "def even_Power_Sum(n):\n    return sum((2 * i) ** 5 for i in range(1, n + 1))\n",
    276: "import math\ndef volume_cylinder(r, h):\n    return math.pi * r * r * h\n",
    278: "def count_first_elements(test_tup):\n    return next(i for i, e in enumerate(test_tup) if isinstance(e, tuple))\n",
    279: "def is_num_decagonal(n):\n    return 4 * n * n - 3 * n\n",
    281: "def all_unique(test_list):\n    return len(set(test_list)) == len(test_list)\n",
    286: "def max_sub_array_sum_repeated(a, n, k):\n    arr = a * k\n    return max(sum(arr[i:j]) for i in range(len(arr)) for j in range(i + 1, len(arr) + 1))\n",
    292: "def find(n, m):\n    return n // m\n",
    293: "import math\ndef otherside_rightangle(w, h):\n    return math.sqrt(w * w + h * h)\n",
    294: "def max_val(listval):\n    return max(x for x in listval if isinstance(x, int))\n",
    300: "from math import comb\ndef count_binary_seq(n):\n    return sum(comb(n, r) ** 2 for r in range(n + 1))\n",
    301: "def dict_depth(d):\n    if not isinstance(d, dict):\n        return 0\n    return 1 + max((dict_depth(v) for v in d.values()), default=0)\n",
    306: "def max_sum_increasing_subseq(a, n, index, k):\n    best = 0\n    for mask in range(1 << (index + 1)):\n        sub = [a[i] for i in range(index + 1) if mask >> i & 1]\n        if all(sub[i] < sub[i + 1] for i in range(len(sub) - 1)) and all(v < a[k] for v in sub):\n            best = max(best, sum(sub))\n    return best + a[k]\n",
    309: "def maximum(a, b):\n    return a if a >= b else b\n",
    311: "def set_left_most_unset_bit(n):\n    for i in range(n.bit_length() - 1, -1, -1):\n        if not n >> i & 1:\n            return n | (1 << i)\n    return n\n",
    312: "import math\ndef volume_cone(r, h):\n    return math.pi * r * r * h / 3\n",
    388: "def highest_Power_of_2(n):\n    return 1 << (n.bit_length() - 1)\n",
    389: "def find_lucas(n):\n    a, b = 2, 1\n    for _ in range(n):\n        a, b = b, a + b\n    return a\n",
    394: "def check_distinct(test_tup):\n    return len(set(test_tup)) == len(test_tup)\n",
    395: "from collections import Counter\ndef first_non_repeating_character(s):\n    counts = Counter(s)\n    for c in s:\n        if counts[c] == 1:\n            return c\n    return None\n",
    397: "def median_numbers(a, b, c):\n    return sorted([a, b, c])[1]\n",
    399: "def bitwise_xor(test_tup1, test_tup2):\n    return tuple(a ^ b for a, b in zip(test_tup1, test_tup2))\n",
    404: "def minimum(a, b):\n    return a if a <= b else b\n",
    409: "def min_product_tuple(list1):\n    return min(x * y for x, y in list1)\n",
    424: "def extract_rear(test_tuple):\n    return [s[-1] for s in test_tuple]\n",
    425: "def count_element_in_list(list1, x):\n    return sum(1 for sub in list1 if x in sub)\n",
    427: "def change_date_format(dt):\n    y, m, d = dt.split('-')\n    return '-'.join([d, m, y])\n",
    434: "import re\ndef text_match_one(text):\n    return re.search(r'ab+', text) is not None\n",
    445: "def index_multiplication(test_tup1, test_tup2):\n    return tuple(tuple(a * b for a, b in zip(x, y)) for x, y in zip(test_tup1, test_tup2))\n",
    446: "def count_Occurrence(tup, lst):\n    return sum(1 for item in tup if item in lst)\n",
    450: "def extract_string(str, l):\n    return [e for e in str if len(e) == l]\n",
    451: "def remove_whitespaces(text1):\n    return ''.join(text1.split())\n",
    455: "def check_monthnumb_number(monthnum2):\n    return monthnum2 in (1, 3, 5, 7, 8, 10, 12)\n",
    457: "def Find_Min(lst):\n    return min(lst, key=len)\n",
    459: "def remove_uppercase(str1):\n    return ''.join(c for c in str1 if not c.isupper())\n",
    471: "from math import prod\ndef find_remainder(arr, n):\n    return prod(arr) % n\n",
    478: "def remove_lowercase(str1):\n    return ''.join(c for c in str1 if not c.islower())\n",
}

# Other readings of the same statement that a competent programmer may choose.
READINGS = {
    105: [("sum(lst)", "def count(lst):\n    return sum(lst)\n")],
    223: [("len(arr) instead of n", "def is_majority(arr, n, x):\n    return arr.count(x) > len(arr) / 2\n")],
    252: [("(abs, 0.0) for a real number", "def convert(numbers):\n    return (abs(numbers), 0.0)\n")],
    286: [("circular wrap-around", "def max_sub_array_sum_repeated(a, n, k):\n    arr = a * k\n    best = arr[0]\n    for i in range(len(arr)):\n        total = 0\n        for j in range(len(arr)):\n            total += arr[(i + j) % len(arr)]\n            best = max(best, total)\n    return best\n")],
    292: [("int(n / m)", "def find(n, m):\n    return int(n / m)\n")],
    471: [("product of remainders step by step", "def find_remainder(arr, n):\n    mul = 1\n    for x in arr:\n        mul = (mul * (x % n)) % n\n    return mul % n\n")],
}

R = random.Random(20261212)
LETTERS = "abcdefghijklmnopqrstuvwxyz"


def word(low=1, high=6, alphabet=LETTERS):
    return "".join(R.choice(alphabet) for _ in range(R.randint(low, high)))


def number(high):
    return lambda: (R.randint(1, high),)


def nested_dict(depth):
    return {i: (nested_dict(depth - 1) if depth > 0 and R.random() < 0.5 else R.randint(0, 9))
            for i in range(R.randint(0, 3))}


def eulerian_case():
    n = R.randint(1, 8)
    return (n, R.randint(0, n - 1))


def pattern_case():
    k = R.randint(1, 6)
    return ([R.choice("xyz") for _ in range(k)], [R.choice("ab") for _ in range(k)])


def nonzero_list():
    n = R.randint(1, 10)
    return ([0] * R.randint(0, n - 1) + [R.choice([1, 2, -3]) for _ in range(n)],)


def tuple_with_tuple():
    items = [R.randint(1, 9) for _ in range(4)]
    items[R.randint(0, 3)] = tuple(R.randint(1, 9) for _ in range(2))
    return (tuple(items),)


def hetero_list():
    items = [R.choice([R.randint(0, 9), word(1, 3)]) for _ in range(R.randint(1, 6))]
    items.append(R.randint(0, 9))
    return (items,)


def increasing_subseq_case():
    n = R.randint(3, 8)
    a = R.sample(range(1, 30), n)
    index = R.randint(0, n - 3)
    return (a, n, index, R.randint(index + 1, n - 1))


def repeated_case():
    n = R.randint(1, 6)
    return ([R.randint(-30, 30) for _ in range(n)], n, R.randint(1, 4))


def majority_case():
    arr = sorted(R.randint(1, 5) for _ in range(R.randint(3, 10)))
    return (arr, len(arr), R.choice(arr))


def amicable_limit():
    # The second range cuts the pair (220, 284) in half.
    return (R.choice([R.randint(100, 1300), R.randint(221, 283), R.randint(285, 1210)]),)


# One call returns the arguments of one random input from the tested domain.
INPUTS = {
    11: lambda: (word(1, 10, "abc"), R.choice("abc")),
    17: number(100), 20: number(1500), 56: number(3000),
    61: lambda: ("".join(R.choice("0123456789") for _ in range(R.randint(1, 9))),),
    64: lambda: ([(word(1, 5), R.randint(0, 100)) for _ in range(R.randint(1, 7))],),
    67: number(11),
    68: lambda: ([R.randint(0, 5) for _ in range(R.randint(1, 8))],),
    74: pattern_case,
    75: lambda: ([(R.randint(1, 30), R.randint(1, 30), R.randint(1, 30)) for _ in range(R.randint(1, 4))],
                 R.randint(2, 9)),
    84: lambda: (R.randint(1, 12),),
    89: lambda: (R.randint(0, 100),),
    93: lambda: (R.randint(0, 9), R.randint(0, 7)),
    96: lambda: (R.choice([R.randint(1, 50), R.randint(50, 400), 1]),),
    97: lambda: ([[R.randint(1, 12) for _ in range(R.randint(1, 5))] for _ in range(R.randint(1, 4))],),
    103: eulerian_case,
    105: lambda: ([R.choice([True, False]) for _ in range(R.randint(1, 8))],),
    115: lambda: ([{i: i for i in range(R.randint(0, 2))} for _ in range(R.randint(1, 4))],),
    118: lambda: (" ".join(word(1, 5) for _ in range(R.randint(1, 6))),),
    123: amicable_limit,
    127: lambda: (R.randint(-9, 9), R.randint(-9, 9)),
    131: lambda: (word(1, 10, "aeiouAEIOUxyz"),),
    137: nonzero_list,
    140: lambda: ([tuple(R.randint(0, 5) for _ in range(R.randint(1, 3))) for _ in range(R.randint(1, 5))],),
    141: lambda: ([R.randint(-20, 20) for _ in range(R.randint(1, 9))],),
    165: lambda: (word(1, 10),),
    171: number(100),
    172: lambda: ("".join(R.choice(["std", "s", "t", "d", "x", "st", "sd", "td"]) for _ in range(R.randint(1, 6))),),
    223: majority_case,
    224: lambda: (R.randint(0, 1000),),
    226: lambda: (word(1, 10),),
    230: lambda: (word(1, 12, "ab  ").strip() or "a", R.choice("@$-")),
    238: lambda: (word(0, 10),),
    240: lambda: ([R.randint(1, 9) for _ in range(R.randint(1, 6))], [R.randint(1, 9) for _ in range(R.randint(0, 4))]),
    242: lambda: (word(0, 12),),
    252: lambda: (R.choice([1, 4, 5, R.randint(1, 40)]),),
    253: lambda: ([R.choice([1, 2, "abc", 1.2, 3, 7, "x"]) for _ in range(R.randint(1, 6))],),
    256: lambda: (R.randint(0, 300),),
    262: lambda: ((lambda l: (l, R.randint(0, len(l))))([R.randint(1, 9) for _ in range(R.randint(0, 7))])),
    271: lambda: (R.randint(1, 8),),
    276: lambda: (R.randint(1, 20), R.randint(1, 20)),
    278: tuple_with_tuple,
    279: number(60),
    281: lambda: ([R.randint(1, 6) for _ in range(R.randint(1, 8))],),
    286: repeated_case,
    292: lambda: (R.randint(1, 60), R.randint(1, 12)),
    293: lambda: (R.randint(1, 40), R.randint(1, 40)),
    294: hetero_list,
    300: lambda: (R.randint(1, 40),),
    301: lambda: (nested_dict(3),),
    306: increasing_subseq_case,
    309: lambda: (R.randint(-20, 20), R.randint(-20, 20)),
    311: lambda: (R.choice([R.randint(1, 300), 2 ** R.randint(1, 8) - 1, 2 ** R.randint(1, 8) - 2]),),
    312: lambda: (R.randint(1, 20), R.randint(1, 20)),
    388: lambda: (R.randint(1, 10 ** 6),),
    389: lambda: (R.randint(0, 17),),
    394: lambda: (tuple(R.randint(1, 8) for _ in range(R.randint(1, 8))),),
    395: lambda: ("".join(R.choice("aabbc") for _ in range(R.randint(0, 10))),),
    397: lambda: (R.randint(-50, 50), R.randint(-50, 50), R.randint(-50, 50)),
    399: lambda: ((lambda n: (tuple(R.randint(0, 60) for _ in range(n)), tuple(R.randint(0, 60) for _ in range(n))))(R.randint(1, 7))),
    404: lambda: (R.randint(-20, 20), R.randint(-20, 20)),
    409: lambda: ([(R.randint(0, 20), R.randint(0, 20)) for _ in range(R.randint(1, 5))],),
    424: lambda: (tuple(word(1, 5) for _ in range(R.randint(1, 5))),),
    425: lambda: ([[R.choice(["A", "B", "C"]) for _ in range(R.randint(1, 4))] for _ in range(R.randint(1, 4))],
                 R.choice(["A", "B", "C", "D"])),
    427: lambda: ("%04d-%02d-%02d" % (R.randint(1900, 2100), R.randint(1, 12), R.randint(1, 28)),),
    434: lambda: ("".join(R.choice("abcd ") for _ in range(R.randint(1, 8))),),
    445: lambda: ((lambda n: (tuple(tuple(R.randint(1, 9) for _ in range(2)) for _ in range(n)),
                              tuple(tuple(R.randint(1, 9) for _ in range(2)) for _ in range(n))))(R.randint(1, 4))),
    446: lambda: (tuple(R.randint(1, 9) for _ in range(R.randint(1, 8))), [R.randint(1, 9) for _ in range(R.randint(1, 4))]),
    450: lambda: ([word(1, 9) for _ in range(R.randint(1, 6))], R.randint(1, 10)),
    451: lambda: ("".join(R.choice("ab \t\n") for _ in range(R.randint(1, 12))),),
    455: lambda: (R.randint(1, 12),),
    457: lambda: ([[R.choice("xyz") for _ in range(R.randint(1, 5))] for _ in range(R.randint(1, 5))],),
    459: lambda: ("".join(R.choice("aAbB") for _ in range(R.randint(0, 10))),),
    471: lambda: ([R.randint(0, 50) for _ in range(R.randint(1, 6))], R.randint(1, 20)),
    478: lambda: ("".join(R.choice("aAbB") for _ in range(R.randint(0, 10))),),
}

# Runs in a child process: calls both solutions on every input and compares the results.
CHILD = '''
import json, math, copy
REFERENCE = compile(%r, "<reference>", "exec")
INDEPENDENT = compile(%r, "<independent>", "exec")
INPUTS = %r
NAME = %r
AS_SET = %r
TOLERANCE = %r

def run(source, args):
    namespace = {}
    try:
        exec(source, namespace)
        # Each solution gets its own copy: the reference may change the input in place.
        return ("OK", repr(namespace[NAME](*copy.deepcopy(args))))
    except BaseException as error:
        return ("EXC", type(error).__name__)

def close(a, b):
    def number(value):
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if number(a) and number(b):
        return math.isclose(a, b, rel_tol=TOLERANCE, abs_tol=1e-9)
    if isinstance(a, dict) and isinstance(b, dict) and a.keys() == b.keys():
        return all(close(a[key], b[key]) for key in a)
    if type(a) is type(b) and isinstance(a, (tuple, list)) and len(a) == len(b):
        return all(close(x, y) for x, y in zip(a, b))
    return a == b

def same(reference, independent):
    if reference[0] != independent[0]:
        return False
    if reference[0] == "EXC":
        return reference[1] == independent[1]
    a, b = eval(reference[1]), eval(independent[1])
    try:
        return set(a) == set(b) if AS_SET else close(a, b)
    except TypeError:
        return close(a, b)

report = []
for args in INPUTS:
    reference, independent = run(REFERENCE, args), run(INDEPENDENT, args)
    report.append([same(reference, independent), reference[1][:90], independent[1][:90]])
print(json.dumps(report))
'''


def review_record(record):
    """Run the three checks on one record of kod.jsonl; return None if the task is not covered."""
    task_id = record["source"]["task_id"]
    if task_id not in SOLUTIONS or task_id not in INPUTS:
        return None
    tests, imports = record["tests"], record["test_imports"]
    solution = SOLUTIONS[task_id]
    review = {
        "mine": run_solution(solution, tests, imports)["passed"],
        "readings": {label: run_solution(code, tests, imports)["passed"]
                     for label, code in READINGS.get(task_id, [])},
        "agree": 0,
        "mismatches": [],
    }
    inputs = [INPUTS[task_id]() for _ in range(SAMPLES)]
    program = CHILD % (record["reference_solution"], solution, inputs,
                       tested_function_name(tests, record["reference_solution"]),
                       task_id in AS_SET, 1e-3)
    try:
        run = subprocess.run([sys.executable, "-I", "-c", program], capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        review["mismatches"] = [("the comparison timed out", "", "")]
        return review
    if run.returncode != 0:
        detail = run.stderr.decode("utf-8", errors="replace").strip()[-200:]
        review["mismatches"] = [(detail, "", "")]
        return review
    report = json.loads(run.stdout.decode("utf-8"))
    mismatches = [(item[1], item[2]) for item in report if not item[0]]
    review["agree"] = len(report) - len(mismatches)
    review["mismatches"] = mismatches[:3]
    return review
