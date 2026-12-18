# Why does ZipServ lose its lead above 64 columns?

**Result.** On one RTX 4060 Laptop GPU, the fused kernel beat the DEFAULT_MATH cuBLAS baseline at 64 and 80 columns in all five blocks. It lost at the other eleven sampled widths. Two changes coincide at 65 columns: cuBLAS selects a faster implementation and the fused launch can accommodate fewer resident blocks.

| Output width | 64 | 65 | 72 | 80 | 81 | 96 | 128 |
|---|---:|---:|---:|---:|---:|---:|---:|
| cuBLAS, µs | 269.8 | 221.1 | 224.2 | 227.0 | 227.9 | 230.3 | 232.5 |
| Fused, µs | 167.2 | 255.9 | 257.7 | 178.9 | 276.8 | 274.4 | 320.1 |
| Median paired ratio | 1.613 | 0.864 | 0.870 | 1.269 | 0.823 | 0.839 | 0.726 |
| Max fused blocks/SM | 3 | 2 | 2 | 3 | 2 | 2 | 2 |

**Dispatch.** Separate CUPTI runs captured 84,000 activities across 13 widths with zero reported drops. At 64 columns, cuBLAS launches a 256×128 GEMM followed by a split-K reduction. At 65 it selects a single 64×128 GEMM. Removing the 8.7 µs reduction accounts for only part of the roughly 49 µs difference. The fused SplitK argument was fixed at one.

**Resource test.** With 64 blocks on 24 SMs, reducing the residency ceiling from three to two leaves at least 16 blocks waiting. In five randomized control processes, increasing only the Fast64 dynamic shared-memory reservation from 32,768 to 33,280 bytes reduced that ceiling and raised paired latency by **45.8%**. At 72 and 80 columns, shared memory is identical, but the boundary and aligned kernels use 199 and 159 registers per thread respectively. Only the latter allows three resident blocks. At 96 columns, shared memory alone prevents three. Hardware-counter access was denied, so these are driver limits. Achieved occupancy and cache effects remain unresolved.

**Numerics.** All 65 timed processes checked host and device inputs, exact standalone decompression and final outputs. Across three paths, zero of 74,956,800 comparisons exceeded the predefined screen of 2e−5 + 0.01|FP64 reference|. Fused and baseline outputs differed at 64 columns despite passing the screen.

**Scope.** [HPMLL 1537838](https://github.com/HPMLL/ZipServ_ASPLOS26/tree/15378387cb09634527ab0b20b7abfc9ffd5b62c5), host BF16 compatibility patch, CUDA 12.0, synthetic BF16, M = K = 4096. Five randomized blocks, 100 warmups and 2000 timed calls per path. Compression and post-run validation were outside the events. The next test is to reduce resource use in Safe80 and Fast96 while checking for spills. No serving speedup is implied.
