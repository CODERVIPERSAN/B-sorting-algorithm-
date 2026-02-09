"""
B*-Sort v2: Heuristic-Guided Sorting Algorithm

Inspired by A* search algorithm:
- A* uses f(n) = g(n) + h(n) to guide pathfinding
- B* uses heuristics derived from data analysis to guide element placement

Core Concept:
1. Analyze array to build statistical model (distribution, presortedness, entropy)
2. Use heuristic h(element) to estimate where element "belongs"
3. Partition: elements on left that "fit" stay, last element gets swapped/inserted
4. Recursively process until sorted

The heuristic function estimates the "ideal position" of each element based on
the statistical properties of the data, similar to how A* estimates distance to goal.
"""

import math
from typing import List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum


# =============================================================================
# Phase 1: Statistical Analysis of Array
# =============================================================================

@dataclass
class ArrayStatistics:
    """Complete statistical profile of an array."""
    size: int
    min_val: float
    max_val: float
    range_val: float
    mean: float
    variance: float
    std_dev: float
    
    # Presortedness metrics
    sorted_pairs: int           # Count of arr[i] <= arr[i+1]
    presortedness: float        # sorted_pairs / (n-1), 0=random, 1=sorted
    inversions_estimate: float  # Estimated inversion count (sampled)
    longest_run: int            # Longest ascending run
    run_count: int              # Number of runs
    
    # Distribution metrics
    is_uniform: bool            # Roughly uniform distribution
    is_normal: bool             # Roughly normal distribution
    skewness: float             # Distribution skew
    
    # Duplicate analysis
    unique_ratio: float         # unique_count / size
    mode_frequency: float       # Frequency of most common value
    
    # Entropy
    entropy: float              # Shannon entropy estimate


def analyze_array(arr: List[float]) -> ArrayStatistics:
    """
    Comprehensive O(n) statistical analysis of the array.
    This builds the "map" that our heuristic will use.
    """
    n = len(arr)
    
    if n == 0:
        return ArrayStatistics(
            size=0, min_val=0, max_val=0, range_val=0, mean=0, variance=0, std_dev=0,
            sorted_pairs=0, presortedness=1.0, inversions_estimate=0, longest_run=0, run_count=0,
            is_uniform=True, is_normal=False, skewness=0,
            unique_ratio=1.0, mode_frequency=0, entropy=0
        )
    
    if n == 1:
        return ArrayStatistics(
            size=1, min_val=arr[0], max_val=arr[0], range_val=0, mean=arr[0], variance=0, std_dev=0,
            sorted_pairs=0, presortedness=1.0, inversions_estimate=0, longest_run=1, run_count=1,
            is_uniform=True, is_normal=False, skewness=0,
            unique_ratio=1.0, mode_frequency=1.0, entropy=0
        )
    
    # Single pass for basic stats
    min_val = max_val = arr[0]
    total = arr[0]
    sorted_pairs = 0
    current_run = 1
    longest_run = 1
    run_count = 1
    
    # For variance (Welford's online algorithm)
    mean_acc = arr[0]
    m2 = 0.0
    
    # Frequency counting (sampled for large arrays)
    sample_step = max(1, n // 1000)
    freq = {}
    
    for i in range(1, n):
        val = arr[i]
        
        # Min/max
        if val < min_val:
            min_val = val
        if val > max_val:
            max_val = val
        
        total += val
        
        # Welford's algorithm for variance
        delta = val - mean_acc
        mean_acc += delta / (i + 1)
        delta2 = val - mean_acc
        m2 += delta * delta2
        
        # Presortedness
        if arr[i] >= arr[i-1]:
            sorted_pairs += 1
            current_run += 1
            if current_run > longest_run:
                longest_run = current_run
        else:
            if current_run > 0:
                run_count += 1
            current_run = 1
        
        # Frequency sampling
        if i % sample_step == 0:
            freq[val] = freq.get(val, 0) + 1
    
    range_val = max_val - min_val
    mean = total / n
    variance = m2 / n if n > 1 else 0
    std_dev = math.sqrt(variance)
    presortedness = sorted_pairs / (n - 1) if n > 1 else 1.0
    
    # Estimate inversions from presortedness
    # For random array: expected inversions = n(n-1)/4
    # Scale by (1 - presortedness)
    max_inversions = n * (n - 1) / 4
    inversions_estimate = max_inversions * (1 - presortedness)
    
    # Distribution analysis
    unique_count = len(freq)
    sample_size = len([v for v in freq.values()])
    unique_ratio = unique_count / (n // sample_step) if n > 0 else 1.0
    mode_frequency = max(freq.values()) / (n // sample_step) if freq else 0
    
    # Check if uniform (low variance relative to range)
    expected_uniform_var = (range_val ** 2) / 12 if range_val > 0 else 0
    is_uniform = abs(variance - expected_uniform_var) < expected_uniform_var * 0.3 if expected_uniform_var > 0 else True
    
    # Check if normal (using skewness approximation)
    skewness = 0.0
    if std_dev > 0:
        skew_sum = sum((x - mean) ** 3 for x in arr[:min(n, 1000)])
        skewness = (skew_sum / min(n, 1000)) / (std_dev ** 3)
    is_normal = abs(skewness) < 0.5 and not is_uniform
    
    # Entropy estimation
    entropy = 0.0
    total_freq = sum(freq.values())
    if total_freq > 0:
        for count in freq.values():
            p = count / total_freq
            if p > 0:
                entropy -= p * math.log2(p)
    
    return ArrayStatistics(
        size=n,
        min_val=min_val,
        max_val=max_val,
        range_val=range_val,
        mean=mean,
        variance=variance,
        std_dev=std_dev,
        sorted_pairs=sorted_pairs,
        presortedness=presortedness,
        inversions_estimate=inversions_estimate,
        longest_run=longest_run,
        run_count=run_count,
        is_uniform=is_uniform,
        is_normal=is_normal,
        skewness=skewness,
        unique_ratio=unique_ratio,
        mode_frequency=mode_frequency,
        entropy=entropy
    )


# =============================================================================
# Phase 2: Heuristic Functions (like A*'s h(n))
# =============================================================================

class BStarHeuristic:
    """
    Heuristic calculator for B*-Sort.
    
    Like A* uses h(n) to estimate distance to goal,
    B* uses h(element) to estimate the "ideal position" of an element.
    """
    
    def __init__(self, stats: ArrayStatistics):
        self.stats = stats
        self.n = stats.size
        self.min_val = stats.min_val
        self.max_val = stats.max_val
        self.range_val = stats.range_val if stats.range_val > 0 else 1
        self.mean = stats.mean
        self.std_dev = stats.std_dev if stats.std_dev > 0 else 1
    
    def ideal_position(self, value: float) -> int:
        """
        Estimate the ideal sorted position for a value.
        Returns index in [0, n-1].
        
        This is the core heuristic - like A*'s h(n).
        """
        if self.n <= 1:
            return 0
        
        # Normalize value to [0, 1] based on range
        normalized = (value - self.min_val) / self.range_val
        
        # Clamp to valid range
        normalized = max(0.0, min(1.0, normalized))
        
        # Map to position
        ideal_pos = int(normalized * (self.n - 1))
        
        return ideal_pos
    
    def position_cost(self, value: float, current_pos: int) -> float:
        """
        Calculate the "cost" of having a value at a given position.
        Lower cost = better placement.
        
        Like A*'s f(n) = g(n) + h(n):
        - g(n) = current position (work done)
        - h(n) = distance to ideal position (work remaining)
        """
        ideal = self.ideal_position(value)
        displacement = abs(current_pos - ideal)
        
        # Normalize by array size
        cost = displacement / self.n if self.n > 0 else 0
        
        return cost
    
    def should_be_left_of(self, val_a: float, val_b: float) -> bool:
        """Determine if val_a should be to the left of val_b."""
        return val_a <= val_b
    
    def partition_score(self, value: float, pivot: float, is_left: bool) -> float:
        """
        Score how well a value fits in a partition.
        Higher score = better fit.
        """
        if is_left:
            # Left partition: value should be <= pivot
            if value <= pivot:
                return 1.0  # Perfect fit
            else:
                # Penalty based on how far above pivot
                overshoot = (value - pivot) / self.range_val
                return max(0.0, 1.0 - overshoot)
        else:
            # Right partition: value should be > pivot
            if value > pivot:
                return 1.0
            else:
                undershoot = (pivot - value) / self.range_val
                return max(0.0, 1.0 - undershoot)


# =============================================================================
# Phase 3: B*-Sort Algorithm
# =============================================================================

def bstar_partition(arr: List[float], left: int, right: int, heuristic: BStarHeuristic) -> int:
    """
    Heuristic-guided partition.
    
    Instead of blindly picking a pivot, we use the heuristic to:
    1. Select a pivot based on the median estimate from statistics
    2. Partition so elements that "fit" stay on left
    3. The last element (boundary) gets swapped/inserted to correct position
    
    Returns: pivot index after partition
    """
    if left >= right:
        return left
    
    n = right - left + 1
    
    # Use heuristic to estimate median (ideal pivot)
    # The median should be at position (left + right) / 2 in sorted order
    mid_pos = (left + right) // 2
    
    # Estimate the value that should be at mid_pos
    # Using linear interpolation based on statistics
    fraction = (mid_pos - left) / n if n > 1 else 0.5
    estimated_pivot_value = heuristic.min_val + fraction * heuristic.range_val
    
    # Find the element closest to our estimated pivot
    pivot_idx = left
    min_diff = abs(arr[left] - estimated_pivot_value)
    
    for i in range(left + 1, right + 1):
        diff = abs(arr[i] - estimated_pivot_value)
        if diff < min_diff:
            min_diff = diff
            pivot_idx = i
    
    # Move pivot to end
    arr[pivot_idx], arr[right] = arr[right], arr[pivot_idx]
    pivot = arr[right]
    
    # Partition: elements <= pivot go left
    i = left - 1
    
    for j in range(left, right):
        # Use heuristic to decide if element belongs on left
        if heuristic.should_be_left_of(arr[j], pivot):
            i += 1
            arr[i], arr[j] = arr[j], arr[i]
    
    # Place pivot in correct position
    arr[i + 1], arr[right] = arr[right], arr[i + 1]
    
    return i + 1


def bstar_insert_last(arr: List[float], left: int, right: int, heuristic: BStarHeuristic) -> None:
    """
    Insert the last element into its correct position in the left partition.
    
    This is the "only work on last element" concept:
    - All elements except last are assumed to be in relative order
    - We find where the last element belongs and insert it
    """
    if left >= right:
        return
    
    last_val = arr[right]
    ideal_pos = heuristic.ideal_position(last_val)
    
    # Clamp to current range
    ideal_pos = max(left, min(right, ideal_pos))
    
    # Binary search for correct insertion point
    insert_pos = right
    lo, hi = left, right - 1
    
    while lo <= hi:
        mid = (lo + hi) // 2
        if arr[mid] > last_val:
            insert_pos = mid
            hi = mid - 1
        else:
            lo = mid + 1
    
    # Shift elements and insert
    if insert_pos < right:
        for i in range(right, insert_pos, -1):
            arr[i] = arr[i - 1]
        arr[insert_pos] = last_val


def bstar_sort_recursive(arr: List[float], left: int, right: int, 
                          heuristic: BStarHeuristic, depth: int = 0) -> None:
    """
    Iterative B*-Sort with heuristic-guided partitioning (stack-based to avoid recursion limit).
    """
    # Use explicit stack to avoid recursion limit
    stack = [(left, right)]
    
    while stack:
        left, right = stack.pop()
        
        if left >= right:
            continue
        
        n = right - left + 1
        
        # For small subarrays, use insertion sort
        if n <= 16:
            for i in range(left + 1, right + 1):
                key = arr[i]
                j = i - 1
                while j >= left and arr[j] > key:
                    arr[j + 1] = arr[j]
                    j -= 1
                arr[j + 1] = key
            continue
        
        # Check if already sorted (use presortedness heuristic)
        is_sorted = True
        for i in range(left, right):
            if arr[i] > arr[i + 1]:
                is_sorted = False
                break
        
        if is_sorted:
            continue
        
        # Heuristic-guided partition
        pivot_idx = bstar_partition(arr, left, right, heuristic)
        
        # Push both partitions to stack (smaller first for better cache behavior)
        if pivot_idx - left < right - pivot_idx:
            stack.append((pivot_idx + 1, right))
            stack.append((left, pivot_idx - 1))
        else:
            stack.append((left, pivot_idx - 1))
            stack.append((pivot_idx + 1, right))


def bstar_sort_iterative(arr: List[float], heuristic: BStarHeuristic) -> None:
    """
    Iterative B*-Sort using heuristic-guided element placement.
    
    Core idea: Build sorted array from left to right.
    For each position, use heuristic to find the element that belongs there.
    """
    n = len(arr)
    if n <= 1:
        return
    
    for i in range(n - 1):
        # Find element that should be at position i
        # Use heuristic to estimate
        best_idx = i
        best_cost = heuristic.position_cost(arr[i], i)
        
        for j in range(i + 1, n):
            cost = heuristic.position_cost(arr[j], i)
            if cost < best_cost or (cost == best_cost and arr[j] < arr[best_idx]):
                best_cost = cost
                best_idx = j
        
        # Swap if we found a better element
        if best_idx != i:
            arr[i], arr[best_idx] = arr[best_idx], arr[i]
        
        # Verify and fix: ensure arr[i] is actually the minimum of remaining
        # This guarantees correctness even if heuristic is imperfect
        min_idx = i
        for j in range(i + 1, n):
            if arr[j] < arr[min_idx]:
                min_idx = j
        
        if min_idx != i:
            arr[i], arr[min_idx] = arr[min_idx], arr[i]


def bstar_sort_hybrid(arr: List[float], heuristic: BStarHeuristic) -> None:
    """
    Hybrid B*-Sort: Uses heuristic for initial placement, then refines.
    
    Phase 1: Bucket elements by heuristic position estimate
    Phase 2: Sort within buckets
    Phase 3: Merge buckets
    """
    n = len(arr)
    if n <= 1:
        return
    
    # Phase 1: Create buckets based on heuristic positions
    num_buckets = max(1, int(math.sqrt(n)))
    buckets = [[] for _ in range(num_buckets)]
    
    for val in arr:
        # Use heuristic to determine bucket
        ideal_pos = heuristic.ideal_position(val)
        bucket_idx = min(num_buckets - 1, ideal_pos * num_buckets // n)
        buckets[bucket_idx].append(val)
    
    # Phase 2: Sort each bucket (small, so insertion sort is fine)
    for bucket in buckets:
        bucket.sort()
    
    # Phase 3: Merge buckets back
    idx = 0
    for bucket in buckets:
        for val in bucket:
            arr[idx] = val
            idx += 1


# =============================================================================
# Main B*-Sort Interface
# =============================================================================

def bstar_sort(arr: List[float], verbose: bool = False, method: str = "recursive") -> List[float]:
    """
    B*-Sort: Heuristic-Guided Sorting Algorithm.
    
    Like A* uses heuristics to guide search, B* uses statistical analysis
    to guide sorting decisions.
    
    Args:
        arr: Input list to sort
        verbose: Print analysis details
        method: "recursive" (quicksort-style), "iterative" (selection-style), 
                or "hybrid" (bucket-style)
    
    Returns:
        Sorted list
    """
    if len(arr) <= 1:
        return arr[:]
    
    # Phase 1: Analyze array to build heuristic
    stats = analyze_array(arr)
    heuristic = BStarHeuristic(stats)
    
    if verbose:
        print("=" * 60)
        print("B*-Sort Analysis (like A* building its map)")
        print("=" * 60)
        print(f"  Size: {stats.size}")
        print(f"  Range: [{stats.min_val:.2f}, {stats.max_val:.2f}]")
        print(f"  Mean: {stats.mean:.2f}, Std Dev: {stats.std_dev:.2f}")
        print(f"  Presortedness: {stats.presortedness:.2%}")
        print(f"  Estimated inversions: {stats.inversions_estimate:.0f}")
        print(f"  Longest run: {stats.longest_run}, Run count: {stats.run_count}")
        print(f"  Distribution: {'Uniform' if stats.is_uniform else 'Normal' if stats.is_normal else 'Other'}")
        print(f"  Unique ratio: {stats.unique_ratio:.2%}")
        print(f"  Entropy: {stats.entropy:.2f} bits")
        print(f"  Method: {method}")
        print("=" * 60)
    
    # Phase 2 & 3: Sort using heuristic-guided algorithm
    result = arr[:]
    
    if method == "recursive":
        bstar_sort_recursive(result, 0, len(result) - 1, heuristic)
    elif method == "iterative":
        bstar_sort_iterative(result, heuristic)
    elif method == "hybrid":
        bstar_sort_hybrid(result, heuristic)
    else:
        bstar_sort_recursive(result, 0, len(result) - 1, heuristic)
    
    return result


def bstar_sort_inplace(arr: List[float], verbose: bool = False) -> None:
    """In-place B*-Sort."""
    result = bstar_sort(arr, verbose)
    arr[:] = result


# =============================================================================
# Demo and Testing
# =============================================================================

if __name__ == "__main__":
    import random
    
    print("=" * 70)
    print("B*-Sort v2: Heuristic-Guided Sorting (like A* for sorting)")
    print("=" * 70)
    
    # Test cases
    test_cases = [
        ("Nearly sorted", list(range(100)) + [50]),
        ("Random integers", [random.randint(0, 1000) for _ in range(100)]),
        ("Reversed", list(range(100, 0, -1))),
        ("Many duplicates", [random.choice([1, 2, 3, 4, 5]) for _ in range(100)]),
        ("Uniform floats", [random.random() for _ in range(100)]),
    ]
    
    for name, arr in test_cases:
        print(f"\n{'='*70}")
        print(f"Test: {name}")
        print(f"{'='*70}")
        
        # Test all methods
        for method in ["recursive", "hybrid"]:
            arr_copy = arr[:]
            result = bstar_sort(arr_copy, verbose=(method == "recursive"), method=method)
            expected = sorted(arr)
            correct = result == expected
            print(f"  {method:12s}: {'✓ Correct' if correct else '✗ FAILED'}")
            
            if not correct:
                print(f"    Expected: {expected[:10]}...")
                print(f"    Got:      {result[:10]}...")
    
    # Larger test
    print(f"\n{'='*70}")
    print("Large array test (n=10000)")
    print(f"{'='*70}")
    
    large_arr = [random.randint(-10000, 10000) for _ in range(10000)]
    
    import time
    
    for method in ["recursive", "hybrid"]:
        arr_copy = large_arr[:]
        start = time.perf_counter()
        result = bstar_sort(arr_copy, method=method)
        elapsed = (time.perf_counter() - start) * 1000
        correct = result == sorted(large_arr)
        print(f"  {method:12s}: {elapsed:8.2f} ms - {'✓' if correct else '✗'}")
    
    # Compare with Python's sort
    arr_copy = large_arr[:]
    start = time.perf_counter()
    expected = sorted(arr_copy)
    elapsed = (time.perf_counter() - start) * 1000
    print(f"  {'Python sort':12s}: {elapsed:8.2f} ms - ✓")
