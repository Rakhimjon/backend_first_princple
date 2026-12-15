"""
Topic 02: Benchmark — Linear Regex Router vs. Radix Tree (Trie) Router

This script registers 500 routes and measures the time taken to resolve
10,000 incoming requests using:
1. Naive Linear Regex search: O(N)
2. Radix Tree (Trie) traversal: O(K)
"""

import re
import time
from radix_router import RadixRouter


class LinearRegexRouter:
    def __init__(self):
        self.routes = []

    def add(self, method: str, path_pattern: str, handler):
        # Convert path like "/users/:id/orders" to regex r"^/users/(?P<id>[^/]+)/orders$"
        regex_pattern = "^" + re.sub(r":([a-zA-Z_]+)", r"(?P<\1>[^/]+)", path_pattern) + "$"
        compiled = re.compile(regex_pattern)
        self.routes.append((method.upper(), compiled, handler))

    def resolve(self, method: str, path: str):
        method = method.upper()
        for r_method, pattern, handler in self.routes:
            if r_method == method:
                match = pattern.match(path)
                if match:
                    return handler, match.groupdict(), 200
        return None, {}, 404


def run_benchmark():
    num_routes = 500
    iterations = 10_000

    linear_router = LinearRegexRouter()
    radix_router = RadixRouter()

    dummy_handler = lambda: "ok"

    # Register 500 routes
    for i in range(num_routes):
        path = f"/api/v1/resource_{i}/:id/action_{i}"
        linear_router.add("GET", path, dummy_handler)
        radix_router.add("GET", path, dummy_handler)

    # We test matching the LAST route (worst-case for linear scan)
    target_path = f"/api/v1/resource_{num_routes - 1}/42/action_{num_routes - 1}"

    print(f"🔬 Benchmarking {num_routes} registered routes with {iterations:,} request resolutions...")
    print(f"🎯 Target Path: {target_path}\n")

    # 1. Benchmark Linear Regex Router
    t0 = time.perf_counter()
    for _ in range(iterations):
        linear_router.resolve("GET", target_path)
    linear_duration = time.perf_counter() - t0

    # 2. Benchmark Radix Trie Router
    t0 = time.perf_counter()
    for _ in range(iterations):
        radix_router.resolve("GET", target_path)
    radix_duration = time.perf_counter() - t0

    speedup = linear_duration / radix_duration

    print(f"📊 RESULTS:")
    print(f"  • Linear Regex Router: {linear_duration:.4f} seconds (O(N) search)")
    print(f"  • Radix Tree Router:   {radix_duration:.4f} seconds (O(K) tree lookup)")
    print(f"  ⚡ Radix Trie is {speedup:.1f}x FASTER than Linear Regex!")


if __name__ == "__main__":
    run_benchmark()
