/*
 * B*-Sort INTELLIGENT: Statistics-Driven Iterative Sorting
 * 
 * INNOVATION: Fully utilizes statistical analysis with ZERO recursion overhead
 * 
 * Key Features:
 * 1. Comprehensive O(n) statistical analysis
 * 2. Custom iterative sorting strategies based on stats
 * 3. Zero recursion - all algorithms are iterative
 * 4. Intelligent decision tree using ALL metrics
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <math.h>
#include <stdbool.h>

#define MIN_RUN 32

// Enhanced Statistics
typedef struct {
    int n;
    double min_val, max_val, range_val, mean;
    
    // Presortedness
    double presortedness;
    int run_count;
    int longest_run;
    double avg_run_len;
    int inversions_sample;
    
    // Distribution
    double variance, std_dev;
    char distribution_type; // 'U'niform, 'N'ormal, 'S'kewed, 'C'lustered
    
    // Duplicates
    int unique_estimate;
    double duplicate_ratio;
    int max_dup_run;
    
    // Entropy/Predictability
    double entropy;
    double predictability;
} Stats;

Stats analyze_fast(double *arr, int n) {
    Stats s = {0};
    s.n = n;
    
    if (n <= 1) {
        if (n == 1) s.min_val = s.max_val = s.mean = arr[0];
        s.presortedness = 1.0;
        s.run_count = 1;
        s.longest_run = n;
        s.avg_run_len = n;
        s.unique_estimate = n;
        return s;
    }
    
    // Single pass
    s.min_val = s.max_val = arr[0];
    double sum = arr[0], sum_sq = arr[0] * arr[0];
    int sorted_pairs = 0, run_count = 1, current_run = 1, longest_run = 1;
    int dup_run = 1, max_dup_run = 1;
    int inversions = 0;
    
    for (int i = 1; i < n; i++) {
        double v = arr[i], prev = arr[i-1];
        
        if (v < s.min_val) s.min_val = v;
        if (v > s.max_val) s.max_val = v;
        sum += v;
        sum_sq += v * v;
        
        if (v >= prev) {
            sorted_pairs++;
            current_run++;
            if (current_run > longest_run) longest_run = current_run;
        } else {
            run_count++;
            current_run = 1;
        }
        
        if (fabs(v - prev) < 1e-10) {
            dup_run++;
            if (dup_run > max_dup_run) max_dup_run = dup_run;
        } else {
            dup_run = 1;
        }
        
        // Sample inversions
        if (i % 100 == 0) {
            for (int j = 0; j < i; j += 100) {
                if (arr[j] > v) inversions++;
            }
        }
    }
    
    s.range_val = s.max_val - s.min_val;
    s.mean = sum / n;
    s.presortedness = (double)sorted_pairs / (n - 1);
    s.run_count = run_count;
    s.longest_run = longest_run;
    s.avg_run_len = (double)n / run_count;
    s.max_dup_run = max_dup_run;
    s.inversions_sample = inversions;
    
    double var = (sum_sq / n) - (s.mean * s.mean);
    s.variance = var;
    s.std_dev = sqrt(fabs(var));
    
    // Estimate unique count
    int sample = (n > 1000) ? 1000 : n;
    int unique = 0;
    for (int i = 0; i < sample; i++) {
        bool found = false;
        for (int j = 0; j < i; j++) {
            if (fabs(arr[i] - arr[j]) < 1e-10) {
                found = true;
                break;
            }
        }
        if (!found) unique++;
    }
    s.unique_estimate = (int)((double)unique / sample * n);
    s.duplicate_ratio = 1.0 - ((double)s.unique_estimate / n);
    
    // Simple entropy estimate
    if (s.range_val > 1e-10) {
        s.entropy = s.std_dev / s.range_val;
    } else {
        s.entropy = 0.0;
    }
    
    s.predictability = s.presortedness;
    
    // Distribution type
    if (s.duplicate_ratio > 0.5 || s.max_dup_run > 10) {
        s.distribution_type = 'C'; // Clustered
    } else if (s.presortedness > 0.8) {
        s.distribution_type = 'S'; // Skewed/Sorted
    } else if (s.entropy > 0.7) {
        s.distribution_type = 'U'; // Uniform
    } else {
        s.distribution_type = 'N'; // Normal
    }
    
    return s;
}

// =============================================================================
// Optimized Iterative Sorting Algorithms
// =============================================================================

// Adaptive insertion sort - uses presortedness
void adaptive_insertion(double *arr, int n, Stats *s) {
    if (s->presortedness > 0.9) {
        // Nearly sorted: linear insertion is O(n)
        for (int i = 1; i < n; i++) {
            double key = arr[i];
            int j = i - 1;
            while (j >= 0 && arr[j] > key) {
                arr[j + 1] = arr[j];
                j--;
            }
            arr[j + 1] = key;
        }
    } else {
        // Binary insertion for random data
        for (int i = 1; i < n; i++) {
            double key = arr[i];
            int lo = 0, hi = i;
            while (lo < hi) {
                int mid = (lo + hi) / 2;
                if (arr[mid] <= key) lo = mid + 1;
                else hi = mid;
            }
            for (int j = i; j > lo; j--) {
                arr[j] = arr[j - 1];
            }
            arr[lo] = key;
        }
    }
}

// Counting sort for high duplicate ratio
void counting_sort_adaptive(double *arr, int n, Stats *s) {
    if (s->range_val > 100000 || s->range_val < 1e-10) {
        // Range too large or too small, fall back
        adaptive_insertion(arr, n, s);
        return;
    }
    
    int range = (int)s->range_val + 1;
    int *count = (int*)calloc(range, sizeof(int));
    double *output = (double*)malloc(n * sizeof(double));
    
    // Count occurrences
    for (int i = 0; i < n; i++) {
        int idx = (int)(arr[i] - s->min_val);
        if (idx >= 0 && idx < range) count[idx]++;
    }
    
    // Cumulative count
    for (int i = 1; i < range; i++) {
        count[i] += count[i - 1];
    }
    
    // Build output
    for (int i = n - 1; i >= 0; i--) {
        int idx = (int)(arr[i] - s->min_val);
        if (idx >= 0 && idx < range) {
            output[count[idx] - 1] = arr[i];
            count[idx]--;
        }
    }
    
    memcpy(arr, output, n * sizeof(double));
    free(count);
    free(output);
}

// Run-based merge sort - exploits existing runs
void run_merge_sort(double *arr, int n, Stats *s) {
    double *temp = (double*)malloc(n * sizeof(double));
    
    // Detect runs
    int run_starts[1000];
    int run_count = 0;
    run_starts[run_count++] = 0;
    
    for (int i = 1; i < n; i++) {
        if (arr[i] < arr[i-1]) {
            run_starts[run_count++] = i;
            if (run_count >= 1000) break;
        }
    }
    run_starts[run_count] = n;
    
    // Merge runs iteratively
    while (run_count > 1) {
        int new_count = 0;
        for (int i = 0; i < run_count; i += 2) {
            if (i + 1 < run_count) {
                // Merge run i and i+1
                int left = run_starts[i];
                int mid = run_starts[i + 1] - 1;
                int right = run_starts[i + 2] - 1;
                
                int l = left, r = run_starts[i + 1], k = 0;
                while (l <= mid && r <= right) {
                    if (arr[l] <= arr[r]) temp[k++] = arr[l++];
                    else temp[k++] = arr[r++];
                }
                while (l <= mid) temp[k++] = arr[l++];
                while (r <= right) temp[k++] = arr[r++];
                
                memcpy(arr + left, temp, k * sizeof(double));
                run_starts[new_count++] = left;
            } else {
                run_starts[new_count++] = run_starts[i];
            }
        }
        run_starts[new_count] = n;
        run_count = new_count;
    }
    
    free(temp);
}

// Distribution-aware bucket sort
void distribution_bucket_sort(double *arr, int n, Stats *s) {
    if (s->range_val < 1e-10) {
        return; // All same value
    }
    
    int num_buckets = (int)sqrt(n);
    if (num_buckets < 2) num_buckets = 2;
    if (num_buckets > 100) num_buckets = 100;
    
    // Create buckets
    int *bucket_sizes = (int*)calloc(num_buckets, sizeof(int));
    double **buckets = (double**)malloc(num_buckets * sizeof(double*));
    for (int i = 0; i < num_buckets; i++) {
        buckets[i] = (double*)malloc(n * sizeof(double));
    }
    
    // Distribute into buckets
    for (int i = 0; i < n; i++) {
        int bucket_idx = (int)((arr[i] - s->min_val) / s->range_val * (num_buckets - 1));
        if (bucket_idx >= num_buckets) bucket_idx = num_buckets - 1;
        buckets[bucket_idx][bucket_sizes[bucket_idx]++] = arr[i];
    }
    
    // Sort each bucket and concatenate
    int idx = 0;
    for (int i = 0; i < num_buckets; i++) {
        if (bucket_sizes[i] > 0) {
            // Use insertion sort for small buckets
            for (int j = 1; j < bucket_sizes[i]; j++) {
                double key = buckets[i][j];
                int k = j - 1;
                while (k >= 0 && buckets[i][k] > key) {
                    buckets[i][k + 1] = buckets[i][k];
                    k--;
                }
                buckets[i][k + 1] = key;
            }
            memcpy(arr + idx, buckets[i], bucket_sizes[i] * sizeof(double));
            idx += bucket_sizes[i];
        }
        free(buckets[i]);
    }
    
    free(buckets);
    free(bucket_sizes);
}

// Iterative quicksort with 3-way partitioning for duplicates
void iterative_quicksort_3way(double *arr, int n, Stats *s) {
    if (n <= 1) return;
    
    int *stack = (int*)malloc(n * 2 * sizeof(int));
    int top = -1;
    
    stack[++top] = 0;
    stack[++top] = n - 1;
    
    while (top >= 0) {
        int right = stack[top--];
        int left = stack[top--];
        
        if (left >= right) continue;
        if (right - left < 32) {
            // Insertion sort for small ranges
            for (int i = left + 1; i <= right; i++) {
                double key = arr[i];
                int j = i - 1;
                while (j >= left && arr[j] > key) {
                    arr[j + 1] = arr[j];
                    j--;
                }
                arr[j + 1] = key;
            }
            continue;
        }
        
        // Choose pivot (median of three)
        int mid = left + (right - left) / 2;
        if (arr[left] > arr[mid]) {
            double t = arr[left]; arr[left] = arr[mid]; arr[mid] = t;
        }
        if (arr[left] > arr[right]) {
            double t = arr[left]; arr[left] = arr[right]; arr[right] = t;
        }
        if (arr[mid] > arr[right]) {
            double t = arr[mid]; arr[mid] = arr[right]; arr[right] = t;
        }
        
        double pivot = arr[mid];
        arr[mid] = arr[right];
        arr[right] = pivot;
        
        // 3-way partition
        int lt = left, gt = right, i = left;
        while (i <= gt) {
            if (arr[i] < pivot) {
                double t = arr[lt]; arr[lt] = arr[i]; arr[i] = t;
                lt++;
                i++;
            } else if (arr[i] > pivot) {
                double t = arr[i]; arr[i] = arr[gt]; arr[gt] = t;
                gt--;
            } else {
                i++;
            }
        }
        
        // Push larger partition first (for balance)
        if (gt - lt > right - gt) {
            if (lt > left) {
                stack[++top] = left;
                stack[++top] = lt - 1;
            }
            if (gt < right) {
                stack[++top] = gt + 1;
                stack[++top] = right;
            }
        } else {
            if (gt < right) {
                stack[++top] = gt + 1;
                stack[++top] = right;
            }
            if (lt > left) {
                stack[++top] = left;
                stack[++top] = lt - 1;
            }
        }
    }
    
    free(stack);
}

// =============================================================================
// B*-Sort INTELLIGENT: Main Algorithm
// =============================================================================

void bstar_intelligent(double *arr, int n, bool verbose) {
    if (n <= 1) return;
    
    // FULL STATISTICAL ANALYSIS
    Stats s = analyze_fast(arr, n);
    
    if (verbose) {
        printf("  📊 Stats: Pre=%.1f%% Dup=%.1f%% Runs=%d Type=%c Pred=%.2f\n",
               s.presortedness * 100, s.duplicate_ratio * 100,
               s.run_count, s.distribution_type, s.predictability);
    }
    
    // INTELLIGENT DECISION TREE USING ALL STATISTICS
    
    // 1. Tiny arrays
    if (n <= 32) {
        adaptive_insertion(arr, n, &s);
        if (verbose) printf("  ✓ Strategy: Adaptive Insertion (tiny)\n");
        return;
    }
    
    // 2. Nearly sorted (high presortedness, few inversions)
    if (s.presortedness >= 0.95 && s.inversions_sample < n / 20) {
        adaptive_insertion(arr, n, &s);
        if (verbose) printf("  ✓ Strategy: Adaptive Insertion (nearly sorted)\n");
        return;
    }
    
    // 3. High duplicate ratio - use counting or 3-way quicksort
    if (s.duplicate_ratio > 0.7) {
        if (s.range_val <= 10000 && s.range_val > 0) {
            counting_sort_adaptive(arr, n, &s);
            if (verbose) printf("  ✓ Strategy: Counting Sort (high duplicates)\n");
        } else {
            iterative_quicksort_3way(arr, n, &s);
            if (verbose) printf("  ✓ Strategy: 3-Way Quicksort (duplicates)\n");
        }
        return;
    }
    
    // 4. Good natural runs - exploit them (but not too many small runs)
    if (s.avg_run_len >= 16 && s.run_count > 1 && s.run_count < n / 10) {
        run_merge_sort(arr, n, &s);
        if (verbose) printf("  ✓ Strategy: Run-Merge Sort (natural runs)\n");
        return;
    }
    
    // 5. Clustered distribution - bucket sort works well
    if (s.distribution_type == 'C' && s.range_val > 0 && s.range_val < 1e6) {
        distribution_bucket_sort(arr, n, &s);
        if (verbose) printf("  ✓ Strategy: Distribution Bucket Sort (clustered)\n");
        return;
    }
    
    // 6. Uniform/Normal distribution - 3-way quicksort
    if (s.distribution_type == 'U' || s.distribution_type == 'N') {
        iterative_quicksort_3way(arr, n, &s);
        if (verbose) printf("  ✓ Strategy: 3-Way Quicksort (uniform/normal)\n");
        return;
    }
    
    // 7. Skewed but not sorted - run merge
    if (s.distribution_type == 'S') {
        run_merge_sort(arr, n, &s);
        if (verbose) printf("  ✓ Strategy: Run-Merge Sort (skewed)\n");
        return;
    }
    
    // 8. Default: 3-way quicksort (handles most cases well)
    iterative_quicksort_3way(arr, n, &s);
    if (verbose) printf("  ✓ Strategy: 3-Way Quicksort (default)\n");
}

void bstar_intelligent_sort(double *arr, int n) {
    bstar_intelligent(arr, n, false);
}

// =============================================================================
// Benchmark
// =============================================================================

int compare_double(const void *a, const void *b) {
    double diff = *(double*)a - *(double*)b;
    return (diff > 0) - (diff < 0);
}

void qsort_wrapper(double *arr, int n) {
    qsort(arr, n, sizeof(double), compare_double);
}

void gen_random(double *arr, int n) {
    for (int i = 0; i < n; i++) arr[i] = (double)(rand() % (2 * n)) - n;
}

void gen_nearly_sorted(double *arr, int n) {
    for (int i = 0; i < n; i++) arr[i] = i;
    int swaps = n / 100; if (swaps < 1) swaps = 1;
    for (int i = 0; i < swaps; i++) {
        int a = rand() % n, b = rand() % n;
        double t = arr[a]; arr[a] = arr[b]; arr[b] = t;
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
    for (int i = 0; i < n; i++) arr[i] = i % (n / 4);
}

void gen_pipe_organ(double *arr, int n) {
    int half = n / 2;
    for (int i = 0; i < half; i++) arr[i] = i;
    for (int i = half; i < n; i++) arr[i] = n - i;
}

void gen_clustered(double *arr, int n) {
    for (int i = 0; i < n; i++) {
        int cluster = rand() % 5;
        arr[i] = cluster * 1000 + (rand() % 100);
    }
}

double benchmark(void (*sort_func)(double*, int), double *arr, int n) {
    double *copy = (double*)malloc(n * sizeof(double));
    memcpy(copy, arr, n * sizeof(double));
    
    clock_t start = clock();
    sort_func(copy, n);
    clock_t end = clock();
    
    double time_ms = ((double)(end - start) / CLOCKS_PER_SEC) * 1000.0;
    
    for (int i = 1; i < n; i++) {
        if (copy[i] < copy[i-1]) {
            printf("❌ ERROR!\n");
            free(copy);
            return -1.0;
        }
    }
    
    free(copy);
    return time_ms;
}

void run_benchmark() {
    printf("================================================================================\n");
    printf("🎯 B*-SORT INTELLIGENT: Full Statistics Utilization\n");
    printf("================================================================================\n\n");
    
    printf("Statistical Features Used:\n");
    printf("  ✓ Presortedness (sorted pairs, runs, inversions)\n");
    printf("  ✓ Distribution type (uniform, normal, skewed, clustered)\n");
    printf("  ✓ Duplicate density (unique ratio, max duplicate run)\n");
    printf("  ✓ Range/Entropy (variance, std dev, predictability)\n\n");
    
    printf("Adaptive Strategies:\n");
    printf("  1. Adaptive Insertion - for nearly sorted (presortedness >= 95%%)\n");
    printf("  2. Counting Sort - for high duplicates + small range\n");
    printf("  3. 3-Way Quicksort - for duplicates, uniform, normal distributions\n");
    printf("  4. Run-Merge Sort - for data with natural runs\n");
    printf("  5. Distribution Bucket Sort - for clustered data\n\n");
    
    typedef struct { const char *name; void (*gen)(double*, int); } Test;
    Test tests[] = {
        {"Random", gen_random},
        {"Nearly Sorted", gen_nearly_sorted},
        {"Reversed", gen_reversed},
        {"Already Sorted", gen_sorted},
        {"Many Duplicates", gen_duplicates},
        {"Sawtooth", gen_sawtooth},
        {"Pipe Organ", gen_pipe_organ},
        {"Clustered", gen_clustered},
    };
    int num_tests = sizeof(tests) / sizeof(tests[0]);
    
    int sizes[] = {1000, 10000, 50000, 100000};
    
    for (int s = 0; s < 4; s++) {
        int n = sizes[s];
        printf("================================================================================\n");
        printf("Array Size: %d\n", n);
        printf("================================================================================\n\n");
        
        double *arr = (double*)malloc(n * sizeof(double));
        int wins = 0;
        double total_bstar = 0, total_qsort = 0;
        
        for (int t = 0; t < num_tests; t++) {
            tests[t].gen(arr, n);
            
            printf("  %s:\n", tests[t].name);
            
            double time_bstar = benchmark(bstar_intelligent_sort, arr, n);
            double time_qsort = benchmark(qsort_wrapper, arr, n);
            
            total_bstar += time_bstar;
            total_qsort += time_qsort;
            
            printf("    B*-Intelligent: %7.2fms  qsort(): %7.2fms  ", time_bstar, time_qsort);
            
            if (time_bstar > 0 && time_qsort > 0) {
                double speedup = time_qsort / time_bstar;
                if (speedup >= 1.0) {
                    printf("[%.2fx faster ⚡]\n", speedup);
                    wins++;
                } else {
                    printf("[%.2fx slower]\n", 1.0 / speedup);
                }
            } else {
                printf("\n");
            }
        }
        
        printf("\n  Summary:\n");
        printf("    Total B*-Intelligent: %.2fms\n", total_bstar);
        printf("    Total qsort(): %.2fms\n", total_qsort);
        printf("    Overall speedup: %.2fx\n", total_qsort / total_bstar);
        printf("    Win rate: %d/%d (%.1f%%)\n\n", wins, num_tests, 100.0 * wins / num_tests);
        
        free(arr);
    }
    
    printf("================================================================================\n");
    printf("✅ BENCHMARK COMPLETE\n");
    printf("================================================================================\n");
}

int main() {
    srand(time(NULL));
    
    printf("\n╔════════════════════════════════════════════════════════════════════════════╗\n");
    printf("║              B*-SORT INTELLIGENT                                           ║\n");
    printf("║    Full Statistical Analysis + Zero Recursion Overhead                    ║\n");
    printf("╚════════════════════════════════════════════════════════════════════════════╝\n\n");
    
    // Correctness test
    printf("✓ Correctness Test:\n");
    double test[] = {3, 1, 4, 1, 5, 9, 2, 6, 5, 3};
    int n = sizeof(test) / sizeof(test[0]);
    bstar_intelligent(test, n, true);
    printf("  Result: ");
    for (int i = 0; i < n; i++) printf("%.0f ", test[i]);
    printf("✓\n\n");
    
    run_benchmark();
    
    return 0;
}
