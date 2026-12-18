# Where the fused advantage changes on an RTX 4060 Laptop

**Question.** How does output width affect the latency and numerical agreement of the released ZipServ BF16 benchmark?

**Scope.** I tested HPMLL commit 1537838 on one RTX 4060 Laptop GPU (8 GB, SM 8.9). CUDA 12.0 rejected host calls to device-only BF16 bit casts. A separate compatibility build replaced those host conversions with raw BF16 representations. GPU kernels were unchanged. The original build did not run.

**Design.** With synthetic inputs (seed 12345), M = K = 4096 and SplitK = 1, five randomized blocks yielded 30 processes. Each implementation used 100 warmups and 2000 timed calls. I divided the TC-labelled cuBLAS latency by fused latency within each process. The [paper’s Figure 11](https://cse.hkust.edu.hk/~weiwa/papers/zipserv-asplos26.pdf) covers multiple layer shapes on different GPUs and uses 1000 timed calls.

|N|8|16|32|64|128|256|
|---|---:|---:|---:|---:|---:|---:|
|Median ratio|1.277|1.273|1.311|1.613|0.726|0.721|
|IQR width|0.00063|0.00098|0.00161|0.00019|0.00025|0.00028|

**Observation.** From N = 64 to 128, fused latency rose from 0.167 to 0.320 ms while the TC-labelled baseline fell from 0.270 to 0.233 ms. The crossover involves both implementations. Fixed within-process ordering and cache treatment limit causal interpretation. Events exclude host compression, transfers and cache flushing.

**Numerics.** Independent diagnostics recovered every BF16 word of the synthetic A matrix through standalone decompression. At N = 64, 644 of 262,144 fused outputs differed from the TC-labelled reference beyond the upstream relative threshold. The largest relative discrepancy (34.9%) occurred at an absolute difference of 2.20e−7. Across all widths and three implementations, no diagnostic output exceeded the predefined absolute-plus-relative screen against a supplemental full FP64 reference. Timing processes lacked complete output arrays, so their ratios remain exploratory.

**Evidence.** Separate CUPTI runs at 16 and 128 captured 6300 kernel activities each with zero reported drops. The cuBLAS modes selected distinct kernels. Instruction-level Tensor Core usage remains unverified. Nsight imports were insufficient for activity attribution.

**Next experiment.** Sample intermediate widths, preserve post-timing array checks per process and inspect kernel resource use. These measurements support no claim about serving latency.
