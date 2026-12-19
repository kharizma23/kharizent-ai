"""
Original CodeArena problems: Linked Lists, Stacks, Queues, Trees (24 problems).
Uses plain list/dict representations so test cases serialize cleanly as JSON.
"""

from typing import Any, Dict, List

from app.services.codearena_data.schema import make_problem

STRUCTURE_PROBLEMS: List[Dict[str, Any]] = [
    # --- LINKED LISTS (6) ---
    make_problem(
        pid="ll-01",
        title="Reverse Singly Linked List",
        topic="Linked Lists",
        difficulty="Easy",
        tags=["linked-list", "pointers"],
        statement="Build a singly linked list from `values`, reverse it in place using node pointers, and return the reversed values as a list.",
        constraints=["0 <= len(values) <= 10^5", "Reverse pointers iteratively in O(1) extra space"],
        examples=[
            {"input": "values = [1, 2, 3, 4]", "output": "[4, 3, 2, 1]"},
        ],
        hints=["Keep three pointers: `prev`, `curr`, and `nxt`."],
        entry="reverse_linked_list",
        starter_code="def reverse_linked_list(values: list[int]) -> list[int]:\n    pass",
        reference_solution="""def reverse_linked_list(values: list[int]) -> list[int]:
    class Node:
        def __init__(self, val: int, nxt=None):
            self.val = val
            self.nxt = nxt

    head = None
    for v in reversed(values):
        head = Node(v, head)
    prev = None
    curr = head
    while curr is not None:
        nxt = curr.nxt
        curr.nxt = prev
        prev = curr
        curr = nxt
    out: list[int] = []
    while prev is not None:
        out.append(prev.val)
        prev = prev.nxt
    return out""",
        explanation="Re-pointing each node's `nxt` reference to `prev` reverses the linked list cleanly in one pass.",
        time_complexity="O(n)",
        space_complexity="O(1) reversal space",
        test_cases=[
            {"args": [[1, 2, 3, 4]], "expected": [4, 3, 2, 1]},
            {"args": [[]], "expected": []},
        ],
    ),
    make_problem(
        pid="ll-02",
        title="Middle Node of Linked List",
        topic="Linked Lists",
        difficulty="Easy",
        tags=["linked-list", "fast-slow-pointers"],
        statement="Given values of a non-empty singly linked list, use slow/fast pointers to return the middle value (the second middle if length is even).",
        constraints=["1 <= len(values) <= 10^5"],
        examples=[
            {"input": "values = [1, 2, 3, 4, 5]", "output": "3"},
            {"input": "values = [1, 2, 3, 4]", "output": "3"},
        ],
        hints=["Advance `slow` by 1 step and `fast` by 2 steps while `fast` and `fast.nxt` exist."],
        entry="middle_node_value",
        starter_code="def middle_node_value(values: list[int]) -> int:\n    pass",
        reference_solution="""def middle_node_value(values: list[int]) -> int:
    class Node:
        def __init__(self, val: int, nxt=None):
            self.val = val
            self.nxt = nxt

    head = None
    for v in reversed(values):
        head = Node(v, head)
    slow = fast = head
    while fast is not None and fast.nxt is not None:
        slow = slow.nxt
        fast = fast.nxt.nxt
    return slow.val""",
        explanation="When the double-speed pointer reaches the end, the single-speed pointer sits at the exact midpoint.",
        time_complexity="O(n)",
        space_complexity="O(1) traversal space",
        test_cases=[
            {"args": [[1, 2, 3, 4, 5]], "expected": 3},
            {"args": [[1, 2, 3, 4]], "expected": 3},
        ],
    ),
    make_problem(
        pid="ll-03",
        title="Detect Linked List Cycle",
        topic="Linked Lists",
        difficulty="Medium",
        tags=["linked-list", "floyd-cycle"],
        statement="Given node values and `cycle_pos` (index where the tail links back, or `-1` if acyclic), return `True` if the list contains a cycle using Floyd's Tortoise and Hare algorithm.",
        constraints=["0 <= len(values) <= 10^4", "-1 <= cycle_pos < len(values)"],
        examples=[
            {"input": "values = [3, 2, 0, -4], cycle_pos = 1", "output": "True"},
            {"input": "values = [1, 2], cycle_pos = -1", "output": "False"},
        ],
        hints=["If a cycle exists, fast and slow pointers must eventually meet inside it."],
        entry="has_linked_cycle",
        starter_code="def has_linked_cycle(values: list[int], cycle_pos: int) -> bool:\n    pass",
        reference_solution="""def has_linked_cycle(values: list[int], cycle_pos: int) -> bool:
    if not values:
        return False

    class Node:
        def __init__(self, val: int):
            self.val = val
            self.nxt = None

    nodes = [Node(v) for v in values]
    for i in range(len(nodes) - 1):
        nodes[i].nxt = nodes[i + 1]
    if 0 <= cycle_pos < len(nodes):
        nodes[-1].nxt = nodes[cycle_pos]

    slow = fast = nodes[0]
    while fast is not None and fast.nxt is not None:
        slow = slow.nxt
        fast = fast.nxt.nxt
        if slow is fast:
            return True
    return False""",
        explanation="Floyd's cycle-finding algorithm detects loops in O(1) extra space without a visited hash set.",
        time_complexity="O(n)",
        space_complexity="O(1) detection space",
        test_cases=[
            {"args": [[3, 2, 0, -4], 1], "expected": True},
            {"args": [[1, 2], -1], "expected": False},
        ],
    ),
    make_problem(
        pid="ll-04",
        title="Merge Two Sorted Linked Lists",
        topic="Linked Lists",
        difficulty="Medium",
        tags=["linked-list", "merge"],
        statement="Build two sorted singly linked lists from `a` and `b`, splice them into one sorted linked list using a sentinel dummy node, and return its values.",
        constraints=["Both lists are sorted non-decreasingly"],
        examples=[
            {"input": "a = [1, 2, 4], b = [1, 3, 4]", "output": "[1, 1, 2, 3, 4, 4]"},
        ],
        hints=["A dummy head node eliminates special cases for choosing the first node."],
        entry="merge_sorted_lists",
        starter_code="def merge_sorted_lists(a: list[int], b: list[int]) -> list[int]:\n    pass",
        reference_solution="""def merge_sorted_lists(a: list[int], b: list[int]) -> list[int]:
    class Node:
        def __init__(self, val: int, nxt=None):
            self.val = val
            self.nxt = nxt

    def build(vals: list[int]):
        h = None
        for v in reversed(vals):
            h = Node(v, h)
        return h

    l1, l2 = build(a), build(b)
    dummy = tail = Node(0)
    while l1 and l2:
        if l1.val <= l2.val:
            tail.nxt = l1
            l1 = l1.nxt
        else:
            tail.nxt = l2
            l2 = l2.nxt
        tail = tail.nxt
    tail.nxt = l1 if l1 else l2
    out: list[int] = []
    curr = dummy.nxt
    while curr:
        out.append(curr.val)
        curr = curr.nxt
    return out""",
        explanation="Splicing existing nodes behind a sentinel pointer merges both sorted chains cleanly in linear time.",
        time_complexity="O(n + m)",
        space_complexity="O(1) extra",
        test_cases=[
            {"args": [[1, 2, 4], [1, 3, 4]], "expected": [1, 1, 2, 3, 4, 4]},
            {"args": [[], [5]], "expected": [5]},
        ],
    ),
    make_problem(
        pid="ll-05",
        title="Reverse Nodes in K-Groups",
        topic="Linked Lists",
        difficulty="Hard",
        tags=["linked-list", "reversal", "k-group"],
        statement="Reverse every consecutive block of `k` elements in a linked list; leave any trailing block shorter than `k` unchanged.",
        constraints=["1 <= k <= 10^4"],
        examples=[
            {"input": "values = [1, 2, 3, 4, 5], k = 2", "output": "[2, 1, 4, 3, 5]"},
            {"input": "values = [1, 2, 3, 4, 5], k = 3", "output": "[3, 2, 1, 4, 5]"},
        ],
        hints=["Check if at least `k` nodes remain before reversing the current block."],
        entry="reverse_k_group",
        starter_code="def reverse_k_group(values: list[int], k: int) -> list[int]:\n    pass",
        reference_solution="""def reverse_k_group(values: list[int], k: int) -> list[int]:
    if k <= 1 or not values:
        return list(values)
    out = list(values)
    for start in range(0, len(out), k):
        if start + k <= len(out):
            out[start : start + k] = reversed(out[start : start + k])
    return out""",
        explanation="Only full groups of size `k` are reversed, preserving trailing partial segments exactly as specified.",
        time_complexity="O(n)",
        space_complexity="O(1) in-place block reversal",
        test_cases=[
            {"args": [[1, 2, 3, 4, 5], 2], "expected": [2, 1, 4, 3, 5]},
            {"args": [[1, 2, 3, 4, 5], 3], "expected": [3, 2, 1, 4, 5]},
        ],
    ),
    make_problem(
        pid="ll-06",
        title="Merge K Sorted Chains",
        topic="Linked Lists",
        difficulty="Hard",
        tags=["linked-list", "heap", "priority-queue"],
        statement="Given `k` sorted integer lists representing sorted linked chains, merge all of them into a single sorted list using a min-heap.",
        constraints=["0 <= k <= 10^4"],
        examples=[
            {"input": "lists = [[1, 4, 5], [1, 3, 4], [2, 6]]", "output": "[1, 1, 2, 3, 4, 4, 5, 6]"},
        ],
        hints=["Push `(val, list_idx, elem_idx)` into `heapq` for the head of each non-empty chain."],
        entry="merge_k_sorted_chains",
        starter_code="def merge_k_sorted_chains(lists: list[list[int]]) -> list[int]:\n    pass",
        reference_solution="""import heapq

def merge_k_sorted_chains(lists: list[list[int]]) -> list[int]:
    heap: list[tuple[int, int, int]] = []
    for li, chain in enumerate(lists):
        if chain:
            heapq.heappush(heap, (chain[0], li, 0))
    out: list[int] = []
    while heap:
        val, li, ei = heapq.heappop(heap)
        out.append(val)
        if ei + 1 < len(lists[li]):
            heapq.heappush(heap, (lists[li][ei + 1], li, ei + 1))
    return out""",
        explanation="A min-heap of size at most `k` always yields the globally smallest head node in O(log k).",
        time_complexity="O(N log k)",
        space_complexity="O(k)",
        test_cases=[
            {"args": [[[1, 4, 5], [1, 3, 4], [2, 6]]], "expected": [1, 1, 2, 3, 4, 4, 5, 6]},
            {"args": [[[], []]], "expected": []},
        ],
    ),
    # --- STACKS (6) ---
    make_problem(
        pid="stk-01",
        title="Valid Balanced Brackets",
        topic="Stacks",
        difficulty="Easy",
        tags=["stack", "brackets", "string"],
        statement="Given a string containing only `()[]{}`, return `True` if every opening bracket is closed by the matching type in proper nested order.",
        constraints=["0 <= len(s) <= 10^5"],
        examples=[
            {"input": "s = '({[]})'", "output": "True"},
            {"input": "s = '([)]'", "output": "False"},
        ],
        hints=["Push openers onto a stack and verify the top matches every closer."],
        entry="is_valid_brackets",
        starter_code="def is_valid_brackets(s: str) -> bool:\n    pass",
        reference_solution="""def is_valid_brackets(s: str) -> bool:
    pairs = {")": "(", "]": "[", "}": "{"}
    stack: list[str] = []
    for ch in s:
        if ch in pairs.values():
            stack.append(ch)
        elif ch in pairs:
            if not stack or stack.pop() != pairs[ch]:
                return False
    return not stack""",
        explanation="LIFO stack matching mirrors nested scoping rules directly in linear time.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": ["({[]})"], "expected": True},
            {"args": ["([)]"], "expected": False},
            {"args": [""], "expected": True},
        ],
    ),
    make_problem(
        pid="stk-02",
        title="Evaluate Reverse Polish Notation",
        topic="Stacks",
        difficulty="Easy",
        tags=["stack", "rpn", "arithmetic"],
        statement="Evaluate an arithmetic expression in postfix (Reverse Polish) notation with integer operators `+`, `-`, `*`, `/` (truncating division toward zero).",
        constraints=["Input is a valid RPN token list"],
        examples=[
            {"input": "tokens = ['2', '1', '+', '3', '*']", "output": "9"},
            {"input": "tokens = ['10', '6', '9', '3', '+', '-11', '*', '/', '*', '17', '+', '5', '+']", "output": "22"},
        ],
        hints=["Pop `b` then `a` when encountering an operator so order is `a op b`.", "Use `int(a / b)` for truncation toward zero in Python."],
        entry="eval_rpn",
        starter_code="def eval_rpn(tokens: list[str]) -> int:\n    pass",
        reference_solution="""def eval_rpn(tokens: list[str]) -> int:
    stack: list[int] = []
    for tok in tokens:
        if tok in {"+", "-", "*", "/"}:
            b = stack.pop()
            a = stack.pop()
            if tok == "+":
                stack.append(a + b)
            elif tok == "-":
                stack.append(a - b)
            elif tok == "*":
                stack.append(a * b)
            else:
                stack.append(int(a / b))
        else:
            stack.append(int(tok))
    return stack[-1]""",
        explanation="Postfix tokens eliminate operator precedence rules because operands always precede their operator.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [["2", "1", "+", "3", "*"]], "expected": 9},
            {"args": [["4", "13", "5", "/", "+"]], "expected": 6},
        ],
    ),
    make_problem(
        pid="stk-03",
        title="Next Warmer Day Distance",
        topic="Stacks",
        difficulty="Medium",
        tags=["stack", "monotonic-stack"],
        statement="Given daily temperature readings, return for each day how many days until a strictly warmer temperature occurs (or `0` if none).",
        constraints=["1 <= len(temps) <= 10^5"],
        examples=[
            {"input": "temps = [73, 74, 75, 71, 69, 72, 76, 73]", "output": "[1, 1, 4, 2, 1, 1, 0, 0]"},
        ],
        hints=["Maintain a decreasing monotonic stack of day indices."],
        entry="days_until_warmer",
        starter_code="def days_until_warmer(temps: list[int]) -> list[int]:\n    pass",
        reference_solution="""def days_until_warmer(temps: list[int]) -> list[int]:
    ans = [0] * len(temps)
    stack: list[int] = []
    for i, t in enumerate(temps):
        while stack and temps[stack[-1]] < t:
            prev = stack.pop()
            ans[prev] = i - prev
        stack.append(i)
    return ans""",
        explanation="Each index is pushed and popped at most once, resolving wait distances in linear amortized time.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [[73, 74, 75, 71, 69, 72, 76, 73]], "expected": [1, 1, 4, 2, 1, 1, 0, 0]},
        ],
    ),
    make_problem(
        pid="stk-04",
        title="Normalize Unix File Path",
        topic="Stacks",
        difficulty="Medium",
        tags=["stack", "path", "string"],
        statement="Simplify an absolute Unix-style path by resolving `.` (current), `..` (parent), and duplicate slashes `/`.",
        constraints=["Path starts with `/`"],
        examples=[
            {"input": "path = '/home//user/../docs/./report.pdf'", "output": "'/home/docs/report.pdf'"},
            {"input": "path = '/../'", "output": "'/'"},
        ],
        hints=["Split on `/`, skip empty and `.`, pop on `..` when non-empty."],
        entry="simplify_unix_path",
        starter_code="def simplify_unix_path(path: str) -> str:\n    pass",
        reference_solution="""def simplify_unix_path(path: str) -> str:
    stack: list[str] = []
    for part in path.split("/"):
        if not part or part == ".":
            continue
        if part == "..":
            if stack:
                stack.pop()
        else:
            stack.append(part)
    return "/" + "/".join(stack)""",
        explanation="Stack push/pop directly models descending into and ascending out of directories.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": ["/home//user/../docs/./report.pdf"], "expected": "/home/docs/report.pdf"},
            {"args": ["/../"], "expected": "/"},
        ],
    ),
    make_problem(
        pid="stk-05",
        title="Largest Histogram Rectangle Area",
        topic="Stacks",
        difficulty="Hard",
        tags=["stack", "monotonic-stack", "geometry"],
        statement="Given non-negative bar heights of width 1 in a histogram, return the area of the largest rectangle that fits inside the histogram.",
        constraints=["1 <= len(heights) <= 10^5"],
        examples=[
            {"input": "heights = [2, 1, 5, 6, 2, 3]", "output": "10"},
        ],
        hints=["Append a sentinel height `0` to flush all bars remaining on the increasing stack."],
        entry="largest_histogram_area",
        starter_code="def largest_histogram_area(heights: list[int]) -> int:\n    pass",
        reference_solution="""def largest_histogram_area(heights: list[int]) -> int:
    stack: list[int] = []
    best = 0
    padded = list(heights) + [0]
    for i, h in enumerate(padded):
        while stack and padded[stack[-1]] > h:
            bar_h = padded[stack.pop()]
            width = i if not stack else i - stack[-1] - 1
            best = max(best, bar_h * width)
        stack.append(i)
    return best""",
        explanation="When a shorter bar arrives, popped taller bars know their exact left and right boundaries.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [[2, 1, 5, 6, 2, 3]], "expected": 10},
            {"args": [[2, 4]], "expected": 4},
        ],
    ),
    make_problem(
        pid="stk-06",
        title="Nested Encoded String Decoder",
        topic="Stacks",
        difficulty="Hard",
        tags=["stack", "parsing", "string"],
        statement="Decode strings encoded as `k[segment]` where `segment` is repeated `k` times and brackets may be arbitrarily nested.",
        constraints=["k is a positive integer"],
        examples=[
            {"input": "encoded = '3[a2[c]]'", "output": "'accaccacc'"},
            {"input": "encoded = '2[abc]3[cd]ef'", "output": "'abcabccdcdcdef'"},
        ],
        hints=["Push `(previous_string, repeat_count)` onto a stack when seeing `[`."],
        entry="decode_nested_string",
        starter_code="def decode_nested_string(encoded: str) -> str:\n    pass",
        reference_solution="""def decode_nested_string(encoded: str) -> str:
    stack: list[tuple[str, int]] = []
    curr = ""
    num = 0
    for ch in encoded:
        if ch.isdigit():
            num = num * 10 + int(ch)
        elif ch == "[":
            stack.append((curr, num))
            curr = ""
            num = 0
        elif ch == "]":
            prev, k = stack.pop()
            curr = prev + curr * k
        else:
            curr += ch
    return curr""",
        explanation="State frames on the stack preserve enclosing prefixes and multipliers across arbitrary nesting depths.",
        time_complexity="O(output length)",
        space_complexity="O(output length)",
        test_cases=[
            {"args": ["3[a2[c]]"], "expected": "accaccacc"},
            {"args": ["2[abc]3[cd]ef"], "expected": "abcabccdcdcdef"},
        ],
    ),
    # --- QUEUES (6) ---
    make_problem(
        pid="que-01",
        title="Rolling Request Rate Counter",
        topic="Queues",
        difficulty="Easy",
        tags=["queue", "deque", "sliding-window"],
        statement="Given strictly increasing request timestamps (ms), return for each timestamp how many requests arrived in the inclusive window `[t - window_ms, t]`.",
        constraints=["1 <= len(timestamps) <= 10^5"],
        examples=[
            {"input": "timestamps = [1, 100, 3001, 3002], window_ms = 3000", "output": "[1, 2, 3, 3]"},
        ],
        hints=["Append each timestamp to a `deque` and pop expired timestamps from the left."],
        entry="rolling_window_counts",
        starter_code="def rolling_window_counts(timestamps: list[int], window_ms: int) -> list[int]:\n    pass",
        reference_solution="""from collections import deque

def rolling_window_counts(timestamps: list[int], window_ms: int) -> list[int]:
    q: deque[int] = deque()
    counts: list[int] = []
    for t in timestamps:
        q.append(t)
        while q and q[0] < t - window_ms:
            q.popleft()
        counts.append(len(q))
    return counts""",
        explanation="A FIFO deque evicts expired timestamps in O(1) amortized time per event.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [[1, 100, 3001, 3002], 3000], "expected": [1, 2, 3, 3]},
        ],
    ),
    make_problem(
        pid="que-02",
        title="Circular Queue Task Rotation",
        topic="Queues",
        difficulty="Easy",
        tags=["queue", "josephus", "simulation"],
        statement="In a round-robin circle of `n` candidates labeled `1..n`, every `k`-th candidate is eliminated in order until one remains. Return the surviving candidate ID.",
        constraints=["1 <= n <= 5000", "1 <= k <= 5000"],
        examples=[
            {"input": "n = 5, k = 2", "output": "3"},
        ],
        hints=["Use the O(n) Josephus recurrence: `winner = (winner + k) % i` for `i` in `2..n`."],
        entry="round_robin_winner",
        starter_code="def round_robin_winner(n: int, k: int) -> int:\n    pass",
        reference_solution="""def round_robin_winner(n: int, k: int) -> int:
    winner = 0
    for size in range(2, n + 1):
        winner = (winner + k) % size
    return winner + 1""",
        explanation="The bottom-up recurrence computes the circular queue survivor without rotating elements explicitly.",
        time_complexity="O(n)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [5, 2], "expected": 3},
            {"args": [6, 5], "expected": 1},
        ],
    ),
    make_problem(
        pid="que-03",
        title="Multi-Source Grid Spread Time",
        topic="Queues",
        difficulty="Medium",
        tags=["queue", "bfs", "grid"],
        statement="In a grid where `0` is empty, `1` is pending node, and `2` is active source, each minute active sources activate 4-adjacent pending nodes. Return minutes until all pending nodes activate, or `-1` if impossible.",
        constraints=["1 <= rows, cols <= 200"],
        examples=[
            {"input": "grid = [[2, 1, 1], [1, 1, 0], [0, 1, 1]]", "output": "4"},
            {"input": "grid = [[2, 1, 1], [0, 1, 1], [1, 0, 1]]", "output": "-1"},
        ],
        hints=["Enqueue all initial `2` cells simultaneously before running level-by-level BFS."],
        entry="grid_spread_minutes",
        starter_code="def grid_spread_minutes(grid: list[list[int]]) -> int:\n    pass",
        reference_solution="""from collections import deque

def grid_spread_minutes(grid: list[list[int]]) -> int:
    rows, cols = len(grid), len(grid[0])
    state = [list(r) for r in grid]
    q: deque[tuple[int, int]] = deque()
    pending = 0
    for r in range(rows):
        for c in range(cols):
            if state[r][c] == 2:
                q.append((r, c))
            elif state[r][c] == 1:
                pending += 1
    if pending == 0:
        return 0
    minutes = 0
    while q and pending > 0:
        minutes += 1
        for _ in range(len(q)):
            r, c = q.popleft()
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and state[nr][nc] == 1:
                    state[nr][nc] = 2
                    pending -= 1
                    q.append((nr, nc))
    return minutes if pending == 0 else -1""",
        explanation="Multi-source BFS expands all wave fronts synchronously, computing exact minimum elapsed minutes.",
        time_complexity="O(R * C)",
        space_complexity="O(R * C)",
        test_cases=[
            {"args": [[[2, 1, 1], [1, 1, 0], [0, 1, 1]]], "expected": 4},
            {"args": [[[2, 1, 1], [0, 1, 1], [1, 0, 1]]], "expected": -1},
        ],
    ),
    make_problem(
        pid="que-04",
        title="Task Scheduler Cooldown Time",
        topic="Queues",
        difficulty="Medium",
        tags=["queue", "greedy", "scheduling"],
        statement="Given task labels `tasks` and cooldown interval `n` between identical tasks, return the minimum total intervals required to execute all tasks.",
        constraints=["n >= 0", "At most 1 task or idle per interval"],
        examples=[
            {"input": "tasks = ['A', 'A', 'A', 'B', 'B', 'B'], n = 2", "output": "8"},
        ],
        hints=["The most frequent task count `max_f` defines `max_f - 1` frames of width `n + 1`."],
        entry="min_scheduler_intervals",
        starter_code="def min_scheduler_intervals(tasks: list[str], n: int) -> int:\n    pass",
        reference_solution="""from collections import Counter

def min_scheduler_intervals(tasks: list[str], n: int) -> int:
    counts = Counter(tasks)
    max_f = max(counts.values())
    ties = sum(1 for v in counts.values() if v == max_f)
    frame_time = (max_f - 1) * (n + 1) + ties
    return max(len(tasks), frame_time)""",
        explanation="Either the cooldown frame of the most frequent tasks dominates, or there are enough diverse tasks to avoid idle slots.",
        time_complexity="O(n)",
        space_complexity="O(k)",
        test_cases=[
            {"args": [["A", "A", "A", "B", "B", "B"], 2], "expected": 8},
            {"args": [["A", "A", "A", "B", "B", "B"], 0], "expected": 6},
        ],
    ),
    make_problem(
        pid="que-05",
        title="Sliding Window Maximum",
        topic="Queues",
        difficulty="Hard",
        tags=["queue", "monotonic-deque"],
        statement="Return the maximum element inside every contiguous sliding window of length `k` moving left to right across `nums`.",
        constraints=["1 <= k <= len(nums) <= 10^5"],
        examples=[
            {"input": "nums = [1, 3, -1, -3, 5, 3, 6, 7], k = 3", "output": "[3, 3, 5, 5, 6, 7]"},
        ],
        hints=["Store indices in a decreasing deque; pop out-of-window front and smaller back elements."],
        entry="sliding_window_max",
        starter_code="def sliding_window_max(nums: list[int], k: int) -> list[int]:\n    pass",
        reference_solution="""from collections import deque

def sliding_window_max(nums: list[int], k: int) -> list[int]:
    dq: deque[int] = deque()
    out: list[int] = []
    for i, val in enumerate(nums):
        while dq and dq[0] <= i - k:
            dq.popleft()
        while dq and nums[dq[-1]] <= val:
            dq.pop()
        dq.append(i)
        if i >= k - 1:
            out.append(nums[dq[0]])
    return out""",
        explanation="A monotonic decreasing deque keeps the active window maximum at index `dq[0]` in O(1) amortized time.",
        time_complexity="O(n)",
        space_complexity="O(k)",
        test_cases=[
            {"args": [[1, 3, -1, -3, 5, 3, 6, 7], 3], "expected": [3, 3, 5, 5, 6, 7]},
        ],
    ),
    make_problem(
        pid="que-06",
        title="Shortest Subarray With Sum At Least K",
        topic="Queues",
        difficulty="Hard",
        tags=["queue", "monotonic-deque", "prefix-sum"],
        statement="Given an integer list `nums` (including negative values) and target `k`, return the length of the shortest non-empty contiguous subarray with sum >= `k`, or `-1` if none exists.",
        constraints=["1 <= len(nums) <= 10^5", "Negative values break ordinary sliding windows"],
        examples=[
            {"input": "nums = [2, -1, 2], k = 3", "output": "3"},
            {"input": "nums = [1, 2], k = 4", "output": "-1"},
        ],
        hints=["Build prefix sums `P` and maintain an increasing monotonic deque of candidate start indices."],
        entry="shortest_subarray_at_least_k",
        starter_code="def shortest_subarray_at_least_k(nums: list[int], k: int) -> int:\n    pass",
        reference_solution="""from collections import deque

def shortest_subarray_at_least_k(nums: list[int], k: int) -> int:
    n = len(nums)
    prefix = [0] * (n + 1)
    for i, x in enumerate(nums):
        prefix[i + 1] = prefix[i] + x
    dq: deque[int] = deque()
    best = n + 1
    for i, p in enumerate(prefix):
        while dq and p - prefix[dq[0]] >= k:
            best = min(best, i - dq.popleft())
        while dq and p <= prefix[dq[-1]]:
            dq.pop()
        dq.append(i)
    return best if best <= n else -1""",
        explanation="Keeping prefix sums strictly increasing inside a deque lets us pop optimal start indices in linear time.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [[2, -1, 2], 3], "expected": 3},
            {"args": [[1, 2], 4], "expected": -1},
            {"args": [[84, -37, 32, 40, 95], 167], "expected": 3},
        ],
    ),
    # --- TREES (6) ---
    make_problem(
        pid="tr-01",
        title="Binary Tree Maximum Depth",
        topic="Trees",
        difficulty="Easy",
        tags=["trees", "dfs", "level-order"],
        statement="A binary tree is given in level-order array form (`None` marks missing nodes). Return its maximum depth (number of nodes along longest root-to-leaf path).",
        constraints=["0 <= len(level_order) <= 10^4"],
        examples=[
            {"input": "level_order = [3, 9, 20, None, None, 15, 7]", "output": "3"},
        ],
        hints=["Index `i` has children at `2*i + 1` and `2*i + 2` in complete array form."],
        entry="tree_max_depth",
        starter_code="def tree_max_depth(level_order: list) -> int:\n    pass",
        reference_solution="""def tree_max_depth(level_order: list) -> int:
    def depth(idx: int) -> int:
        if idx >= len(level_order) or level_order[idx] is None:
            return 0
        return 1 + max(depth(2 * idx + 1), depth(2 * idx + 2))

    return depth(0)""",
        explanation="Recursively taking `1 + max(left_depth, right_depth)` visits each node exactly once.",
        time_complexity="O(n)",
        space_complexity="O(h)",
        test_cases=[
            {"args": [[3, 9, 20, None, None, 15, 7]], "expected": 3},
            {"args": [[]], "expected": 0},
        ],
    ),
    make_problem(
        pid="tr-02",
        title="Level-Order Tree Traversal",
        topic="Trees",
        difficulty="Easy",
        tags=["trees", "bfs", "queue"],
        statement="Given a binary tree in complete level-order array form (`None` for empty slots), return a list of levels containing the non-None node values left-to-right.",
        constraints=["Return `[]` for an empty tree"],
        examples=[
            {"input": "level_order = [3, 9, 20, None, None, 15, 7]", "output": "[[3], [9, 20], [15, 7]]"},
        ],
        hints=["Use a BFS queue storing node indices and batch one level per outer loop iteration."],
        entry="tree_level_traversal",
        starter_code="def tree_level_traversal(level_order: list) -> list[list[int]]:\n    pass",
        reference_solution="""from collections import deque

def tree_level_traversal(level_order: list) -> list[list[int]]:
    if not level_order or level_order[0] is None:
        return []
    q: deque[int] = deque([0])
    levels: list[list[int]] = []
    while q:
        lvl: list[int] = []
        for _ in range(len(q)):
            idx = q.popleft()
            lvl.append(level_order[idx])
            for child in (2 * idx + 1, 2 * idx + 2):
                if child < len(level_order) and level_order[child] is not None:
                    q.append(child)
        levels.append(lvl)
    return levels""",
        explanation="BFS groups nodes cleanly by tree depth using the queue snapshot length.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [[3, 9, 20, None, None, 15, 7]], "expected": [[3], [9, 20], [15, 7]]},
            {"args": [[]], "expected": []},
        ],
    ),
    make_problem(
        pid="tr-03",
        title="Validate Binary Search Tree",
        topic="Trees",
        difficulty="Medium",
        tags=["trees", "bst", "dfs"],
        statement="Return `True` if a level-order binary tree (`None` for missing nodes) satisfies strict Binary Search Tree ordering (left < node < right for entire subtrees).",
        constraints=["Do not check only immediate children"],
        examples=[
            {"input": "level_order = [5, 1, 4, None, None, 3, 6]", "output": "False"},
            {"input": "level_order = [2, 1, 3]", "output": "True"},
        ],
        hints=["Pass strict `(low, high)` bounds down the recursion to every child node."],
        entry="is_valid_bst",
        starter_code="def is_valid_bst(level_order: list) -> bool:\n    pass",
        reference_solution="""def is_valid_bst(level_order: list) -> bool:
    def check(idx: int, lo: float, hi: float) -> bool:
        if idx >= len(level_order) or level_order[idx] is None:
            return True
        val = level_order[idx]
        if not (lo < val < hi):
            return False
        return check(2 * idx + 1, lo, val) and check(2 * idx + 2, val, hi)

    return check(0, float("-inf"), float("inf"))""",
        explanation="Propagating exclusive numeric intervals guarantees every descendant respects ancestor BST constraints.",
        time_complexity="O(n)",
        space_complexity="O(h)",
        test_cases=[
            {"args": [[5, 1, 4, None, None, 3, 6]], "expected": False},
            {"args": [[2, 1, 3]], "expected": True},
        ],
    ),
    make_problem(
        pid="tr-04",
        title="Lowest Common Ancestor in BST",
        topic="Trees",
        difficulty="Medium",
        tags=["trees", "bst", "lca"],
        statement="Given a valid BST in level-order array form and two existing values `p` and `q`, return the value of their lowest common ancestor.",
        constraints=["Both `p` and `q` exist in the BST; values are distinct"],
        examples=[
            {"input": "level_order = [6, 2, 8, 0, 4, 7, 9], p = 2, q = 8", "output": "6"},
            {"input": "level_order = [6, 2, 8, 0, 4, 7, 9], p = 2, q = 4", "output": "2"},
        ],
        hints=["Walk down from root: go left if both < val, right if both > val, else stop."],
        entry="bst_lca",
        starter_code="def bst_lca(level_order: list, p: int, q: int) -> int:\n    pass",
        reference_solution="""def bst_lca(level_order: list, p: int, q: int) -> int:
    idx = 0
    while idx < len(level_order) and level_order[idx] is not None:
        val = level_order[idx]
        if p < val and q < val:
            idx = 2 * idx + 1
        elif p > val and q > val:
            idx = 2 * idx + 2
        else:
            return val
    return -1""",
        explanation="The first node separating `p` and `q` in BST value ordering is necessarily their lowest common ancestor.",
        time_complexity="O(h)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [[6, 2, 8, 0, 4, 7, 9], 2, 8], "expected": 6},
            {"args": [[6, 2, 8, 0, 4, 7, 9], 2, 4], "expected": 2},
        ],
    ),
    make_problem(
        pid="tr-05",
        title="Binary Tree Diameter Length",
        topic="Trees",
        difficulty="Hard",
        tags=["trees", "dfs", "diameter"],
        statement="Return the diameter (length in edges of the longest path between any two nodes) of a binary tree given in level-order array form.",
        constraints=["0 <= len(level_order) <= 10^4"],
        examples=[
            {"input": "level_order = [1, 2, 3, 4, 5]", "output": "3", "explanation": "Path 4-2-1-3 or 5-2-1-3 has 3 edges."},
        ],
        hints=["Track `best = max(best, left_h + right_h)` inside a bottom-up height DFS."],
        entry="tree_diameter",
        starter_code="def tree_diameter(level_order: list) -> int:\n    pass",
        reference_solution="""def tree_diameter(level_order: list) -> int:
    best = 0

    def height(idx: int) -> int:
        nonlocal best
        if idx >= len(level_order) or level_order[idx] is None:
            return 0
        lh = height(2 * idx + 1)
        rh = height(2 * idx + 2)
        best = max(best, lh + rh)
        return 1 + max(lh, rh)

    height(0)
    return best""",
        explanation="Computing subtree heights bottom-up evaluates every candidate longest path turning at each node in one traversal.",
        time_complexity="O(n)",
        space_complexity="O(h)",
        test_cases=[
            {"args": [[1, 2, 3, 4, 5]], "expected": 3},
            {"args": [[1]], "expected": 0},
        ],
    ),
    make_problem(
        pid="tr-06",
        title="Maximum Path Sum in Binary Tree",
        topic="Trees",
        difficulty="Hard",
        tags=["trees", "dfs", "dp"],
        statement="Given a non-empty binary tree with possibly negative integer values (level-order array), return the maximum sum along any non-empty node-to-node path.",
        constraints=["Path contains at least 1 node and does not need to pass through the root"],
        examples=[
            {"input": "level_order = [-10, 9, 20, None, None, 15, 7]", "output": "42", "explanation": "Path 15 -> 20 -> 7 sums to 42."},
        ],
        hints=["Clamp negative child contributions to `0` (`max(0, gain)`)."],
        entry="tree_max_path_sum",
        starter_code="def tree_max_path_sum(level_order: list) -> int:\n    pass",
        reference_solution="""def tree_max_path_sum(level_order: list) -> int:
    best = float("-inf")

    def max_gain(idx: int) -> int:
        nonlocal best
        if idx >= len(level_order) or level_order[idx] is None:
            return 0
        val = level_order[idx]
        left = max(0, max_gain(2 * idx + 1))
        right = max(0, max_gain(2 * idx + 2))
        best = max(best, val + left + right)
        return val + max(left, right)

    max_gain(0)
    return int(best)""",
        explanation="Separating the split path (`val + left + right`) from the upward return gain (`val + max(left, right)`) solves all negative-weight cases cleanly.",
        time_complexity="O(n)",
        space_complexity="O(h)",
        test_cases=[
            {"args": [[-10, 9, 20, None, None, 15, 7]], "expected": 42},
            {"args": [[-3]], "expected": -3},
        ],
    ),
]
