"""
B*-Sort Benchmarking Suite

Compares B*-Sort against standard sorting algorithms on various data distributions.
"""

import time
import random
import statistics
from typing import List, Callable, Tuple
from dataclasses import dataclass

from bstar_sort import bstar_sort, analyze_data, SortStrategy


@dataclass
class BenchmarkResult:
    """Result of a single benchmark run."""
    algorithm: str
    data_type: str
    size: int
    mean_time_ms: float
    std_time_ms: float
    runs: int
    strategy_used: str = ""


def benchmark_sort(
    sort_func: Callable[[List], List],
    data_generator: Callable[[int], List],
    size: int,
    runs: int = 5,
    name: str = ""
) -> Tuple[float, float]:
    """
    Benchmark a sorting function.
    
    Returns:
        (mean_time_ms, std_time_ms)
    """
    times = []
    
    for _ in range(runs):
        arr = data_generator(size)
        
        start = time.perf_counter()
        result = sort_func(arr)
        end = time.perf_counter()
        
        times.append((end - start) * 1000)  # Convert to ms
        
        # Verify correctness
        assert result == sorted(arr), f"{name} produced incorrect result!"
    
    return statistics.mean(times), statistics.stdev(times) if len(times) > 1 else 0


# =============================================================================
# Data Generators
# =============================================================================

def gen_random_int(n: int) -> List[int]:
    """Random integers in large range."""
    return [random.randint(-1_000_000, 1_000_000) for _ in range(n)]


def gen_random_float(n: int) -> List[float]:
    """Random floats."""
    return [random.uniform(-1000, 1000) for _ in range(n)]


def gen_nearly_sorted(n: int) -> List[int]:
    """Nearly sorted: sorted with ~1% swaps."""
    arr = list(range(n))
    swaps = max(1, n // 100)
    for _ in range(swaps):
        i, j = random.randint(0, n-1), random.randint(0, n-1)
        arr[i], arr[j] = arr[j], arr[i]
    return arr


def gen_reversed(n: int) -> List[int]:
    """Reverse sorted."""
    return list(range(n, 0, -1))


def gen_sorted(n: int) -> List[int]:
    """Already sorted."""
    return list(range(n))


def gen_small_range(n: int) -> List[int]:
    """Small integer range (good for counting sort)."""
    return [random.randint(0, 100) for _ in range(n)]


def gen_uniform_float(n: int) -> List[float]:
    """Uniform floats in [0, 1) (good for bucket sort)."""
    return [random.random() for _ in range(n)]


def gen_many_duplicates(n: int) -> List[int]:
    """Many duplicates."""
    return [random.choice([1, 2, 3, 4, 5]) for _ in range(n)]


def gen_pipe_organ(n: int) -> List[int]:
    """Pipe organ pattern: ascending then descending."""
    half = n // 2
    return list(range(half)) + list(range(half, 0, -1))


def gen_sawtooth(n: int) -> List[int]:
    """Sawtooth pattern: multiple ascending runs."""
    run_size = max(1, n // 10)
    arr = []
    for i in range(10):
        arr.extend(range(run_size))
    return arr[:n]


# =============================================================================
# Sorting Algorithms to Compare
# =============================================================================

def python_sorted(arr: List) -> List:
    """Python's built-in Timsort."""
    return sorted(arr)


def python_list_sort(arr: List) -> List:
    """Python's list.sort() (also Timsort)."""
    result = arr[:]
    result.sort()
    return result


# =============================================================================
# Main Benchmark
# =============================================================================

def run_benchmarks(sizes: List[int] = None, runs: int = 5):
    """Run comprehensive benchmarks."""
    
    if sizes is None:
        sizes = [100, 1000, 10000, 50000]
    
    generators = [
        ("Random Int", gen_random_int),
        ("Random Float", gen_random_float),
        ("Nearly Sorted", gen_nearly_sorted),
        ("Sorted", gen_sorted),
        ("Reversed", gen_reversed),
        ("Small Range", gen_small_range),
        ("Uniform [0,1)", gen_uniform_float),
        ("Many Duplicates", gen_many_duplicates),
        ("Pipe Organ", gen_pipe_organ),
        ("Sawtooth", gen_sawtooth),
    ]
    
    algorithms = [
        ("B*-Sort", bstar_sort),
        ("Python sorted()", python_sorted),
    ]
    
    results: List[BenchmarkResult] = []
    
    print("=" * 80)
    print("B*-Sort Benchmark Suite")
    print("=" * 80)
    print(f"Runs per test: {runs}")
    print()
    
    for size in sizes:
        print(f"\n{'='*80}")
        print(f"SIZE: {size:,} elements")
        print(f"{'='*80}")
        
        for gen_name, gen_func in generators:
            print(f"\n  {gen_name}:")
            
            # Get B*-Sort strategy for this data type
            sample = gen_func(min(size, 1000))
            profile = analyze_data(sample)
            strategy = profile.recommended_strategy.value
            
            for algo_name, algo_func in algorithms:
                try:
                    mean_ms, std_ms = benchmark_sort(
                        algo_func, gen_func, size, runs, algo_name
                    )
                    
                    strategy_info = f" [{strategy}]" if algo_name == "B*-Sort" else ""
                    print(f"    {algo_name:20s}: {mean_ms:8.2f} ms ± {std_ms:5.2f}{strategy_info}")
                    
                    results.append(BenchmarkResult(
                        algorithm=algo_name,
                        data_type=gen_name,
                        size=size,
                        mean_time_ms=mean_ms,
                        std_time_ms=std_ms,
                        runs=runs,
                        strategy_used=strategy if algo_name == "B*-Sort" else ""
                    ))
                    
                except Exception as e:
                    print(f"    {algo_name:20s}: ERROR - {e}")
    
    # Summary
    print("\n" + "=" * 80)
    print("SUMMARY: B*-Sort vs Python sorted() speedup")
    print("=" * 80)
    
    for size in sizes:
        print(f"\nSize {size:,}:")
        for gen_name, _ in generators:
            bstar_results = [r for r in results 
                           if r.algorithm == "B*-Sort" 
                           and r.data_type == gen_name 
                           and r.size == size]
            python_results = [r for r in results 
                            if r.algorithm == "Python sorted()" 
                            and r.data_type == gen_name 
                            and r.size == size]
            
            if bstar_results and python_results:
                bstar_time = bstar_results[0].mean_time_ms
                python_time = python_results[0].mean_time_ms
                speedup = python_time / bstar_time if bstar_time > 0 else 0
                strategy = bstar_results[0].strategy_used
                
                indicator = "🚀" if speedup > 1.1 else "≈" if speedup > 0.9 else "🐢"
                print(f"  {gen_name:20s}: {speedup:5.2f}x {indicator} [{strategy}]")
    
    return results


def quick_test():
    """Quick correctness test."""
    print("Running correctness tests...")
    
    test_cases = [
        ("Empty", []),
        ("Single", [42]),
        ("Two sorted", [1, 2]),
        ("Two reversed", [2, 1]),
        ("Small random", [3, 1, 4, 1, 5, 9, 2, 6]),
        ("Negative", [-5, -2, -8, -1, -9]),
        ("Mixed", [-3, 0, 5, -1, 2, -4, 3]),
        ("Duplicates", [1, 1, 1, 2, 2, 3]),
        ("Floats", [3.14, 2.71, 1.41, 0.58]),
    ]
    
    all_passed = True
    for name, arr in test_cases:
        result = bstar_sort(arr)
        expected = sorted(arr)
        passed = result == expected
        status = "✓" if passed else "✗"
        print(f"  {status} {name}: {arr[:5]}{'...' if len(arr) > 5 else ''}")
        if not passed:
            print(f"    Expected: {expected}")
            print(f"    Got: {result}")
            all_passed = False
    
    # Larger random tests
    for size in [100, 1000, 10000]:
        arr = [random.randint(-10000, 10000) for _ in range(size)]
        result = bstar_sort(arr)
        expected = sorted(arr)
        passed = result == expected
        status = "✓" if passed else "✗"
        print(f"  {status} Random n={size}")
        if not passed:
            all_passed = False
    
    print()
    if all_passed:
        print("All correctness tests passed! ✓")
    else:
        print("Some tests failed! ✗")
    
    return all_passed


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--quick":
        quick_test()
    else:
        quick_test()
        print()
        run_benchmarks(sizes=[1000, 10000, 50000], runs=3)
