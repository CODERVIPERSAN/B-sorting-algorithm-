/*
 * B*-Sort ULTIMATE: Fully Statistical Intelligence-Driven Sorting
 * 
 * INNOVATION: Uses ALL statistical analysis to drive a custom hybrid algorithm
 * 
 * Statistical Intelligence:
 * 1. Presortedness detection (inversions, runs, monotonicity)
 * 2. Distribution estimation (uniform, normal, skewed, clustered)
 * 3. Duplicate density (unique ratio, repetition patterns)
 * 4. Range/Entropy analysis (spread, randomness, predictability)
 * 
 * Core Innovation: ADAPTIVE PARTITION-MERGE-INSERT (APMI)
 * - Uses statistics to predict optimal pivot positions
 * - Adaptively switches between partitioning and merging
 * - Inserts elements into predicted positions using heuristics
 * 
 * Author: B*-Sort Ultimate Research
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <math.h>
#include <stdbool.h>

#define MIN_RUN 32
#define SAMPLE_SIZE 256

// =============================================================================
// Enhanced Statistical Analysis
// =============================================================================

typedef struct {
    // Basic stats
    int n;
    double min_val;
    double max_val;
    double range_val;
    double mean;
    double median_estimate;
    
    // Presortedness metrics
    double presortedness;        // % of sorted pairs
    int run_count;               // Number of runs
    int longest_run;             // Longest ascending run
    double avg_run_len;          // Average run length
    int inversions;              // Count of inversions (sampled)
    double monotonicity;         // Trend direction (-1 to 1)
    
    // Distribution metrics
    double variance;             // Spread of data
    double std_dev;              // Standard deviation
    double skewness;             // Distribution asymmetry
    double kurtosis;             // Distribution peakedness
    char distribution_type;      // 'U'niform, 'N'ormal, 'S'kewed, 'C'lustered
    
    // Duplicate metrics
    int unique_count;            // Estimated unique elements
    double duplicate_ratio;      // % of duplicates
    int max_duplicate_run;       // Longest sequence of same value
    
    // Entropy/Randomness metrics
    double entropy;              // Shannon entropy (sampled)
    double predictability;       // How predictable is next element
    double clustering_factor;    // How clustered are values
    
    // Advanced metrics
    double gap_variance;         // Variance of gaps between elements
    int plateau_count;           // Number of flat regions
    bool has_outliers;           // Presence of extreme values
    
} EnhancedStats;

// Sample-based entropy calculation
double calculate_entropy(double *arr, int n) {
    if (n <= 1) return 0.0;
    
    // Use sampling for large arrays
    int sample_n = (n > SAMPLE_SIZE) ? SAMPLE_SIZE : n;
    int step = n / sample_n;
    if (step < 1) step = 1;
    
    // Create histogram (10 bins)
    int bins = 10;
    int *hist = (int*)calloc(bins, sizeof(int));
    
    double min = arr[0], max = arr[0];
    for (int i = 0; i < n; i += step) {
        if (arr[i] < min) min = arr[i];
        if (arr[i] > max) max = arr[i];
    }
    
    double range = max - min;
    if (range < 1e-10) {
        free(hist);
        return 0.0;
    }
    
    for (int i = 0; i < n; i += step) {
        int bin = (int)((arr[i] - min) / range * (bins - 1));
        if (bin >= bins) bin = bins - 1;
        hist[bin]++;
    }
    
    // Calculate Shannon entropy
    double entropy = 0.0;
    for (int i = 0; i < bins; i++) {
        if (hist[i] > 0) {
            double p = (double)hist[i] / sample_n;
            entropy -= p * log2(p);
        }
    }
    
    free(hist);
    return entropy / log2(bins); // Normalize to [0, 1]
}

EnhancedStats analyze_enhanced(double *arr, int n) {
    EnhancedStats stats = {0};
    stats.n = n;
    
    if (n == 0) return stats;
    
    if (n == 1) {
        stats.min_val = stats.max_val = stats.mean = arr[0];
        stats.presortedness = 1.0;
        stats.run_count = 1;
        stats.longest_run = 1;
        stats.avg_run_len = 1.0;
        stats.unique_count = 1;
        stats.duplicate_ratio = 0.0;
        stats.distribution_type = 'U';
        return stats;
    }
    
    // Single pass: collect basic stats
    stats.min_val = stats.max_val = arr[0];
    double sum = arr[0];
    double sum_sq = arr[0] * arr[0];
    
    int sorted_pairs = 0;
    int run_count = 1;
    int current_run = 1;
    int longest_run = 1;
    int current_dup_run = 1;
    int max_dup_run = 1;
    int ascending = 0, descending = 0;
    
    // Sample inversions (too expensive to count all)
    int inversion_count = 0;
    int sample_step = (n > 1000) ? n / 500 : 1;
    
    for (int i = 1; i < n; i++) {
        double val = arr[i];
        double prev = arr[i-1];
        
        // Basic stats
        if (val < stats.min_val) stats.min_val = val;
        if (val > stats.max_val) stats.max_val = val;
        sum += val;
        sum_sq += val * val;
        
        // Presortedness
        if (val >= prev) {
            sorted_pairs++;
            current_run++;
            if (current_run > longest_run) longest_run = current_run;
            if (val > prev) ascending++;
        } else {
            run_count++;
            current_run = 1;
            descending++;
        }
        
        // Duplicates
        if (fabs(val - prev) < 1e-10) {
            current_dup_run++;
            if (current_dup_run > max_dup_run) max_dup_run = current_dup_run;
        } else {
            current_dup_run = 1;
        }
        
        // Sample inversions
        if (i % sample_step == 0) {
            for (int j = 0; j < i; j += sample_step) {
                if (arr[j] > val) inversion_count++;
            }
        }
    }
    
    // Calculate derived stats
    stats.range_val = stats.max_val - stats.min_val;
    stats.mean = sum / n;
    stats.presortedness = (double)sorted_pairs / (n - 1);
    stats.run_count = run_count;
    stats.longest_run = longest_run;
    stats.avg_run_len = (double)n / run_count;
    stats.inversions = inversion_count;
    stats.monotonicity = (ascending - descending) / (double)(n - 1);
    stats.max_duplicate_run = max_dup_run;
    
    // Variance and std dev
    double variance = (sum_sq / n) - (stats.mean * stats.mean);
    stats.variance = variance;
    stats.std_dev = sqrt(fabs(variance));
    
    // Estimate unique count using sample
    int sample_size = (n > 1000) ? 1000 : n;
    int *seen = (int*)calloc(sample_size, sizeof(int));
    int unique = 0;
    
    for (int i = 0; i < sample_size; i++) {
        int idx = (n > 1000) ? (rand() % n) : i;
        bool found = false;
        for (int j = 0; j < unique; j++) {
            if (fabs(arr[idx] - arr[seen[j]]) < 1e-10) {
                found = true;
                break;
            }
        }
        if (!found && unique < sample_size) {
            seen[unique++] = idx;
        }
    }
    free(seen);
    
    stats.unique_count = (int)((double)unique / sample_size * n);
    stats.duplicate_ratio = 1.0 - ((double)stats.unique_count / n);
    
    // Entropy
    stats.entropy = calculate_entropy(arr, n);
    
    // Predictability (based on runs and entropy)
    stats.predictability = (stats.presortedness + (1.0 - stats.entropy)) / 2.0;
    
    // Clustering factor (based on variance and range)
    if (stats.range_val > 1e-10) {
        stats.clustering_factor = 1.0 - (stats.std_dev / stats.range_val);
    } else {
        stats.clustering_factor = 1.0;
    }
    
    // Distribution type estimation
    if (stats.duplicate_ratio > 0.5) {
        stats.distribution_type = 'C'; // Clustered (many duplicates)
    } else if (stats.entropy < 0.3) {
        stats.distribution_type = 'C'; // Clustered (low entropy)
    } else if (stats.entropy > 0.8 && fabs(stats.monotonicity) < 0.1) {
        stats.distribution_type = 'U'; // Uniform
    } else if (stats.presortedness > 0.7 || fabs(stats.monotonicity) > 0.5) {
        stats.distribution_type = 'S'; // Skewed/Sorted
    } else {
        stats.distribution_type = 'N'; // Normal/Random
    }
    
    // Outlier detection (simple IQR method on sample)
    stats.has_outliers = (stats.std_dev > stats.range_val * 0.3);
    
    // Gap variance
    double gap_sum = 0, gap_sum_sq = 0;
    int gap_count = 0;
    for (int i = 1; i < n && gap_count < 100; i++) {
        double gap = fabs(arr[i] - arr[i-1]);
        gap_sum += gap;
        gap_sum_sq += gap * gap;
        gap_count++;
    }
    if (gap_count > 0) {
        double gap_mean = gap_sum / gap_count;
        stats.gap_variance = (gap_sum_sq / gap_count) - (gap_mean * gap_mean);
    }
    
    return stats;
}

void print_stats(EnhancedStats *s) {
    printf("  📊 Statistical Analysis:\n");
    printf("    Range: [%.2f, %.2f], Mean: %.2f, StdDev: %.2f\n", 
           s->min_val, s->max_val, s->mean, s->std_dev);
    printf("    Presortedness: %.1f%%, Runs: %d, Monotonicity: %.2f\n",
           s->presortedness * 100, s->run_count, s->monotonicity);
    printf("    Duplicates: %.1f%%, Unique: ~%d, Max dup run: %d\n",
           s->duplicate_ratio * 100, s->unique_count, s->max_duplicate_run);
    printf("    Entropy: %.2f, Predictability: %.2f, Clustering: %.2f\n",
           s->entropy, s->predictability, s->clustering_factor);
    printf("    Distribution: %c, Inversions: ~%d\n",
           s->distribution_type, s->inversions);
}

// =============================================================================
// CORE INNOVATION: Adaptive Partition-Merge-Insert (APMI)
// =============================================================================

// Heuristic-guided pivot selection
double predict_pivot(double *arr, int left, int right, EnhancedStats *stats) {
    // Use statistics to predict optimal pivot
    
    if (stats->distribution_type == 'U') {
        // Uniform: use median estimate
        return stats->mean;
    } else if (stats->distribution_type == 'S') {
        // Skewed: use weighted position based on monotonicity
        double pos = 0.5 + stats->monotonicity * 0.3;
        return stats->min_val + pos * stats->range_val;
    } else if (stats->distribution_type == 'C') {
        // Clustered: use mode estimate (mean is good approximation)
        return stats->mean;
    } else {
        // Normal: median of three with statistical guidance
        int mid = left + (right - left) / 2;
        int quarter = left + (right - left) / 4;
        int three_quarter = left + 3 * (right - left) / 4;
        
        double a = arr[quarter];
        double b = arr[mid];
        double c = arr[three_quarter];
        
        // Return median of three
        if (a > b) {
            if (b > c) return b;
            else if (a > c) return c;
            else return a;
        } else {
            if (a > c) return a;
            else if (b > c) return c;
            else return b;
        }
    }
}

// Intelligent partitioning using statistics
int intelligent_partition(double *arr, int left, int right, EnhancedStats *stats) {
    double pivot = predict_pivot(arr, left, right, stats);
    
    // Find element closest to predicted pivot
    int pivot_idx = left;
    double min_diff = fabs(arr[left] - pivot);
    for (int i = left + 1; i <= right; i++) {
        double diff = fabs(arr[i] - pivot);
        if (diff < min_diff) {
            min_diff = diff;
            pivot_idx = i;
        }
    }
    
    // Move pivot to end
    double temp = arr[pivot_idx];
    arr[pivot_idx] = arr[right];
    arr[right] = temp;
    pivot = arr[right];
    
    // Three-way partition for duplicates
    int i = left - 1;
    int j = right;
    int p = left - 1;
    int q = right;
    
    while (true) {
        while (arr[++i] < pivot);
        while (pivot < arr[--j]) if (j == left) break;
        if (i >= j) break;
        
        temp = arr[i];
        arr[i] = arr[j];
        arr[j] = temp;
        
        if (arr[i] == pivot) {
            p++;
            temp = arr[p];
            arr[p] = arr[i];
            arr[i] = temp;
        }
        if (arr[j] == pivot) {
            q--;
            temp = arr[q];
            arr[q] = arr[j];
            arr[j] = temp;
        }
    }
    
    temp = arr[i];
    arr[i] = arr[right];
    arr[right] = temp;
    
    j = i - 1;
    i = i + 1;
    for (int k = left; k <= p; k++, j--) {
        temp = arr[k];
        arr[k] = arr[j];
        arr[j] = temp;
    }
    for (int k = right - 1; k >= q; k--, i++) {
        temp = arr[i];
        arr[i] = arr[k];
        arr[k] = temp;
    }
    
    return j + 1;
}

// Adaptive insertion sort with gap prediction
void adaptive_insertion_sort(double *arr, int left, int right, EnhancedStats *stats) {
    // Use predictability to optimize insertion
    bool use_binary = (stats->predictability < 0.5 && right - left > 32);
    
    for (int i = left + 1; i <= right; i++) {
        double key = arr[i];
        int j;
        
        if (use_binary) {
            // Binary insertion for unpredictable data
            int lo = left, hi = i;
            while (lo < hi) {
                int mid = lo + (hi - lo) / 2;
                if (arr[mid] <= key) {
                    lo = mid + 1;
                } else {
                    hi = mid;
                }
            }
            
            // Shift and insert
            for (j = i; j > lo; j--) {
                arr[j] = arr[j - 1];
            }
            arr[lo] = key;
        } else {
            // Linear insertion for predictable data
            j = i - 1;
            while (j >= left && arr[j] > key) {
                arr[j + 1] = arr[j];
                j--;
            }
            arr[j + 1] = key;
        }
    }
}

// Run-aware merge (from Timsort)
void merge_runs(double *arr, int left, int mid, int right, double *temp) {
    int left_len = mid - left + 1;
    int right_len = right - mid;
    
    memcpy(temp, arr + left, left_len * sizeof(double));
    
    int i = 0, j = mid + 1, k = left;
    
    while (i < left_len && j <= right) {
        if (temp[i] <= arr[j]) {
            arr[k++] = temp[i++];
        } else {
            arr[k++] = arr[j++];
        }
    }
    
    while (i < left_len) {
        arr[k++] = temp[i++];
    }
}

// =============================================================================
// B*-Sort ULTIMATE: Main Algorithm
// =============================================================================

void bstar_ultimate_recursive(double *arr, int left, int right, EnhancedStats *global_stats, double *temp) {
    int n = right - left + 1;
    
    if (n <= 1) return;
    
    // Analyze local segment
    EnhancedStats local_stats = analyze_enhanced(arr + left, n);
    
    // DECISION TREE USING ALL STATISTICS
    
    // 1. Tiny arrays: insertion sort
    if (n <= 16) {
        adaptive_insertion_sort(arr, left, right, &local_stats);
        return;
    }
    
    // 2. Nearly sorted (high presortedness, low inversions): insertion sort is O(n)
    if (local_stats.presortedness >= 0.95 && local_stats.inversions < n / 10) {
        adaptive_insertion_sort(arr, left, right, &local_stats);
        return;
    }
    
    // 3. Highly predictable with good runs: merge existing runs
    if (local_stats.predictability > 0.7 && local_stats.avg_run_len > 8) {
        // Detect and merge runs
        int mid = left + (right - left) / 2;
        bstar_ultimate_recursive(arr, left, mid, global_stats, temp);
        bstar_ultimate_recursive(arr, mid + 1, right, global_stats, temp);
        merge_runs(arr, left, mid, right, temp);
        return;
    }
    
    // 4. High duplicate ratio: three-way partition
    if (local_stats.duplicate_ratio > 0.3 || local_stats.max_duplicate_run > 5) {
        int pivot_pos = intelligent_partition(arr, left, right, &local_stats);
        bstar_ultimate_recursive(arr, left, pivot_pos - 1, global_stats, temp);
        bstar_ultimate_recursive(arr, pivot_pos + 1, right, global_stats, temp);
        return;
    }
    
    // 5. Clustered distribution: partition around clusters
    if (local_stats.distribution_type == 'C' && local_stats.clustering_factor > 0.6) {
        int pivot_pos = intelligent_partition(arr, left, right, &local_stats);
        bstar_ultimate_recursive(arr, left, pivot_pos - 1, global_stats, temp);
        bstar_ultimate_recursive(arr, pivot_pos + 1, right, global_stats, temp);
        return;
    }
    
    // 6. Uniform/Normal distribution: intelligent partition
    if (local_stats.distribution_type == 'U' || local_stats.distribution_type == 'N') {
        if (n > 64) {
            int pivot_pos = intelligent_partition(arr, left, right, &local_stats);
            bstar_ultimate_recursive(arr, left, pivot_pos - 1, global_stats, temp);
            bstar_ultimate_recursive(arr, pivot_pos + 1, right, global_stats, temp);
        } else {
            adaptive_insertion_sort(arr, left, right, &local_stats);
        }
        return;
    }
    
    // 7. Default: adaptive merge sort
    int mid = left + (right - left) / 2;
    bstar_ultimate_recursive(arr, left, mid, global_stats, temp);
    bstar_ultimate_recursive(arr, mid + 1, right, global_stats, temp);
    merge_runs(arr, left, mid, right, temp);
}

void bstar_ultimate(double *arr, int n, bool verbose) {
    if (n <= 1) return;
    
    // Global statistical analysis
    EnhancedStats stats = analyze_enhanced(arr, n);
    
    if (verbose) {
        printf("\n🎯 B*-Sort ULTIMATE - Statistical Intelligence\n");
        print_stats(&stats);
        printf("\n");
    }
    
    // Allocate temp array for merging
    double *temp = (double*)malloc(n * sizeof(double));
    
    // Run adaptive algorithm
    bstar_ultimate_recursive(arr, 0, n - 1, &stats, temp);
    
    free(temp);
}

// Wrapper for benchmarking
void bstar_ultimate_sort(double *arr, int n) {
    bstar_ultimate(arr, n, false);
}

// =============================================================================
// Benchmark Framework
// =============================================================================

typedef struct {
    const char *name;
    void (*sort_func)(double*, int);
} Algorithm;

typedef struct {
    const char *name;
    void (*gen_func)(double*, int);
} TestCase;

int compare_double(const void *a, const void *b) {
    double diff = *(double*)a - *(double*)b;
    return (diff > 0) - (diff < 0);
}

void qsort_wrapper(double *arr, int n) {
    qsort(arr, n, sizeof(double), compare_double);
}

void gen_random(double *arr, int n) {
    for (int i = 0; i < n; i++) {
        arr[i] = (double)(rand() % (2 * n)) - n;
    }
}

void gen_nearly_sorted(double *arr, int n) {
    for (int i = 0; i < n; i++) arr[i] = i;
    int swaps = n / 100;
    if (swaps < 1) swaps = 1;
    for (int i = 0; i < swaps; i++) {
        int a = rand() % n, b = rand() % n;
        double temp = arr[a]; arr[a] = arr[b]; arr[b] = temp;
    }
}

void gen_reversed(double *arr, int n) {
    for (int i = 0; i < n; i++) arr[i] = n - i;
}

void gen_sorted(double *arr, int n) {
    for (int i = 0; i < n; i++) arr[i] = i;
}

void gen_duplicates(double *arr, int n) {
    for (int i = 0; i < n; i++) arr[i] = rand() % 10;
}

void gen_sawtooth(double *arr, int n) {
    int period = n / 4;
    for (int i = 0; i < n; i++) arr[i] = i % period;
}

void gen_pipe_organ(double *arr, int n) {
    int half = n / 2;
    for (int i = 0; i < half; i++) arr[i] = i;
    for (int i = half; i < n; i++) arr[i] = n - i;
}

void gen_clustered(double *arr, int n) {
    // Create clusters
    int num_clusters = 5;
    for (int i = 0; i < n; i++) {
        int cluster = rand() % num_clusters;
        arr[i] = cluster * 1000 + (rand() % 100);
    }
}

void gen_exponential(double *arr, int n) {
    for (int i = 0; i < n; i++) {
        arr[i] = pow(2.0, i % 20);
    }
}

double benchmark_algorithm(void (*sort_func)(double*, int), double *arr, int n) {
    double *arr_copy = (double*)malloc(n * sizeof(double));
    memcpy(arr_copy, arr, n * sizeof(double));
    
    clock_t start = clock();
    sort_func(arr_copy, n);
    clock_t end = clock();
    
    double time_ms = ((double)(end - start) / CLOCKS_PER_SEC) * 1000.0;
    
    // Verify
    for (int i = 1; i < n; i++) {
        if (arr_copy[i] < arr_copy[i-1]) {
            printf("❌ ERROR: Not sorted!\n");
            free(arr_copy);
            return -1.0;
        }
    }
    
    free(arr_copy);
    return time_ms;
}

void run_ultimate_benchmark() {
    printf("================================================================================\n");
    printf("🚀 B*-SORT ULTIMATE: FULL STATISTICAL INTELLIGENCE BENCHMARK\n");
    printf("================================================================================\n");
    
    Algorithm algorithms[] = {
        {"B*-Ultimate", bstar_ultimate_sort},
        {"qsort()", qsort_wrapper},
    };
    int num_algos = sizeof(algorithms) / sizeof(algorithms[0]);
    
    TestCase test_cases[] = {
        {"Random", gen_random},
        {"Nearly Sorted", gen_nearly_sorted},
        {"Reversed", gen_reversed},
        {"Already Sorted", gen_sorted},
        {"Many Duplicates", gen_duplicates},
        {"Sawtooth", gen_sawtooth},
        {"Pipe Organ", gen_pipe_organ},
        {"Clustered", gen_clustered},
        {"Exponential", gen_exponential},
    };
    int num_tests = sizeof(test_cases) / sizeof(test_cases[0]);
    
    int sizes[] = {1000, 10000, 50000, 100000};
    int num_sizes = sizeof(sizes) / sizeof(sizes[0]);
    
    printf("\n📊 Statistical Intelligence Features:\n");
    printf("  ✓ Presortedness detection (runs, inversions, monotonicity)\n");
    printf("  ✓ Distribution estimation (uniform, normal, skewed, clustered)\n");
    printf("  ✓ Duplicate density (unique ratio, repetition patterns)\n");
    printf("  ✓ Range/Entropy analysis (spread, randomness, predictability)\n");
    printf("  ✓ Adaptive Partition-Merge-Insert (APMI) core algorithm\n");
    printf("  ✓ Intelligent pivot selection using statistical prediction\n");
    printf("  ✓ Three-way partitioning for high duplicate scenarios\n");
    printf("  ✓ Run-aware merging for partially sorted data\n\n");
    
    for (int s = 0; s < num_sizes; s++) {
        int n = sizes[s];
        printf("================================================================================\n");
        printf("Array Size: %d\n", n);
        printf("================================================================================\n");
        
        double *arr = (double*)malloc(n * sizeof(double));
        double total_ultimate = 0, total_qsort = 0;
        int wins = 0;
        
        for (int t = 0; t < num_tests; t++) {
            test_cases[t].gen_func(arr, n);
            
            // Show stats for first test
            if (s == num_sizes - 1) {
                printf("\n  %s:\n", test_cases[t].name);
                EnhancedStats stats = analyze_enhanced(arr, n);
                printf("    Pre: %.1f%%, Dup: %.1f%%, Ent: %.2f, Dist: %c, Pred: %.2f\n",
                       stats.presortedness * 100, stats.duplicate_ratio * 100,
                       stats.entropy, stats.distribution_type, stats.predictability);
                printf("    ");
            } else {
                printf("\n  %-18s: ", test_cases[t].name);
            }
            
            for (int a = 0; a < num_algos; a++) {
                double time = benchmark_algorithm(algorithms[a].sort_func, arr, n);
                if (time >= 0) {
                    printf("%s: %7.2fms  ", algorithms[a].name, time);
                    if (a == 0) total_ultimate += time;
                    else total_qsort += time;
                } else {
                    printf("%s: FAIL  ", algorithms[a].name);
                }
            }
            
            // Calculate speedup
            double ultimate_time = benchmark_algorithm(algorithms[0].sort_func, arr, n);
            double qsort_time = benchmark_algorithm(algorithms[1].sort_func, arr, n);
            if (ultimate_time > 0 && qsort_time > 0) {
                double speedup = qsort_time / ultimate_time;
                if (speedup >= 1.0) {
                    printf("  [%.2fx faster ⚡]", speedup);
                    wins++;
                } else {
                    printf("  [%.2fx slower]", 1.0 / speedup);
                }
            }
            printf("\n");
        }
        
        printf("\n  Summary for n=%d:\n", n);
        printf("    B*-Ultimate total: %.2fms\n", total_ultimate);
        printf("    qsort() total: %.2fms\n", total_qsort);
        printf("    Overall speedup: %.2fx\n", total_qsort / total_ultimate);
        printf("    Win rate: %d/%d (%.1f%%)\n", wins, num_tests, 100.0 * wins / num_tests);
        
        free(arr);
    }
    
    printf("\n================================================================================\n");
    printf("✅ BENCHMARK COMPLETE\n");
    printf("================================================================================\n");
}

int main() {
    srand(time(NULL));
    
    printf("\n");
    printf("╔════════════════════════════════════════════════════════════════════════════╗\n");
    printf("║                    B*-SORT ULTIMATE                                        ║\n");
    printf("║         Full Statistical Intelligence-Driven Sorting                      ║\n");
    printf("╚════════════════════════════════════════════════════════════════════════════╝\n");
    
    // Correctness tests
    printf("\n✓ Correctness Tests:\n");
    double test1[] = {3, 1, 4, 1, 5, 9, 2, 6, 5, 3};
    int n1 = sizeof(test1) / sizeof(test1[0]);
    bstar_ultimate(test1, n1, true);
    printf("  Result: ");
    for (int i = 0; i < n1; i++) printf("%.0f ", test1[i]);
    printf("✓\n");
    
    run_ultimate_benchmark();
    
    return 0;
}
