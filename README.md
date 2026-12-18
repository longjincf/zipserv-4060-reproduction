# ZipServ on an RTX 4060 Laptop

**Round 3** · [English research note](research-note.md) · [Results in Chinese](round3/report.md) · [Optimized patch and reproduction](round3/README.md)

On the measured synthetic problem, Safe80 and Fast96 each reached a three-block residency ceiling on SM89. At N = 65, 72 and 96, optimized kernel latency fell 25–30% relative to the host-patched compatibility build. The original upstream commit was not directly buildable with the local CUDA 12.0 toolkit.

![Paired kernel results](round3/latency.png)

**Round 2** · [English research note](research-note-round2.md) · [Chinese findings](round2/report.md) · [Reproduction scripts and derived data](round2/README.md)

## Round 1

A single-GPU BF16 kernel study. Read [the Chinese report](report.md) and [round-one note](research-note-round1.md). This is an independent compatibility build from [HPMLL at 1537838](https://github.com/HPMLL/ZipServ_ASPLOS26/tree/15378387cb09634527ab0b20b7abfc9ffd5b62c5). No model or serving stack is required.

## Rebuild in an empty Linux directory

Copy the scripts and insert.inc there. Use a CUDA 12.0 Debian-style installation under /usr with g++-12, Python 3.12, git, make and Nsight Systems. Run as an ordinary user. Keep an existing archive separate. The runner refuses to overwrite an existing run.

```bash
bash build.sh >build.log 2>&1
# On this CUDA release the preceding command failed at the host BF16 intrinsic.
bash compat.sh >compat.log 2>&1
python3 run.py pilot 128 pilot
cat raw/pilot/stdout
# Proceed only after a successful pilot and review of its error sections.
python3 freeze.py
sha256sum plan.json >freeze.sha256
python3 run.py series | tee sequence
bash extras.sh | tee extra-sequence
```

The first local attempt (attempt.sh) also added /usr/include to CPLUS_INCLUDE_PATH and failed at include_next. build.sh relies on the system include search and resets the environment after test_env. compat.sh patches a copy. diag.sh adds checks and binary dumps in a separate executable. Rebuilding changes absolute paths, timestamps and hashes. Freeze a new plan for a new experiment.

## Offline verification

In the private archive or a new run directory, use Python 3.12 with requirements.txt in an isolated environment.

```bash
python verify.py --test
python plots.py
```

The public handoff contains scripts and derived tables only, plus the frozen design and figures. Raw logs, device identifiers, binaries, input/output arrays and profiler captures stay private. The public tables support plotting and arithmetic review. They cannot authenticate the private run records. No GTC data or PCV verdict is included.

P means the non-TC label, T the TC label and F the fused implementation. Pair XY compares X against Y. Times are ms per launch averaged by the benchmark, ratios are dimensionless. Quartiles use linear interpolation. Each diagnostic row describes one full pair or one sampled reference comparison. Never pool diagnostic, pilot or trace times into the timing series.

See [methods](methods.md) for dispatch, timing scope, error policy and limitations. For the public package run `python review_tables.py` with standard Python to recompute the timing aggregates. Use `python plots.py` with the listed dependencies to regenerate both figures. The research timeline is available at [GapToCUDA](https://longjincf.github.io/PCV/gtc/).

## Supplemental checks

On the GPU host, after extras.sh, run the following in order.

```bash
bash extra_trace.sh
bash full.sh
g++-12 -std=c++14 -O3 -ffp-contract=off worst.cpp -o worst
./worst >worst.csv
python3 run.py retrace16 16 trace
python3 run.py retrace128 128 trace
bash import.sh >retry.log 2>&1
python3 verify.py --test
python3 trace_check.py
python3 audit.py
```

Import only copies of Nsight streams. The installed QdstrmImporter changed its input. The first two Nsight records are retained as digest conflicts. CUPTI supplied the independent activity counts. The supplemental CPU reference reuses the six diagnostic dumps and adds no GPU timing observations. The offline checks need c++filt for demangling. A local archive contains binaries for hashing only. Rebuild on your own machine before executing.
