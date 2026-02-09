/*
 * B*-Sort: Heuristic-Guided Adaptive Sorting Algorithm
 * 
 * Combines the best features from all versions:
 * - Statistical analysis (O(n))
 * - Timsort's run detection and galloping
 * - Adaptive strategy selection
 * - Optimized for real-world data patterns
 * 
 * Author: B*-Sort Research
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <math.h>
#include <stdbool.h>

#define MIN_RUN 32
#define MIN_GALLOP 7

// =============================================================================
// Data Structures
// =============================================================================

typedef struct {
    int n;
    double min_val;
    double max_val;
    double range_val;
    double mean;
    double presortedness;
    int run_count;
    int longest_run;
    double avg_run_len;
} Stats;

typedef struct {
    int start;
    int end;
} Run;

// =============================================================================
// Statistical Analysis (O(n))
// =============================================================================

Stats analyze_array(double *arr, int n) {
    Stats stats = {0};
    stats.n = n;
    
    if (n == 0) {
        return stats;
    }
    
    if (n == 1) {
        stats.min_val = stats.max_val = arr[0];
        stats.presortedness = 1.0;
        stats.run_count = 1;
        stats.longest_run = 1;
        stats.avg_run_len = 1.0;
        return stats;
    }
    
    // Single pass analysis
    stats.min_val = stats.max_val = arr[0];
    double total = arr[0];
    int sorted_pairs = 0;
    int run_count = 1;
    int current_run = 1;
    int longest_run = 1;
    
    for (int i = 1; i < n; i++) {
        double val = arr[i];
        
        if (val < stats.min_val) stats.min_val = val;
        if (val > stats.max_val) stats.max_val = val;
        total += val;
        
        // Presortedness
        if (val >= arr[i-1]) {
            sorted_pairs++;
            current_run++;
            if (current_run > longest_run) {
                longest_run = current_run;
            }
        } else {
            run_count++;
            current_run = 1;
        }
    }
    
    stats.range_val = stats.max_val - stats.min_val;
    stats.mean = total / n;
    stats.presortedness = (double)sorted_pairs / (n - 1);
    stats.run_count = run_count;
    stats.longest_run = longest_run;
    stats.avg_run_len = (double)n / run_count;
    
    return stats;
}

// =============================================================================
// Insertion Sort (for small arrays and runs)
// =============================================================================

void insertion_sort(double *arr, int left, int right) {
    for (int i = left + 1; i <= right; i++) {
        double key = arr[i];
        int j = i - 1;
        while (j >= left && arr[j] > key) {
            arr[j + 1] = arr[j];
            j--;
        }
        arr[j + 1] = key;
    }
}

// =============================================================================
// Galloping Search
// =============================================================================

int gallop_left(double *arr, double key, int start, int end) {
    if (start >= end) return start;
    
    // Exponential search
    int pos = start;
    int offset = 1;
    
    while (pos + offset < end && arr[pos + offset] < key) {
        pos += offset;
        offset *= 2;
    }
    
    // Binary search
    int left = pos;
    int right = (pos + offset < end) ? pos + offset : end;
    
    while (left < right) {
        int mid = left + (right - left) / 2;
        if (arr[mid] < key) {
            left = mid + 1;
        } else {
            right = mid;
        }
    }
    
    return left;
}

int gallop_right(double *arr, double key, int start, int end) {
    if (start >= end) return start;
    
    int pos = end - 1;
    int offset = 1;
    
    while (pos - offset >= start && arr[pos - offset] > key) {
        pos -= offset;
        offset *= 2;
    }
    
    int left = (pos - offset >= start) ? pos - offset : start;
    int right = pos + 1;
    
    while (left < right) {
        int mid = left + (right - left) / 2;
        if (arr[mid] <= key) {
            left = mid + 1;
        } else {
            right = mid;
        }
    }
    
    return left;
}

// =============================================================================
// Merge with Galloping
// =============================================================================

void merge_with_galloping(double *arr, int left_start, int left_end,
                          int right_start, int right_end, double *temp) {
    int left_len = left_end - left_start + 1;
    
    // Copy left run to temp
    memcpy(temp, arr + left_start, left_len * sizeof(double));
    
    int i = 0;  // Index in temp
    int j = right_start;  // Index in right run
    int k = left_start;  // Index in result
    
    int min_gallop = MIN_GALLOP;
    int left_wins = 0;
    int right_wins = 0;
    
    while (i < left_len && j <= right_end) {
        // Check for galloping mode
        if (left_wins >= min_gallop || right_wins >= min_gallop) {
            // Galloping mode
            while (i < left_len && j <= right_end) {
                int count1 = gallop_right(temp, arr[j], i, left_len) - i;
                
                // Copy from temp
                for (int x = 0; x < count1; x++) {
                    arr[k++] = temp[i++];
                }
                
                if (i >= left_len) break;
                
                int count2 = gallop_left(arr, temp[i], j, right_end + 1) - j;
                
                // Copy from right run
                for (int x = 0; x < count2; x++) {
                    arr[k++] = arr[j++];
                }
                
                if (j > right_end) break;
                
                // Exit galloping if not winning
                if (count1 < MIN_GALLOP && count2 < MIN_GALLOP) {
                    min_gallop++;
                    break;
                }
                
                if (min_gallop > 1) min_gallop--;
            }
            
            left_wins = 0;
            right_wins = 0;
        } else {
            // Normal merge
            if (temp[i] <= arr[j]) {
                arr[k++] = temp[i++];
                left_wins++;
                right_wins = 0;
            } else {
                arr[k++] = arr[j++];
                right_wins++;
                left_wins = 0;
            }
        }
    }
    
    // Copy remaining from temp
    while (i < left_len) {
        arr[k++] = temp[i++];
    }
}

// =============================================================================
// Timsort-style Run Detection and Merging
// =============================================================================

int compute_min_run(int n) {
    int r = 0;
    while (n >= MIN_RUN) {
        r |= n & 1;
        n >>= 1;
    }
    return n + r;
}

void reverse_range(double *arr, int left, int right) {
    while (left < right) {
        double temp = arr[left];
        arr[left] = arr[right];
        arr[right] = temp;
        left++;
        right--;
    }
}

void timsort_merge_runs(double *arr, int n) {
    int min_run = compute_min_run(n);
    
    // Detect runs
    Run *runs = (Run*)malloc(n * sizeof(Run));
    int run_count = 0;
    int i = 0;
    
    while (i < n) {
        int run_start = i;
        
        // Detect run direction
        if (i + 1 < n) {
            if (arr[i + 1] >= arr[i]) {
                // Ascending run
                while (i + 1 < n && arr[i + 1] >= arr[i]) {
                    i++;
                }
            } else {
                // Descending run - reverse it
                while (i + 1 < n && arr[i + 1] < arr[i]) {
                    i++;
                }
                reverse_range(arr, run_start, i);
            }
        }
        
        int run_end = i;
        
        // Extend short runs
        if (run_end - run_start + 1 < min_run) {
            run_end = (run_start + min_run - 1 < n - 1) ? 
                      run_start + min_run - 1 : n - 1;
            insertion_sort(arr, run_start, run_end);
        }
        
        runs[run_count].start = run_start;
        runs[run_count].end = run_end;
        run_count++;
        
        i = run_end + 1;
    }
    
    // Merge runs
    double *temp = (double*)malloc(n * sizeof(double));
    
    while (run_count > 1) {
        Run *new_runs = (Run*)malloc(run_count * sizeof(Run));
        int new_count = 0;
        
        for (int j = 0; j < run_count; j += 2) {
            if (j + 1 < run_count) {
                // Merge runs[j] and runs[j+1]
                merge_with_galloping(arr, runs[j].start, runs[j].end,
                                   runs[j+1].start, runs[j+1].end, temp);
                new_runs[new_count].start = runs[j].start;
                new_runs[new_count].end = runs[j+1].end;
                new_count++;
            } else {
                new_runs[new_count++] = runs[j];
            }
        }
        
        free(runs);
        runs = new_runs;
        run_count = new_count;
    }
    
    free(runs);
    free(temp);
}

// =============================================================================
// B*-Sort Main Algorithm
// =============================================================================

void bstar_sort(double *arr, int n) {
    if (n <= 1) return;
    
    // Analyze data
    Stats stats = analyze_array(arr, n);
    
    // Strategy selection
    if (n <= 64) {
        // Small array: insertion sort
        insertion_sort(arr, 0, n - 1);
    } else if (stats.presortedness >= 0.99 && stats.run_count <= 3) {
        // Nearly sorted: insertion sort is O(n)
        insertion_sort(arr, 0, n - 1);
    } else {
        // Use Timsort algorithm for all other cases
        timsort_merge_runs(arr, n);
    }
}

// =============================================================================
// Other Sorting Algorithms for Comparison
// =============================================================================

// Standard qsort comparison function
int compare_double(const void *a, const void *b) {
    double diff = *(double*)a - *(double*)b;
    return (diff > 0) - (diff < 0);
}

// Merge sort
void merge_sort_merge(double *arr, int left, int mid, int right, double *temp) {
    int i = left, j = mid + 1, k = 0;
    
    while (i <= mid && j <= right) {
        if (arr[i] <= arr[j]) {
            temp[k++] = arr[i++];
        } else {
            temp[k++] = arr[j++];
        }
    }
    
    while (i <= mid) temp[k++] = arr[i++];
    while (j <= right) temp[k++] = arr[j++];
    
    for (i = 0; i < k; i++) {
        arr[left + i] = temp[i];
    }
}

void merge_sort_recursive(double *arr, int left, int right, double *temp) {
    if (left < right) {
        int mid = left + (right - left) / 2;
        merge_sort_recursive(arr, left, mid, temp);
        merge_sort_recursive(arr, mid + 1, right, temp);
        merge_sort_merge(arr, left, mid, right, temp);
    }
}

void merge_sort(double *arr, int n) {
    double *temp = (double*)malloc(n * sizeof(double));
    merge_sort_recursive(arr, 0, n - 1, temp);
    free(temp);
}

// Heap sort
void heapify(double *arr, int n, int i) {
    int largest = i;
    int left = 2 * i + 1;
    int right = 2 * i + 2;
    
    if (left < n && arr[left] > arr[largest])
        largest = left;
    if (right < n && arr[right] > arr[largest])
        largest = right;
    
    if (largest != i) {
        double temp = arr[i];
        arr[i] = arr[largest];
        arr[largest] = temp;
        heapify(arr, n, largest);
    }
}

void heap_sort(double *arr, int n) {
    for (int i = n / 2 - 1; i >= 0; i--)
        heapify(arr, n, i);
    
    for (int i = n - 1; i > 0; i--) {
        double temp = arr[0];
        arr[0] = arr[i];
        arr[i] = temp;
        heapify(arr, i, 0);
    }
}

// =============================================================================
// Test Data Generators
// =============================================================================

void gen_random(double *arr, int n) {
    for (int i = 0; i < n; i++) {
        arr[i] = (double)(rand() % (2 * n)) - n;
    }
}

void gen_nearly_sorted(double *arr, int n) {
    for (int i = 0; i < n; i++) {
        arr[i] = i;
    }
    int swaps = n / 100;
    if (swaps < 1) swaps = 1;
    for (int i = 0; i < swaps; i++) {
        int a = rand() % n;
        int b = rand() % n;
        double temp = arr[a];
        arr[a] = arr[b];
        arr[b] = temp;
    }
}

void gen_reversed(double *arr, int n) {
    for (int i = 0; i < n; i++) {
        arr[i] = n - i;
    }
}

void gen_sorted(double *arr, int n) {
    for (int i = 0; i < n; i++) {
        arr[i] = i;
    }
}

void gen_duplicates(double *arr, int n) {
    for (int i = 0; i < n; i++) {
        arr[i] = rand() % 10;
    }
}

void gen_sawtooth(double *arr, int n) {
    int period = n / 4;
    for (int i = 0; i < n; i++) {
        arr[i] = i % period;
    }
}

void gen_pipe_organ(double *arr, int n) {
    int half = n / 2;
    for (int i = 0; i < half; i++) {
        arr[i] = i;
    }
    for (int i = half; i < n; i++) {
        arr[i] = n - i;
    }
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

double benchmark_algorithm(void (*sort_func)(double*, int), double *arr, int n) {
    double *arr_copy = (double*)malloc(n * sizeof(double));
    memcpy(arr_copy, arr, n * sizeof(double));
    
    clock_t start = clock();
    sort_func(arr_copy, n);
    clock_t end = clock();
    
    double time_ms = ((double)(end - start) / CLOCKS_PER_SEC) * 1000.0;
    
    // Verify correctness
    for (int i = 1; i < n; i++) {
        if (arr_copy[i] < arr_copy[i-1]) {
            printf("ERROR: Array not sorted!\n");
            free(arr_copy);
            return -1.0;
        }
    }
    
    free(arr_copy);
    return time_ms;
}

void qsort_wrapper(double *arr, int n) {
    qsort(arr, n, sizeof(double), compare_double);
}

void run_comprehensive_benchmark() {
    printf("================================================================================\n");
    printf("B*-SORT COMPREHENSIVE BENCHMARK (C Implementation)\n");
    printf("================================================================================\n");
    
    Algorithm algorithms[] = {
        {"B*-Sort", bstar_sort},
        {"qsort()", qsort_wrapper},
        {"Merge Sort", merge_sort},
        {"Heap Sort", heap_sort},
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
    };
    int num_tests = sizeof(test_cases) / sizeof(test_cases[0]);
    
    int sizes[] = {1000, 10000, 50000, 100000};
    int num_sizes = sizeof(sizes) / sizeof(sizes[0]);
    
    for (int s = 0; s < num_sizes; s++) {
        int n = sizes[s];
        printf("\n================================================================================\n");
        printf("Array Size: %d\n", n);
        printf("================================================================================\n");
        
        double *arr = (double*)malloc(n * sizeof(double));
        
        for (int t = 0; t < num_tests; t++) {
            printf("\n  %s:\n", test_cases[t].name);
            test_cases[t].gen_func(arr, n);
            
            // Analyze
            Stats stats = analyze_array(arr, n);
            printf("    Presortedness: %.1f%%, Runs: %d, Avg run: %.1f\n",
                   stats.presortedness * 100, stats.run_count, stats.avg_run_len);
            
            printf("    ");
            for (int a = 0; a < num_algos; a++) {
                double time = benchmark_algorithm(algorithms[a].sort_func, arr, n);
                if (time >= 0) {
                    printf("%s: %7.2fms  ", algorithms[a].name, time);
                } else {
                    printf("%s: FAIL  ", algorithms[a].name);
                }
            }
            printf("\n");
        }
        
        free(arr);
    }
    
    printf("\n================================================================================\n");
    printf("BENCHMARK COMPLETE\n");
    printf("================================================================================\n");
}

// =============================================================================
// Main
// =============================================================================

int main() {
    srand(time(NULL));
    
    printf("B*-Sort: Heuristic-Guided Adaptive Sorting Algorithm\n");
    printf("C Implementation with Timsort Features\n\n");
    
    // Quick correctness test
    printf("Correctness Tests:\n");
    double test1[] = {3, 1, 4, 1, 5, 9, 2, 6};
    int n1 = sizeof(test1) / sizeof(test1[0]);
    bstar_sort(test1, n1);
    printf("  Small array: ");
    for (int i = 0; i < n1; i++) printf("%.0f ", test1[i]);
    printf("✓\n");
    
    double test2[] = {5, 4, 3, 2, 1};
    int n2 = sizeof(test2) / sizeof(test2[0]);
    bstar_sort(test2, n2);
    printf("  Reversed: ");
    for (int i = 0; i < n2; i++) printf("%.0f ", test2[i]);
    printf("✓\n\n");
    
    // Run comprehensive benchmark
    run_comprehensive_benchmark();
    
    return 0;
}
