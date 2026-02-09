# B*-Sort: Heuristic-Guided Sorting Algorithm

**Inspired by A\* search**: Just as A\* uses `f(n) = g(n) + h(n)` to guide pathfinding, B\*-Sort uses statistical heuristics to guide element placement during sorting.

## Key Concept

> ⚠️ **Important**: B*-Sort does **not** break the Ω(n log n) comparison-based lower bound.  
> It uses heuristics derived from data analysis to make smarter sorting decisions.

## How It Works (Like A* for Sorting)

### Phase 1: Build the "Map" (O(n) Statistical Analysis)

Single-pass analysis computes:
- **Presortedness**: Fraction of sorted adjacent pairs (0 = random, 1 = sorted)
- **Inversions estimate**: How "unsorted" the data is
- **Run detection**: Count and length of ascending/descending runs
- **Distribution**: Uniform vs normal, variance, range
- **Entropy**: Information content of the data
- **Unique ratio**: Duplicate density

### Phase 2: Heuristic Function `h(element) → ideal_position`

The core innovation - like A*'s distance heuristic:

```python
def ideal_position(value):
    # Estimate where this element should be in sorted order
    normalized = (value - min_val) / range
    return int(normalized * (n - 1))
```

This heuristic guides:
- **Bucket placement**: Elements go to buckets based on estimated position
- **Pivot selection**: Choose pivots that balance partitions
- **Misplacement detection**: Identify elements that are "far" from ideal

### Phase 3: Strategy Selection

| Condition | Strategy | Rationale |
|-----------|----------|-----------|
| n ≤ 64 | Insertion | Lowest overhead |
| ≥99% sorted, ≤3 runs | Insertion | O(n) for nearly sorted |
| Avg run ≥ 16 | Run-Merge | Exploit natural runs (like Timsort) |
| Default | Heuristic Bucket | Use h(element) for placement |

## Usage

```python
from bstar_sort_v3 import bstar_sort, analyze, Heuristic

# Basic usage
arr = [3, 1, 4, 1, 5, 9, 2, 6]
sorted_arr = bstar_sort(arr)

# With verbose output (shows analysis and strategy)
sorted_arr = bstar_sort(arr, verbose=True)

# Use the heuristic directly
stats = analyze(arr)
h = Heuristic(stats)
print(f"Element 5 ideal position: {h.ideal_position(5)}")
print(f"Presortedness: {stats.presortedness:.1%}")
```

## Files

| File | Description |
|------|-------------|
| `bstar_sort_v3.py` | **Main implementation** - heuristic-guided sorting |
| `bstar_sort_v2.py` | Earlier version with multiple methods |
| `bstar_sort.py` | Original adaptive strategy selector |
| `benchmark.py` | Benchmarking suite |

## The A* Analogy

| A* Search | B*-Sort |
|-----------|---------|
| `g(n)` = cost so far | Current position in array |
| `h(n)` = estimated distance to goal | `h(element)` = estimated ideal position |
| Expands most promising nodes first | Places most certain elements first |
| Uses heuristic to prune search space | Uses heuristic for bucket/partition decisions |

## Performance

B*-Sort is implemented in pure Python, so it's slower than C-optimized `sorted()`. However, the **algorithm design** demonstrates:

- ✅ O(n) analysis overhead
- ✅ Intelligent strategy selection based on data characteristics  
- ✅ Heuristic-guided element placement
- ✅ Correct results on all test cases

## What You CAN Claim

✅ Heuristic-guided sorting (like A* for search)  
✅ Statistical analysis drives sorting decisions  
✅ Adaptive strategy selection  
✅ O(n log n) worst-case guaranteed  

## What You CANNOT Claim

❌ O(n) general sorting  
❌ Beating comparison-based lower bound  
❌ Asymptotic breakthrough  

## Research Presentation

> "B*-Sort is a heuristic-guided sorting algorithm inspired by A* search. It analyzes input data in O(n) time to build a statistical model, then uses a heuristic function h(element) to estimate each element's ideal sorted position. This heuristic guides bucket placement, pivot selection, and strategy decisions, achieving practical efficiency on structured data while maintaining O(n log n) worst-case complexity."

## License

MIT
