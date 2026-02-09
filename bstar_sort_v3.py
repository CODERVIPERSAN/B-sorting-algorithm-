"""
B*-Sort v3: Heuristic-Guided Sorting Algorithm

Core Concept (like A* search):
- A* uses f(n) = g(n) + h(n) to find optimal path
- B* uses statistical heuristics to guide element placement

Key Insight:
- Analyze array to understand its "shape" (distribution, presortedness, entropy)
- Use heuristic h(element) to estimate ideal position
- Partition: keep elements that "fit" on left, only adjust misplaced elements
- Like A* expands most promising nodes first, B* places most certain elements first

Algorithm:
1. Compute statistical profile in O(n)
2. Use heuristic to estimate each element's ideal position
3. Place elements using heuristic-guided bucket/position mapping
4. Refine with minimal swaps/insertions for misplaced elements
"""

import math
from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass


# =============================================================================
# Statistical Analysis (Building the "Map" for our heuristic)
# =============================================================================

@dataclass
class ArrayStats:
    """Statistical profile - the 'map' B* uses for heuristics."""
    n: int
    min_val: float
    max_val: float
    range_val: float
    mean: float
    std_dev: float
    
    # Presortedness
    presortedness: float      # 0=random, 1=sorted
    inversions_est: float     # Estimated inversion count
    
    # Runs
    run_count: int
    longest_run: int
    avg_run_len: float
    
    # Distribution
    is_uniform: bool
    entropy: float
    
    # Duplicates
    unique_ratio: float


def analyze(arr: List[float]) -> ArrayStats:
    """O(n) statistical analysis - builds the heuristic map."""
    n = len(arr)
    if n == 0:
        return ArrayStats(0, 0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, True, 0, 1.0)
    if n == 1:
        return ArrayStats(1, arr[0], arr[0], 0, arr[0], 0, 1.0, 0, 1, 1, 1, True, 0, 1.0)
    
    # Single pass
    min_v = max_v = total = arr[0]
    sorted_pairs = 0
    run_count = 1
    current_run = 1
    longest_run = 1
    
    # Welford's for variance
    mean_acc = arr[0]
    m2 = 0.0
    
    # Sampling for duplicates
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
        
        # Duplicate sampling
        if i % step == 0:
            seen.add(v)
    
    range_val = max_v - min_v
    mean = total / n
    var = m2 / n if n > 1 else 0
    std_dev = math.sqrt(var)
    presortedness = sorted_pairs / (n - 1)
    inversions_est = (n * (n-1) / 4) * (1 - presortedness)
    avg_run_len = n / run_count
    
    # Uniformity check
    expected_var = (range_val ** 2) / 12 if range_val > 0 else 0
    is_uniform = abs(var - expected_var) < expected_var * 0.5 if expected_var > 0 else True
    
    # Entropy
    unique_ratio = len(seen) / (n // step) if n > step else 1.0
    entropy = math.log2(len(seen)) if len(seen) > 1 else 0
    
    return ArrayStats(
        n=n, min_val=min_v, max_val=max_v, range_val=range_val,
        mean=mean, std_dev=std_dev, presortedness=presortedness,
        inversions_est=inversions_est, run_count=run_count,
        longest_run=longest_run, avg_run_len=avg_run_len,
        is_uniform=is_uniform, entropy=entropy, unique_ratio=unique_ratio
    )


# =============================================================================
# Heuristic Function: h(element) -> ideal_position
# =============================================================================

class Heuristic:
    """
    The core heuristic - like A*'s h(n) estimates distance to goal,
    B*'s h(element) estimates the ideal sorted position.
    """
    
    def __init__(self, stats: ArrayStats):
        self.stats = stats
        self.n = stats.n
        self.min_v = stats.min_val
        self.range = stats.range_val if stats.range_val > 0 else 1
    
    def ideal_position(self, value: float) -> int:
        """
        Estimate where this element should be in sorted order.
        Uses linear interpolation based on value's position in range.
        
        This is the key heuristic - like A*'s distance estimate.
        """
        if self.n <= 1:
            return 0
        
        # Normalize to [0, 1]
        normalized = (value - self.min_v) / self.range
        normalized = max(0.0, min(1.0, normalized))
        
        # Map to position [0, n-1]
        return int(normalized * (self.n - 1))
    
    def position_error(self, value: float, current_pos: int) -> float:
        """
        How "wrong" is this element at current position?
        Lower = better placement. Like A*'s f(n) cost.
        """
        ideal = self.ideal_position(value)
        return abs(current_pos - ideal) / self.n
    
    def bucket_index(self, value: float, num_buckets: int) -> int:
        """Map element to bucket using heuristic."""
        normalized = (value - self.min_v) / self.range
        normalized = max(0.0, min(1.0, normalized))
        return min(num_buckets - 1, int(normalized * num_buckets))


# =============================================================================
# B*-Sort Core Algorithm
# =============================================================================

def bstar_sort(arr: List[float], verbose: bool = False) -> List[float]:
    """
    B*-Sort: Heuristic-guided sorting.
    
    Strategy selection based on data analysis:
    1. Nearly sorted (>90%) -> Adaptive insertion (fix only misplaced)
    2. High presortedness with runs -> Run-aware merge
    3. Uniform distribution -> Heuristic bucket sort
    4. General case -> Heuristic-guided partition sort
    """
    n = len(arr)
    if n <= 1:
        return arr[:]
    
    # Phase 1: Analyze (build the map)
    stats = analyze(arr)
    h = Heuristic(stats)
    
    if verbose:
        print(f"B*-Sort Analysis:")
        print(f"  n={stats.n}, range=[{stats.min_val:.2f}, {stats.max_val:.2f}]")
        print(f"  presortedness={stats.presortedness:.1%}, runs={stats.run_count}")
        print(f"  inversions_est={stats.inversions_est:.0f}, entropy={stats.entropy:.2f}")
    
    # Phase 2: Select strategy based on heuristics
    result = arr[:]
    
    if n <= 64:
        # Small arrays: insertion sort has lowest overhead
        if verbose:
            print(f"  Strategy: INSERTION (small array)")
        _insertion_sort(result)
    
    elif stats.presortedness >= 0.99 and stats.run_count <= 3:
        # Truly nearly sorted: insertion sort is O(n)
        if verbose:
            print(f"  Strategy: ADAPTIVE_INSERTION (nearly sorted)")
        _adaptive_insertion_sort(result, h)
    
    elif stats.avg_run_len >= 16:
        # Good long runs: merge-based approach (like Timsort)
        if verbose:
            print(f"  Strategy: RUN_MERGE (good runs detected)")
        _run_merge_sort(result, stats)
    
    else:
        # Default: heuristic bucket sort - works well for most cases
        if verbose:
            print(f"  Strategy: HEURISTIC_BUCKET (default)")
        result = _heuristic_bucket_sort(result, h)
    
    return result


# =============================================================================
# Strategy 1: Adaptive Insertion (for nearly sorted)
# =============================================================================

def _adaptive_insertion_sort(arr: List[float], h: Heuristic) -> None:
    """
    For nearly sorted arrays: standard insertion sort is already O(n) for nearly sorted.
    We use it directly since it's optimal for this case.
    """
    n = len(arr)
    
    # Standard insertion sort - O(n) for nearly sorted data
    for i in range(1, n):
        key = arr[i]
        j = i - 1
        while j >= 0 and arr[j] > key:
            arr[j+1] = arr[j]
            j -= 1
        arr[j+1] = key


def _adaptive_insertion_sort_OLD(arr: List[float], h: Heuristic) -> None:
    """
    OLD VERSION - kept for reference.
    """
    n = len(arr)
    
    # Find misplaced elements using heuristic
    misplaced = []
    for i in range(n):
        error = h.position_error(arr[i], i)
        if error > 0.1:  # Threshold: element is >10% away from ideal
            misplaced.append(i)
    
    # If few misplaced, use targeted insertion
    if len(misplaced) < n * 0.1:
        # Extract misplaced, sort rest, reinsert
        for idx in reversed(misplaced):
            val = arr[idx]
            # Find correct position via binary search
            left, right = 0, idx
            while left < right:
                mid = (left + right) // 2
                if arr[mid] < val:
                    left = mid + 1
                else:
                    right = mid
            # Shift and insert
            for j in range(idx, left, -1):
                arr[j] = arr[j-1]
            arr[left] = val
    else:
        # Too many misplaced, fall back to insertion sort
        for i in range(1, n):
            key = arr[i]
            j = i - 1
            while j >= 0 and arr[j] > key:
                arr[j+1] = arr[j]
                j -= 1
            arr[j+1] = key


# =============================================================================
# Strategy 2: Run-Aware Merge (for data with natural runs)
# =============================================================================

def _run_merge_sort(arr: List[float], stats: ArrayStats) -> None:
    """
    Exploit natural runs in the data (like Timsort).
    Detect runs, then merge them.
    """
    n = len(arr)
    
    # Detect runs
    runs = []
    i = 0
    while i < n:
        run_start = i
        if i + 1 < n:
            if arr[i+1] >= arr[i]:
                # Ascending run
                while i + 1 < n and arr[i+1] >= arr[i]:
                    i += 1
            else:
                # Descending run - reverse it
                while i + 1 < n and arr[i+1] < arr[i]:
                    i += 1
                # Reverse this run
                left, right = run_start, i
                while left < right:
                    arr[left], arr[right] = arr[right], arr[left]
                    left += 1
                    right -= 1
        runs.append((run_start, i))
        i += 1
    
    # Merge runs pairwise
    while len(runs) > 1:
        new_runs = []
        for j in range(0, len(runs), 2):
            if j + 1 < len(runs):
                # Merge runs[j] and runs[j+1]
                start1, end1 = runs[j]
                start2, end2 = runs[j+1]
                _merge_inplace(arr, start1, end1, end2)
                new_runs.append((start1, end2))
            else:
                new_runs.append(runs[j])
        runs = new_runs


def _merge_inplace(arr: List[float], start: int, mid: int, end: int) -> None:
    """Merge two adjacent sorted subarrays."""
    left = arr[start:mid+1]
    right = arr[mid+1:end+1]
    
    i = j = 0
    k = start
    
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            arr[k] = left[i]
            i += 1
        else:
            arr[k] = right[j]
            j += 1
        k += 1
    
    while i < len(left):
        arr[k] = left[i]
        i += 1
        k += 1
    
    while j < len(right):
        arr[k] = right[j]
        j += 1
        k += 1


# =============================================================================
# Strategy 3: Heuristic Bucket Sort (for uniform distribution)
# =============================================================================

def _heuristic_bucket_sort(arr: List[float], h: Heuristic) -> List[float]:
    """
    Use heuristic to place elements in buckets.
    Each element goes to bucket[h.ideal_position(element)].
    
    This is where B* shines - using the statistical model to
    predict where each element belongs.
    """
    n = len(arr)
    num_buckets = max(1, int(math.sqrt(n)))
    
    buckets: List[List[float]] = [[] for _ in range(num_buckets)]
    
    # Place each element using heuristic
    for val in arr:
        bucket_idx = h.bucket_index(val, num_buckets)
        buckets[bucket_idx].append(val)
    
    # Sort each bucket (small, so insertion sort is efficient)
    for bucket in buckets:
        _insertion_sort(bucket)
    
    # Concatenate
    result = []
    for bucket in buckets:
        result.extend(bucket)
    
    return result


def _insertion_sort(arr: List[float]) -> None:
    """Simple insertion sort for small arrays."""
    for i in range(1, len(arr)):
        key = arr[i]
        j = i - 1
        while j >= 0 and arr[j] > key:
            arr[j+1] = arr[j]
            j -= 1
        arr[j+1] = key


# =============================================================================
# Strategy 4: Heuristic-Guided Partition Sort (general case)
# =============================================================================

def _heuristic_partition_sort(arr: List[float], h: Heuristic) -> None:
    """
    Quicksort with heuristic-guided pivot selection.
    
    Instead of random/median-of-3 pivot, use heuristic to
    estimate the ideal pivot value for balanced partitions.
    """
    n = len(arr)
    stack = [(0, n - 1)]
    
    while stack:
        left, right = stack.pop()
        
        if right - left < 16:
            # Small partition: insertion sort
            for i in range(left + 1, right + 1):
                key = arr[i]
                j = i - 1
                while j >= left and arr[j] > key:
                    arr[j+1] = arr[j]
                    j -= 1
                arr[j+1] = key
            continue
        
        # Use heuristic to select pivot
        # Ideal pivot should split array in half
        mid_pos = (left + right) // 2
        
        # Estimate value at mid position using heuristic (inverse mapping)
        fraction = (mid_pos - left) / (right - left)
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
        
        arr[i+1], arr[right] = arr[right], arr[i+1]
        pivot_final = i + 1
        
        # Push partitions
        if pivot_final - 1 > left:
            stack.append((left, pivot_final - 1))
        if pivot_final + 1 < right:
            stack.append((pivot_final + 1, right))


# =============================================================================
# Convenience
# =============================================================================

def sort(arr: List[float], verbose: bool = False) -> List[float]:
    """Alias for bstar_sort."""
    return bstar_sort(arr, verbose)


# =============================================================================
# Demo
# =============================================================================

if __name__ == "__main__":
    import random
    import time
    
    print("=" * 70)
    print("B*-Sort v3: Heuristic-Guided Sorting")
    print("=" * 70)
    
    tests = [
        ("Nearly sorted", lambda n: list(range(n-5)) + random.sample(range(n), 5)),
        ("Random integers", lambda n: [random.randint(0, n*10) for _ in range(n)]),
        ("Reversed", lambda n: list(range(n, 0, -1))),
        ("Many duplicates", lambda n: [random.choice(range(10)) for _ in range(n)]),
        ("Uniform floats", lambda n: [random.random() for _ in range(n)]),
        ("Sawtooth", lambda n: (list(range(n//4)) * 4)[:n]),
    ]
    
    for name, gen in tests:
        print(f"\n{name}:")
        arr = gen(100)
        result = bstar_sort(arr, verbose=True)
        correct = result == sorted(arr)
        print(f"  Result: {'✓ Correct' if correct else '✗ FAILED'}")
    
    # Performance test
    print(f"\n{'='*70}")
    print("Performance (n=50000)")
    print(f"{'='*70}")
    
    for name, gen in tests:
        arr = gen(50000)
        
        # B*-Sort
        start = time.perf_counter()
        result = bstar_sort(arr)
        bstar_time = (time.perf_counter() - start) * 1000
        
        # Python sort
        arr2 = arr[:]
        start = time.perf_counter()
        expected = sorted(arr2)
        python_time = (time.perf_counter() - start) * 1000
        
        correct = result == expected
        ratio = python_time / bstar_time if bstar_time > 0 else 0
        
        print(f"  {name:20s}: B*={bstar_time:7.2f}ms, Py={python_time:6.2f}ms, "
              f"ratio={ratio:.2f}x {'✓' if correct else '✗'}")
