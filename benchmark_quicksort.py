"""
B*-Sort vs Quicksort Benchmark

Compares B*-Sort Final against various quicksort implementations:
1. Standard quicksort (recursive)
2. Iterative quicksort (stack-based)
3. Heuristic-guided quicksort (B*-Sort's version)
4. Python's sorted() (Timsort)
"""

import time
import random
from typing import List, Callable, Tuple
from dataclasses import dataclass

from bstar_final import bstar_sort, analyze, Heuristic


# =============================================================================
# Quicksort Implementations
# =============================================================================

def quicksort_recursive(arr: List[float], left: int = 0, right: int = None) -> None:
    """Standard recursive quicksort."""
    if right is None:
        right = len(arr) - 1
    
    if left < right:
        # Partition
        pivot = arr[right]
        i = left - 1
        for j in range(left, right):
            if arr[j] <= pivot:
                i += 1
                arr[i], arr[j] = arr[j], arr[i]
        arr[i + 1], arr[right] = arr[right], arr[i + 1]
        pivot_pos = i + 1
        
        # Recurse
        quicksort_recursive(arr, left, pivot_pos - 1)
        quicksort_recursive(arr, pivot_pos + 1, right)


def quicksort_iterative(arr: List[float]) -> None:
    """Iterative quicksort using explicit stack."""
    n = len(arr)
    if n <= 1:
        return
    
    stack = [(0, n - 1)]
    
    while stack:
        left, right = stack.pop()
        if left >= right:
            continue
        
        # Partition
        pivot = arr[right]
        i = left - 1
        for j in range(left, right):
            if arr[j] <= pivot:
                i += 1
                arr[i], arr[j] = arr[j], arr[i]
        arr[i + 1], arr[right] = arr[right], arr[i + 1]
        pivot_pos = i + 1
        
        # Push subarrays to stack
        if pivot_pos - left < right - pivot_pos:
            # Left is smaller, push right first
            if pivot_pos + 1 < right:
                stack.append((pivot_pos + 1, right))
            if left < pivot_pos - 1:
                stack.append((left, pivot_pos - 1))
        else:
            # Right is smaller, push left first
            if left < pivot_pos - 1:
                stack.append((left, pivot_pos - 1))
            if pivot_pos + 1 < right:
                stack.append((pivot_pos + 1, right))


def quicksort_median_of_three(arr: List[float]) -> None:
    """Quicksort with median-of-three pivot selection."""
    n = len(arr)
    if n <= 1:
        return
    
    stack = [(0, n - 1)]
    
    while stack:
        left, right = stack.pop()
        if left >= right or right - left < 16:
            continue
        
        # Median-of-three pivot
        mid = (left + right) // 2
        if arr[left] > arr[mid]:
            arr[left], arr[mid] = arr[mid], arr[left]
        if arr[left] > arr[right]:
            arr[left], arr[right] = arr[right], arr[left]
        if arr[mid] > arr[right]:
            arr[mid], arr[right] = arr[right], arr[mid]
        
        # Move median to end
        arr[mid], arr[right] = arr[right], arr[mid]
        pivot = arr[right]
        
        # Partition
        i = left - 1
        for j in range(left, right):
            if arr[j] <= pivot:
                i += 1
                arr[i], arr[j] = arr[j], arr[i]
        arr[i + 1], arr[right] = arr[right], arr[i + 1]
        pivot_pos = i + 1
        
        # Push subarrays
        if pivot_pos - left < right - pivot_pos:
            if pivot_pos + 1 < right:
                stack.append((pivot_pos + 1, right))
            if left < pivot_pos - 1:
                stack.append((left, pivot_pos - 1))
        else:
            if left < pivot_pos - 1:
                stack.append((left, pivot_pos - 1))
            if pivot_pos + 1 < right:
                stack.append((pivot_pos + 1, right))
    
    # Insertion sort for small subarrays
    for i in range(1, n):
        key = arr[i]
        j = i - 1
        while j >= 0 and arr[j] > key:
            arr[j + 1] = arr[j]
            j -= 1
        arr[j + 1] = key


def quicksort_heuristic(arr: List[float]) -> None:
    """B*-Sort's heuristic-guided quicksort."""
    n = len(arr)
    if n <= 1:
        return
    
    # Build heuristic
    stats = analyze(arr)
    h = Heuristic(stats)
    
    stack = [(0, n - 1)]
    
    while stack:
        left, right = stack.pop()
        if right - left < 16:
            # Insertion sort for small subarrays
            for i in range(left + 1, right + 1):
                key = arr[i]
                j = i - 1
                while j >= left and arr[j] > key:
                    arr[j + 1] = arr[j]
                    j -= 1
                arr[j + 1] = key
            continue
        
        if left >= right:
            continue
        
        # Heuristic-guided pivot selection
        mid_pos = (left + right) // 2
        fraction = (mid_pos - left) / (right - left) if right > left else 0.5
        estimated_pivot = h.min_v + fraction * h.range
        
        # Find element closest to estimated pivot
        pivot_idx = left
        min_diff = abs(arr[left] - estimated_pivot)
        for i in range(left + 1, right + 1):
            diff = abs(arr[i] - estimated_pivot)
            if diff < min_diff:
                min_diff = diff
                pivot_idx = i
        
        # Move pivot to end
        arr[pivot_idx], arr[right] = arr[right], arr[pivot_idx]
        pivot = arr[right]
        
        # Partition
        i = left - 1
        for j in range(left, right):
            if arr[j] <= pivot:
                i += 1
                arr[i], arr[j] = arr[j], arr[i]
        
        arr[i + 1], arr[right] = arr[right], arr[i + 1]
        pivot_final = i + 1
        
        # Push partitions
        if pivot_final - left < right - pivot_final:
            if pivot_final + 1 < right:
                stack.append((pivot_final + 1, right))
            if left < pivot_final - 1:
                stack.append((left, pivot_final - 1))
        else:
            if left < pivot_final - 1:
                stack.append((left, pivot_final - 1))
            if pivot_final + 1 < right:
                stack.append((pivot_final + 1, right))


# =============================================================================
# Benchmark Framework
# =============================================================================

@dataclass
class BenchmarkResult:
    algorithm: str
    test_case: str
    size: int
    time_ms: float
    correct: bool


def benchmark_algorithm(algo_func: Callable, arr: List[float], name: str) -> Tuple[float, bool]:
    """Run a single benchmark."""
    arr_copy = arr[:]
    expected = sorted(arr)
    
    try:
        start = time.perf_counter()
        if name == "Python sorted()":
            result = algo_func(arr_copy)
        else:
            algo_func(arr_copy)
            result = arr_copy
        elapsed = (time.perf_counter() - start) * 1000
        return elapsed, result == expected
    except RecursionError:
        return float('inf'), False
    except Exception as e:
        return float('inf'), False


def run_quicksort_benchmark():
    """Run comprehensive benchmark comparing quicksort variants."""
    
    print("=" * 100)
    print("B*-SORT VS QUICKSORT BENCHMARK")
    print("Comparing: B*-Sort, Recursive QS, Iterative QS, Median-of-3 QS, Heuristic QS, Python")
    print("=" * 100)
    
    # Test data generators
    def gen_random(n):
        return [random.randint(-n, n) for _ in range(n)]
    
    def gen_nearly_sorted(n):
        arr = list(range(n))
        for _ in range(max(1, n // 100)):
            i, j = random.randint(0, n-1), random.randint(0, n-1)
            arr[i], arr[j] = arr[j], arr[i]
        return arr
    
    def gen_reversed(n):
        return list(range(n, 0, -1))
    
    def gen_sorted(n):
        return list(range(n))
    
    def gen_duplicates(n):
        return [random.choice(range(10)) for _ in range(n)]
    
    def gen_sawtooth(n):
        return (list(range(n // 4)) * 5)[:n]
    
    def gen_uniform_float(n):
        return [random.random() for _ in range(n)]
    
    def gen_pipe_organ(n):
        half = n // 2
        return list(range(half)) + list(range(half, 0, -1))
    
    def gen_worst_case_qs(n):
        """Worst case for standard quicksort (already sorted with last element as pivot)."""
        return list(range(n))
    
    test_cases = [
        ("Random Integers", gen_random),
        ("Nearly Sorted", gen_nearly_sorted),
        ("Reversed", gen_reversed),
        ("Already Sorted", gen_sorted),
        ("Many Duplicates", gen_duplicates),
        ("Sawtooth Pattern", gen_sawtooth),
        ("Uniform Floats", gen_uniform_float),
        ("Pipe Organ", gen_pipe_organ),
        ("Worst Case QS", gen_worst_case_qs),  # Worst for standard quicksort
    ]
    
    sizes = [100, 1000, 5000, 10000]
    
    # Algorithms to test
    algorithms = [
        ("B*-Sort Final", lambda x: bstar_sort(x)),
        ("Recursive QS", lambda x: quicksort_recursive(x)),
        ("Iterative QS", lambda x: quicksort_iterative(x)),
        ("Median-of-3 QS", lambda x: quicksort_median_of_three(x)),
        ("Heuristic QS", lambda x: quicksort_heuristic(x)),
        ("Python sorted()", lambda x: sorted(x)),
    ]
    
    # Collect results
    all_results = []
    
    for size in sizes:
        print(f"\n{'='*100}")
        print(f"ARRAY SIZE: {size:,}")
        print(f"{'='*100}")
        
        for test_name, gen_func in test_cases:
            arr = gen_func(size)
            
            print(f"\n  {test_name}:")
            sample = str(arr[:5]) + "..." if len(arr) > 5 else str(arr)
            print(f"    Sample: {sample}")
            
            results_row = {"test": test_name, "size": size}
            
            for algo_name, algo_func in algorithms:
                time_ms, correct = benchmark_algorithm(algo_func, arr, algo_name)
                results_row[algo_name] = time_ms
                
                if time_ms == float('inf'):
                    print(f"    {algo_name:<20}: {'FAIL':>10} (recursion/stack overflow)")
                else:
                    status = "✓" if correct else "✗"
                    print(f"    {algo_name:<20}: {time_ms:10.2f}ms {status}")
            
            all_results.append(results_row)
    
    # Summary table
    print("\n" + "=" * 100)
    print("SUMMARY TABLE - WORST CASE TIMINGS (ms)")
    print("=" * 100)
    
    # Get worst case for each algorithm
    summary = {}
    for algo_name, _ in algorithms:
        summary[algo_name] = max([r.get(algo_name, 0) for r in all_results])
    
    # Sort by B*-Sort performance
    sorted_algos = sorted(summary.items(), key=lambda x: x[1])
    
    print(f"\n{'Algorithm':<20} {'Worst Case':>12}")
    print("-" * 35)
    for algo_name, worst_time in sorted_algos:
        if worst_time == float('inf'):
            print(f"{algo_name:<20} {'FAIL':>12}")
        else:
            print(f"{algo_name:<20} {worst_time:12.2f}")
    
    # Performance comparison table
    print("\n" + "=" * 100)
    print("PERFORMANCE COMPARISON AT n=10,000")
    print("=" * 100)
    
    results_10k = [r for r in all_results if r["size"] == 10000]
    
    print(f"\n{'Test Case':<20} {'B*-Sort':>10} {'Rec QS':>10} {'Iter QS':>10} {'Med-3 QS':>10} {'Heur QS':>10} {'Python':>10}")
    print("-" * 90)
    
    for r in results_10k:
        def fmt(val):
            return "FAIL" if val == float('inf') else f"{val:10.2f}"
        
        print(f"{r['test']:<20} {fmt(r.get('B*-Sort Final', 0))} {fmt(r.get('Recursive QS', 0))} "
              f"{fmt(r.get('Iterative QS', 0))} {fmt(r.get('Median-of-3 QS', 0))} "
              f"{fmt(r.get('Heuristic QS', 0))} {fmt(r.get('Python sorted()', 0))}")
    
    # Speedup analysis
    print("\n" + "=" * 100)
    print("SPEEDUP ANALYSIS (B*-Sort vs others, at n=10,000)")
    print("=" * 100)
    
    for r in results_10k:
        bstar_time = r.get('B*-Sort Final', 0)
        if bstar_time == 0 or bstar_time == float('inf'):
            continue
        
        print(f"\n  {r['test']}:")
        for algo_name, _ in algorithms:
            if algo_name == 'B*-Sort Final':
                continue
            other_time = r.get(algo_name, 0)
            if other_time > 0 and other_time != float('inf'):
                ratio = other_time / bstar_time
                bar = "█" * int(min(50, ratio))
                print(f"    vs {algo_name:<15}: {ratio:.2f}x {bar}")
    
    # Recursion depth analysis
    print("\n" + "=" * 100)
    print("RECURSION DEPTH ANALYSIS")
    print("=" * 100)
    
    print("\nTesting recursion limits (n=10000):")
    
    # Test recursive quicksort on different patterns
    test_patterns = [
        ("Random", gen_random(10000)),
        ("Sorted", gen_sorted(10000)),
        ("Reversed", gen_reversed(10000)),
    ]
    
    for pattern_name, test_arr in test_patterns:
        print(f"\n  {pattern_name}:")
        
        # Test recursive quicksort
        try:
            import sys
            old_limit = sys.getrecursionlimit()
            sys.setrecursionlimit(100000)
            
            arr_copy = test_arr[:]
            start = time.perf_counter()
            quicksort_recursive(arr_copy)
            elapsed = (time.perf_counter() - start) * 1000
            print(f"    Recursive QS: {elapsed:.2f}ms ✓")
            
            sys.setrecursionlimit(old_limit)
        except RecursionError:
            print(f"    Recursive QS: FAIL (recursion limit)")
        except Exception as e:
            print(f"    Recursive QS: FAIL ({e})")
        
        # Test iterative quicksort
        try:
            arr_copy = test_arr[:]
            start = time.perf_counter()
            quicksort_iterative(arr_copy)
            elapsed = (time.perf_counter() - start) * 1000
            print(f"    Iterative QS: {elapsed:.2f}ms ✓")
        except Exception as e:
            print(f"    Iterative QS: FAIL ({e})")
    
    print("\n" + "=" * 100)
    print("BENCHMARK COMPLETE")
    print("=" * 100)


if __name__ == "__main__":
    run_quicksort_benchmark()
