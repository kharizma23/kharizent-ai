"""
Original CodeArena problems: Arrays, Strings, Hashing, Python Fundamentals (24 problems).
"""

from typing import Any, Dict, List

from app.services.codearena_data.schema import make_problem

LINEAR_AND_FOUNDATION_PROBLEMS: List[Dict[str, Any]] = [
    # --- ARRAYS (6) ---
    make_problem(
        pid="arr-01",
        title="Pair Sum Indices Lookup",
        topic="Arrays",
        difficulty="Easy",
        tags=["array", "hash-map", "complement"],
        statement="Given an integer list `nums` and a target integer `target`, return the two distinct indices whose elements sum to `target` in ascending order, or `[]` if none exist.",
        constraints=["2 <= len(nums) <= 10^5", "-10^9 <= nums[i], target <= 10^9", "Aim for O(n) time complexity"],
        examples=[
            {"input": "nums = [2, 7, 11, 15], target = 9", "output": "[0, 1]", "explanation": "nums[0] + nums[1] == 9."},
            {"input": "nums = [3, 2, 4], target = 6", "output": "[1, 2]"},
        ],
        hints=["Store previously visited values with their index in a dict.", "Check if `target - value` is already seen before inserting `value`."],
        entry="pair_sum_indices",
        starter_code="def pair_sum_indices(nums: list[int], target: int) -> list[int]:\n    # Return indices [i, j] with nums[i] + nums[j] == target\n    pass",
        reference_solution="""def pair_sum_indices(nums: list[int], target: int) -> list[int]:
    seen: dict[int, int] = {}
    for idx, val in enumerate(nums):
        need = target - val
        if need in seen:
            return [seen[need], idx]
        seen[val] = idx
    return []""",
        explanation="One-pass hash lookup stores each value's index and checks the complement in O(1) average time.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [[2, 7, 11, 15], 9], "expected": [0, 1]},
            {"args": [[3, 2, 4], 6], "expected": [1, 2]},
            {"args": [[1, 2, 3], 10], "expected": []},
        ],
    ),
    make_problem(
        pid="arr-02",
        title="Equilibrium Pivot Index",
        topic="Arrays",
        difficulty="Easy",
        tags=["array", "prefix-sum"],
        statement="Return the leftmost index `i` where the sum of elements strictly to the left equals the sum of elements strictly to the right. Return `-1` if no such index exists.",
        constraints=["1 <= len(nums) <= 10^5", "Use O(1) extra space"],
        examples=[
            {"input": "nums = [1, 7, 3, 6, 5, 6]", "output": "3", "explanation": "Left sum 1+7+3=11 equals right sum 5+6=11."},
            {"input": "nums = [1, 2, 3]", "output": "-1"},
        ],
        hints=["Precompute `total = sum(nums)`.", "Right sum at index `i` is `total - left_sum - nums[i]`."],
        entry="equilibrium_index",
        starter_code="def equilibrium_index(nums: list[int]) -> int:\n    pass",
        reference_solution="""def equilibrium_index(nums: list[int]) -> int:
    total = sum(nums)
    left = 0
    for i, val in enumerate(nums):
        if left == total - left - val:
            return i
        left += val
    return -1""",
        explanation="Track the running prefix sum and derive the suffix sum directly from total minus prefix minus current element.",
        time_complexity="O(n)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [[1, 7, 3, 6, 5, 6]], "expected": 3},
            {"args": [[1, 2, 3]], "expected": -1},
            {"args": [[2, 1, -1]], "expected": 0},
        ],
    ),
    make_problem(
        pid="arr-03",
        title="Maximum Contiguous Subarray Score",
        topic="Arrays",
        difficulty="Medium",
        tags=["array", "kadane", "dynamic-programming"],
        statement="Given a non-empty list of integers representing daily latency delta scores, return the largest possible sum of any non-empty contiguous subarray.",
        constraints=["1 <= len(scores) <= 10^5", "-10^4 <= scores[i] <= 10^4"],
        examples=[
            {"input": "scores = [-2, 1, -3, 4, -1, 2, 1, -5, 4]", "output": "6", "explanation": "Subarray [4, -1, 2, 1] sums to 6."},
            {"input": "scores = [-5, -2, -9]", "output": "-2"},
        ],
        hints=["Decide at each element whether to extend the previous subarray or start fresh.", "Initialize both running and best sums to `scores[0]` to handle all-negative lists."],
        entry="max_subarray_sum",
        starter_code="def max_subarray_sum(scores: list[int]) -> int:\n    pass",
        reference_solution="""def max_subarray_sum(scores: list[int]) -> int:
    curr = best = scores[0]
    for x in scores[1:]:
        curr = max(x, curr + x)
        best = max(best, curr)
    return best""",
        explanation="Kadane's algorithm maintains the maximum subarray ending at the current index and tracks the global maximum.",
        time_complexity="O(n)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [[-2, 1, -3, 4, -1, 2, 1, -5, 4]], "expected": 6},
            {"args": [[-5, -2, -9]], "expected": -2},
            {"args": [[7]], "expected": 7},
        ],
    ),
    make_problem(
        pid="arr-04",
        title="Product Except Current Slot",
        topic="Arrays",
        difficulty="Medium",
        tags=["array", "prefix", "suffix"],
        statement="Given an integer list `nums`, return a list `result` where `result[i]` equals the product of every element in `nums` except `nums[i]`, without using division.",
        constraints=["2 <= len(nums) <= 10^5", "Do not use `/` or `//`"],
        examples=[
            {"input": "nums = [1, 2, 3, 4]", "output": "[24, 12, 8, 6]"},
            {"input": "nums = [-1, 1, 0, -3, 3]", "output": "[0, 0, 9, 0, 0]"},
        ],
        hints=["First pass stores prefix products strictly before index `i`.", "Second pass multiplies in suffix products strictly after index `i`."],
        entry="product_except_self",
        starter_code="def product_except_self(nums: list[int]) -> list[int]:\n    pass",
        reference_solution="""def product_except_self(nums: list[int]) -> list[int]:
    n = len(nums)
    out = [1] * n
    prefix = 1
    for i in range(n):
        out[i] = prefix
        prefix *= nums[i]
    suffix = 1
    for i in range(n - 1, -1, -1):
        out[i] *= suffix
        suffix *= nums[i]
    return out""",
        explanation="Two linear sweeps accumulate left and right products directly into the output array, avoiding division and zero edge cases.",
        time_complexity="O(n)",
        space_complexity="O(1) extra",
        test_cases=[
            {"args": [[1, 2, 3, 4]], "expected": [24, 12, 8, 6]},
            {"args": [[-1, 1, 0, -3, 3]], "expected": [0, 0, 9, 0, 0]},
        ],
    ),
    make_problem(
        pid="arr-05",
        title="Trapped Rainwater Capacity",
        topic="Arrays",
        difficulty="Hard",
        tags=["array", "two-pointers"],
        statement="Given non-negative bar heights representing an elevation map of unit width, compute how many total units of water can be trapped between bars after rain.",
        constraints=["0 <= len(heights) <= 10^5", "0 <= heights[i] <= 10^5"],
        examples=[
            {"input": "heights = [0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]", "output": "6"},
            {"input": "heights = [4, 2, 0, 3, 2, 5]", "output": "9"},
        ],
        hints=["Water above index `i` is bounded by `min(max_left, max_right) - heights[i]`.", "Move whichever side pointer has the smaller boundary maximum."],
        entry="trap_water",
        starter_code="def trap_water(heights: list[int]) -> int:\n    pass",
        reference_solution="""def trap_water(heights: list[int]) -> int:
    left, right = 0, len(heights) - 1
    max_l = max_r = water = 0
    while left < right:
        if heights[left] <= heights[right]:
            max_l = max(max_l, heights[left])
            water += max_l - heights[left]
            left += 1
        else:
            max_r = max(max_r, heights[right])
            water += max_r - heights[right]
            right -= 1
    return water""",
        explanation="Two pointers maintain running left and right maxima in O(1) space, guaranteeing the smaller side is always the limiting wall.",
        time_complexity="O(n)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [[0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]], "expected": 6},
            {"args": [[4, 2, 0, 3, 2, 5]], "expected": 9},
            {"args": [[]], "expected": 0},
        ],
    ),
    make_problem(
        pid="arr-06",
        title="Smallest Missing Positive Integer",
        topic="Arrays",
        difficulty="Hard",
        tags=["array", "cyclic-placement", "in-place"],
        statement="Given an unsorted list of integers, return the smallest positive integer (>= 1) that does not appear in the list using O(n) time and O(1) auxiliary space.",
        constraints=["1 <= len(nums) <= 10^5", "You may mutate a copy or rearrange in place"],
        examples=[
            {"input": "nums = [3, 4, -1, 1]", "output": "2"},
            {"input": "nums = [7, 8, 9, 11]", "output": "1"},
        ],
        hints=["The answer must lie in `[1, n + 1]`.", "Place each value `v` in `[1, n]` at index `v - 1` by swapping."],
        entry="first_missing_positive",
        starter_code="def first_missing_positive(nums: list[int]) -> int:\n    pass",
        reference_solution="""def first_missing_positive(nums: list[int]) -> int:
    arr = list(nums)
    n = len(arr)
    for i in range(n):
        while 1 <= arr[i] <= n and arr[arr[i] - 1] != arr[i]:
            target = arr[i] - 1
            arr[i], arr[target] = arr[target], arr[i]
    for i, val in enumerate(arr):
        if val != i + 1:
            return i + 1
    return n + 1""",
        explanation="Cyclic index placement puts every in-range positive integer `v` at index `v - 1`; the first mismatched index gives the missing positive.",
        time_complexity="O(n)",
        space_complexity="O(1) extra (input preserved via copy if needed)",
        test_cases=[
            {"args": [[3, 4, -1, 1]], "expected": 2},
            {"args": [[7, 8, 9, 11]], "expected": 1},
            {"args": [[1, 2, 3]], "expected": 4},
        ],
    ),
    # --- STRINGS (6) ---
    make_problem(
        pid="str-01",
        title="Alphanumeric Palindrome Check",
        topic="Strings",
        difficulty="Easy",
        tags=["string", "two-pointers"],
        statement="Return `True` if a string reads the same forward and backward after converting to lowercase and ignoring all non-alphanumeric characters.",
        constraints=["0 <= len(s) <= 2 * 10^5"],
        examples=[
            {"input": "s = 'A man, a plan, a canal: Panama'", "output": "True"},
            {"input": "s = 'career twin'", "output": "False"},
        ],
        hints=["Use left and right pointers skipping non-alphanumeric characters.", "Compare `s[left].lower()` and `s[right].lower()`."],
        entry="is_clean_palindrome",
        starter_code="def is_clean_palindrome(s: str) -> bool:\n    pass",
        reference_solution="""def is_clean_palindrome(s: str) -> bool:
    left, right = 0, len(s) - 1
    while left < right:
        while left < right and not s[left].isalnum():
            left += 1
        while left < right and not s[right].isalnum():
            right -= 1
        if s[left].lower() != s[right].lower():
            return False
        left += 1
        right -= 1
    return True""",
        explanation="Two pointers skip punctuation and compare lowercase alphanumeric characters in O(1) extra space.",
        time_complexity="O(n)",
        space_complexity="O(1)",
        test_cases=[
            {"args": ["A man, a plan, a canal: Panama"], "expected": True},
            {"args": ["career twin"], "expected": False},
            {"args": [""], "expected": True},
        ],
    ),
    make_problem(
        pid="str-02",
        title="Run-Length Telemetry Compressor",
        topic="Strings",
        difficulty="Easy",
        tags=["string", "encoding"],
        statement="Compress consecutive identical characters into `<char><count>` segments (always including count, e.g., `'aaab'` -> `'a3b1'`). Return `''` for an empty string.",
        constraints=["0 <= len(text) <= 10^5", "Use a list builder instead of repeated concatenation"],
        examples=[
            {"input": "text = 'aaabbc'", "output": "'a3b2c1'"},
            {"input": "text = ''", "output": "''"},
        ],
        hints=["Keep track of the current run character and count.", "Flush the final run after exiting the loop."],
        entry="run_length_encode",
        starter_code="def run_length_encode(text: str) -> str:\n    pass",
        reference_solution="""def run_length_encode(text: str) -> str:
    if not text:
        return ""
    parts: list[str] = []
    curr = text[0]
    count = 1
    for ch in text[1:]:
        if ch == curr:
            count += 1
        else:
            parts.append(f"{curr}{count}")
            curr = ch
            count = 1
    parts.append(f"{curr}{count}")
    return "".join(parts)""",
        explanation="Collecting encoded runs into a list and joining once guarantees linear time construction.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": ["aaabbc"], "expected": "a3b2c1"},
            {"args": ["x"], "expected": "x1"},
            {"args": [""], "expected": ""},
        ],
    ),
    make_problem(
        pid="str-03",
        title="Longest Substring Without Repeats",
        topic="Strings",
        difficulty="Medium",
        tags=["string", "sliding-window", "hash-map"],
        statement="Return the length of the longest contiguous substring of `s` that contains no duplicate characters.",
        constraints=["0 <= len(s) <= 10^5", "String may include spaces and symbols"],
        examples=[
            {"input": "s = 'abcabcbb'", "output": "3", "explanation": "Substring 'abc' has length 3."},
            {"input": "s = 'bbbbb'", "output": "1"},
        ],
        hints=["Store the last seen index of each character.", "Advance `start = max(start, last_seen[ch] + 1)` on repeat."],
        entry="longest_unique_substring",
        starter_code="def longest_unique_substring(s: str) -> int:\n    pass",
        reference_solution="""def longest_unique_substring(s: str) -> int:
    last_seen: dict[str, int] = {}
    start = best = 0
    for idx, ch in enumerate(s):
        if ch in last_seen and last_seen[ch] >= start:
            start = last_seen[ch] + 1
        last_seen[ch] = idx
        best = max(best, idx - start + 1)
    return best""",
        explanation="A sliding window shrinks strictly past any repeated character using its last recorded index.",
        time_complexity="O(n)",
        space_complexity="O(min(n, charset))",
        test_cases=[
            {"args": ["abcabcbb"], "expected": 3},
            {"args": ["bbbbb"], "expected": 1},
            {"args": ["pwwkew"], "expected": 3},
        ],
    ),
    make_problem(
        pid="str-04",
        title="Longest Shared Command Prefix",
        topic="Strings",
        difficulty="Medium",
        tags=["string", "prefix"],
        statement="Given a list of CLI commands/strings, return the longest common prefix shared by every string. Return `''` if the list is empty or no prefix exists.",
        constraints=["0 <= len(words) <= 10^4", "0 <= len(words[i]) <= 10^3"],
        examples=[
            {"input": "words = ['deploy-api', 'deploy-app', 'deploy-auth']", "output": "'deploy-a'"},
            {"input": "words = ['git', 'node']", "output": "''"},
        ],
        hints=["Scan character positions vertically across the first string.", "Stop at the first mismatch or end of any word."],
        entry="longest_common_prefix",
        starter_code="def longest_common_prefix(words: list[str]) -> str:\n    pass",
        reference_solution="""def longest_common_prefix(words: list[str]) -> str:
    if not words:
        return ""
    first = words[0]
    for i, ch in enumerate(first):
        for w in words[1:]:
            if i >= len(w) or w[i] != ch:
                return first[:i]
    return first""",
        explanation="Vertical scanning compares characters column by column and exits immediately upon the first discrepancy.",
        time_complexity="O(S) where S is total characters compared",
        space_complexity="O(1)",
        test_cases=[
            {"args": [["deploy-api", "deploy-app", "deploy-auth"]], "expected": "deploy-a"},
            {"args": [["git", "node"]], "expected": ""},
            {"args": [[]], "expected": ""},
        ],
    ),
    make_problem(
        pid="str-05",
        title="Minimum Covering Window Substring",
        topic="Strings",
        difficulty="Hard",
        tags=["string", "sliding-window", "frequency"],
        statement="Given strings `source` and `target`, return the shortest contiguous substring of `source` containing every character of `target` (including multiplicities). Return `''` if none exists.",
        constraints=["1 <= len(source), len(target) <= 10^5"],
        examples=[
            {"input": "source = 'ADOBECODEBANC', target = 'ABC'", "output": "'BANC'"},
            {"input": "source = 'a', target = 'aa'", "output": "''"},
        ],
        hints=["Expand the right pointer until all required character counts are satisfied.", "Contract the left pointer greedily while maintaining validity."],
        entry="min_window_substring",
        starter_code="def min_window_substring(source: str, target: str) -> str:\n    pass",
        reference_solution="""from collections import Counter

def min_window_substring(source: str, target: str) -> str:
    if not source or not target or len(target) > len(source):
        return ""
    need = Counter(target)
    window: dict[str, int] = {}
    required = len(need)
    formed = left = 0
    best = (float("inf"), 0, 0)
    for right, ch in enumerate(source):
        window[ch] = window.get(ch, 0) + 1
        if ch in need and window[ch] == need[ch]:
            formed += 1
        while formed == required and left <= right:
            if right - left + 1 < best[0]:
                best = (right - left + 1, left, right + 1)
            out_ch = source[left]
            window[out_ch] -= 1
            if out_ch in need and window[out_ch] < need[out_ch]:
                formed -= 1
            left += 1
    return "" if best[0] == float("inf") else source[best[1]:best[2]]""",
        explanation="Tracking how many distinct required characters meet their target count allows O(1) validity checks inside the sliding window.",
        time_complexity="O(n + m)",
        space_complexity="O(n + m)",
        test_cases=[
            {"args": ["ADOBECODEBANC", "ABC"], "expected": "BANC"},
            {"args": ["a", "aa"], "expected": ""},
            {"args": ["a", "a"], "expected": "a"},
        ],
    ),
    make_problem(
        pid="str-06",
        title="Wildcard Glob Pattern Matcher",
        topic="Strings",
        difficulty="Hard",
        tags=["string", "dynamic-programming", "matching"],
        statement="Implement wildcard matching where `?` matches any single character and `*` matches any sequence of zero or more characters. The entire `text` must match `pattern`.",
        constraints=["0 <= len(text), len(pattern) <= 1000"],
        examples=[
            {"input": "text = 'adceb', pattern = '*a*b'", "output": "True"},
            {"input": "text = 'cb', pattern = '?a'", "output": "False"},
        ],
        hints=["Greedy backtracking on the most recent `*` position handles full matching cleanly.", "Record `star_idx` and `match_idx` whenever you encounter `*`."],
        entry="wildcard_match",
        starter_code="def wildcard_match(text: str, pattern: str) -> bool:\n    pass",
        reference_solution="""def wildcard_match(text: str, pattern: str) -> bool:
    ti = pi = 0
    star_idx = -1
    match_idx = 0
    while ti < len(text):
        if pi < len(pattern) and (pattern[pi] == "?" or pattern[pi] == text[ti]):
            ti += 1
            pi += 1
        elif pi < len(pattern) and pattern[pi] == "*":
            star_idx = pi
            match_idx = ti
            pi += 1
        elif star_idx != -1:
            pi = star_idx + 1
            match_idx += 1
            ti = match_idx
        else:
            return False
    while pi < len(pattern) and pattern[pi] == "*":
        pi += 1
    return pi == len(pattern)""",
        explanation="Recording the latest `*` anchor avoids exponential recursion and guarantees matching with O(1) extra space.",
        time_complexity="O(n * m) worst, O(n + m) typical",
        space_complexity="O(1)",
        test_cases=[
            {"args": ["adceb", "*a*b"], "expected": True},
            {"args": ["cb", "?a"], "expected": False},
            {"args": ["", "***"], "expected": True},
        ],
    ),
    # --- HASHING (6) ---
    make_problem(
        pid="hsh-01",
        title="Anagram Signature Check",
        topic="Hashing",
        difficulty="Easy",
        tags=["hashing", "counter", "string"],
        statement="Return `True` if strings `a` and `b` are exact character anagrams (case-sensitive), else `False`.",
        constraints=["0 <= len(a), len(b) <= 10^5"],
        examples=[
            {"input": "a = 'listen', b = 'silent'", "output": "True"},
            {"input": "a = 'api', b = 'app'", "output": "False"},
        ],
        hints=["Check length equality first.", "Compare `Counter(a)` and `Counter(b)`."],
        entry="are_anagrams",
        starter_code="def are_anagrams(a: str, b: str) -> bool:\n    pass",
        reference_solution="""from collections import Counter

def are_anagrams(a: str, b: str) -> bool:
    if len(a) != len(b):
        return False
    return Counter(a) == Counter(b)""",
        explanation="Comparing character frequency maps confirms identical multisets in linear time.",
        time_complexity="O(n)",
        space_complexity="O(k) distinct characters",
        test_cases=[
            {"args": ["listen", "silent"], "expected": True},
            {"args": ["api", "app"], "expected": False},
        ],
    ),
    make_problem(
        pid="hsh-02",
        title="First Non-Repeating Character Index",
        topic="Hashing",
        difficulty="Easy",
        tags=["hashing", "frequency"],
        statement="Return the index of the first character in string `s` that appears exactly once. Return `-1` if every character repeats or `s` is empty.",
        constraints=["0 <= len(s) <= 10^5"],
        examples=[
            {"input": "s = 'kharizent'", "output": "0"},
            {"input": "s = 'aabb'", "output": "-1"},
        ],
        hints=["Count frequencies in pass one.", "Return the earliest index with count 1 in pass two."],
        entry="first_unique_char",
        starter_code="def first_unique_char(s: str) -> int:\n    pass",
        reference_solution="""from collections import Counter

def first_unique_char(s: str) -> int:
    counts = Counter(s)
    for i, ch in enumerate(s):
        if counts[ch] == 1:
            return i
    return -1""",
        explanation="Two linear passes give O(n) runtime and exact earliest-index guarantees.",
        time_complexity="O(n)",
        space_complexity="O(k)",
        test_cases=[
            {"args": ["kharizent"], "expected": 0},
            {"args": ["aabb"], "expected": -1},
            {"args": ["loveleetcode"], "expected": 2},
        ],
    ),
    make_problem(
        pid="hsh-03",
        title="Top-K Frequent Skill Tags",
        topic="Hashing",
        difficulty="Medium",
        tags=["hashing", "counter", "ranking"],
        statement="Given a list of skill strings `skills` and integer `k`, return the `k` most frequent tags ordered by descending count, breaking ties alphabetically.",
        constraints=["1 <= k <= unique(skills)", "Preserve deterministic alphabetical tie-breaking"],
        examples=[
            {"input": "skills = ['python', 'sql', 'python', 'fastapi', 'sql', 'python'], k = 2", "output": "['python', 'sql']"},
        ],
        hints=["Use `Counter` to aggregate frequencies.", "Sort unique items by `(-count, tag)`."],
        entry="top_k_skill_tags",
        starter_code="def top_k_skill_tags(skills: list[str], k: int) -> list[str]:\n    pass",
        reference_solution="""from collections import Counter

def top_k_skill_tags(skills: list[str], k: int) -> list[str]:
    counts = Counter(skills)
    ordered = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))
    return [tag for tag, _ in ordered[:k]]""",
        explanation="Counting is O(n) and sorting distinct tags with tuple key `(-freq, name)` guarantees deterministic tie-breaking.",
        time_complexity="O(n + u log u)",
        space_complexity="O(u)",
        test_cases=[
            {"args": [["python", "sql", "python", "fastapi", "sql", "python"], 2], "expected": ["python", "sql"]},
            {"args": [["b", "a", "b", "a", "c"], 2], "expected": ["a", "b"]},
        ],
    ),
    make_problem(
        pid="hsh-04",
        title="Subarray Sum Equals Target Count",
        topic="Hashing",
        difficulty="Medium",
        tags=["hashing", "prefix-sum"],
        statement="Given an integer list `nums` (which may contain negative numbers) and integer `k`, count the total number of contiguous subarrays whose sum equals `k`.",
        constraints=["1 <= len(nums) <= 10^5", "Negative integers prevent simple sliding windows"],
        examples=[
            {"input": "nums = [1, 1, 1], k = 2", "output": "2"},
            {"input": "nums = [1, -1, 1, 1, -1], k = 1", "output": "6"},
        ],
        hints=["Track frequency of prefix sums seen so far, initialized with `{0: 1}`.", "At each step add `freq[prefix - k]` to total count."],
        entry="count_subarrays_sum_k",
        starter_code="def count_subarrays_sum_k(nums: list[int], k: int) -> int:\n    pass",
        reference_solution="""def count_subarrays_sum_k(nums: list[int], k: int) -> int:
    freq: dict[int, int] = {0: 1}
    prefix = count = 0
    for val in nums:
        prefix += val
        count += freq.get(prefix - k, 0)
        freq[prefix] = freq.get(prefix, 0) + 1
    return count""",
        explanation="Any previous prefix equal to `current_prefix - k` defines a valid subarray summing to `k`.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [[1, 1, 1], 2], "expected": 2},
            {"args": [[1, 2, 3], 3], "expected": 2},
            {"args": [[1, -1, 0], 0], "expected": 3},
        ],
    ),
    make_problem(
        pid="hsh-05",
        title="Longest Consecutive Integer Streak",
        topic="Hashing",
        difficulty="Hard",
        tags=["hashing", "set"],
        statement="Given an unsorted list of integers, return the length of the longest sequence of consecutive integers (in any original order) in O(n) average time.",
        constraints=["0 <= len(nums) <= 10^5", "Do not sort the list"],
        examples=[
            {"input": "nums = [100, 4, 200, 1, 3, 2]", "output": "4", "explanation": "Consecutive sequence is [1, 2, 3, 4]."},
        ],
        hints=["Put all values in a Python `set`.", "Only start counting a streak at `x` if `x - 1` is NOT in the set."],
        entry="longest_consecutive_streak",
        starter_code="def longest_consecutive_streak(nums: list[int]) -> int:\n    pass",
        reference_solution="""def longest_consecutive_streak(nums: list[int]) -> int:
    num_set = set(nums)
    best = 0
    for x in num_set:
        if x - 1 not in num_set:
            length = 1
            while x + length in num_set:
                length += 1
            best = max(best, length)
    return best""",
        explanation="Each element is visited at most twice because inner loops only run from true streak start points.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [[100, 4, 200, 1, 3, 2]], "expected": 4},
            {"args": [[]], "expected": 0},
            {"args": [[9, 1, 4, 7, 3, -1, 0, 5, 8, -1, 6]], "expected": 7},
        ],
    ),
    make_problem(
        pid="hsh-06",
        title="Exact-K Distinct Element Subarrays",
        topic="Hashing",
        difficulty="Hard",
        tags=["hashing", "sliding-window"],
        statement="Given a list of integers `nums` and positive integer `k`, return the count of contiguous subarrays containing EXACTLY `k` distinct integers.",
        constraints=["1 <= len(nums) <= 10^5", "1 <= k <= len(nums)"],
        examples=[
            {"input": "nums = [1, 2, 1, 2, 3], k = 2", "output": "7"},
        ],
        hints=["Write a helper `at_most(m)` counting subarrays with at most `m` distinct values.", "Return `at_most(k) - at_most(k - 1)`."],
        entry="subarrays_exact_k_distinct",
        starter_code="def subarrays_exact_k_distinct(nums: list[int], k: int) -> int:\n    pass",
        reference_solution="""def subarrays_exact_k_distinct(nums: list[int], k: int) -> int:
    def at_most(limit: int) -> int:
        if limit <= 0:
            return 0
        counts: dict[int, int] = {}
        left = total = 0
        for right, val in enumerate(nums):
            counts[val] = counts.get(val, 0) + 1
            while len(counts) > limit:
                out_v = nums[left]
                counts[out_v] -= 1
                if counts[out_v] == 0:
                    del counts[out_v]
                left += 1
            total += right - left + 1
        return total

    return at_most(k) - at_most(k - 1)""",
        explanation="Subtracting at-most-(k-1) from at-most-k converts an exact-cardinality constraint into two monotone sliding windows.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [[1, 2, 1, 2, 3], 2], "expected": 7},
            {"args": [[1, 2, 1, 3, 4], 3], "expected": 3},
        ],
    ),
    # --- PYTHON FUNDAMENTALS (6) ---
    make_problem(
        pid="py-01",
        title="Safe Nested Dict Getter",
        topic="Python Fundamentals",
        difficulty="Easy",
        tags=["python", "dict", "defensive"],
        statement="Write a function that traverses a nested dictionary using a list of keys `path`, returning `default` if any key is missing or an intermediate value is not a dict.",
        constraints=["Do not mutate `data`", "Handle empty paths cleanly by returning `data`"],
        examples=[
            {"input": "data = {'twin': {'score': 82}}, path = ['twin', 'score'], default = 0", "output": "82"},
            {"input": "data = {'twin': None}, path = ['twin', 'score'], default = 0", "output": "0"},
        ],
        hints=["Loop through `path` while verifying `isinstance(curr, dict)`.", "Check `key in curr` before indexing."],
        entry="deep_get",
        starter_code="def deep_get(data: dict, path: list[str], default=None):\n    pass",
        reference_solution="""def deep_get(data: dict, path: list[str], default=None):
    curr = data
    for key in path:
        if isinstance(curr, dict) and key in curr:
            curr = curr[key]
        else:
            return default
    return curr""",
        explanation="Iterative traversal safely checks mapping membership at every hop without throwing KeyError or TypeError.",
        time_complexity="O(len(path))",
        space_complexity="O(1)",
        test_cases=[
            {"args": [{"twin": {"score": 82}}, ["twin", "score"], 0], "expected": 82},
            {"args": [{"twin": None}, ["twin", "score"], 0], "expected": 0},
            {"args": [{"a": 1}, ["b"], -1], "expected": -1},
        ],
        skill_id="python",
    ),
    make_problem(
        pid="py-02",
        title="Order-Preserving Deduplication",
        topic="Python Fundamentals",
        difficulty="Easy",
        tags=["python", "set", "list"],
        statement="Return a new list containing only the first occurrence of each element in `items`, preserving original insertion order.",
        constraints=["Input elements are hashable", "Do not rely on sorting"],
        examples=[
            {"input": "items = ['sql', 'python', 'sql', 'git', 'python']", "output": "['sql', 'python', 'git']"},
        ],
        hints=["`dict.fromkeys(items)` preserves order in Python 3.7+."],
        entry="dedupe_preserve_order",
        starter_code="def dedupe_preserve_order(items: list):\n    pass",
        reference_solution="""def dedupe_preserve_order(items: list) -> list:
    return list(dict.fromkeys(items))""",
        explanation="Python dictionaries preserve insertion order, making `list(dict.fromkeys(items))` concise and linear time.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [["sql", "python", "sql", "git", "python"]], "expected": ["sql", "python", "git"]},
            {"args": [[3, 1, 2, 1, 3]], "expected": [3, 1, 2]},
        ],
        skill_id="python",
    ),
    make_problem(
        pid="py-03",
        title="Batch Chunk Generator Output",
        topic="Python Fundamentals",
        difficulty="Medium",
        tags=["python", "slicing", "generators"],
        statement="Split a list `items` into consecutive non-overlapping chunks of length `size` (the last chunk may be shorter). Raise `ValueError` if `size <= 0`.",
        constraints=["1 <= size <= 10^5", "Preserve original ordering"],
        examples=[
            {"input": "items = [1, 2, 3, 4, 5], size = 2", "output": "[[1, 2], [3, 4], [5]]"},
        ],
        hints=["Step through indices with `range(0, len(items), size)`.", "Slice `items[i:i + size]` for each batch."],
        entry="chunk_items",
        starter_code="def chunk_items(items: list, size: int) -> list[list]:\n    pass",
        reference_solution="""def chunk_items(items: list, size: int) -> list[list]:
    if size <= 0:
        raise ValueError("Chunk size must be positive.")
    return [items[i : i + size] for i in range(0, len(items), size)]""",
        explanation="Stepping with `range(0, n, size)` cleanly slices constant-size batches without index overflow.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [[1, 2, 3, 4, 5], 2], "expected": [[1, 2], [3, 4], [5]]},
            {"args": [[], 3], "expected": []},
        ],
        skill_id="python",
    ),
    make_problem(
        pid="py-04",
        title="Flatten Arbitrary Nested Lists",
        topic="Python Fundamentals",
        difficulty="Medium",
        tags=["python", "recursion", "typing"],
        statement="Flatten a nested structure containing integers and arbitrarily nested lists into a single flat list of integers in left-to-right order.",
        constraints=["Handle empty sublists like `[[]]` cleanly", "Do not mutate input"],
        examples=[
            {"input": "nested = [1, [2, [3, 4], []], 5]", "output": "[1, 2, 3, 4, 5]"},
        ],
        hints=["Use an explicit stack to avoid hitting recursion depth limits.", "Push list elements in reversed order onto the stack."],
        entry="flatten_nested_ints",
        starter_code="def flatten_nested_ints(nested: list) -> list[int]:\n    pass",
        reference_solution="""def flatten_nested_ints(nested: list) -> list[int]:
    out: list[int] = []
    stack: list = list(reversed(nested))
    while stack:
        item = stack.pop()
        if isinstance(item, list):
            stack.extend(reversed(item))
        else:
            out.append(item)
    return out""",
        explanation="An iterative stack mimics DFS traversal safely even on deeply nested lists.",
        time_complexity="O(N) total elements",
        space_complexity="O(N)",
        test_cases=[
            {"args": [[1, [2, [3, 4], []], 5]], "expected": [1, 2, 3, 4, 5]},
            {"args": [[[], [[]]]], "expected": []},
        ],
        skill_id="python",
    ),
    make_problem(
        pid="py-05",
        title="Group Records by Key Extractor",
        topic="Python Fundamentals",
        difficulty="Hard",
        tags=["python", "aggregation", "dict"],
        statement="Given a list of dicts `records`, group them by `key_field` and compute the average of numeric `value_field` rounded to 2 decimal places per group (skipping missing/None values).",
        constraints=["Return `{}` if no valid numeric entries exist", "Preserve rounded float outputs"],
        examples=[
            {"input": "records = [{'team': 'A', 'score': 80}, {'team': 'A', 'score': 90}, {'team': 'B', 'score': None}], key_field='team', value_field='score'", "output": "{'A': 85.0}"},
        ],
        hints=["Accumulate `(total, count)` per group key in a dict.", "Skip any record missing `key_field` or with non-numeric `value_field`."],
        entry="group_mean_by_key",
        starter_code="def group_mean_by_key(records: list[dict], key_field: str, value_field: str) -> dict[str, float]:\n    pass",
        reference_solution="""def group_mean_by_key(records: list[dict], key_field: str, value_field: str) -> dict[str, float]:
    buckets: dict[str, list[float]] = {}
    for rec in records:
        if key_field not in rec or value_field not in rec:
            continue
        val = rec[value_field]
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            continue
        grp = str(rec[key_field])
        buckets.setdefault(grp, []).append(float(val))
    return {k: round(sum(vals) / len(vals), 2) for k, vals in buckets.items() if vals}""",
        explanation="Filtering booleans (subclass of int in Python!) and None prevents silent data corruption during aggregation.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {
                "args": [[{"team": "A", "score": 80}, {"team": "A", "score": 90}, {"team": "B", "score": None}], "team", "score"],
                "expected": {"A": 85.0},
            },
            {
                "args": [[{"team": "X", "score": True}, {"team": "X", "score": 50}], "team", "score"],
                "expected": {"X": 50.0},
            },
        ],
        skill_id="python",
    ),
    make_problem(
        pid="py-06",
        title="TTL-Aware LRU Cache Operations",
        topic="Python Fundamentals",
        difficulty="Hard",
        tags=["python", "ordereddict", "cache", "design"],
        statement="Simulate a fixed-capacity LRU cache over a sequence of operations `[['put', key, val], ['get', key]]`. Return a list of all `'get'` results (`-1` on cache miss).",
        constraints=["capacity >= 1", "Updating an existing key refreshes its recency"],
        examples=[
            {"input": "capacity = 2, ops = [['put', 1, 10], ['put', 2, 20], ['get', 1], ['put', 3, 30], ['get', 2]]", "output": "[10, -1]"},
        ],
        hints=["Use `collections.OrderedDict` with `move_to_end` and `popitem(last=False)`."],
        entry="run_lru_cache",
        starter_code="def run_lru_cache(capacity: int, ops: list[list]) -> list[int]:\n    pass",
        reference_solution="""from collections import OrderedDict

def run_lru_cache(capacity: int, ops: list[list]) -> list[int]:
    cache: OrderedDict[int, int] = OrderedDict()
    results: list[int] = []
    for op in ops:
        if op[0] == "get":
            key = op[1]
            if key in cache:
                cache.move_to_end(key)
                results.append(cache[key])
            else:
                results.append(-1)
        elif op[0] == "put":
            key, val = op[1], op[2]
            if key in cache:
                cache.move_to_end(key)
            cache[key] = val
            if len(cache) > capacity:
                cache.popitem(last=False)
    return results""",
        explanation="`OrderedDict` provides O(1) recency promotion and least-recently-used eviction directly in the Python standard library.",
        time_complexity="O(1) per operation",
        space_complexity="O(capacity)",
        test_cases=[
            {
                "args": [2, [["put", 1, 10], ["put", 2, 20], ["get", 1], ["put", 3, 30], ["get", 2]]],
                "expected": [10, -1],
            },
        ],
        skill_id="python",
    ),
]
