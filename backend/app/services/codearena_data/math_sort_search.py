"""
Original CodeArena problems: Mathematics, Sorting, Searching, Bit Manipulation (24 problems).
"""

from typing import Any, Dict, List

from app.services.codearena_data.schema import make_problem

MATH_SORT_SEARCH_PROBLEMS: List[Dict[str, Any]] = [
    # --- MATHEMATICS (6) ---
    make_problem(
        pid="mth-01",
        title="Greatest Common Divisor Pair",
        topic="Mathematics",
        difficulty="Easy",
        tags=["math", "euclid", "gcd"],
        statement="Return the greatest common divisor (GCD) of two non-negative integers `a` and `b` using the Euclidean algorithm (without calling `math.gcd`).",
        constraints=["0 <= a, b <= 10^12", "gcd(0, 0) = 0"],
        examples=[
            {"input": "a = 48, b = 18", "output": "6"},
            {"input": "a = 0, b = 7", "output": "7"},
        ],
        hints=["Repeatedly replace `(a, b)` with `(b, a % b)` until `b == 0`."],
        entry="euclid_gcd",
        starter_code="def euclid_gcd(a: int, b: int) -> int:\n    pass",
        reference_solution="""def euclid_gcd(a: int, b: int) -> int:
    a, b = abs(a), abs(b)
    while b != 0:
        a, b = b, a % b
    return a""",
        explanation="The Euclidean algorithm reduces the pair logarithmically via modulo remainders until the remainder reaches zero.",
        time_complexity="O(log min(a, b))",
        space_complexity="O(1)",
        test_cases=[
            {"args": [48, 18], "expected": 6},
            {"args": [0, 7], "expected": 7},
            {"args": [0, 0], "expected": 0},
        ],
    ),
    make_problem(
        pid="mth-02",
        title="Count Primes Below Limit",
        topic="Mathematics",
        difficulty="Easy",
        tags=["math", "primes", "sieve"],
        statement="Return the number of prime numbers strictly less than a non-negative integer `n`.",
        constraints=["0 <= n <= 10^6"],
        examples=[
            {"input": "n = 10", "output": "4", "explanation": "Primes < 10 are 2, 3, 5, 7."},
            {"input": "n = 2", "output": "0"},
        ],
        hints=["Use the Sieve of Eratosthenes starting multiples at `p * p`."],
        entry="count_primes_below",
        starter_code="def count_primes_below(n: int) -> int:\n    pass",
        reference_solution="""def count_primes_below(n: int) -> int:
    if n <= 2:
        return 0
    is_prime = [True] * n
    is_prime[0] = is_prime[1] = False
    p = 2
    while p * p < n:
        if is_prime[p]:
            for mult in range(p * p, n, p):
                is_prime[mult] = False
        p += 1
    return sum(is_prime)""",
        explanation="Marking multiples starting from `p*p` avoids redundant checks and achieves near-linear runtime.",
        time_complexity="O(n log log n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [10], "expected": 4},
            {"args": [2], "expected": 0},
            {"args": [20], "expected": 8},
        ],
    ),
    make_problem(
        pid="mth-03",
        title="Fast Modular Exponentiation",
        topic="Mathematics",
        difficulty="Medium",
        tags=["math", "binary-exponentiation", "modular"],
        statement="Compute `(base ** exp) % mod` efficiently for large non-negative integers `exp` using binary exponentiation (without using 3-argument `pow`).",
        constraints=["0 <= base, exp <= 10^15", "mod >= 1"],
        examples=[
            {"input": "base = 3, exp = 13, mod = 100", "output": "23"},
        ],
        hints=["Square `base` each iteration and multiply into `result` whenever the lowest bit of `exp` is 1."],
        entry="mod_pow",
        starter_code="def mod_pow(base: int, exp: int, mod: int) -> int:\n    pass",
        reference_solution="""def mod_pow(base: int, exp: int, mod: int) -> int:
    if mod == 1:
        return 0
    result = 1
    base %= mod
    while exp > 0:
        if exp & 1:
            result = (result * base) % mod
        base = (base * base) % mod
        exp >>= 1
    return result""",
        explanation="Exponentiation by squaring decomposes `exp` into binary bits so only O(log exp) multiplications are needed.",
        time_complexity="O(log exp)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [3, 13, 100], "expected": 23},
            {"args": [2, 10, 1000], "expected": 24},
            {"args": [5, 0, 1], "expected": 0},
        ],
    ),
    make_problem(
        pid="mth-04",
        title="Trailing Zeros in Factorial",
        topic="Mathematics",
        difficulty="Medium",
        tags=["math", "factorial", "number-theory"],
        statement="Return the number of trailing zeros in `n!` without computing `n!` directly.",
        constraints=["0 <= n <= 10^12"],
        examples=[
            {"input": "n = 25", "output": "6"},
            {"input": "n = 5", "output": "1"},
        ],
        hints=["Each factor of 10 requires a pair `(2, 5)`, and factors of 5 are strictly rarer.", "Sum `n // 5 + n // 25 + n // 125 + ...`."],
        entry="factorial_trailing_zeros",
        starter_code="def factorial_trailing_zeros(n: int) -> int:\n    pass",
        reference_solution="""def factorial_trailing_zeros(n: int) -> int:
    zeros = 0
    div = 5
    while div <= n:
        zeros += n // div
        div *= 5
    return zeros""",
        explanation="Counting multiples of every power of 5 yields the exact multiplicity of 5 in `n!` in logarithmic steps.",
        time_complexity="O(log_5 n)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [25], "expected": 6},
            {"args": [5], "expected": 1},
            {"args": [100], "expected": 24},
        ],
    ),
    make_problem(
        pid="mth-05",
        title="Nth Catalan Number Modulo",
        topic="Mathematics",
        difficulty="Hard",
        tags=["math", "combinatorics", "dp"],
        statement="Return the `n`-th Catalan number modulo `1_000_000_007`, which counts valid balanced parenthesis expressions of `n` pairs.",
        constraints=["0 <= n <= 500"],
        examples=[
            {"input": "n = 3", "output": "5"},
            {"input": "n = 4", "output": "14"},
        ],
        hints=["Recurrence: `C[i] = sum(C[j] * C[i - 1 - j] for j in range(i))` with `C[0] = 1`."],
        entry="catalan_mod",
        starter_code="def catalan_mod(n: int) -> int:\n    pass",
        reference_solution="""def catalan_mod(n: int) -> int:
    mod = 1_000_000_007
    dp = [0] * (n + 1)
    dp[0] = 1
    for i in range(1, n + 1):
        acc = 0
        for j in range(i):
            acc = (acc + dp[j] * dp[i - 1 - j]) % mod
        dp[i] = acc
    return dp[n]""",
        explanation="Dynamic programming evaluates the Catalan convolution recurrence under modulo arithmetic.",
        time_complexity="O(n^2)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [0], "expected": 1},
            {"args": [3], "expected": 5},
            {"args": [4], "expected": 14},
        ],
    ),
    make_problem(
        pid="mth-06",
        title="Extended Euclid Modular Inverse",
        topic="Mathematics",
        difficulty="Hard",
        tags=["math", "modular-inverse", "euclid"],
        statement="Given integers `a` and `m` (`m > 1`), return the smallest non-negative `x` such that `(a * x) % m == 1`, or `-1` if no modular inverse exists.",
        constraints=["m >= 2", "Modular inverse exists iff gcd(a, m) == 1"],
        examples=[
            {"input": "a = 3, m = 11", "output": "4", "explanation": "(3 * 4) % 11 == 1."},
            {"input": "a = 2, m = 4", "output": "-1"},
        ],
        hints=["Use the Extended Euclidean algorithm to compute Bézout coefficients `x, y`."],
        entry="modular_inverse",
        starter_code="def modular_inverse(a: int, m: int) -> int:\n    pass",
        reference_solution="""def modular_inverse(a: int, m: int) -> int:
    old_r, r = a % m, m
    old_s, s = 1, 0
    while r != 0:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
    if old_r != 1:
        return -1
    return old_s % m""",
        explanation="When gcd(a, m) is 1, Bézout's coefficient `old_s` satisfies `a * old_s ≡ 1 (mod m)`.",
        time_complexity="O(log m)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [3, 11], "expected": 4},
            {"args": [2, 4], "expected": -1},
            {"args": [10, 17], "expected": 12},
        ],
    ),
    # --- SORTING (6) ---
    make_problem(
        pid="srt-01",
        title="Merge Overlapping Intervals",
        topic="Sorting",
        difficulty="Easy",
        tags=["sorting", "intervals"],
        statement="Given a list of closed integer intervals `[start, end]`, merge all overlapping intervals and return the sorted disjoint intervals.",
        constraints=["0 <= len(intervals) <= 10^5", "start <= end"],
        examples=[
            {"input": "intervals = [[1, 3], [2, 6], [8, 10], [15, 18]]", "output": "[[1, 6], [8, 10], [15, 18]]"},
        ],
        hints=["Sort intervals by start coordinate.", "Extend the last merged interval if `start <= last_end`."],
        entry="merge_intervals",
        starter_code="def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:\n    pass",
        reference_solution="""def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:
    if not intervals:
        return []
    ordered = sorted(intervals, key=lambda iv: (iv[0], iv[1]))
    merged: list[list[int]] = [[ordered[0][0], ordered[0][1]]]
    for s, e in ordered[1:]:
        if s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return merged""",
        explanation="Sorting by start time ensures overlapping intervals are always adjacent in a single linear merge pass.",
        time_complexity="O(n log n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [[[1, 3], [2, 6], [8, 10], [15, 18]]], "expected": [[1, 6], [8, 10], [15, 18]]},
            {"args": [[[1, 4], [4, 5]]], "expected": [[1, 5]]},
        ],
    ),
    make_problem(
        pid="srt-02",
        title="Three-Way Priority Partition",
        topic="Sorting",
        difficulty="Easy",
        tags=["sorting", "dutch-national-flag", "in-place"],
        statement="Sort a list containing only values `0`, `1`, and `2` in a single linear pass using constant auxiliary space and return the sorted list.",
        constraints=["0 <= len(nums) <= 10^5", "Do not call `sort()`"],
        examples=[
            {"input": "nums = [2, 0, 2, 1, 1, 0]", "output": "[0, 0, 1, 1, 2, 2]"},
        ],
        hints=["Maintain three boundaries: `low`, `mid`, and `high`.", "Do not increment `mid` after swapping with `high`."],
        entry="sort_three_colors",
        starter_code="def sort_three_colors(nums: list[int]) -> list[int]:\n    pass",
        reference_solution="""def sort_three_colors(nums: list[int]) -> list[int]:
    arr = list(nums)
    low = mid = 0
    high = len(arr) - 1
    while mid <= high:
        if arr[mid] == 0:
            arr[low], arr[mid] = arr[mid], arr[low]
            low += 1
            mid += 1
        elif arr[mid] == 1:
            mid += 1
        else:
            arr[mid], arr[high] = arr[high], arr[mid]
            high -= 1
    return arr""",
        explanation="Dutch National Flag partitioning segregates 0s, 1s, and 2s in one sweep.",
        time_complexity="O(n)",
        space_complexity="O(1) extra",
        test_cases=[
            {"args": [[2, 0, 2, 1, 1, 0]], "expected": [0, 0, 1, 1, 2, 2]},
            {"args": [[2, 0, 1]], "expected": [0, 1, 2]},
        ],
    ),
    make_problem(
        pid="srt-03",
        title="Merge Sort Implementation",
        topic="Sorting",
        difficulty="Medium",
        tags=["sorting", "divide-and-conquer", "merge-sort"],
        statement="Sort a list of integers in ascending order by implementing stable Merge Sort (without using built-in `sorted()` or `.sort()`).",
        constraints=["0 <= len(nums) <= 10^5", "Preserve relative order of equal keys"],
        examples=[
            {"input": "nums = [5, 2, 4, 6, 1, 3]", "output": "[1, 2, 3, 4, 5, 6]"},
        ],
        hints=["Split the array at `mid = len(nums) // 2` recursively.", "Merge two sorted halves comparing left and right heads with `<=`."],
        entry="merge_sort",
        starter_code="def merge_sort(nums: list[int]) -> list[int]:\n    pass",
        reference_solution="""def merge_sort(nums: list[int]) -> list[int]:
    if len(nums) <= 1:
        return list(nums)
    mid = len(nums) // 2
    left = merge_sort(nums[:mid])
    right = merge_sort(nums[mid:])
    merged: list[int] = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged""",
        explanation="Divide-and-conquer splitting yields O(n log n) guaranteed worst-case performance and stability.",
        time_complexity="O(n log n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [[5, 2, 4, 6, 1, 3]], "expected": [1, 2, 3, 4, 5, 6]},
            {"args": [[]], "expected": []},
            {"args": [[3, -1, 0, -1]], "expected": [-1, -1, 0, 3]},
        ],
    ),
    make_problem(
        pid="srt-04",
        title="Custom Comparator Largest Number",
        topic="Sorting",
        difficulty="Medium",
        tags=["sorting", "comparator", "string"],
        statement="Arrange a list of non-negative integers so their concatenation forms the largest possible decimal integer, returned as a string.",
        constraints=["1 <= len(nums) <= 10^4", "Handle all zeros (`[0, 0]` -> `'0'`)"],
        examples=[
            {"input": "nums = [3, 30, 34, 5, 9]", "output": "'9534330'"},
            {"input": "nums = [0, 0]", "output": "'0'"},
        ],
        hints=["Compare two string numbers `a` and `b` by ordering `a + b` versus `b + a`."],
        entry="largest_concatenated_number",
        starter_code="def largest_concatenated_number(nums: list[int]) -> str:\n    pass",
        reference_solution="""from functools import cmp_to_key

def largest_concatenated_number(nums: list[int]) -> str:
    tokens = [str(n) for n in nums]

    def cmp(a: str, b: str) -> int:
        if a + b > b + a:
            return -1
        if a + b < b + a:
            return 1
        return 0

    tokens.sort(key=cmp_to_key(cmp))
    if not tokens or tokens[0] == "0":
        return "0"
    return "".join(tokens)""",
        explanation="Pairwise concatenation comparison forms a strict weak ordering that maximizes the final decimal string.",
        time_complexity="O(n log n * k)",
        space_complexity="O(n * k)",
        test_cases=[
            {"args": [[3, 30, 34, 5, 9]], "expected": "9534330"},
            {"args": [[0, 0]], "expected": "0"},
        ],
    ),
    make_problem(
        pid="srt-05",
        title="Count Array Inversions",
        topic="Sorting",
        difficulty="Hard",
        tags=["sorting", "merge-sort", "inversions"],
        statement="Count how many pairs `(i, j)` satisfy `i < j` and `nums[i] > nums[j]` using merge sort in O(n log n) time.",
        constraints=["0 <= len(nums) <= 10^5"],
        examples=[
            {"input": "nums = [2, 4, 1, 3, 5]", "output": "3", "explanation": "Inversions: (2,1), (4,1), (4,3)."},
        ],
        hints=["Whenever `right[j] < left[i]` during merge, add `len(left) - i` to the inversion count."],
        entry="count_inversions",
        starter_code="def count_inversions(nums: list[int]) -> int:\n    pass",
        reference_solution="""def count_inversions(nums: list[int]) -> int:
    def sort_count(arr: list[int]) -> tuple[list[int], int]:
        if len(arr) <= 1:
            return arr, 0
        mid = len(arr) // 2
        left, inv_l = sort_count(arr[:mid])
        right, inv_r = sort_count(arr[mid:])
        merged: list[int] = []
        i = j = 0
        inv = inv_l + inv_r
        while i < len(left) and j < len(right):
            if left[i] <= right[j]:
                merged.append(left[i])
                i += 1
            else:
                merged.append(right[j])
                inv += len(left) - i
                j += 1
        merged.extend(left[i:])
        merged.extend(right[j:])
        return merged, inv

    _, total = sort_count(list(nums))
    return total""",
        explanation="Counting cross-half inversions during the merge step avoids the naive quadratic pair scan.",
        time_complexity="O(n log n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [[2, 4, 1, 3, 5]], "expected": 3},
            {"args": [[1, 2, 3]], "expected": 0},
            {"args": [[5, 4, 3, 2, 1]], "expected": 10},
        ],
    ),
    make_problem(
        pid="srt-06",
        title="Maximum Gap via Bucket Sorting",
        topic="Sorting",
        difficulty="Hard",
        tags=["sorting", "buckets", "pigeonhole"],
        statement="Given an unsorted list of non-negative integers, find the maximum difference between two successive elements in its sorted order in O(n) time.",
        constraints=["Return 0 if `len(nums) < 2`", "Use pigeonhole buckets instead of comparison sorting"],
        examples=[
            {"input": "nums = [3, 6, 9, 1]", "output": "3"},
            {"input": "nums = [10]", "output": "0"},
        ],
        hints=["The minimum possible maximum gap is `ceil((max_v - min_v) / (n - 1))`.", "Track only each bucket's min and max values."],
        entry="maximum_sorted_gap",
        starter_code="def maximum_sorted_gap(nums: list[int]) -> int:\n    pass",
        reference_solution="""def maximum_sorted_gap(nums: list[int]) -> int:
    n = len(nums)
    if n < 2:
        return 0
    lo, hi = min(nums), max(nums)
    if lo == hi:
        return 0
    bucket_size = max(1, (hi - lo) // (n - 1))
    bucket_count = (hi - lo) // bucket_size + 1
    b_min: list[int | None] = [None] * bucket_count
    b_max: list[int | None] = [None] * bucket_count
    for x in nums:
        idx = (x - lo) // bucket_size
        b_min[idx] = x if b_min[idx] is None else min(b_min[idx], x)
        b_max[idx] = x if b_max[idx] is None else max(b_max[idx], x)
    max_gap = 0
    prev_max = lo
    for i in range(bucket_count):
        if b_min[i] is None:
            continue
        max_gap = max(max_gap, b_min[i] - prev_max)
        prev_max = b_max[i]
    return max_gap""",
        explanation="By the pigeonhole principle, the maximum gap cannot occur inside a bucket, only between adjacent non-empty buckets.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [[3, 6, 9, 1]], "expected": 3},
            {"args": [[10]], "expected": 0},
            {"args": [[5, 5, 5]], "expected": 0},
        ],
    ),
    # --- SEARCHING (6) ---
    make_problem(
        pid="sch-01",
        title="Binary Search Lower Bound",
        topic="Searching",
        difficulty="Easy",
        tags=["searching", "binary-search"],
        statement="Given a sorted ascending list `nums` and integer `target`, return the smallest index `i` where `nums[i] >= target`, or `len(nums)` if all elements are smaller.",
        constraints=["0 <= len(nums) <= 10^5", "Must run in O(log n) time"],
        examples=[
            {"input": "nums = [1, 3, 5, 6], target = 5", "output": "2"},
            {"input": "nums = [1, 3, 5, 6], target = 7", "output": "4"},
        ],
        hints=["Maintain half-open range `[lo, hi)` initialized to `[0, len(nums)]`."],
        entry="lower_bound_index",
        starter_code="def lower_bound_index(nums: list[int], target: int) -> int:\n    pass",
        reference_solution="""def lower_bound_index(nums: list[int], target: int) -> int:
    lo, hi = 0, len(nums)
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo""",
        explanation="Half-open binary search converges directly on the insertion boundary without off-by-one bugs.",
        time_complexity="O(log n)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [[1, 3, 5, 6], 5], "expected": 2},
            {"args": [[1, 3, 5, 6], 7], "expected": 4},
            {"args": [[1, 3, 5, 6], 0], "expected": 0},
        ],
    ),
    make_problem(
        pid="sch-02",
        title="Integer Square Root Floor",
        topic="Searching",
        difficulty="Easy",
        tags=["searching", "binary-search", "math"],
        statement="Return the largest integer `r` such that `r * r <= x` for a non-negative integer `x`, using binary search.",
        constraints=["0 <= x <= 10^16", "Do not use floating-point `sqrt`"],
        examples=[
            {"input": "x = 8", "output": "2"},
            {"input": "x = 16", "output": "4"},
        ],
        hints=["Search `[0, x]` and track the largest valid `mid` where `mid * mid <= x`."],
        entry="int_sqrt_floor",
        starter_code="def int_sqrt_floor(x: int) -> int:\n    pass",
        reference_solution="""def int_sqrt_floor(x: int) -> int:
    if x < 2:
        return x
    lo, hi, ans = 1, x // 2, 1
    while lo <= hi:
        mid = (lo + hi) // 2
        sq = mid * mid
        if sq == x:
            return mid
        if sq < x:
            ans = mid
            lo = mid + 1
        else:
            hi = mid - 1
    return ans""",
        explanation="Exact integer arithmetic prevents floating-point rounding errors on large inputs.",
        time_complexity="O(log x)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [8], "expected": 2},
            {"args": [16], "expected": 4},
            {"args": [0], "expected": 0},
        ],
    ),
    make_problem(
        pid="sch-03",
        title="Search in Rotated Sorted Array",
        topic="Searching",
        difficulty="Medium",
        tags=["searching", "binary-search", "rotated"],
        statement="A strictly increasing list of integers was rotated at an unknown pivot. Return the index of `target`, or `-1` if absent, in O(log n) time.",
        constraints=["1 <= len(nums) <= 10^5", "All values are distinct"],
        examples=[
            {"input": "nums = [4, 5, 6, 7, 0, 1, 2], target = 0", "output": "4"},
            {"input": "nums = [4, 5, 6, 7, 0, 1, 2], target = 3", "output": "-1"},
        ],
        hints=["At every midpoint, at least one half (`[lo, mid]` or `[mid, hi]`) is sorted."],
        entry="search_rotated",
        starter_code="def search_rotated(nums: list[int], target: int) -> int:\n    pass",
        reference_solution="""def search_rotated(nums: list[int], target: int) -> int:
    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[lo] <= nums[mid]:
            if nums[lo] <= target < nums[mid]:
                hi = mid - 1
            else:
                lo = mid + 1
        else:
            if nums[mid] < target <= nums[hi]:
                lo = mid + 1
            else:
                hi = mid - 1
    return -1""",
        explanation="Identifying the sorted half determines definitively whether the target lies inside or outside it.",
        time_complexity="O(log n)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [[4, 5, 6, 7, 0, 1, 2], 0], "expected": 4},
            {"args": [[4, 5, 6, 7, 0, 1, 2], 3], "expected": -1},
        ],
    ),
    make_problem(
        pid="sch-04",
        title="Minimum Batch Processing Rate",
        topic="Searching",
        difficulty="Medium",
        tags=["searching", "binary-search-on-answer"],
        statement="Given task queues `piles` and a deadline of `hours`, find the minimum integer processing speed `k` (tasks/hour) to finish all queues within `hours`, processing at most one queue per hour.",
        constraints=["len(piles) <= hours <= 10^9", "1 <= piles[i] <= 10^6"],
        examples=[
            {"input": "piles = [3, 6, 7, 11], hours = 8", "output": "4"},
        ],
        hints=["Feasibility is monotone in `k`: if speed `k` finishes on time, every speed > `k` also finishes."],
        entry="min_processing_speed",
        starter_code="def min_processing_speed(piles: list[int], hours: int) -> int:\n    pass",
        reference_solution="""def min_processing_speed(piles: list[int], hours: int) -> int:
    lo, hi = 1, max(piles)
    while lo < hi:
        mid = (lo + hi) // 2
        needed = sum((p + mid - 1) // mid for p in piles)
        if needed <= hours:
            hi = mid
        else:
            lo = mid + 1
    return lo""",
        explanation="Binary search over the answer space `[1, max(piles)]` finds the smallest feasible speed cleanly.",
        time_complexity="O(n log max(piles))",
        space_complexity="O(1)",
        test_cases=[
            {"args": [[3, 6, 7, 11], 8], "expected": 4},
            {"args": [[30, 11, 23, 4, 20], 5], "expected": 30},
        ],
    ),
    make_problem(
        pid="sch-05",
        title="Median of Two Sorted Arrays",
        topic="Searching",
        difficulty="Hard",
        tags=["searching", "binary-search", "partition"],
        statement="Given two sorted ascending integer lists `a` and `b`, return the exact median as a float in O(log min(len(a), len(b))) time.",
        constraints=["len(a) + len(b) >= 1"],
        examples=[
            {"input": "a = [1, 3], b = [2]", "output": "2.0"},
            {"input": "a = [1, 2], b = [3, 4]", "output": "2.5"},
        ],
        hints=["Binary search the partition cut on the shorter array so left halves total `(m + n + 1) // 2` elements."],
        entry="median_two_sorted",
        starter_code="def median_two_sorted(a: list[int], b: list[int]) -> float:\n    pass",
        reference_solution="""def median_two_sorted(a: list[int], b: list[int]) -> float:
    if len(a) > len(b):
        a, b = b, a
    m, n = len(a), len(b)
    half = (m + n + 1) // 2
    lo, hi = 0, m
    while lo <= hi:
        i = (lo + hi) // 2
        j = half - i
        a_left = a[i - 1] if i > 0 else float("-inf")
        a_right = a[i] if i < m else float("inf")
        b_left = b[j - 1] if j > 0 else float("-inf")
        b_right = b[j] if j < n else float("inf")
        if a_left <= b_right and b_left <= a_right:
            if (m + n) % 2 == 1:
                return float(max(a_left, b_left))
            return (max(a_left, b_left) + min(a_right, b_right)) / 2.0
        if a_left > b_right:
            hi = i - 1
        else:
            lo = i + 1
    return 0.0""",
        explanation="Partitioning both arrays simultaneously finds the exact median boundary without merging.",
        time_complexity="O(log min(m, n))",
        space_complexity="O(1)",
        test_cases=[
            {"args": [[1, 3], [2]], "expected": 2.0},
            {"args": [[1, 2], [3, 4]], "expected": 2.5},
        ],
    ),
    make_problem(
        pid="sch-06",
        title="Split Array Largest Subarray Sum",
        topic="Searching",
        difficulty="Hard",
        tags=["searching", "binary-search-on-answer", "greedy"],
        statement="Partition non-negative integers `nums` into `k` non-empty contiguous subarrays so that the largest subarray sum is minimized. Return that minimum possible maximum sum.",
        constraints=["1 <= k <= len(nums) <= 10^4"],
        examples=[
            {"input": "nums = [7, 2, 5, 10, 8], k = 2", "output": "18", "explanation": "Split [7,2,5] (14) and [10,8] (18)."},
        ],
        hints=["Search cap between `max(nums)` and `sum(nums)`.", "Greedily pack elements into the current chunk while sum <= cap."],
        entry="minimize_largest_split",
        starter_code="def minimize_largest_split(nums: list[int], k: int) -> int:\n    pass",
        reference_solution="""def minimize_largest_split(nums: list[int], k: int) -> int:
    def can_split(cap: int) -> bool:
        groups = 1
        curr = 0
        for x in nums:
            if curr + x > cap:
                groups += 1
                curr = x
                if groups > k:
                    return False
            else:
                curr += x
        return True

    lo, hi = max(nums), sum(nums)
    while lo < hi:
        mid = (lo + hi) // 2
        if can_split(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo""",
        explanation="The greedy feasibility predicate runs in O(n), allowing binary search to pinpoint the optimal cap.",
        time_complexity="O(n log sum(nums))",
        space_complexity="O(1)",
        test_cases=[
            {"args": [[7, 2, 5, 10, 8], 2], "expected": 18},
            {"args": [[1, 2, 3, 4, 5], 2], "expected": 9},
        ],
    ),
    # --- BIT MANIPULATION (6) ---
    make_problem(
        pid="bit-01",
        title="Single Non-Duplicate Element",
        topic="Bit Manipulation",
        difficulty="Easy",
        tags=["bit-manipulation", "xor"],
        statement="Every integer in `nums` appears exactly twice except one. Find and return that single unique element using O(n) time and O(1) space.",
        constraints=["len(nums) is odd >= 1"],
        examples=[
            {"input": "nums = [4, 1, 2, 1, 2]", "output": "4"},
        ],
        hints=["XORing a number with itself gives 0; XORing with 0 leaves it unchanged."],
        entry="single_unique_xor",
        starter_code="def single_unique_xor(nums: list[int]) -> int:\n    pass",
        reference_solution="""def single_unique_xor(nums: list[int]) -> int:
    acc = 0
    for val in nums:
        acc ^= val
    return acc""",
        explanation="Paired elements cancel under XOR because XOR is commutative and associative.",
        time_complexity="O(n)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [[4, 1, 2, 1, 2]], "expected": 4},
            {"args": [[9]], "expected": 9},
        ],
    ),
    make_problem(
        pid="bit-02",
        title="Count Active Set Bits",
        topic="Bit Manipulation",
        difficulty="Easy",
        tags=["bit-manipulation", "kernighan"],
        statement="Return the number of `1` bits in the binary representation of a non-negative integer `n`.",
        constraints=["0 <= n <= 2^64 - 1"],
        examples=[
            {"input": "n = 11", "output": "3", "explanation": "Binary 1011 has three 1-bits."},
        ],
        hints=["`n &= (n - 1)` clears the lowest set bit each iteration."],
        entry="count_set_bits",
        starter_code="def count_set_bits(n: int) -> int:\n    pass",
        reference_solution="""def count_set_bits(n: int) -> int:
    count = 0
    while n > 0:
        n &= n - 1
        count += 1
    return count""",
        explanation="Brian Kernighan's bit trick runs only as many iterations as there are set bits.",
        time_complexity="O(k) set bits",
        space_complexity="O(1)",
        test_cases=[
            {"args": [11], "expected": 3},
            {"args": [0], "expected": 0},
            {"args": [255], "expected": 8},
        ],
    ),
    make_problem(
        pid="bit-03",
        title="Power of Two Bit Test",
        topic="Bit Manipulation",
        difficulty="Medium",
        tags=["bit-manipulation", "powers"],
        statement="Return `True` if integer `n` is an exact power of two (`1, 2, 4, 8, ...`), else `False`, without loops or logarithms.",
        constraints=["Handle zero and negative integers safely"],
        examples=[
            {"input": "n = 16", "output": "True"},
            {"input": "n = 18", "output": "False"},
            {"input": "n = 0", "output": "False"},
        ],
        hints=["A positive power of two has exactly one set bit in binary."],
        entry="is_power_of_two",
        starter_code="def is_power_of_two(n: int) -> bool:\n    pass",
        reference_solution="""def is_power_of_two(n: int) -> bool:
    return n > 0 and (n & (n - 1)) == 0""",
        explanation="Checking `n > 0` excludes zero/negatives while `n & (n - 1) == 0` tests for a single set bit.",
        time_complexity="O(1)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [16], "expected": True},
            {"args": [18], "expected": False},
            {"args": [0], "expected": False},
            {"args": [-4], "expected": False},
        ],
    ),
    make_problem(
        pid="bit-04",
        title="Bitwise AND of Closed Range",
        topic="Bit Manipulation",
        difficulty="Medium",
        tags=["bit-manipulation", "range"],
        statement="Return the bitwise AND of all integers in the inclusive range `[left, right]`.",
        constraints=["0 <= left <= right <= 2^31 - 1"],
        examples=[
            {"input": "left = 5, right = 7", "output": "4"},
            {"input": "left = 0, right = 1", "output": "0"},
        ],
        hints=["Any differing lower bit turns 0 somewhere in the range.", "Shift both `left` and `right` right until equal, counting shifts."],
        entry="range_bitwise_and",
        starter_code="def range_bitwise_and(left: int, right: int) -> int:\n    pass",
        reference_solution="""def range_bitwise_and(left: int, right: int) -> int:
    shifts = 0
    while left < right:
        left >>= 1
        right >>= 1
        shifts += 1
    return left << shifts""",
        explanation="The range bitwise AND equals the common binary prefix of `left` and `right` padded with zeros.",
        time_complexity="O(log right)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [5, 7], "expected": 4},
            {"args": [0, 1], "expected": 0},
        ],
    ),
    make_problem(
        pid="bit-05",
        title="Find Unique Pair Among Duplicates",
        topic="Bit Manipulation",
        difficulty="Hard",
        tags=["bit-manipulation", "xor", "partition"],
        statement="Every integer in `nums` appears exactly twice except two distinct numbers. Return those two unique numbers in ascending order using O(1) extra space.",
        constraints=["len(nums) >= 2 and even"],
        examples=[
            {"input": "nums = [1, 2, 1, 3, 2, 5]", "output": "[3, 5]"},
        ],
        hints=["XOR all values to get `xor_all = x ^ y`.", "Isolate the rightmost differing bit with `diff = xor_all & -xor_all` and partition."],
        entry="two_unique_numbers",
        starter_code="def two_unique_numbers(nums: list[int]) -> list[int]:\n    pass",
        reference_solution="""def two_unique_numbers(nums: list[int]) -> list[int]:
    xor_all = 0
    for v in nums:
        xor_all ^= v
    diff_bit = xor_all & -xor_all
    a = b = 0
    for v in nums:
        if v & diff_bit:
            a ^= v
        else:
            b ^= v
    return sorted([a, b])""",
        explanation="Partitioning by a bit where the two targets differ separates them into two single-unique XOR groups.",
        time_complexity="O(n)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [[1, 2, 1, 3, 2, 5]], "expected": [3, 5]},
            {"args": [[0, 1]], "expected": [0, 1]},
        ],
    ),
    make_problem(
        pid="bit-06",
        title="Maximum XOR Pair Using Bit Prefixes",
        topic="Bit Manipulation",
        difficulty="Hard",
        tags=["bit-manipulation", "prefix-set", "greedy"],
        statement="Given a non-empty list of non-negative integers `nums`, return the maximum possible value of `nums[i] ^ nums[j]` over all pairs `i, j`.",
        constraints=["1 <= len(nums) <= 10^4", "0 <= nums[i] < 2^31"],
        examples=[
            {"input": "nums = [3, 10, 5, 25, 2, 8]", "output": "28", "explanation": "5 ^ 25 == 28."},
        ],
        hints=["Build the maximum XOR bit-by-bit from MSB (bit 30) down to LSB (bit 0).", "Check if any two masked prefixes XOR to the candidate answer."],
        entry="max_xor_pair",
        starter_code="def max_xor_pair(nums: list[int]) -> int:\n    pass",
        reference_solution="""def max_xor_pair(nums: list[int]) -> int:
    best = 0
    mask = 0
    for bit in range(30, -1, -1):
        mask |= 1 << bit
        prefixes = {n & mask for n in nums}
        candidate = best | (1 << bit)
        if any((p ^ candidate) in prefixes for p in prefixes):
            best = candidate
    return best""",
        explanation="Testing whether `candidate` can be formed greedily from MSB to LSB guarantees the exact maximum XOR in 31 passes.",
        time_complexity="O(31 * n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [[3, 10, 5, 25, 2, 8]], "expected": 28},
            {"args": [[0]], "expected": 0},
        ],
    ),
]
