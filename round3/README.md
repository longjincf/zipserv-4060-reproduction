# Round 3 · Safe80 registers and Fast96 shared memory

[Results in Chinese](report.md) · [English research note](research-note.md) · [Optimized patch](staged.diff) · [Paired effects](paired.csv) · [Trace and limits](dispatch.csv)

This independent study targets SM89, synthetic BF16, M = K = 4096, SplitK = 1. The new dispatch applies only at N = 65–79 and N = 96, with the original fallback elsewhere. Formal timing covers N = 65, 72 and 96. The remaining Safe80 widths are correctness checks only. This is a research patch for the locked HPMLL benchmark.

## Apply just the optimized patch

On a fresh copy, set ROUND3 to this directory's absolute path. Use the compatibility patch exactly once. All variant patches are alternatives relative to the compatibility tree. Do not stack them.

```bash
export ROUND3="$PWD"
git clone https://github.com/HPMLL/ZipServ_ASPLOS26 upstream-r3
cd upstream-r3
git checkout --detach 15378387cb09634527ab0b20b7abfc9ffd5b62c5
sha256sum -c "$ROUND3/upstream.sha256"
git apply "$ROUND3/compat.diff"
git apply --check "$ROUND3/staged.diff"
git apply --whitespace=nowarn "$ROUND3/staged.diff"
sha256sum -c "$ROUND3/optimized-sources.sha256"
make -B -C build CUDA_PATH=/usr HOST_COMPILER=g++-12 SMS=89 INCLUDES=
```

The tested Debian-style toolkit uses /usr/bin/nvcc 12.0.140, g++-12 and cuBLAS 12.0.2.224. The original host bit-cast failure under CUDA 12.0 is recorded in [round one](https://github.com/longjincf/zipserv-4060-reproduction/tree/4a302b49e3601febe5e05c9b0ec22c948959e78f). No timings are attributed to an unmodified upstream build.

## Variants

| ID | Device code and launch | Role |
|---|---|---|
| compat | Original GPU kernels with the round-one host-only patch | Preserved reference library |
| guard | Bounds the final unused offset prefetches and uses the new dispatch wrapper | Primary matched baseline |
| staged | Predicated zero fill for Safe80, three half-tiles for Fast96 | Selected optimized candidate |
| pad | Same device binary as staged, reserve 44,480 B per block | Occupancy sensitivity test |
| single | Fast96 with single-buffered sign/mantissa storage | Alternative at N = 96 only |

All timed processes use the same round-two diagnostic executable. LD_LIBRARY_PATH selects one libL_API.so from an isolated directory. The runner records actual mappings and file hashes. The pad and staged host libraries differ, while the extracted SM89 cubin digest is identical. Inspect the readable changes in [patch.py](patch.py), [helpers.cuh](helpers.cuh) and [pad.sh](pad.sh).

## Check the public data

With Python 3.12 in this directory, run `python analyze.py`. This standard-library script recomputes quartiles, paired ratios and trace/resource consistency. Use `python plot.py` in an isolated environment with requirements.txt to regenerate both figures. Private raw evidence is required for rechecking input bytes and numerical outputs. No logs, IPs, device UUIDs, matrix dumps or binaries are published.

- [plan.json](plan.json) records the selection, stop rules, randomization, artifact hashes and numerical criteria frozen between pilots and timing.
- [runs.csv](runs.csv) has one row per pilot, timing or CUPTI process. Only timing rows enter [summary.csv](summary.csv). Times are in ms. P means PEDANTIC_MATH, T means DEFAULT_MATH and F means fused. The column ratio is T/F. Secondary is P/F.
- [paired.csv](paired.csv) divides the numerator variant's fused latency by the denominator variant's within the same randomized block. Values above one favor the denominator. Each b column represents one block.
- [numeric.csv](numeric.csv) compares complete arrays. The first letter denotes the test output and the remainder the reference. The original printed count and the frozen mixed threshold use different criteria.
- [kernels.csv](kernels.csv) records CUPTI symbols, per-thread registers, memory bytes and activity times. [dispatch.csv](dispatch.csv) binds these to the extracted module limits. Occupancy columns give theoretical limits. The active-warp fraction was not measured.
- [sanitizers.csv](sanitizers.csv) includes unsuccessful tool invocations. [tails.csv](tails.csv) contains only supplementary untimed validation.

## Reproduce privately

Start with a clean directory to protect any previous archive. On a machine with the tested layout, copy only source and build inputs from round3. Run commands from the directory with the scripts. Use the existing round-two build directory as the optional argument to setup.sh to reuse the exact compatibility library, diagnostic executable, trace binary and FP64 caches as in this experiment.

```bash
mkdir ../r3-fresh
cp *.sh *.py *.cu *.cpp *.cuh *.h *.inc compat.diff upstream.sha256 requirements.txt ../r3-fresh/
cd ../r3-fresh
bash setup.sh
bash probes.sh
# Review pilot numerical outputs and sanitizer reports before freezing.
bash series.sh
python3 tailcheck.py prepare
python3 tailcheck.py run | tee tails/sequence
python3 verify.py --test
python3 verify_aux.py
python3 analyze.py
python3 plot.py
```

The bundled 2022.4.1 sanitizer could not instrument the process. probes.sh goes directly to an isolated NVIDIA 12.9.79 sanitizer archive verified with the distribution manifest. It does not replace the compiler, GPU driver or libraries used by the benchmark. Skip this optional download only if omitting sanitizer evidence and the corresponding check. No privileges are required.

The archived freeze script verifies the specific baseline library digest. For a rebuild that produces a different binary, inspect the differences and record a new baseline identity in a new experiment before freezing. Original plans and reports must stay separate. New working directories and compilation timestamps will produce new manifest hashes.

The scripts verify final outputs after the measured loops. They do not check each internal launch's matrix. The application does not exercise model serving, varied compression distributions or other devices.
