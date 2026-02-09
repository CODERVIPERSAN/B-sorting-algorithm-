"""
Why Timsort is Faster Than Other Sorting Algorithms

Timsort (Python's sorted()) is a hybrid adaptive sorting algorithm that combines:
1. Merge sort's stability
2. Insertion sort's speed on small arrays
3. Natural run detection and merging
4. Optimizations for real-world data patterns

This analysis demonstrates Timsort's key advantages through benchmarks and
visualizations of its adaptive behavior.
"""

import time
import random
from typing import List, Tuple
from dataclasses import dataclass


# =============================================================================
# Timsort-like Implementation (Simplified)
# =============================================================================

def timsort_like_simplified(arr: List[float]) -> List[float]:
    """
    Simplified Timsort implementation showing key concepts:
    1. Detect natural runs
    2. Use insertion sort for small runs
    3. Merge runs efficiently
    """
    n = len(arr)
    if n <= 1:
        return arr[:]
    
    # Phase 1: Detect natural runs
    runs = []
    i = 0
    MIN_RUN = 32  # Minimum run length (Timsort uses 32)
    
    while i < n:
        run_start = i
        
        # Find run
        if i + 1 < n:
            if arr[i + 1] >= arr[i]:
                # Ascending run
                while i + 1 < n and arr[i + 1] >= arr[i]:
                    i += 1
            else:
                # Descending run - reverse it
                while i + 1 < n and arr[i + 1] < arr[i]:
                    i += 1
                # Reverse in place
                left, right = run_start, i
                while left < right:
                    arr[left], arr[right] = arr[right], arr[left]
                    left += 1
                    right -= 1
        
        run_end = i
        
        # If run is too short, extend it using insertion sort
        if run_end - run_start + 1 < MIN_RUN:
            run_end = min(run_start + MIN_RUN - 1, n - 1)
            # Insertion sort on this extended run
            for j in range(run_start + 1, run_end + 1):
                key = arr[j]
                k = j - 1
                while k >= run_start and arr[k] > key:
                    arr[k + 1] = arr[k]
                    k -= 1
                arr[k + 1] = key
        
        runs.append((run_start, run_end))
        i += 1
    
    # Phase 2: Merge runs using Timsort's merge strategy
    # Timsort uses a sophisticated merge pattern, we'll use a simplified version
    while len(runs) > 1:
        new_runs = []
        
        for j in range(0, len(runs), 2):
            if j + 1 < len(runs):
                # Merge runs[j] and runs[j+1]
                start1, end1 = runs[j]
                start2, end2 = runs[j + 1]
                
                # Merge into temp array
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
            else:
                new_runs.append(runs[j])
        
        runs = new_runs
    
    return arr


# =============================================================================
# Other Sorting Algorithms for Comparison
# =============================================================================

def quicksort(arr: List[float]) -> List[float]:
    """Standard quicksort."""
    if len(arr) <= 1:
        return arr[:]
    
    pivot = arr[len(arr) // 2]
    left = [x for x in arr if x < pivot]
    middle = [x for x in arr if x == pivot]
    right = [x for x in arr if x > pivot]
    
    return quicksort(left) + middle + quicksort(right)


def mergesort(arr: List[float]) -> List[float]:
    """Standard merge sort."""
    if len(arr) <= 1:
        return arr[:]
    
    mid = len(arr) // 2
    left = mergesort(arr[:mid])
    right = mergesort(arr[mid:])
    
    # Merge
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    
    result.extend(left[i:])
    result.extend(right[j:])
    return result


def heapsort(arr: List[float]) -> List[float]:
    """Heap sort."""
    def heapify(arr, n, i):
        largest = i
        left = 2 * i + 1
        right = 2 * i + 2
        
        if left < n and arr[left] > arr[largest]:
            largest = left
        if right < n and arr[right] > arr[largest]:
            largest = right
        
        if largest != i:
            arr[i], arr[largest] = arr[largest], arr[i]
            heapify(arr, n, largest)
    
    n = len(arr)
    
    # Build max heap
    for i in range(n // 2 - 1, -1, -1):
        heapify(arr, n, i)
    
    # Extract elements
    for i in range(n - 1, 0, -1):
        arr[0], arr[i] = arr[i], arr[0]
        heapify(arr, i, 0)
    
    return arr


# =============================================================================
# Test Data Generators
# =============================================================================

def gen_random(n: int) -> List[int]:
    """Random data - worst case for most algorithms."""
    return [random.randint(-n, n) for _ in range(n)]


def gen_nearly_sorted(n: int) -> List[int]:
    """Nearly sorted - Timsort's specialty."""
    arr = list(range(n))
    # Make a few random swaps
    for _ in range(max(1, n // 100)):
        i, j = random.randint(0, n-1), random.randint(0, n-1)
        arr[i], arr[j] = arr[j], arr[i]
    return arr


def gen_reversed(n: int) -> List[int]:
    """Reversed - Timsort handles this well."""
    return list(range(n, 0, -1))


def gen_with_runs(n: int) -> List[int]:
    """Data with natural runs - Timsort's ideal case."""
    runs = []
    run_length = n // 10
    for i in range(10):
        start = i * run_length
        run = list(range(start, start + run_length))
        if i % 2 == 1:
            run.reverse()  # Some descending runs
        runs.extend(run)
    return runs[:n]


def gen_realistic(n: int) -> List[int]:
    """Realistic data pattern (like timestamps, etc.)."""
    # Mostly sorted with occasional outliers
    arr = list(range(n))
    for _ in range(n // 20):
        i = random.randint(0, n-1)
        arr[i] = random.randint(-n, n)
    return arr


# =============================================================================
# Benchmark Framework
# =============================================================================

def benchmark_algorithm(func, arr, name):
    """Benchmark a single algorithm."""
    arr_copy = arr[:]
    expected = sorted(arr)
    
    try:
        start = time.perf_counter()
        if name == "Python sorted()":
            result = func(arr_copy)
        else:
            result = func(arr_copy)
        elapsed = (time.perf_counter() - start) * 1000
        return elapsed, result == expected
    except Exception as e:
        return float('inf'), False


def analyze_timsort_advantages():
    """Demonstrate Timsort's key advantages."""
    
    print("=" * 80)
    print("WHY TIMSORT IS FASTER THAN OTHER SORTING ALGORITHMS")
    print("=" * 80)
    
    print("\n1. ADAPTIVE NATURE - Detects and exploits existing order")
    print("-" * 60)
    
    # Test on nearly sorted data
    sizes = [1000, 5000, 10000]
    
    for size in sizes:
        print(f"\nArray size: {size:,}")
        print("-" * 40)
        
        test_cases = [
            ("Random", gen_random),
            ("Nearly Sorted", gen_nearly_sorted),
            ("Reversed", gen_reversed),
            ("With Runs", gen_with_runs),
            ("Realistic", gen_realistic),
        ]
        
        algorithms = [
            ("Python sorted()", sorted),
            ("Timsort-like", timsort_like_simplified),
            ("Quicksort", quicksort),
            ("Merge Sort", mergesort),
            ("Heap Sort", heapsort),
        ]
        
        for test_name, gen_func in test_cases:
            arr = gen_func(size)
            print(f"\n  {test_name}:")
            
            # Analyze the data
            sorted_pairs = sum(1 for i in range(len(arr)-1) if arr[i] <= arr[i+1])
            presortedness = sorted_pairs / (len(arr) - 1) if len(arr) > 1 else 1.0
            print(f"    Presortedness: {presortedness:.1%}")
            
            for algo_name, algo_func in algorithms:
                time_ms, correct = benchmark_algorithm(algo_func, arr, algo_name)
                if time_ms == float('inf'):
                    print(f"    {algo_name:<15}: FAIL")
                else:
                    status = "✓" if correct else "✗"
                    print(f"    {algo_name:<15}: {time_ms:8.2f}ms {status}")
    
    print("\n" + "=" * 80)
    print("2. KEY TIMSORT ADVANTAGES")
    print("=" * 80)
    
    print("\n✓ Natural Run Detection:")
    print("   - Detects ascending/descending runs in O(n)")
    print("   - Reverses descending runs to make them ascending")
    print("   - Exploits existing order instead of destroying it")
    
    print("\n✓ Insertion Sort for Small Arrays:")
    print("   - Uses insertion sort for runs < 32 elements")
    print("   - Insertion sort is O(n) for nearly sorted data")
    print("   - Lower overhead than recursive divide-and-conquer")
    
    print("\n✓ Smart Merge Strategy:")
    print("   - Merges runs in a balanced way (like merge sort)")
    print("   - Uses galloping mode for highly unbalanced merges")
    print("   - Minimizes memory moves and comparisons")
    
    print("\n✓ Optimized for Real-World Data:")
    print("   - Real data often has partial order (timestamps, logs, etc.)")
    print("   - Timsort adapts to these patterns automatically")
    print("   - No need to know data characteristics in advance")
    
    print("\n✓ Stable and In-Place:")
    print("   - Stable sort (preserves order of equal elements)")
    print("   - Uses O(n) auxiliary space (not O(n log n) like naive merge sort)")
    print("   - Optimized for cache locality")
    
    print("\n" + "=" * 80)
    print("3. PERFORMANCE COMPARISON")
    print("=" * 80)
    
    # Detailed comparison
    size = 10000
    test_cases = [
        ("Random", gen_random),
        ("Nearly Sorted", gen_nearly_sorted),
        ("Reversed", gen_reversed),
        ("With Runs", gen_with_runs),
    ]
    
    print(f"\nDetailed comparison at n={size:,}:")
    print("-" * 60)
    
    for test_name, gen_func in test_cases:
        print(f"\n{test_name}:")
        arr = gen_func(size)
        
        # Count runs
        runs = 1
        for i in range(1, len(arr)):
            if arr[i] < arr[i-1]:
                runs += 1
        
        avg_run_len = len(arr) / runs
        print(f"  Runs: {runs}, Avg length: {avg_run_len:.1f}")
        
        algorithms = [
            ("Python sorted()", sorted),
            ("Timsort-like", timsort_like_simplified),
            ("Quicksort", quicksort),
            ("Merge Sort", mergesort),
        ]
        
        results = []
        for algo_name, algo_func in algorithms:
            time_ms, correct = benchmark_algorithm(algo_func, arr, algo_name)
            if time_ms != float('inf') and correct:
                results.append((algo_name, time_ms))
        
        # Sort by time
        results.sort(key=lambda x: x[1])
        
        for i, (algo_name, time_ms) in enumerate(results):
            if i == 0:
                print(f"  🥇 {algo_name:<15}: {time_ms:8.2f}ms (fastest)")
            else:
                speedup = results[0][1] / time_ms if time_ms > 0 else 0
                print(f"    {algo_name:<15}: {time_ms:8.2f}ms ({speedup:.2f}x slower)")
    
    print("\n" + "=" * 80)
    print("4. WHY PYTHON CHOSE TIMSORT")
    print("=" * 80)
    
    print("\n• Real-world data is rarely random:")
    print("  - Logs are chronologically ordered")
    print("  - User IDs often have clustering")
    print("  - Financial data has temporal patterns")
    
    print("\n• Timsort's adaptive nature gives:")
    print("  - O(n) on already sorted data")
    print("  - O(n log n) on random data (same as others)")
    print("  - Better constant factors in practice")
    
    print("\n• Memory efficiency:")
    print("  - Uses temporary storage only during merges")
    print("  - Optimized for modern CPU caches")
    print("  - Minimal data movement")
    
    print("\n" + "=" * 80)
    print("CONCLUSION")
    print("=" * 80)
    print("\nTimsort is faster because it's ADAPTIVE - it analyzes the data")
    print("and chooses the optimal strategy, rather than using one-size-fits-all.")
    print("\nKey insight: Real data has patterns. Timsort exploits them.")


if __name__ == "__main__":
    analyze_timsort_advantages()
