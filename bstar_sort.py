"""
B*-Sort: Behavior-Driven, Structure-Aware Adaptive Sorting Framework

A heuristic-driven adaptive sorting algorithm that:
1. Analyzes input data structure in O(n) time
2. Dynamically selects the optimal sorting strategy
3. Achieves practical speedups on structured/skewed data

Note: This does NOT break the Ω(n log n) comparison-based lower bound.
It optimizes for real-world workloads through intelligent strategy selection.
"""

import math
from typing import List, Tuple, Callable, Any, Optional
from enum import Enum
from dataclasses import dataclass


class SortStrategy(Enum):
    """Available sorting strategies."""
    INSERTION = "insertion"
    COUNTING = "counting"
    RADIX = "radix"
    BUCKET = "bucket"
    PDQSORT = "pdqsort"
    TIMSORT = "timsort"


@dataclass
class DataProfile:
    """Profile of input data characteristics computed in O(n) scan."""
    size: int
    min_val: float
    max_val: float
    range_val: float
    run_count: int                # Number of ascending/descending runs
    avg_run_length: float         # Average length of runs
    presortedness: float          # 0.0 = random, 1.0 = fully sorted
    duplicate_ratio: float        # Fraction of duplicates
    unique_count: int
    entropy: float                # Shannon entropy estimate
    is_integer: bool              # All values are integers
    is_small_range: bool          # Range fits in reasonable counting sort
    is_uniform_float: bool        # Floats in [0, 1) range
    recommended_strategy: SortStrategy


# =============================================================================
# Phase 1: Data Analysis (O(n) scan)
# =============================================================================

def analyze_data(arr: List[float]) -> DataProfile:
    """
    Analyze input data to compute heuristics for strategy selection.
    Time: O(n), Space: O(1) for most metrics, O(k) for duplicate counting where k = unique values
    """
    n = len(arr)
    
    if n == 0:
        return DataProfile(
            size=0, min_val=0, max_val=0, range_val=0,
            run_count=0, avg_run_length=0, presortedness=1.0,
            duplicate_ratio=0, unique_count=0, entropy=0,
            is_integer=True, is_small_range=True, is_uniform_float=False,
            recommended_strategy=SortStrategy.INSERTION
        )
    
    if n == 1:
        return DataProfile(
            size=1, min_val=arr[0], max_val=arr[0], range_val=0,
            run_count=1, avg_run_length=1, presortedness=1.0,
            duplicate_ratio=0, unique_count=1, entropy=0,
            is_integer=isinstance(arr[0], int), is_small_range=True,
            is_uniform_float=0 <= arr[0] < 1,
            recommended_strategy=SortStrategy.INSERTION
        )
    
    # Single pass analysis
    min_val = max_val = arr[0]
    run_count = 1
    current_run_len = 1
    ascending = None
    sorted_pairs = 0
    is_integer = True
    in_unit_range = True
    
    # For duplicate detection (sample-based for large arrays)
    sample_size = min(n, 10000)
    sample_step = max(1, n // sample_size)
    seen_sample = set()
    sample_duplicates = 0
    sample_count = 0
    
    for i in range(n):
        val = arr[i]
        
        # Min/max
        if val < min_val:
            min_val = val
        if val > max_val:
            max_val = val
        
        # Integer check
        if is_integer and not isinstance(val, int):
            if isinstance(val, float) and not val.is_integer():
                is_integer = False
        
        # Unit range check for bucket sort
        if in_unit_range and (val < 0 or val >= 1):
            in_unit_range = False
        
        # Run detection
        if i > 0:
            if arr[i] >= arr[i-1]:
                sorted_pairs += 1
                if ascending is False:
                    run_count += 1
                    current_run_len = 1
                ascending = True
            else:
                if ascending is True:
                    run_count += 1
                    current_run_len = 1
                ascending = False
            current_run_len += 1
        
        # Duplicate sampling
        if i % sample_step == 0:
            sample_count += 1
            if val in seen_sample:
                sample_duplicates += 1
            else:
                seen_sample.add(val)
    
    range_val = max_val - min_val
    avg_run_length = n / run_count if run_count > 0 else n
    presortedness = sorted_pairs / (n - 1) if n > 1 else 1.0
    duplicate_ratio = sample_duplicates / sample_count if sample_count > 0 else 0
    unique_count = len(seen_sample)
    
    # Entropy estimation (based on sample)
    entropy = 0.0
    if unique_count > 1:
        # Approximate entropy from sample distribution
        freq = {}
        for val in seen_sample:
            freq[val] = freq.get(val, 0) + 1
        for count in freq.values():
            p = count / sample_count
            if p > 0:
                entropy -= p * math.log2(p)
    
    # Determine characteristics
    is_small_range = is_integer and range_val < n * 2 and range_val < 1_000_000
    is_uniform_float = in_unit_range and not is_integer
    
    # Select strategy
    strategy = _select_strategy(
        n=n,
        presortedness=presortedness,
        is_small_range=is_small_range,
        is_integer=is_integer,
        is_uniform_float=is_uniform_float,
        duplicate_ratio=duplicate_ratio,
        range_val=range_val,
        avg_run_length=avg_run_length
    )
    
    return DataProfile(
        size=n,
        min_val=min_val,
        max_val=max_val,
        range_val=range_val,
        run_count=run_count,
        avg_run_length=avg_run_length,
        presortedness=presortedness,
        duplicate_ratio=duplicate_ratio,
        unique_count=unique_count,
        entropy=entropy,
        is_integer=is_integer,
        is_small_range=is_small_range,
        is_uniform_float=is_uniform_float,
        recommended_strategy=strategy
    )


# =============================================================================
# Phase 2: Decision Engine
# =============================================================================

def _select_strategy(
    n: int,
    presortedness: float,
    is_small_range: bool,
    is_integer: bool,
    is_uniform_float: bool,
    duplicate_ratio: float,
    range_val: float,
    avg_run_length: float
) -> SortStrategy:
    """
    Decision engine: select optimal sorting strategy based on data profile.
    
    Decision tree:
    1. Very small arrays -> Insertion (low overhead)
    2. Nearly sorted (>90% sorted pairs) -> Insertion/Timsort
    3. Small integer range -> Counting Sort (O(n + k))
    4. Fixed-width integers with many elements -> Radix Sort
    5. Uniform floats in [0,1) -> Bucket Sort
    6. General case -> PDQSort (pattern-defeating quicksort)
    """
    
    # Very small arrays: insertion sort has lowest overhead
    if n <= 32:
        return SortStrategy.INSERTION
    
    # Nearly sorted: use insertion or timsort
    if presortedness >= 0.95:
        return SortStrategy.INSERTION if n <= 1000 else SortStrategy.TIMSORT
    
    # High presortedness with runs: timsort excels
    if presortedness >= 0.8 and avg_run_length >= 8:
        return SortStrategy.TIMSORT
    
    # Small integer range: counting sort is O(n + k)
    if is_small_range and range_val <= n:
        return SortStrategy.COUNTING
    
    # Large arrays of integers: radix sort
    if is_integer and n >= 1000 and range_val <= 2**32:
        return SortStrategy.RADIX
    
    # Uniform floats in [0, 1): bucket sort
    if is_uniform_float and n >= 100:
        return SortStrategy.BUCKET
    
    # High duplicate ratio: counting or pdqsort handles well
    if duplicate_ratio >= 0.5 and is_small_range:
        return SortStrategy.COUNTING
    
    # General case: PDQSort (introsort variant)
    return SortStrategy.PDQSORT


# =============================================================================
# Phase 3: Sorting Algorithms
# =============================================================================

def insertion_sort(arr: List[float], left: int = 0, right: int = None) -> None:
    """In-place insertion sort. O(n²) worst, O(n) for nearly sorted."""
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
    """Counting sort for integers. O(n + k) where k = range."""
    if not arr:
        return arr
    
    min_val = min(arr)
    max_val = max(arr)
    range_val = max_val - min_val + 1
    
    count = [0] * range_val
    for val in arr:
        count[val - min_val] += 1
    
    result = []
    for i, c in enumerate(count):
        result.extend([i + min_val] * c)
    
    return result


def radix_sort(arr: List[int]) -> List[int]:
    """LSD Radix sort for non-negative integers. O(d * n) where d = digits."""
    if not arr:
        return arr
    
    # Handle negative numbers by separating
    negatives = [-x for x in arr if x < 0]
    positives = [x for x in arr if x >= 0]
    
    def radix_sort_positive(nums: List[int]) -> List[int]:
        if not nums:
            return nums
        max_val = max(nums)
        exp = 1
        while max_val // exp > 0:
            nums = _counting_sort_by_digit(nums, exp)
            exp *= 10
        return nums
    
    sorted_neg = radix_sort_positive(negatives)
    sorted_pos = radix_sort_positive(positives)
    
    return [-x for x in reversed(sorted_neg)] + sorted_pos


def _counting_sort_by_digit(arr: List[int], exp: int) -> List[int]:
    """Helper for radix sort: sort by specific digit."""
    n = len(arr)
    output = [0] * n
    count = [0] * 10
    
    for val in arr:
        index = (val // exp) % 10
        count[index] += 1
    
    for i in range(1, 10):
        count[i] += count[i - 1]
    
    for i in range(n - 1, -1, -1):
        index = (arr[i] // exp) % 10
        output[count[index] - 1] = arr[i]
        count[index] -= 1
    
    return output


def bucket_sort(arr: List[float], num_buckets: int = None) -> List[float]:
    """Bucket sort for uniform floats in [0, 1). O(n) average."""
    if not arr:
        return arr
    
    n = len(arr)
    if num_buckets is None:
        num_buckets = max(1, n // 10)
    
    # Find actual range
    min_val = min(arr)
    max_val = max(arr)
    range_val = max_val - min_val
    
    if range_val == 0:
        return arr[:]
    
    buckets = [[] for _ in range(num_buckets)]
    
    for val in arr:
        # Normalize to [0, 1) range for bucket index
        normalized = (val - min_val) / range_val
        idx = min(int(normalized * num_buckets), num_buckets - 1)
        buckets[idx].append(val)
    
    # Sort each bucket with insertion sort
    result = []
    for bucket in buckets:
        insertion_sort(bucket)
        result.extend(bucket)
    
    return result


def pdqsort(arr: List[float]) -> None:
    """
    Pattern-Defeating QuickSort (simplified implementation).
    Combines quicksort with insertion sort and heap sort fallback.
    O(n log n) average and worst case.
    """
    _pdqsort_impl(arr, 0, len(arr) - 1, 2 * int(math.log2(len(arr) + 1)) if arr else 0)


def _pdqsort_impl(arr: List[float], left: int, right: int, depth_limit: int) -> None:
    """PDQSort implementation with depth limiting."""
    while right - left >= 16:
        if depth_limit == 0:
            # Fall back to heapsort to guarantee O(n log n)
            _heapsort(arr, left, right)
            return
        
        depth_limit -= 1
        
        # Median-of-three pivot selection
        mid = (left + right) // 2
        if arr[mid] < arr[left]:
            arr[left], arr[mid] = arr[mid], arr[left]
        if arr[right] < arr[left]:
            arr[left], arr[right] = arr[right], arr[left]
        if arr[right] < arr[mid]:
            arr[mid], arr[right] = arr[right], arr[mid]
        
        pivot = arr[mid]
        arr[mid], arr[right - 1] = arr[right - 1], arr[mid]
        
        # Partition
        i = left
        j = right - 1
        while True:
            i += 1
            while arr[i] < pivot:
                i += 1
            j -= 1
            while arr[j] > pivot:
                j -= 1
            if i >= j:
                break
            arr[i], arr[j] = arr[j], arr[i]
        
        arr[i], arr[right - 1] = arr[right - 1], arr[i]
        
        # Recurse on smaller partition, iterate on larger
        if i - left < right - i:
            _pdqsort_impl(arr, left, i - 1, depth_limit)
            left = i + 1
        else:
            _pdqsort_impl(arr, i + 1, right, depth_limit)
            right = i - 1
    
    # Small partition: use insertion sort
    insertion_sort(arr, left, right)


def _heapsort(arr: List[float], left: int, right: int) -> None:
    """Heapsort for fallback. O(n log n) guaranteed."""
    n = right - left + 1
    
    def heapify(size: int, root: int):
        largest = root
        l = 2 * root + 1
        r = 2 * root + 2
        
        if l < size and arr[left + l] > arr[left + largest]:
            largest = l
        if r < size and arr[left + r] > arr[left + largest]:
            largest = r
        
        if largest != root:
            arr[left + root], arr[left + largest] = arr[left + largest], arr[left + root]
            heapify(size, largest)
    
    # Build max heap
    for i in range(n // 2 - 1, -1, -1):
        heapify(n, i)
    
    # Extract elements
    for i in range(n - 1, 0, -1):
        arr[left], arr[left + i] = arr[left + i], arr[left]
        heapify(i, 0)


def timsort(arr: List[float]) -> List[float]:
    """
    Timsort: adaptive merge sort optimized for real-world data.
    Uses Python's built-in sort which is Timsort.
    """
    result = arr[:]
    result.sort()
    return result


# =============================================================================
# Main B*-Sort Interface
# =============================================================================

def bstar_sort(arr: List[float], verbose: bool = False) -> List[float]:
    """
    B*-Sort: Behavior-Driven, Structure-Aware Adaptive Sorting.
    
    Analyzes input data in O(n) time and selects the optimal sorting strategy.
    
    Args:
        arr: Input list to sort
        verbose: If True, print analysis and strategy selection
    
    Returns:
        Sorted list
    """
    if len(arr) <= 1:
        return arr[:]
    
    # Phase 1: Analyze data
    profile = analyze_data(arr)
    
    if verbose:
        print(f"B*-Sort Analysis:")
        print(f"  Size: {profile.size}")
        print(f"  Range: [{profile.min_val}, {profile.max_val}]")
        print(f"  Presortedness: {profile.presortedness:.2%}")
        print(f"  Duplicate ratio: {profile.duplicate_ratio:.2%}")
        print(f"  Run count: {profile.run_count}, Avg run length: {profile.avg_run_length:.1f}")
        print(f"  Is integer: {profile.is_integer}, Small range: {profile.is_small_range}")
        print(f"  Selected strategy: {profile.recommended_strategy.value}")
    
    # Phase 3: Execute selected strategy
    strategy = profile.recommended_strategy
    
    if strategy == SortStrategy.INSERTION:
        result = arr[:]
        insertion_sort(result)
        return result
    
    elif strategy == SortStrategy.COUNTING:
        return counting_sort([int(x) for x in arr])
    
    elif strategy == SortStrategy.RADIX:
        return radix_sort([int(x) for x in arr])
    
    elif strategy == SortStrategy.BUCKET:
        return bucket_sort(arr)
    
    elif strategy == SortStrategy.TIMSORT:
        return timsort(arr)
    
    else:  # PDQSORT
        result = arr[:]
        pdqsort(result)
        return result


def bstar_sort_inplace(arr: List[float], verbose: bool = False) -> None:
    """In-place variant of B*-Sort."""
    sorted_arr = bstar_sort(arr, verbose)
    arr[:] = sorted_arr


# =============================================================================
# Convenience functions
# =============================================================================

def sort(arr: List[float]) -> List[float]:
    """Alias for bstar_sort."""
    return bstar_sort(arr)


if __name__ == "__main__":
    # Quick demo
    import random
    
    print("=" * 60)
    print("B*-Sort Demo")
    print("=" * 60)
    
    # Test 1: Nearly sorted
    print("\n1. Nearly sorted array:")
    arr1 = list(range(100))
    arr1[50], arr1[51] = arr1[51], arr1[50]  # One swap
    result1 = bstar_sort(arr1, verbose=True)
    print(f"   Sorted correctly: {result1 == sorted(arr1)}")
    
    # Test 2: Small integer range
    print("\n2. Small integer range:")
    arr2 = [random.randint(0, 50) for _ in range(1000)]
    result2 = bstar_sort(arr2, verbose=True)
    print(f"   Sorted correctly: {result2 == sorted(arr2)}")
    
    # Test 3: Uniform floats
    print("\n3. Uniform floats [0, 1):")
    arr3 = [random.random() for _ in range(1000)]
    result3 = bstar_sort(arr3, verbose=True)
    print(f"   Sorted correctly: {result3 == sorted(arr3)}")
    
    # Test 4: Random integers (general case)
    print("\n4. Random integers (general case):")
    arr4 = [random.randint(-10000, 10000) for _ in range(1000)]
    result4 = bstar_sort(arr4, verbose=True)
    print(f"   Sorted correctly: {result4 == sorted(arr4)}")
