# Recovering ZipServ performance at 65, 72 and 96 columns

**Result.** On one RTX 4060 Laptop GPU, I raised the theoretical residency limit from two to three blocks per SM for two ZipServ BF16 kernels. The optimized versions beat the original GPU kernels and the same-process DEFAULT_MATH cuBLAS baseline in all five randomized blocks at each measured width.

| Output columns | 65 | 72 | 96 |
|---|---:|---:|---:|
| Original GPU kernel, host compatibility patch (µs) | 255.9 | 257.5 | 274.3 |
| Matched baseline with guarded prefetch (µs) | 257.2 | 258.7 | 277.4 |
| Optimized (µs) | 191.0 | 191.1 | 192.7 |
| cuBLAS (µs) | 221.2 | 224.2 | 230.1 |
| Matched baseline / optimized | 1.347× | 1.354× | 1.440× |
| cuBLAS / optimized | 1.157× | 1.173× | 1.194× |

**Changes.** Safe80 uses fixed asynchronous copies with zero fill at the boundary. Register allocation fell from 199 to 158 per thread. Fast96 stages B in three half-tiles instead of four, reducing total dynamic shared memory from 36,288 to 30,144 bytes per block. Register use rose from 148 to 168 without reported spills.

**Mechanism test.** Reserving 44,480 bytes per block with the identical optimized GPU binary restored the two-block ceiling and increased paired latency by 42–57%. This supports a resource constraint explanation. The reservation may also affect cache allocation. Driver occupancy queries give ceilings. Hardware counters for achieved occupancy were unavailable.

**Numerics.** Each of 65 timed processes verified host and device inputs, standalone decompression and full final outputs. Across 63,160,320 comparisons against FP64, none exceeded 2e−5 + 0.01|reference|. Fused outputs matched the cuBLAS TC-labelled results bitwise throughout this series. Additional correctness-only checks covered all other widths from 65 through 79.

**Scope.** [HPMLL 1537838](https://github.com/HPMLL/ZipServ_ASPLOS26/tree/15378387cb09634527ab0b20b7abfc9ffd5b62c5), CUDA 12.0, synthetic BF16, M = K = 4096, SplitK = 1. The unmodified repository did not compile locally. I used a host BF16 compatibility patch. Each path had 100 warmups and 2000 timed calls. Times are medians. Ratios were paired before aggregation. Compression and post-run checks were excluded. The next test is whether the gain persists across different exponent distributions and layer shapes. No serving workload was measured.
