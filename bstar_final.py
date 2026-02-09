"""
B*-Sort Final: Heuristic-Guided Iterative Sorting Algorithm

Combines the best of v1, v2, v3 into a single optimized implementation.
Key features:
- Fully ITERATIVE (no recursion) - uses DP-table/stack approach
- O(n) statistical analysis to build heuristic
- Heuristic h(element) estimates ideal position (like A* search)
- Adaptive strategy selection based on data characteristics

Author: B*-Sort Research
"""

import math
from typing import List, Tuple, Dict
from dataclasses import dataclass


# =============================================================================
# Phase 1: Statistical Analysis (O(n) - builds the "map")
# =============================================================================

@dataclass
class Stats:
    """Statistical profile of the array."""
    n: int
    min_val: float
    max_val: float
    range_val: float
    mean: float
    std_dev: float
    presortedness: float      # 0=random, 1=sorted
    inversions_est: float
    run_count: int
    longest_run: int
    avg_run_len: float
    is_uniform: bool
    entropy: float
    unique_ratio: float


def analyze(arr: List[float]) -> Stats:
    """O(n) single-pass statistical analysis."""
    n = len(arr)
    if n == 0:
        return Stats(0, 0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, True, 0, 1.0)
    if n == 1:
        return Stats(1, arr[0], arr[0], 0, arr[0], 0, 1.0, 0, 1, 1, 1, True, 0, 1.0)
    
    # Single pass
    min_v = max_v = total = arr[0]
    sorted_pairs = 0
    run_count = 1
    current_run = 1
    longest_run = 1
    
    # Welford's algorithm for variance
    mean_acc = arr[0]
    m2 = 0.0
    
    # Sampling for duplicates/entropy
    step = max(1, n // 500)
    seen = set()
    
    for i in range(1, n):
        v = arr[i]
        min_v = min(min_v, v)
        max_v = max(max_v, v)
        total += v
        
        # Variance
        delta = v - mean_acc
        mean_acc += delta / (i + 1)
        m2 += delta * (v - mean_acc)
        
        # Presortedness
        if v >= arr[i-1]:
            sorted_pairs += 1
            current_run += 1
            longest_run = max(longest_run, current_run)
        else:
            run_count += 1
            current_run = 1
        
        # Sampling
        if i % step == 0:
            seen.add(v)
    
    range_val = max_v - min_v
    mean = total / n
    var = m2 / n if n > 1 else 0
    std_dev = math.sqrt(var)
    presortedness = sorted_pairs / (n - 1)
    inversions_est = (n * (n-1) / 4) * (1 - presortedness)
    avg_run_len = n / run_count if run_count > 0 else n
    
    # Uniformity
    expected_var = (range_val ** 2) / 12 if range_val > 0 else 0
    is_uniform = abs(var - expected_var) < expected_var * 0.5 if expected_var > 0 else True
    
    # Entropy
    unique_ratio = len(seen) / (n // step) if n > step else 1.0
    entropy = math.log2(len(seen)) if len(seen) > 1 else 0
    
    return Stats(
        n=n, min_val=min_v, max_val=max_v, range_val=range_val,
        mean=mean, std_dev=std_dev, presortedness=presortedness,
        inversions_est=inversions_est, run_count=run_count,
        longest_run=longest_run, avg_run_len=avg_run_len,
        is_uniform=is_uniform, entropy=entropy, unique_ratio=unique_ratio
    )


# =============================================================================
# Phase 2: Heuristic Function (like A*'s h(n))
# =============================================================================

class Heuristic:
    """Heuristic calculator - estimates ideal position for each element."""
    
    def __init__(self, stats: Stats):
        self.n = stats.n
        self.min_v = stats.min_val
        self.range = stats.range_val if stats.range_val > 0 else 1
    
    def ideal_position(self, value: float) -> int:
        """Estimate where this element should be in sorted order."""
        if self.n <= 1:
            return 0
        normalized = (value - self.min_v) / self.range
        normalized = max(0.0, min(1.0, normalized))
        return int(normalized * (self.n - 1))
    
    def bucket_index(self, value: float, num_buckets: int) -> int:
        """Map element to bucket using heuristic."""
        normalized = (value - self.min_v) / self.range
        normalized = max(0.0, min(1.0, normalized))
        return min(num_buckets - 1, int(normalized * num_buckets))


# =============================================================================
# Phase 3: Iterative Sorting Algorithms (NO RECURSION)
# =============================================================================

def insertion_sort(arr: List[float], left: int = 0, right: int = None) -> None:
    """Iterative insertion sort. O(n²) worst, O(n) for nearly sorted."""
    if right is None:
        right = len(arr) - 1
    
    for i in range(left + 1, right + 1):
        key = arr[i]
        j = i - 1
        while j >= left and arr[j] > key:
            arr[j + 1] = arr[j]
            j -= 1
        arr[j + 1] = key


def counting_sort(arr: List[int]) -> List[int]:
    """Counting sort for integers. O(n + k)."""
    if not arr:
        return arr
    
    min_val = min(arr)
    max_val = max(arr)
    range_val = max_val - min_val + 1
    
    # DP table: count[i] = frequency of (i + min_val)
    count = [0] * range_val
    for val in arr:
        count[val - min_val] += 1
    
    # Build result iteratively
    result = []
    for i in range(range_val):
        result.extend([i + min_val] * count[i])
    
    return result


def radix_sort(arr: List[int]) -> List[int]:
    """Iterative LSD Radix sort. O(d * n)."""
    if not arr:
        return arr
    
    # Separate negatives and positives
    negatives = [-x for x in arr if x < 0]
    positives = [x for x in arr if x >= 0]
    
    def radix_positive(nums: List[int]) -> List[int]:
        if not nums:
            return nums
        max_val = max(nums)
        exp = 1
        # Iterative digit-by-digit processing
        while max_val // exp > 0:
            # Counting sort by current digit
            output = [0] * len(nums)
            count = [0] * 10
            
            for val in nums:
                idx = (val // exp) % 10
                count[idx] += 1
            
            for i in range(1, 10):
                count[i] += count[i - 1]
            
            for i in range(len(nums) - 1, -1, -1):
                idx = (nums[i] // exp) % 10
                output[count[idx] - 1] = nums[i]
                count[idx] -= 1
            
            nums = output
            exp *= 10
        return nums
    
    sorted_neg = radix_positive(negatives)
    sorted_pos = radix_positive(positives)
    
    return [-x for x in reversed(sorted_neg)] + sorted_pos


def heuristic_bucket_sort(arr: List[float], h: Heuristic) -> List[float]:
    """
    Bucket sort using heuristic for placement.
    Each element goes to bucket[h.ideal_position(element)].
    Fully iterative.
    """
    n = len(arr)
    if n <= 1:
        return arr[:]
    
    num_buckets = max(1, int(math.sqrt(n)))
    buckets: List[List[float]] = [[] for _ in range(num_buckets)]
    
    # Place elements using heuristic
    for val in arr:
        bucket_idx = h.bucket_index(val, num_buckets)
        buckets[bucket_idx].append(val)
    
    # Sort each bucket with insertion sort (iterative)
    for bucket in buckets:
        insertion_sort(bucket)
    
    # Concatenate
    result = []
    for bucket in buckets:
        result.extend(bucket)
    
    return result


def iterative_merge_sort(arr: List[float]) -> None:
    """
    Bottom-up iterative merge sort using DP-table approach.
    No recursion - uses width-doubling technique.
    """
    n = len(arr)
    if n <= 1:
        return
    
    # DP table: temp array for merging
    temp = [0.0] * n
    
    # Bottom-up: start with width=1, double each iteration
    width = 1
    while width < n:
        # Merge pairs of subarrays of size 'width'
        left = 0
        while left < n:
            mid = min(left + width, n)
            right = min(left + 2 * width, n)
            
            # Merge arr[left:mid] and arr[mid:right]
            i, j, k = left, mid, left
            
            while i < mid and j < right:
                if arr[i] <= arr[j]:
                    temp[k] = arr[i]
                    i += 1
                else:
                    temp[k] = arr[j]
                    j += 1
                k += 1
            
            while i < mid:
                temp[k] = arr[i]
                i += 1
                k += 1
            
            while j < right:
                temp[k] = arr[j]
                j += 1
                k += 1
            
            left += 2 * width
        
        # Copy back
        for i in range(n):
            arr[i] = temp[i]
        
        width *= 2


def run_aware_merge_sort(arr: List[float]) -> None:
    """
    Iterative run-aware merge sort (like Timsort).
    Detects natural runs, then merges them iteratively.
    """
    n = len(arr)
    if n <= 1:
        return
    
    # Phase 1: Detect runs (iterative)
    runs = []  # List of (start, end) tuples
    i = 0
    while i < n:
        run_start = i
        if i + 1 < n:
            if arr[i + 1] >= arr[i]:
                # Ascending run
                while i + 1 < n and arr[i + 1] >= arr[i]:
                    i += 1
            else:
                # Descending run - reverse it
                while i + 1 < n and arr[i + 1] < arr[i]:
                    i += 1
                # Reverse in place (iterative)
                left, right = run_start, i
                while left < right:
                    arr[left], arr[right] = arr[right], arr[left]
                    left += 1
                    right -= 1
        runs.append((run_start, i))
        i += 1
    
    # Phase 2: Merge runs iteratively (bottom-up)
    while len(runs) > 1:
        new_runs = []
        j = 0
        while j < len(runs):
            if j + 1 < len(runs):
                # Merge runs[j] and runs[j+1]
                start1, end1 = runs[j]
                start2, end2 = runs[j + 1]
                
                # Merge into temp
                merged = []
                i1, i2 = start1, start2
                while i1 <= end1 and i2 <= end2:
                    if arr[i1] <= arr[i2]:
                        merged.append(arr[i1])
                        i1 += 1
                    else:
                        merged.append(arr[i2])
                        i2 += 1
                while i1 <= end1:
                    merged.append(arr[i1])
                    i1 += 1
                while i2 <= end2:
                    merged.append(arr[i2])
                    i2 += 1
                
                # Copy back
                for k, val in enumerate(merged):
                    arr[start1 + k] = val
                
                new_runs.append((start1, end2))
                j += 2
            else:
                new_runs.append(runs[j])
                j += 1
        runs = new_runs


def iterative_quicksort(arr: List[float], h: Heuristic) -> None:
    """
    Iterative quicksort with heuristic-guided pivot selection.
    Uses explicit stack instead of recursion.
    """
    n = len(arr)
    if n <= 1:
        return
    
    # Stack stores (left, right) pairs to process
    stack = [(0, n - 1)]
    
    while stack:
        left, right = stack.pop()
        
        if right - left < 16:
            # Small partition: insertion sort
            insertion_sort(arr, left, right)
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
        
        # Push partitions to stack (smaller first for better cache)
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
# Main B*-Sort Final Interface
# =============================================================================

def bstar_sort(arr: List[float], verbose: bool = False) -> List[float]:
    """
    B*-Sort Final: Heuristic-guided iterative sorting.
    
    Combines the best strategies:
    1. Analyze data in O(n) to build heuristic
    2. Select optimal strategy based on data characteristics
    3. Execute using fully iterative algorithms (no recursion)
    """
    n = len(arr)
    if n <= 1:
        return arr[:]
    
    # Phase 1: Analyze
    stats = analyze(arr)
    h = Heuristic(stats)
    
    if verbose:
        print(f"B*-Sort Final Analysis:")
        print(f"  n={stats.n}, range=[{stats.min_val:.2f}, {stats.max_val:.2f}]")
        print(f"  presortedness={stats.presortedness:.1%}, runs={stats.run_count}")
        print(f"  avg_run_len={stats.avg_run_len:.1f}, inversions={stats.inversions_est:.0f}")
    
    result = arr[:]
    
    # Phase 2: Strategy selection
    if n <= 64:
        if verbose:
            print(f"  Strategy: INSERTION (small array)")
        insertion_sort(result)
    
    elif stats.presortedness >= 0.99 and stats.run_count <= 3:
        if verbose:
            print(f"  Strategy: INSERTION (nearly sorted)")
        insertion_sort(result)
    
    elif stats.avg_run_len >= 16:
        if verbose:
            print(f"  Strategy: RUN_MERGE (good runs)")
        run_aware_merge_sort(result)
    
    elif stats.range_val < n and all(isinstance(x, int) or (isinstance(x, float) and x.is_integer()) for x in arr[:min(100, n)]):
        if verbose:
            print(f"  Strategy: COUNTING (small integer range)")
        result = counting_sort([int(x) for x in arr])
        result = [float(x) if isinstance(arr[0], float) else x for x in result]
    
    else:
        if verbose:
            print(f"  Strategy: HEURISTIC_BUCKET (default)")
        result = heuristic_bucket_sort(result, h)
    
    return result


# Alias
def sort(arr: List[float], verbose: bool = False) -> List[float]:
    return bstar_sort(arr, verbose)


# =============================================================================
# Comprehensive Benchmark
# =============================================================================

def run_comprehensive_benchmark():
    """Run comprehensive benchmark comparing all versions."""
    import time
    import random
    
    print("=" * 100)
    print("B*-SORT COMPREHENSIVE BENCHMARK")
    print("Comparing: v1 (bstar_sort.py), v2, v3, Final, Python sorted()")
    print("=" * 100)
    
    # Import other versions
    try:
        from bstar_sort import bstar_sort as bstar_v1
    except:
        bstar_v1 = None
    
    try:
        from bstar_sort_v2 import bstar_sort as bstar_v2
    except:
        bstar_v2 = None
    
    try:
        from bstar_sort_v3 import bstar_sort as bstar_v3
    except:
        bstar_v3 = None
    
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
    
    test_cases = [
        ("Random Integers", gen_random),
        ("Nearly Sorted", gen_nearly_sorted),
        ("Reversed", gen_reversed),
        ("Already Sorted", gen_sorted),
        ("Many Duplicates", gen_duplicates),
        ("Sawtooth Pattern", gen_sawtooth),
        ("Uniform Floats", gen_uniform_float),
        ("Pipe Organ", gen_pipe_organ),
    ]
    
    sizes = [100, 1000, 10000]
    
    # Collect all results
    all_results = []
    
    for size in sizes:
        print(f"\n{'='*100}")
        print(f"ARRAY SIZE: {size:,}")
        print(f"{'='*100}")
        
        for test_name, gen_func in test_cases:
            arr = gen_func(size)
            expected = sorted(arr)
            
            results = {"test": test_name, "size": size}
            
            # Sample array
            sample = arr[:8]
            sample_str = str(sample[:5]) + "..." if len(arr) > 5 else str(sample)
            
            print(f"\n  {test_name}:")
            print(f"    Sample: {sample_str}")
            
            # Test each version
            algorithms = [
                ("Final", bstar_sort),
                ("v3", bstar_v3),
                ("v2", bstar_v2),
                ("v1", bstar_v1),
                ("Python", sorted),
            ]
            
            for algo_name, algo_func in algorithms:
                if algo_func is None:
                    results[algo_name] = ("N/A", False)
                    continue
                
                try:
                    arr_copy = arr[:]
                    start = time.perf_counter()
                    if algo_name == "Python":
                        result = sorted(arr_copy)
                    else:
                        result = algo_func(arr_copy)
                    elapsed = (time.perf_counter() - start) * 1000
                    
                    correct = result == expected
                    results[algo_name] = (elapsed, correct)
                except Exception as e:
                    results[algo_name] = (f"ERR: {e}", False)
            
            all_results.append(results)
            
            # Print row
            row = f"    "
            for algo_name, _ in algorithms:
                if algo_name in results:
                    val = results[algo_name]
                    if isinstance(val[0], float):
                        status = "✓" if val[1] else "✗"
                        row += f"{algo_name}: {val[0]:8.2f}ms {status}  "
                    else:
                        row += f"{algo_name}: {val[0]}  "
            print(row)
    
    # Summary table sorted by worst-case timing
    print("\n" + "=" * 100)
    print("SUMMARY TABLE (sorted by Final worst-case timing)")
    print("=" * 100)
    
    # Group by test case
    test_summary = {}
    for r in all_results:
        test = r["test"]
        if test not in test_summary:
            test_summary[test] = {"Final": [], "v3": [], "v2": [], "v1": [], "Python": []}
        for algo in ["Final", "v3", "v2", "v1", "Python"]:
            if algo in r and isinstance(r[algo][0], float):
                test_summary[test][algo].append(r[algo][0])
    
    # Calculate max (worst-case) for each
    summary_rows = []
    for test, times in test_summary.items():
        row = {"test": test}
        for algo in ["Final", "v3", "v2", "v1", "Python"]:
            if times[algo]:
                row[algo] = max(times[algo])
            else:
                row[algo] = float('inf')
        summary_rows.append(row)
    
    # Sort by Final worst-case
    summary_rows.sort(key=lambda x: x.get("Final", float('inf')))
    
    # Print table
    print(f"\n{'Test Case':<20} {'Final':>12} {'v3':>12} {'v2':>12} {'v1':>12} {'Python':>12}")
    print("-" * 80)
    for row in summary_rows:
        def fmt(v):
            if v == float('inf'):
                return "N/A"
            return f"{v:.2f}ms"
        print(f"{row['test']:<20} {fmt(row.get('Final', 0)):>12} {fmt(row.get('v3', 0)):>12} "
              f"{fmt(row.get('v2', 0)):>12} {fmt(row.get('v1', 0)):>12} {fmt(row.get('Python', 0)):>12}")
    
    # Speedup analysis
    print("\n" + "=" * 100)
    print("SPEEDUP ANALYSIS (Final vs Python, at n=10000)")
    print("=" * 100)
    
    for r in all_results:
        if r["size"] == 10000:
            test = r["test"]
            final_time = r.get("Final", (0, False))[0]
            python_time = r.get("Python", (0, False))[0]
            if isinstance(final_time, float) and isinstance(python_time, float) and final_time > 0:
                ratio = python_time / final_time
                bar = "█" * int(min(50, ratio * 10))
                print(f"  {test:<20}: {ratio:.2f}x {bar}")
    
    print("\n" + "=" * 100)
    print("BENCHMARK COMPLETE")
    print("=" * 100)


# =============================================================================
# Demo
# =============================================================================

if __name__ == "__main__":
    import random
    
    print("=" * 70)
    print("B*-Sort Final: Fully Iterative Heuristic-Guided Sorting")
    print("=" * 70)
    
    # Quick correctness tests
    print("\nCorrectness Tests:")
    tests = [
        ("Empty", []),
        ("Single", [42]),
        ("Two", [2, 1]),
        ("Small", [3, 1, 4, 1, 5, 9, 2, 6]),
        ("Negative", [-5, -2, -8, -1]),
        ("Floats", [3.14, 2.71, 1.41]),
    ]
    
    all_pass = True
    for name, arr in tests:
        result = bstar_sort(arr)
        expected = sorted(arr)
        passed = result == expected
        all_pass = all_pass and passed
        print(f"  {'✓' if passed else '✗'} {name}: {arr} -> {result}")
    
    print(f"\n{'All tests passed!' if all_pass else 'Some tests failed!'}")
    
    # Run comprehensive benchmark
    print("\n")
    run_comprehensive_benchmark()
