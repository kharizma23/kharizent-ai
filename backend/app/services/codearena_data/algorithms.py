"""
Original CodeArena problems: Recursion, Graphs, Dynamic Programming, Greedy Algorithms, Backtracking (30 problems).
"""

from typing import Any, Dict, List

from app.services.codearena_data.schema import make_problem

ALGORITHM_PROBLEMS: List[Dict[str, Any]] = [
    # --- RECURSION (6) ---
    make_problem(
        pid="rec-01",
        title="Recursive Digit Sum Root",
        topic="Recursion",
        difficulty="Easy",
        tags=["recursion", "math"],
        statement="Repeatedly sum the decimal digits of a non-negative integer `n` recursively until a single-digit number remains, then return it.",
        constraints=["0 <= n <= 10^18"],
        examples=[
            {"input": "n = 9875", "output": "2", "explanation": "9+8+7+5=29 -> 2+9=11 -> 1+1=2."},
        ],
        hints=["Base case: `if n < 10: return n`.", "Sum digits and recurse on the smaller result."],
        entry="digital_root_recursive",
        starter_code="def digital_root_recursive(n: int) -> int:\n    pass",
        reference_solution="""def digital_root_recursive(n: int) -> int:
    if n < 10:
        return n
    return digital_root_recursive(sum(int(ch) for ch in str(n)))""",
        explanation="Each recursive call strictly shrinks the integer magnitude until it drops below 10.",
        time_complexity="O(log n)",
        space_complexity="O(log log n) stack",
        test_cases=[
            {"args": [9875], "expected": 2},
            {"args": [7], "expected": 7},
        ],
    ),
    make_problem(
        pid="rec-02",
        title="Tower of Hanoi Move Count",
        topic="Recursion",
        difficulty="Easy",
        tags=["recursion", "divide-and-conquer"],
        statement="Return the exact list of `[from_peg, to_peg]` moves required to transfer `n` disks from peg `'A'` to peg `'C'` using helper `'B'`.",
        constraints=["0 <= n <= 10"],
        examples=[
            {"input": "n = 2", "output": "[['A', 'B'], ['A', 'C'], ['B', 'C']]"},
        ],
        hints=["Move `n-1` disks to helper, move disk `n` to target, move `n-1` disks from helper to target."],
        entry="hanoi_moves",
        starter_code="def hanoi_moves(n: int) -> list[list[str]]:\n    pass",
        reference_solution="""def hanoi_moves(n: int) -> list[list[str]]:
    moves: list[list[str]] = []

    def solve(k: int, src: str, aux: str, dst: str) -> None:
        if k == 0:
            return
        solve(k - 1, src, dst, aux)
        moves.append([src, dst])
        solve(k - 1, aux, src, dst)

    solve(n, "A", "B", "C")
    return moves""",
        explanation="Classic structural recursion decomposes an `n`-disk move into two `(n-1)`-disk subproblems plus one direct move.",
        time_complexity="O(2^n)",
        space_complexity="O(2^n) output / O(n) stack",
        test_cases=[
            {"args": [2], "expected": [["A", "B"], ["A", "C"], ["B", "C"]]},
            {"args": [0], "expected": []},
        ],
    ),
    make_problem(
        pid="rec-03",
        title="Fast Power Function (Negative Exponents)",
        topic="Recursion",
        difficulty="Medium",
        tags=["recursion", "math", "exponentiation"],
        statement="Compute `x ** n` recursively for float `x` and signed integer `n`, rounded to 6 decimal places.",
        constraints=["-10^6 <= n <= 10^6", "If n < 0, x != 0"],
        examples=[
            {"input": "x = 2.0, n = -3", "output": "0.125"},
            {"input": "x = 2.0, n = 10", "output": "1024.0"},
        ],
        hints=["Halve `n` on each call: `half = power(x, n // 2)`."],
        entry="recursive_pow",
        starter_code="def recursive_pow(x: float, n: int) -> float:\n    pass",
        reference_solution="""def recursive_pow(x: float, n: int) -> float:
    def fast(base: float, exp: int) -> float:
        if exp == 0:
            return 1.0
        half = fast(base, exp // 2)
        return half * half if exp % 2 == 0 else half * half * base

    val = fast(x, n) if n >= 0 else 1.0 / fast(x, -n)
    return round(val, 6)""",
        explanation="Exponentiation by squaring reduces multiplication count from O(|n|) to O(log |n|).",
        time_complexity="O(log |n|)",
        space_complexity="O(log |n|)",
        test_cases=[
            {"args": [2.0, -3], "expected": 0.125},
            {"args": [2.0, 10], "expected": 1024.0},
        ],
    ),
    make_problem(
        pid="rec-04",
        title="Generate Balanced Parentheses",
        topic="Recursion",
        difficulty="Medium",
        tags=["recursion", "backtracking", "catalan"],
        statement="Generate all valid balanced parenthesis strings with exactly `n` pairs in sorted lexicographical order.",
        constraints=["0 <= n <= 8"],
        examples=[
            {"input": "n = 3", "output": "['((()))', '(()())', '(())()', '()(())', '()()()']"},
        ],
        hints=["Add `'('` when `opened < n`, and add `')'` only when `closed < opened`."],
        entry="generate_parentheses",
        starter_code="def generate_parentheses(n: int) -> list[str]:\n    pass",
        reference_solution="""def generate_parentheses(n: int) -> list[str]:
    if n == 0:
        return []
    out: list[str] = []

    def build(curr: str, opened: int, closed: int) -> None:
        if len(curr) == 2 * n:
            out.append(curr)
            return
        if opened < n:
            build(curr + "(", opened + 1, closed)
        if closed < opened:
            build(curr + ")", opened, closed + 1)

    build("", 0, 0)
    return out""",
        explanation="Exploring `'('` before `')'` while maintaining prefix validity generates all Catalan strings in lexicographical order.",
        time_complexity="O(C_n * n)",
        space_complexity="O(C_n * n)",
        test_cases=[
            {"args": [3], "expected": ["((()))", "(()())", "(())()", "()(())", "()()()"]},
            {"args": [1], "expected": ["()"]},
        ],
    ),
    make_problem(
        pid="rec-05",
        title="Evaluate Nested Arithmetic Expression",
        topic="Recursion",
        difficulty="Hard",
        tags=["recursion", "parser", "expression"],
        statement="Evaluate an integer expression containing non-negative integers, `+`, `-`, spaces, and nested parentheses `(` `)`.",
        constraints=["Input expression is syntactically valid"],
        examples=[
            {"input": "expr = '(1+(4+5+2)-3)+(6+8)'", "output": "23"},
            {"input": "expr = '10 - (2 + 3)'", "output": "5"},
        ],
        hints=["Recurse whenever `'('` is seen and return `(value, next_index)` upon hitting `')'`."],
        entry="evaluate_basic_expr",
        starter_code="def evaluate_basic_expr(expr: str) -> int:\n    pass",
        reference_solution="""def evaluate_basic_expr(expr: str) -> int:
    def parse(idx: int) -> tuple[int, int]:
        total = 0
        num = 0
        sign = 1
        while idx < len(expr):
            ch = expr[idx]
            if ch.isdigit():
                num = num * 10 + int(ch)
            elif ch == "+":
                total += sign * num
                num = 0
                sign = 1
            elif ch == "-":
                total += sign * num
                num = 0
                sign = -1
            elif ch == "(":
                sub_val, idx = parse(idx + 1)
                total += sign * sub_val
                num = 0
            elif ch == ")":
                total += sign * num
                return total, idx
            idx += 1
        return total + sign * num, idx

    result, _ = parse(0)
    return result""",
        explanation="Recursive-descent parsing evaluates nested parenthesized groups cleanly in a single left-to-right pass.",
        time_complexity="O(n)",
        space_complexity="O(depth)",
        test_cases=[
            {"args": ["(1+(4+5+2)-3)+(6+8)"], "expected": 23},
            {"args": ["10 - (2 + 3)"], "expected": 5},
        ],
    ),
    make_problem(
        pid="rec-06",
        title="Count Unique Full Binary Trees",
        topic="Recursion",
        difficulty="Hard",
        tags=["recursion", "memoization", "trees"],
        statement="Return the number of structurally unique full binary trees (every node has 0 or 2 children) with exactly `n` nodes.",
        constraints=["1 <= n <= 29", "Even `n` always yields 0"],
        examples=[
            {"input": "n = 7", "output": "5"},
            {"input": "n = 4", "output": "0"},
        ],
        hints=["Memoize odd partitions: `left` takes `1, 3, ..., n-2` nodes and `right` takes `n - 1 - left`."],
        entry="count_full_binary_trees",
        starter_code="def count_full_binary_trees(n: int) -> int:\n    pass",
        reference_solution="""from functools import lru_cache

def count_full_binary_trees(n: int) -> int:
    @lru_cache(maxsize=None)
    def ways(k: int) -> int:
        if k % 2 == 0:
            return 0
        if k == 1:
            return 1
        total = 0
        for left in range(1, k, 2):
            total += ways(left) * ways(k - 1 - left)
        return total

    return ways(n)""",
        explanation="Memoized structural recursion avoids recomputing identical odd subtree counts.",
        time_complexity="O(n^2)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [7], "expected": 5},
            {"args": [4], "expected": 0},
            {"args": [1], "expected": 1},
        ],
    ),
    # --- GRAPHS (6) ---
    make_problem(
        pid="grp-01",
        title="Count Connected Grid Islands",
        topic="Graphs",
        difficulty="Easy",
        tags=["graphs", "dfs", "grid"],
        statement="Given a 2D grid of `'1'` (land) and `'0'` (water), count the number of 4-directionally connected land islands.",
        constraints=["1 <= rows, cols <= 300"],
        examples=[
            {"input": "grid = [['1','1','0'],['1','0','0'],['0','0','1']]", "output": "2"},
        ],
        hints=["Trigger DFS/BFS from every unvisited `'1'` cell and mark the entire component visited."],
        entry="count_islands",
        starter_code="def count_islands(grid: list[list[str]]) -> int:\n    pass",
        reference_solution="""def count_islands(grid: list[list[str]]) -> int:
    if not grid or not grid[0]:
        return 0
    rows, cols = len(grid), len(grid[0])
    visited: set[tuple[int, int]] = set()
    islands = 0

    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == "1" and (r, c) not in visited:
                islands += 1
                stack = [(r, c)]
                visited.add((r, c))
                while stack:
                    cr, cc = stack.pop()
                    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nr, nc = cr + dr, cc + dc
                        if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == "1" and (nr, nc) not in visited:
                            visited.add((nr, nc))
                            stack.append((nr, nc))
    return islands""",
        explanation="Iterative DFS visits each land cell once without mutating the input grid or overflowing Python's recursion limit.",
        time_complexity="O(R * C)",
        space_complexity="O(R * C)",
        test_cases=[
            {"args": [[["1", "1", "0"], ["1", "0", "0"], ["0", "0", "1"]]], "expected": 2},
            {"args": [[["0", "0"], ["0", "0"]]], "expected": 0},
        ],
    ),
    make_problem(
        pid="grp-02",
        title="Unweighted Shortest Path Length",
        topic="Graphs",
        difficulty="Easy",
        tags=["graphs", "bfs", "shortest-path"],
        statement="Given `n` vertices (`0..n-1`), undirected `edges`, `start`, and `end`, return the minimum number of edges between `start` and `end`, or `-1` if unreachable.",
        constraints=["1 <= n <= 10^4"],
        examples=[
            {"input": "n = 4, edges = [[0,1],[1,2],[2,3],[0,3]], start = 0, end = 3", "output": "1"},
        ],
        hints=["Breadth-first search guarantees the first time a node is reached uses the fewest edges."],
        entry="shortest_unweighted_path",
        starter_code="def shortest_unweighted_path(n: int, edges: list[list[int]], start: int, end: int) -> int:\n    pass",
        reference_solution="""from collections import deque

def shortest_unweighted_path(n: int, edges: list[list[int]], start: int, end: int) -> int:
    if start == end:
        return 0
    adj: list[list[int]] = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    q: deque[tuple[int, int]] = deque([(start, 0)])
    visited = {start}
    while q:
        node, dist = q.popleft()
        for nxt in adj[node]:
            if nxt == end:
                return dist + 1
            if nxt not in visited:
                visited.add(nxt)
                q.append((nxt, dist + 1))
    return -1""",
        explanation="BFS expands vertices strictly in order of hop distance from `start`.",
        time_complexity="O(V + E)",
        space_complexity="O(V + E)",
        test_cases=[
            {"args": [4, [[0, 1], [1, 2], [2, 3], [0, 3]], 0, 3], "expected": 1},
            {"args": [3, [[0, 1]], 0, 2], "expected": -1},
        ],
    ),
    make_problem(
        pid="grp-03",
        title="Prerequisite Topological Order",
        topic="Graphs",
        difficulty="Medium",
        tags=["graphs", "topological-sort", "kahn"],
        statement="Given `num_skills` (`0..num_skills-1`) and `[skill, prerequisite]` pairs, return a valid learning order (preferring smaller indices first via min-heap) or `[]` if a cycle exists.",
        constraints=["1 <= num_skills <= 5000"],
        examples=[
            {"input": "num_skills = 3, deps = [[1, 0], [2, 1]]", "output": "[0, 1, 2]"},
            {"input": "num_skills = 2, deps = [[0, 1], [1, 0]]", "output": "[]"},
        ],
        hints=["Use Kahn's algorithm with a min-heap of zero-indegree nodes for deterministic ordering."],
        entry="topological_skill_order",
        starter_code="def topological_skill_order(num_skills: int, deps: list[list[int]]) -> list[int]:\n    pass",
        reference_solution="""import heapq

def topological_skill_order(num_skills: int, deps: list[list[int]]) -> list[int]:
    adj: list[list[int]] = [[] for _ in range(num_skills)]
    indegree = [0] * num_skills
    for skill, prereq in deps:
        adj[prereq].append(skill)
        indegree[skill] += 1
    heap = [i for i in range(num_skills) if indegree[i] == 0]
    heapq.heapify(heap)
    order: list[int] = []
    while heap:
        node = heapq.heappop(heap)
        order.append(node)
        for nxt in adj[node]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                heapq.heappush(heap, nxt)
    return order if len(order) == num_skills else []""",
        explanation="Kahn's topological sort schedules prerequisite-free skills first and detects dependency cycles cleanly.",
        time_complexity="O((V + E) log V)",
        space_complexity="O(V + E)",
        test_cases=[
            {"args": [3, [[1, 0], [2, 1]]], "expected": [0, 1, 2]},
            {"args": [2, [[0, 1], [1, 0]]], "expected": []},
        ],
    ),
    make_problem(
        pid="grp-04",
        title="Bipartite Graph Check",
        topic="Graphs",
        difficulty="Medium",
        tags=["graphs", "bfs", "coloring"],
        statement="Return `True` if an undirected graph of `n` vertices and `edges` is bipartite (2-colorable with no adjacent nodes sharing a color).",
        constraints=["Graph may be disconnected"],
        examples=[
            {"input": "n = 4, edges = [[0,1],[1,2],[2,3],[3,0]]", "output": "True"},
            {"input": "n = 3, edges = [[0,1],[1,2],[2,0]]", "output": "False"},
        ],
        hints=["Run BFS 2-coloring starting from every uncolored vertex."],
        entry="is_bipartite",
        starter_code="def is_bipartite(n: int, edges: list[list[int]]) -> bool:\n    pass",
        reference_solution="""from collections import deque

def is_bipartite(n: int, edges: list[list[int]]) -> bool:
    adj: list[list[int]] = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    color = [-1] * n
    for start in range(n):
        if color[start] != -1:
            continue
        color[start] = 0
        q: deque[int] = deque([start])
        while q:
            u = q.popleft()
            for v in adj[u]:
                if color[v] == -1:
                    color[v] = 1 - color[u]
                    q.append(v)
                elif color[v] == color[u]:
                    return False
    return True""",
        explanation="A graph is bipartite if and only if it contains no odd-length cycles, detected immediately by color conflict.",
        time_complexity="O(V + E)",
        space_complexity="O(V + E)",
        test_cases=[
            {"args": [4, [[0, 1], [1, 2], [2, 3], [3, 0]]], "expected": True},
            {"args": [3, [[0, 1], [1, 2], [2, 0]]], "expected": False},
        ],
    ),
    make_problem(
        pid="grp-05",
        title="Dijkstra Weighted Shortest Distance",
        topic="Graphs",
        difficulty="Hard",
        tags=["graphs", "dijkstra", "heap"],
        statement="Given `n` vertices, directed weighted edges `[u, v, w]` (`w >= 0`), and `src`, return a list of shortest distances from `src` to every node (`-1` if unreachable).",
        constraints=["w >= 0", "1 <= n <= 10^4"],
        examples=[
            {"input": "n = 4, edges = [[0,1,4],[0,2,1],[2,1,2],[1,3,1]], src = 0", "output": "[0, 3, 1, 4]"},
        ],
        hints=["Use a min-heap of `(distance, node)` and skip stale heap entries."],
        entry="dijkstra_distances",
        starter_code="def dijkstra_distances(n: int, edges: list[list[int]], src: int) -> list[int]:\n    pass",
        reference_solution="""import heapq

def dijkstra_distances(n: int, edges: list[list[int]], src: int) -> list[int]:
    adj: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
    dist = [float("inf")] * n
    dist[src] = 0
    heap: list[tuple[int, int]] = [(0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue
        for v, w in adj[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                heapq.heappush(heap, (nd, v))
    return [-1 if d == float("inf") else int(d) for d in dist]""",
        explanation="With non-negative edge weights, Dijkstra's greedy heap relaxation finalizes shortest distances monotonically.",
        time_complexity="O((V + E) log V)",
        space_complexity="O(V + E)",
        test_cases=[
            {"args": [4, [[0, 1, 4], [0, 2, 1], [2, 1, 2], [1, 3, 1]], 0], "expected": [0, 3, 1, 4]},
        ],
    ),
    make_problem(
        pid="grp-06",
        title="Minimum Spanning Tree Weight (Kruskal)",
        topic="Graphs",
        difficulty="Hard",
        tags=["graphs", "mst", "union-find"],
        statement="Given `n` vertices and undirected weighted edges `[u, v, w]`, return the total weight of a Minimum Spanning Tree, or `-1` if the graph is disconnected.",
        constraints=["1 <= n <= 10^4"],
        examples=[
            {"input": "n = 4, edges = [[0,1,1],[0,2,4],[1,2,2],[1,3,5],[2,3,3]]", "output": "6"},
        ],
        hints=["Sort edges by weight and union endpoints using Disjoint Set Union (path compression + rank)."],
        entry="kruskal_mst_weight",
        starter_code="def kruskal_mst_weight(n: int, edges: list[list[int]]) -> int:\n    pass",
        reference_solution="""def kruskal_mst_weight(n: int, edges: list[list[int]]) -> int:
    parent = list(range(n))
    rank = [0] * n

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> bool:
        ra, rb = find(a), find(b)
        if ra == rb:
            return False
        if rank[ra] < rank[rb]:
            ra, rb = rb, ra
        parent[rb] = ra
        if rank[ra] == rank[rb]:
            rank[ra] += 1
        return True

    used = 0
    total = 0
    for u, v, w in sorted(edges, key=lambda e: e[2]):
        if union(u, v):
            total += w
            used += 1
            if used == n - 1:
                break
    return total if used == n - 1 else -1""",
        explanation="Kruskal's algorithm greedily picks the lightest cycle-free edges using near-O(1) DSU union/find operations.",
        time_complexity="O(E log E)",
        space_complexity="O(V)",
        test_cases=[
            {"args": [4, [[0, 1, 1], [0, 2, 4], [1, 2, 2], [1, 3, 5], [2, 3, 3]]], "expected": 6},
            {"args": [3, [[0, 1, 5]]], "expected": -1},
        ],
    ),
    # --- DYNAMIC PROGRAMMING (6) ---
    make_problem(
        pid="dp-01",
        title="Climbing Stairs Distinct Ways",
        topic="Dynamic Programming",
        difficulty="Easy",
        tags=["dp", "fibonacci"],
        statement="You can climb 1 or 2 steps at a time. Return the number of distinct ways to reach the top of `n` stairs.",
        constraints=["0 <= n <= 100"],
        examples=[
            {"input": "n = 5", "output": "8"},
        ],
        hints=["`ways(n) = ways(n - 1) + ways(n - 2)` with O(1) space variables."],
        entry="climb_stairs_ways",
        starter_code="def climb_stairs_ways(n: int) -> int:\n    pass",
        reference_solution="""def climb_stairs_ways(n: int) -> int:
    if n <= 1:
        return 1
    prev, curr = 1, 1
    for _ in range(2, n + 1):
        prev, curr = curr, prev + curr
    return curr""",
        explanation="Space-compressed DP keeps only the previous two states instead of a full array.",
        time_complexity="O(n)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [5], "expected": 8},
            {"args": [0], "expected": 1},
        ],
    ),
    make_problem(
        pid="dp-02",
        title="Minimum Coin Change Count",
        topic="Dynamic Programming",
        difficulty="Easy",
        tags=["dp", "unbounded-knapsack"],
        statement="Given positive coin denominations `coins` and target `amount`, return the fewest coins needed to sum to `amount`, or `-1` if impossible.",
        constraints=["0 <= amount <= 10^4"],
        examples=[
            {"input": "coins = [1, 2, 5], amount = 11", "output": "3"},
            {"input": "coins = [2], amount = 3", "output": "-1"},
        ],
        hints=["Build bottom-up `dp[a] = min(dp[a], 1 + dp[a - c])` for each coin `c <= a`."],
        entry="min_coin_change",
        starter_code="def min_coin_change(coins: list[int], amount: int) -> int:\n    pass",
        reference_solution="""def min_coin_change(coins: list[int], amount: int) -> int:
    inf = amount + 1
    dp = [inf] * (amount + 1)
    dp[0] = 0
    for a in range(1, amount + 1):
        for c in coins:
            if c <= a and dp[a - c] + 1 < dp[a]:
                dp[a] = dp[a - c] + 1
    return -1 if dp[amount] == inf else dp[amount]""",
        explanation="Unlike greedy selection, bottom-up DP finds globally minimal coin counts for arbitrary denomination sets.",
        time_complexity="O(amount * len(coins))",
        space_complexity="O(amount)",
        test_cases=[
            {"args": [[1, 2, 5], 11], "expected": 3},
            {"args": [[2], 3], "expected": -1},
            {"args": [[1, 3, 4], 6], "expected": 2},
        ],
    ),
    make_problem(
        pid="dp-03",
        title="Longest Increasing Subsequence Length",
        topic="Dynamic Programming",
        difficulty="Medium",
        tags=["dp", "binary-search", "lis"],
        statement="Return the length of the longest strictly increasing subsequence in `nums`.",
        constraints=["0 <= len(nums) <= 10^5"],
        examples=[
            {"input": "nums = [10, 9, 2, 5, 3, 7, 101, 18]", "output": "4"},
        ],
        hints=["Maintain `tails[i]` = smallest tail of any increasing subsequence of length `i + 1` using `bisect_left`."],
        entry="lis_length",
        starter_code="def lis_length(nums: list[int]) -> int:\n    pass",
        reference_solution="""from bisect import bisect_left

def lis_length(nums: list[int]) -> int:
    tails: list[int] = []
    for x in nums:
        idx = bisect_left(tails, x)
        if idx == len(tails):
            tails.append(x)
        else:
            tails[idx] = x
    return len(tails)""",
        explanation="Patience-sorting binary search reduces classic O(n^2) LIS DP to O(n log n).",
        time_complexity="O(n log n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [[10, 9, 2, 5, 3, 7, 101, 18]], "expected": 4},
            {"args": [[]], "expected": 0},
        ],
    ),
    make_problem(
        pid="dp-04",
        title="0/1 Knapsack Maximum Value",
        topic="Dynamic Programming",
        difficulty="Medium",
        tags=["dp", "knapsack"],
        statement="Given item `weights`, `values`, and capacity `cap`, return the maximum total value obtainable without exceeding `cap` (each item usable at most once).",
        constraints=["0 <= cap <= 10^4"],
        examples=[
            {"input": "weights = [1, 3, 4], values = [15, 20, 30], cap = 4", "output": "35"},
        ],
        hints=["Iterate capacity backwards (`range(cap, w - 1, -1)`) to enforce single-use 0/1 transitions in 1D DP."],
        entry="knapsack_01",
        starter_code="def knapsack_01(weights: list[int], values: list[int], cap: int) -> int:\n    pass",
        reference_solution="""def knapsack_01(weights: list[int], values: list[int], cap: int) -> int:
    dp = [0] * (cap + 1)
    for w, v in zip(weights, values):
        for c in range(cap, w - 1, -1):
            dp[c] = max(dp[c], dp[c - w] + v)
    return dp[cap]""",
        explanation="Reverse capacity iteration ensures each item is considered only against states from previous items.",
        time_complexity="O(n * cap)",
        space_complexity="O(cap)",
        test_cases=[
            {"args": [[1, 3, 4], [15, 20, 30], 4], "expected": 35},
            {"args": [[5], [10], 4], "expected": 0},
        ],
    ),
    make_problem(
        pid="dp-05",
        title="Edit Distance (Levenshtein)",
        topic="Dynamic Programming",
        difficulty="Hard",
        tags=["dp", "strings", "edit-distance"],
        statement="Return the minimum number of single-character insertions, deletions, or substitutions required to transform string `a` into string `b`.",
        constraints=["0 <= len(a), len(b) <= 1000"],
        examples=[
            {"input": "a = 'kitten', b = 'sitting'", "output": "3"},
        ],
        hints=["DP transition matches chars with cost 0 or takes `1 + min(insert, delete, replace)`."],
        entry="edit_distance",
        starter_code="def edit_distance(a: str, b: str) -> int:\n    pass",
        reference_solution="""def edit_distance(a: str, b: str) -> int:
    m, n = len(a), len(b)
    prev = list(range(n + 1))
    for i in range(1, m + 1):
        curr = [i] + [0] * n
        for j in range(1, n + 1):
            if a[i - 1] == b[j - 1]:
                curr[j] = prev[j - 1]
            else:
                curr[j] = 1 + min(prev[j], curr[j - 1], prev[j - 1])
        prev = curr
    return prev[n]""",
        explanation="Rolling two rows compresses classic 2D Levenshtein DP space from O(mn) to O(n).",
        time_complexity="O(m * n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": ["kitten", "sitting"], "expected": 3},
            {"args": ["", "abc"], "expected": 3},
        ],
    ),
    make_problem(
        pid="dp-06",
        title="Maximum Non-Adjacent Burst Value",
        topic="Dynamic Programming",
        difficulty="Hard",
        tags=["dp", "interval-dp"],
        statement="Given balloons with values `nums` (virtual `1` on both ends), bursting balloon `i` awards `left * nums[i] * right` using remaining neighbors. Return the maximum total score.",
        constraints=["0 <= len(nums) <= 100"],
        examples=[
            {"input": "nums = [3, 1, 5, 8]", "output": "167"},
        ],
        hints=["Think in reverse: choose which balloon `k` is burst LAST in open interval `(l, r)`."],
        entry="max_burst_score",
        starter_code="def max_burst_score(nums: list[int]) -> int:\n    pass",
        reference_solution="""def max_burst_score(nums: list[int]) -> int:
    arr = [1] + [x for x in nums if x > 0] + [1]
    n = len(arr)
    dp = [[0] * n for _ in range(n)]
    for length in range(2, n):
        for left in range(0, n - length):
            right = left + length
            best = 0
            for k in range(left + 1, right):
                score = dp[left][k] + arr[left] * arr[k] * arr[right] + dp[k][right]
                if score > best:
                    best = score
            dp[left][right] = best
    return dp[0][n - 1]""",
        explanation="Choosing the last burst balloon decouples left and right subintervals cleanly for bottom-up interval DP.",
        time_complexity="O(n^3)",
        space_complexity="O(n^2)",
        test_cases=[
            {"args": [[3, 1, 5, 8]], "expected": 167},
            {"args": [[1, 5]], "expected": 10},
        ],
    ),
    # --- GREEDY ALGORITHMS (6) ---
    make_problem(
        pid="grd-01",
        title="Maximum Non-Overlapping Meetings",
        topic="Greedy Algorithms",
        difficulty="Easy",
        tags=["greedy", "intervals"],
        statement="Given `[start, end]` meeting intervals (`start < end`), return the maximum number of meetings one person can attend without overlapping (end == next start is allowed).",
        constraints=["0 <= len(intervals) <= 10^5"],
        examples=[
            {"input": "intervals = [[1, 2], [2, 3], [3, 4], [1, 3]]", "output": "3"},
        ],
        hints=["Sort by earliest finish time `end` and greedily accept every compatible meeting."],
        entry="max_non_overlapping",
        starter_code="def max_non_overlapping(intervals: list[list[int]]) -> int:\n    pass",
        reference_solution="""def max_non_overlapping(intervals: list[list[int]]) -> int:
    count = 0
    last_end = float("-inf")
    for s, e in sorted(intervals, key=lambda iv: iv[1]):
        if s >= last_end:
            count += 1
            last_end = e
    return count""",
        explanation="An exchange argument proves choosing the earliest-ending interval leaves the largest remaining timeline.",
        time_complexity="O(n log n)",
        space_complexity="O(1) extra",
        test_cases=[
            {"args": [[[1, 2], [2, 3], [3, 4], [1, 3]]], "expected": 3},
            {"args": [[]], "expected": 0},
        ],
    ),
    make_problem(
        pid="grd-02",
        title="Assign Cookies Maximizing Content",
        topic="Greedy Algorithms",
        difficulty="Easy",
        tags=["greedy", "two-pointers", "sorting"],
        statement="Given child greed factors `greed` and cookie sizes `cookies`, maximize how many children receive a cookie with `cookie >= greed` (at most one cookie per child).",
        constraints=["0 <= len(greed), len(cookies) <= 10^5"],
        examples=[
            {"input": "greed = [1, 2, 3], cookies = [1, 1]", "output": "1"},
            {"input": "greed = [1, 2], cookies = [1, 2, 3]", "output": "2"},
        ],
        hints=["Sort both lists ascending and match the smallest cookie that satisfies the least greedy child."],
        entry="max_satisfied_children",
        starter_code="def max_satisfied_children(greed: list[int], cookies: list[int]) -> int:\n    pass",
        reference_solution="""def max_satisfied_children(greed: list[int], cookies: list[int]) -> int:
    g = sorted(greed)
    c = sorted(cookies)
    i = j = 0
    while i < len(g) and j < len(c):
        if c[j] >= g[i]:
            i += 1
        j += 1
    return i""",
        explanation="Avoiding wasting oversized cookies on small greed factors guarantees optimal matching.",
        time_complexity="O(n log n + m log m)",
        space_complexity="O(n + m)",
        test_cases=[
            {"args": [[1, 2, 3], [1, 1]], "expected": 1},
            {"args": [[1, 2], [1, 2, 3]], "expected": 2},
        ],
    ),
    make_problem(
        pid="grd-03",
        title="Minimum Jumps to End",
        topic="Greedy Algorithms",
        difficulty="Medium",
        tags=["greedy", "array", "bfs-layer"],
        statement="Each element `nums[i]` gives your maximum forward jump length. Return the minimum number of jumps to reach the last index (assuming reachable).",
        constraints=["1 <= len(nums) <= 10^5"],
        examples=[
            {"input": "nums = [2, 3, 1, 1, 4]", "output": "2"},
        ],
        hints=["Treat each jump range `[0, curr_end]` as a BFS layer and track the farthest index reachable next."],
        entry="min_jumps_to_end",
        starter_code="def min_jumps_to_end(nums: list[int]) -> int:\n    pass",
        reference_solution="""def min_jumps_to_end(nums: list[int]) -> int:
    if len(nums) <= 1:
        return 0
    jumps = curr_end = farthest = 0
    for i in range(len(nums) - 1):
        farthest = max(farthest, i + nums[i])
        if i == curr_end:
            jumps += 1
            curr_end = farthest
    return jumps""",
        explanation="Expanding the reachable frontier layer by layer achieves optimal jump count in O(1) space.",
        time_complexity="O(n)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [[2, 3, 1, 1, 4]], "expected": 2},
            {"args": [[0]], "expected": 0},
        ],
    ),
    make_problem(
        pid="grd-04",
        title="Circular Fuel Station Circuit",
        topic="Greedy Algorithms",
        difficulty="Medium",
        tags=["greedy", "prefix"],
        statement="Given fuel gained `gas[i]` and travel cost `cost[i]` around a circular route, return the unique starting station index that completes the loop, or `-1` if impossible.",
        constraints=["len(gas) == len(cost) >= 1"],
        examples=[
            {"input": "gas = [1,2,3,4,5], cost = [3,4,5,1,2]", "output": "3"},
            {"input": "gas = [2,3,4], cost = [3,4,3]", "output": "-1"},
        ],
        hints=["If total gas < total cost, return `-1`. Otherwise reset start whenever running tank drops below 0."],
        entry="find_circuit_start",
        starter_code="def find_circuit_start(gas: list[int], cost: list[int]) -> int:\n    pass",
        reference_solution="""def find_circuit_start(gas: list[int], cost: list[int]) -> int:
    if sum(gas) < sum(cost):
        return -1
    tank = start = 0
    for i, (g, c) in enumerate(zip(gas, cost)):
        tank += g - c
        if tank < 0:
            start = i + 1
            tank = 0
    return start""",
        explanation="Whenever running tank dips negative between `start` and `i`, no intermediate station can reach `i + 1` either.",
        time_complexity="O(n)",
        space_complexity="O(1)",
        test_cases=[
            {"args": [[1, 2, 3, 4, 5], [3, 4, 5, 1, 2]], "expected": 3},
            {"args": [[2, 3, 4], [3, 4, 3]], "expected": -1},
        ],
    ),
    make_problem(
        pid="grd-05",
        title="Two-Pass Neighbor Bonus Distribution",
        topic="Greedy Algorithms",
        difficulty="Hard",
        tags=["greedy", "two-pass"],
        statement="Each employee receives at least 1 credit. Employees with a strictly higher rating than an adjacent neighbor must receive strictly more credits. Return the minimum total credits.",
        constraints=["1 <= len(ratings) <= 10^5"],
        examples=[
            {"input": "ratings = [1, 0, 2]", "output": "5"},
            {"input": "ratings = [1, 2, 2]", "output": "4"},
        ],
        hints=["Pass left-to-right to satisfy left neighbors, then right-to-left taking `max` to satisfy right neighbors."],
        entry="min_total_credits",
        starter_code="def min_total_credits(ratings: list[int]) -> int:\n    pass",
        reference_solution="""def min_total_credits(ratings: list[int]) -> int:
    n = len(ratings)
    credits = [1] * n
    for i in range(1, n):
        if ratings[i] > ratings[i - 1]:
            credits[i] = credits[i - 1] + 1
    for i in range(n - 2, -1, -1):
        if ratings[i] > ratings[i + 1]:
            credits[i] = max(credits[i], credits[i + 1] + 1)
    return sum(credits)""",
        explanation="Two directional greedy passes satisfy both neighbor inequalities minimally.",
        time_complexity="O(n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [[1, 0, 2]], "expected": 5},
            {"args": [[1, 2, 2]], "expected": 4},
        ],
    ),
    make_problem(
        pid="grd-06",
        title="Minimum Refueling Stops",
        topic="Greedy Algorithms",
        difficulty="Hard",
        tags=["greedy", "heap", "priority-queue"],
        statement="Travel `target` miles starting with `start_fuel`. Given stations `[pos, fuel]` sorted by position, return the minimum stops needed to reach `target`, or `-1` if unreachable.",
        constraints=["0 <= len(stations) <= 10^4"],
        examples=[
            {"input": "target = 100, start_fuel = 10, stations = [[10,60],[20,30],[30,30],[60,40]]", "output": "2"},
        ],
        hints=["Push every passed station's fuel into a max-heap; refuel lazily from the largest passed station whenever stuck."],
        entry="min_refuel_stops",
        starter_code="def min_refuel_stops(target: int, start_fuel: int, stations: list[list[int]]) -> int:\n    pass",
        reference_solution="""import heapq

def min_refuel_stops(target: int, start_fuel: int, stations: list[list[int]]) -> int:
    max_heap: list[int] = []
    reach = start_fuel
    stops = idx = 0
    while reach < target:
        while idx < len(stations) and stations[idx][0] <= reach:
            heapq.heappush(max_heap, -stations[idx][1])
            idx += 1
        if not max_heap:
            return -1
        reach += -heapq.heappop(max_heap)
        stops += 1
    return stops""",
        explanation="Lazy refueling with a max-heap retrospectively picks the highest-yield stations already reachable.",
        time_complexity="O(n log n)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [100, 10, [[10, 60], [20, 30], [30, 30], [60, 40]]], "expected": 2},
            {"args": [100, 1, [[10, 100]]], "expected": -1},
        ],
    ),
    # --- BACKTRACKING (6) ---
    make_problem(
        pid="btk-01",
        title="Generate Power Set Subsets",
        topic="Backtracking",
        difficulty="Easy",
        tags=["backtracking", "subsets"],
        statement="Return all distinct subsets of a list of distinct integers `nums`, sorted by length then lexicographically.",
        constraints=["0 <= len(nums) <= 12"],
        examples=[
            {"input": "nums = [1, 2]", "output": "[[], [1], [2], [1, 2]]"},
        ],
        hints=["Branch on include/exclude at each index via DFS."],
        entry="all_subsets_sorted",
        starter_code="def all_subsets_sorted(nums: list[int]) -> list[list[int]]:\n    pass",
        reference_solution="""def all_subsets_sorted(nums: list[int]) -> list[list[int]]:
    ordered = sorted(nums)
    out: list[list[int]] = []

    def dfs(idx: int, path: list[int]) -> None:
        out.append(list(path))
        for i in range(idx, len(ordered)):
            path.append(ordered[i])
            dfs(i + 1, path)
            path.pop()

    dfs(0, [])
    return sorted(out, key=lambda s: (len(s), s))""",
        explanation="Standard choose-explore-unchoose backtracking enumerates all `2^n` subsets cleanly.",
        time_complexity="O(n * 2^n)",
        space_complexity="O(n * 2^n)",
        test_cases=[
            {"args": [[1, 2]], "expected": [[], [1], [2], [1, 2]]},
            {"args": [[]], "expected": [[]]},
        ],
    ),
    make_problem(
        pid="btk-02",
        title="All Unique Permutations",
        topic="Backtracking",
        difficulty="Easy",
        tags=["backtracking", "permutations"],
        statement="Given distinct integers `nums`, return all permutations sorted lexicographically.",
        constraints=["0 <= len(nums) <= 7"],
        examples=[
            {"input": "nums = [1, 2, 3]", "output": "[[1,2,3],[1,3,2],[2,1,3],[2,3,1],[3,1,2],[3,2,1]]"},
        ],
        hints=["Track a `used` boolean list and recurse until `len(path) == len(nums)`."],
        entry="all_permutations",
        starter_code="def all_permutations(nums: list[int]) -> list[list[int]]:\n    pass",
        reference_solution="""def all_permutations(nums: list[int]) -> list[list[int]]:
    ordered = sorted(nums)
    used = [False] * len(ordered)
    out: list[list[int]] = []

    def dfs(path: list[int]) -> None:
        if len(path) == len(ordered):
            out.append(list(path))
            return
        for i, val in enumerate(ordered):
            if not used[i]:
                used[i] = True
                path.append(val)
                dfs(path)
                path.pop()
                used[i] = False

    dfs([])
    return out""",
        explanation="Sorting first guarantees backtracking emits permutations directly in lexicographical order.",
        time_complexity="O(n * n!)",
        space_complexity="O(n * n!)",
        test_cases=[
            {"args": [[1, 2, 3]], "expected": [[1, 2, 3], [1, 3, 2], [2, 1, 3], [2, 3, 1], [3, 1, 2], [3, 2, 1]]},
        ],
    ),
    make_problem(
        pid="btk-03",
        title="Combination Sum With Reuse",
        topic="Backtracking",
        difficulty="Medium",
        tags=["backtracking", "combinations"],
        statement="Given distinct positive integers `candidates` and `target`, return all unique combinations summing to `target` (elements may be reused). Each combination and the result list must be sorted.",
        constraints=["1 <= target <= 100"],
        examples=[
            {"input": "candidates = [2, 3, 6, 7], target = 7", "output": "[[2, 2, 3], [7]]"},
        ],
        hints=["Prune as soon as `candidates[i] > remaining` after sorting `candidates`."],
        entry="combination_sum_reuse",
        starter_code="def combination_sum_reuse(candidates: list[int], target: int) -> list[list[int]]:\n    pass",
        reference_solution="""def combination_sum_reuse(candidates: list[int], target: int) -> list[list[int]]:
    nums = sorted(candidates)
    out: list[list[int]] = []

    def dfs(start: int, rem: int, path: list[int]) -> None:
        if rem == 0:
            out.append(list(path))
            return
        for i in range(start, len(nums)):
            if nums[i] > rem:
                break
            path.append(nums[i])
            dfs(i, rem - nums[i], path)
            path.pop()

    dfs(0, target, [])
    return out""",
        explanation="Recursing with `i` (not `i + 1`) permits reuse while preventing permutation duplicates.",
        time_complexity="O(N^(T/M))",
        space_complexity="O(T/M) stack",
        test_cases=[
            {"args": [[2, 3, 6, 7], 7], "expected": [[2, 2, 3], [7]]},
        ],
    ),
    make_problem(
        pid="btk-04",
        title="Grid Word Path Search",
        topic="Backtracking",
        difficulty="Medium",
        tags=["backtracking", "dfs", "grid"],
        statement="Return `True` if `word` can be formed by sequentially adjacent (4-directional) cells in `board` without reusing any cell.",
        constraints=["1 <= rows, cols <= 12"],
        examples=[
            {"input": "board = [['A','B','C'],['S','F','C'],['A','D','E']], word = 'ABCCED'", "output": "True"},
        ],
        hints=["Temporarily track visited cells in a set and remove on backtrack."],
        entry="word_exists_in_grid",
        starter_code="def word_exists_in_grid(board: list[list[str]], word: str) -> bool:\n    pass",
        reference_solution="""def word_exists_in_grid(board: list[list[str]], word: str) -> bool:
    if not word:
        return True
    rows, cols = len(board), len(board[0])
    visited: set[tuple[int, int]] = set()

    def dfs(r: int, c: int, idx: int) -> bool:
        if idx == len(word):
            return True
        if r < 0 or r >= rows or c < 0 or c >= cols:
            return False
        if (r, c) in visited or board[r][c] != word[idx]:
            return False
        visited.add((r, c))
        found = (
            dfs(r + 1, c, idx + 1)
            or dfs(r - 1, c, idx + 1)
            or dfs(r, c + 1, idx + 1)
            or dfs(r, c - 1, idx + 1)
        )
        visited.remove((r, c))
        return found

    return any(dfs(r, c, 0) for r in range(rows) for c in range(cols))""",
        explanation="Backtracking releases visited marks on unwind so alternative paths may still cross previously tried cells.",
        time_complexity="O(R * C * 4^L)",
        space_complexity="O(L)",
        test_cases=[
            {"args": [[["A", "B", "C"], ["S", "F", "C"], ["A", "D", "E"]], "ABCCED"], "expected": True},
            {"args": [[["A", "B"], ["C", "D"]], "ACDB"], "expected": True},
            {"args": [[["A", "B"], ["C", "D"]], "ABCB"], "expected": False},
        ],
    ),
    make_problem(
        pid="btk-05",
        title="Count N-Queens Valid Placements",
        topic="Backtracking",
        difficulty="Hard",
        tags=["backtracking", "constraint-satisfaction", "n-queens"],
        statement="Return the total number of distinct ways to place `n` non-attacking queens on an `n x n` chessboard.",
        constraints=["1 <= n <= 12"],
        examples=[
            {"input": "n = 4", "output": "2"},
            {"input": "n = 8", "output": "92"},
        ],
        hints=["Track occupied columns, main diagonals `(r - c)`, and anti-diagonals `(r + c)` in sets."],
        entry="count_n_queens",
        starter_code="def count_n_queens(n: int) -> int:\n    pass",
        reference_solution="""def count_n_queens(n: int) -> int:
    cols: set[int] = set()
    diag1: set[int] = set()
    diag2: set[int] = set()

    def solve(row: int) -> int:
        if row == n:
            return 1
        ways = 0
        for col in range(n):
            if col in cols or (row - col) in diag1 or (row + col) in diag2:
                continue
            cols.add(col)
            diag1.add(row - col)
            diag2.add(row + col)
            ways += solve(row + 1)
            cols.remove(col)
            diag1.remove(row - col)
            diag2.remove(row + col)
        return ways

    return solve(0)""",
        explanation="O(1) set conflict checks prune invalid queen placements before descending to the next row.",
        time_complexity="O(n!)",
        space_complexity="O(n)",
        test_cases=[
            {"args": [4], "expected": 2},
            {"args": [8], "expected": 92},
        ],
    ),
    make_problem(
        pid="btk-06",
        title="Palindrome Partitioning Decompositions",
        topic="Backtracking",
        difficulty="Hard",
        tags=["backtracking", "palindrome", "partition"],
        statement="Return all ways to partition string `s` into contiguous palindromic substrings, preserving partition order.",
        constraints=["1 <= len(s) <= 16"],
        examples=[
            {"input": "s = 'aab'", "output": "[['a', 'a', 'b'], ['aa', 'b']]"},
        ],
        hints=["At each index `start`, try every slice `s[start:end]` that is a palindrome and recurse on `end`."],
        entry="palindrome_partitions",
        starter_code="def palindrome_partitions(s: str) -> list[list[str]]:\n    pass",
        reference_solution="""def palindrome_partitions(s: str) -> list[list[str]]:
    out: list[list[str]] = []

    def dfs(start: int, path: list[str]) -> None:
        if start == len(s):
            out.append(list(path))
            return
        for end in range(start + 1, len(s) + 1):
            piece = s[start:end]
            if piece == piece[::-1]:
                path.append(piece)
                dfs(end, path)
                path.pop()

    dfs(0, [])
    return out""",
        explanation="Branching only on palindromic prefixes enumerates every valid decomposition cleanly.",
        time_complexity="O(n * 2^n)",
        space_complexity="O(n * 2^n)",
        test_cases=[
            {"args": ["aab"], "expected": [["a", "a", "b"], ["aa", "b"]]},
        ],
    ),
]
