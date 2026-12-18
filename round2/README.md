# Round 2 · ZipServ BF16 on one RTX 4060 Laptop

Read the [findings in Chinese](report.md) or the [one-page English note](research-note.md). [Round 1](https://github.com/longjincf/zipserv-4060-reproduction/blob/4a302b49e3601febe5e05c9b0ec22c948959e78f/report.md) remains a separate study. This directory contains a new timed executable, the original compatibility library and separate profiling and intervention designs. Only scripts, source changes, frozen plans, hashes, figures and derived data are published. No raw logs, device identifiers, arrays or executables are distributed.

## Recompute the published analysis

Use Python 3.12. From this directory, run the following commands. The first command uses only the standard library. The second requires NumPy and Matplotlib as pinned in requirements.txt.

```bash
python analyze.py
python plot.py
```

The public analysis checks process order, paired ratios, medians, linear quartiles, sample sizes, intervention order and the mapping from traced launch parameters to occupancy queries. It cannot re-authenticate the private raw evidence.

| File | What one row represents |
|---|---|
| [runs.csv](runs.csv) | One fresh process, with four independent assessment fields. Only timing rows contribute primary times. |
| [summary.csv](summary.csv) | Five process means at one N. Ratios are paired before taking medians. |
| [numeric.csv](numeric.csv) | One full output pair or an output vs FP64. The first letter is the test output. |
| [kernels.csv](kernels.csv) | One CUPTI segment. Exclude the pilot when comparing widths. |
| [dispatch.csv](dispatch.csv) | One N, linking activity records to the driver's maximum resident blocks query. |
| [changes.csv](changes.csv) | A block-paired log-ratio change, decomposed into changes in T and F. |
| [controls.csv](controls.csv) | One intervention within a control process. Use process ID as the pairing unit. |
| [control-summary.csv](control-summary.csv) | Medians of five independent control processes per setting. |
| [interventions.csv](interventions.csv) | Second latency divided by first latency within control process, then aggregated. |

P denotes PEDANTIC_MATH, T denotes DEFAULT_MATH, F denotes fused. The TC and non-TC names are program labels. Times are ms except fields ending in _us. The stock count uses the original relative threshold. The over count uses the absolute-plus-relative screen.

## Run a fresh experiment

Use a new working directory on the original GPU host. Copy only the scripts and source files from this directory. Keep previous results separate. Requirements include the Debian-style CUDA 12.0 layout, g++-12, cuobjdump and Python 3.12. Supply a path to the round-one build root containing compat/, compat.diff, compat.log and upstream.sha256. This run reused the exact round-one library. To rebuild it from source in another directory, use the parent build.sh and compat.sh with the locked HPMLL commit. Preserve the build and diff logs. freeze.py checks the archived library digest. A differing rebuild is a new configuration and needs an explicit new digest and plan.

```bash
bash setup.sh /path/to/round-one-build
# Inspect both pilot records, post-checks and the activity drop count.
bash measure.sh
bash build_control.sh >control.log 2>&1
python3 controls.py freeze
sha256sum control-plan.json >control.freeze
python3 controls.py run | tee control-sequence
python3 probe.py >probes.log
```

The measurement script freezes the main design and launches the timed blocks, then CUPTI processes. During the original experiment the supplemental plan was frozen separately after the first 64-column reference was available and before the controls ran. Run the controls only after the timed and traced series finish. The probe requests one hardware metric without modifying driver permissions.

## Audit a private run

Use the scripts in the private archive with NumPy and Matplotlib. The full check needs ref/, raw/, frozen manifests, env.txt, executables, patches, build logs, controls and the extracted fused.cubin. On a new setup also record the GPU UUID in env.txt using nvidia-smi before verification. Keep the UUID private.

```bash
python verify.py --test
python analyze.py
python plot.py
```

The verifier reads the saved execution records and recomputes all six full-array comparisons. It cross-checks the cached FP64 reference with four independently sampled rows for every column. It checks the controls against the same 64-column reference, including exact zero padding. Negative tests modify disposable copies only. The optional hardware probe is outside the timed, trace and control cohorts. Files are hash-bound for consistency checks, without any claim of cryptographic attestation.
The separate optional probe can be audited with `python check_probe.py`. Counter access was denied in this run.
