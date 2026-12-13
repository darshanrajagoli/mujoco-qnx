# MuJoCo for QNX 8.0

[![QNX 8.0](https://img.shields.io/badge/QNX-8.0-76B900)](https://www.qnx.com/products/everywhere/)
[![MuJoCo 4.1.0](https://img.shields.io/badge/MuJoCo-4.1.0-black)](https://github.com/google-deepmind/mujoco)
[![tests](https://img.shields.io/badge/upstream%20tests-4%2C779%20pass-76B900)](results/qnx-tests)
[![arch](https://img.shields.io/badge/arch-x86__64%20tested%20%7C%20aarch64le%20built-555)](#build)
[![license](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

[![Three runs of the same walking robot under CPU load: Linux default freezes, hand-tuned Linux walks, QNX walks](media/hero.gif)](https://darshanrajagoli.github.io/mujoco-qnx/demo/)

**[▶ Live replay in your browser](https://darshanrajagoli.github.io/mujoco-qnx/demo/)** (no install) · **[Codelab](https://darshanrajagoli.github.io/mujoco-qnx/codelab/)** (build it yourself)

**Starve a robot's brain of CPU and it falls silent. On Linux, the walking robot below froze until the CPU load ended (22 s, longer than the 20 s run) and moved 0.12 m. On QNX 8.0, the same code kept walking: 1.84 m, normal gait. The reason is a single QNX feature, priority inheritance through message passing.**

This repo is, as far as we know, the first public port of [MuJoCo](https://github.com/google-deepmind/mujoco) (DeepMind's robot physics engine) to QNX 8.0. It includes a real-time demo of a walking robot whose physics and neural-network brain both run as QNX processes.

| | |
|---|---|
| Upstream tests passing on QNX 8.0 x86_64 | **4,779 / 4,779** (0 failures, 2 skipped upstream) |
| Architectures | x86_64 (built and tested), aarch64le (built) |
| QNX 8.0 libc `strtod` | not correctly rounded for **51%** of 200,000 random doubles in our round-trip test (glibc: 0%). The port ships a correctly rounded replacement |
| Priority inversion: Linux socket vs QNX `MsgSend` | robot froze 22 s vs kept walking (median of 4 runs; hand-tuned Linux also walks) |
| Source patch to MuJoCo | 5 files, +129 / -2 lines |

Upstream: https://github.com/google-deepmind/mujoco, tag `4.1.0` · License: Apache-2.0 (this repo and MuJoCo)

**Video (2 min):** https://youtu.be/Exk5ghMIYO8

**Contents:** [Verify in 10 s](#verify-every-number-in-10-seconds) · [Why](#why-a-real-time-os-for-robot-physics) · [Demo](#the-demo-duckrt) · [Experiment](#priority-inversion-the-experiment) · [strtod finding](#finding-qnx-80-strtod-is-not-correctly-rounded) · [Build](#build) · [Tests](#run-the-tests-on-qnx) · [Run](#run-the-demo) · [For judges](#for-judges-criteria-and-evidence) · [Limitations](#known-limitations)

### Repository map

| Path | What it is |
|---|---|
| [`ports/mujoco/`](ports/mujoco) | qnx-ports build files (Makefiles, `common.mk`, CMake toolchain) and the source patch |
| [`demo/duckrt/`](demo/duckrt) | the real-time walking robot: body, brain, hog, policy in plain C |
| [`results/`](results) | every benchmark script, raw CSV/JSON log and chart behind the numbers here |
| [`results/qnx-tests/`](results/qnx-tests) | the raw upstream test logs from QNX, one per test binary |
| [`docs/codelab/`](docs/codelab/mujoco-realtime-qnx.md) | a step-by-step QNX codelab: build, test, run the duck |

---

## Verify every number in 10 seconds

No QNX licence, no build, no dependencies. Clone the repo and recompute every headline figure from the raw logs:

```sh
git clone https://github.com/darshanrajagoli/mujoco-qnx && cd mujoco-qnx
python3 results/verify.py
```

It re-derives the inversion medians from the 12 raw run files, recounts all 4,779 passes in the 66 QNX test logs, and checks the strtod result. It exits non-zero if any number disagrees with this README. The strtod test itself is one portable C file, `results/strtod_roundtrip.c`, so you can run the Linux side on your own machine.

## Why a real-time OS for robot physics

Robot policies are trained in MuJoCo, then run on robots whose control loops need hard deadlines. Today, people who want MuJoCo next to QNX run it on a Linux PC and stream data to QNX over UDP. This port makes MuJoCo run on the RTOS itself, so you can do the following on the same OS that drives the motors:

- **hardware-in-the-loop testing**: the real controller binary, a simulated plant, on one QNX target;
- **model-predictive control**: MuJoCo as the controller's internal model, inside a deadline-bound loop;
- **sim-to-real checks**: the same policy, the same scheduler and the same IPC as on the robot.

## The demo: `duckrt`

[`demo/duckrt`](demo/duckrt) runs the open-source [Open Duck Mini v2](https://github.com/apirrone/Open_Duck_Mini) biped as two QNX processes:

```
   timer pulse every 2 ms (timer_create + SIGEV_PULSE_INIT)
            │
            ▼
 ┌──────────────────────┐   MsgSend (obs, 105 floats)   ┌──────────────────────┐
 │ body   prio 60        │ ───────────────────────────▶ │ brain  prio 10        │
 │ MuJoCo mj_step 500 Hz │ ◀─────────────────────────── │ MLP policy, 50 Hz     │
 │ SCHED_FIFO, mlockall  │   MsgReply (14 joint targets) │ runs at sender's prio │
 └──────────────────────┘                                └──────────────────────┘
```

- **The body** is released by a QNX timer **pulse** (`MsgReceivePulse`). It steps MuJoCo at 500 Hz and asks the brain every 10th step.
- **The brain** is a `name_attach` server. It runs the walking policy, exported from ONNX to plain C (it matches ONNX Runtime to 4.6e-6; see [`verify_policy.py`](demo/duckrt/verify_policy.py)).
- Each cycle's wake-up lateness and work time go into a preallocated buffer, written to CSV after the run: [`results/`](results).

### Priority inversion: the experiment

Three priorities, the textbook setup:

| | Linux 6.18 (WSL2), default | Linux, hand-tuned | QNX 8.0 (QEMU/KVM) |
|---|---|---|---|
| body | SCHED_FIFO 60 | SCHED_FIFO 60 | priority 60 |
| brain | SCHED_FIFO 10 | **SCHED_FIFO 70** | priority 10 |
| CPU hogs, more than CPUs (every core saturated) | SCHED_FIFO 30, 10 hogs on 8 CPUs | SCHED_FIFO 30, 10 hogs on 8 CPUs | priority 30, 6 hogs on 2 vCPUs |
| body ↔ brain | UNIX socket (closest Linux analog) | UNIX socket | `MsgSend` / `MsgReply` |

**Why the hogs are real-time.** They stand in for the other real-time work a robot runs at mid priority (perception, planning, logging to flash). If they ran as ordinary SCHED_OTHER tasks, nothing would starve on either OS and there would be nothing to measure. The setup is the textbook priority-inversion case: high (body) waits on low (brain) while medium (hogs) runs. The Linux kernel is the stock WSL2 6.18 kernel, not PREEMPT_RT. PREEMPT_RT bounds kernel latency but does not pass priority through a UNIX socket, so the inversion would remain. PI futexes exist on Linux, but they apply to locks, not to a request sent to another process.

Three conditions, 4 runs each, 20 s per run. Medians, with the range across runs in brackets ([raw results](results/inversion/), [script](results/inversion.sh)):

| | Linux, default | Linux, brain raised by hand to 70 | QNX, default |
|---|---|---|---|
| Distance walked (normal: 1.85 m) | **0.12 m** [0.10–0.13] | 1.83 m [1.81–1.84] | **1.84 m** [1.84–1.85] |
| Longest stall | **22.0 s** [21.9–22.0] | 34.5 ms [27.6–44.0] | **6.4 ms** [4.6–11.4] |
| Deadline misses / 10,000 cycles | 9,064 [9,025–9,201] | 182 [123–272] | **51** [41–98] |

**Can Linux be fixed?** Yes, and the middle column shows it: raise the brain above the hogs by hand and the robot walks. But then the brain outranks everything else on the machine all the time, not just while it serves the body, and every engineer on the project has to know to do it. QNX needed no tuning to get the same result.

**Matched-load rerun.** The QNX VM above had 2 vCPUs and 6 hogs, Linux 8 CPUs and 10 hogs. We reran QNX with 8 vCPUs and 10 hogs (`QHOGS=10 ONLY=qnx`, [`results/inversion_matched/`](results/inversion_matched)). Medians of 4: **walked 1.74 m, 566 misses, worst stall 24.2 ms**. It still walks with no tuning, but it now misses more deadlines than hand-tuned Linux (182), while its worst stall stays lower (24.2 vs 34.5 ms). An 8-vCPU guest saturated with real-time spinners on an 8-thread host competes with the host itself, so we treat QNX vs tuned Linux as a draw within VM noise. The finding that holds in every run: default Linux freezes, QNX does not.

On Linux, the body waits on a brain that the medium-priority hogs never let run. This is the Mars Pathfinder bug. On QNX, the kernel runs the server **at the priority of the client that sent the message**, so the brain effectively runs at 60 and the hogs can't block it. No code changes are needed: it is how QNX message passing works.

### Plain latency (no inversion): QNX is not faster here, nested-VM jitter dominates

The same loop without inversion, 5 runs × 30 s (15,000 cycles) each. Median over runs:

| | deadline misses / 15,000 | worst wake-up lateness |
|---|---|---|
| Linux, SCHED_FIFO 60, idle | 2 | 3.8 ms |
| Linux, SCHED_FIFO 60, 8 CPU hogs | 39 | 8.5 ms |
| QNX, prio 60, idle | 17 | 3.6 ms |
| QNX, prio 60, 8 CPU hogs | 71 | 9.3 ms |

QNX here runs inside KVM inside WSL2 (nested virtualization). Its timer jitter is mostly the hypervisor's, so **this setup can't show QNX's raw latency advantage, and we don't claim one.** The inversion result above does not depend on timing precision. It is a scheduling decision, and it reproduces the same way every run. All runs, CSVs and the script are in [`results/`](results) ([`bench.sh`](results/bench.sh), [`charts.py`](results/charts.py)).

![worst-case latency](results/worst_latency.png)

## Finding: QNX 8.0 `strtod` is not correctly rounded

MuJoCo's XML round-trip tests failed on QNX by 1 ULP. The cause is in libc:

```c
printf("%.9g\n", strtof("2.1", NULL));   // QNX 8.0: 2.10000014   correct: 2.0999999
```

| 200,000 random values, print then parse | QNX 8.0 libc | this port | Linux glibc |
|---|---|---|---|
| double, `%.17g` | **102,248 differ (51%)** | 0 | 0 |
| float, `%.9g` | **68,186 differ (34%)** | 0 | 0 |

Reproduce: [`results/strtod_roundtrip.c`](results/strtod_roundtrip.c), output in [`strtod_results.txt`](results/strtod_results.txt). The fix, [`engine_qnx_strtod.cc`](ports/mujoco/qnx-port.patch), is a QNX-only `strtod`/`strtof` built on [fast_float](https://github.com/fastfloat/fast_float) (correctly rounded, Apache-2.0/MIT). It is exported from `libmujoco.so` through a version script, so the C++ streams inside MuJoCo use it too. Any QNX program that saves and re-loads floating-point text is affected.

**Independent check.** A second tool logs every string and the exact bits returned, and judges each case against a correctly rounded reference computed in Python, separately from either libc. QNX `printf` was right in all 400,000 cases. Every difference comes from parsing, by up to 4 ulp. Full write-up, raw QNX log and scripts: [`results/strtod_audit/REPORT.md`](results/strtod_audit/REPORT.md). Not yet confirmed by QNX; we are happy to be corrected.

![strtod round-trip](results/strtod_roundtrip.png)

## Build

Tested with **QNX SDP 8.0** (QNX Software Center, non-commercial license), host Ubuntu 24.04 on WSL2, CMake 3.28, targets **x86_64 (QEMU image from `mkqnximage`)** and **aarch64le** (cross-built; not run on hardware).

```bash
source ~/qnx800/qnxsdp-env.sh
mkdir ws && cd ws
git clone https://github.com/qnx-ports/build-files.git
git clone https://github.com/darshanrajagoli/mujoco-qnx.git
git clone --branch 4.1.0 --depth 1 https://github.com/google-deepmind/mujoco.git
git -C mujoco apply ../mujoco-qnx/ports/mujoco/qnx-port.patch
cp -r mujoco-qnx/ports/mujoco build-files/ports/
make -C build-files/ports/mujoco/nto-x86_64-o install -j$(nproc)
make -C build-files/ports/mujoco/nto-aarch64-le install -j$(nproc)
```

[`ports/mujoco/common.mk`](ports/mujoco/common.mk) documents each QNX-specific flag:

| Flag | Why |
|---|---|
| `-Dinline=__inline__` (C) | miniz is `-std=c90`; QNX `<stdlib.h>` uses `static inline` |
| `-D_QNX_SOURCE` (C++) | abseil and googletest need POSIX declarations |
| `LIBM_LIBRARY=…/libm.so` | libccd's `FindLibM` does not look in `QNX_TARGET` |
| `-lregex` | googletest's POSIX regex lives in `libregex` on QNX |
| `PRE_TEST` gtest discovery | cross-built tests can't run on the build host |

Upstream: the port is proposed to QNX's port collection in [qnx-ports/build-files#376](https://github.com/qnx-ports/build-files/pull/376), and the codelab in [qnx/codelabs#128](https://github.com/qnx/codelabs/pull/128).

Source changes ([`qnx-port.patch`](ports/mujoco/qnx-port.patch)): `localtime_r` and `<sys/link.h>` guards, plus the strtod fix above.

## Run the tests on QNX

See the codelab, [docs/codelab/mujoco-realtime-qnx.md](docs/codelab/mujoco-realtime-qnx.md), step "Run the upstream tests". Summary: copy `libmujoco.so`, the plugins, the 66 test binaries and `test/` + `model/` to the target. Set `LD_LIBRARY_PATH` and `MUJOCO_PLUGIN_DIR`, then run each binary from `test/`. Two tests allocate more than 2 GB, so give the VM 4 GB or more.

## Run the demo

```sh
# on the host: get the robot model, copy it to the target
git clone --depth 1 https://github.com/apirrone/Open_Duck_Playground.git
scp -r Open_Duck_Playground/playground/open_duck_mini_v2/xmls root@<target>:/data/duck/
# on QNX
cd /data/duck/xmls && export LD_LIBRARY_PATH=/data/mj/lib
duckrt brain -p 10 &
duckrt body -m scene_flat_terrain.xml -t 20 -p 60 -o run.csv
# inversion: start hogs at priority 30 on every CPU
for i in 1 2 3 4 5 6; do on -p 30 duckrt hog -p 30 -t 22 & done
```

## For judges: criteria and evidence

| Criterion | Where to look |
|---|---|
| Runs on QNX 8.0 | test logs in [`results/qnx-tests`](results/qnx-tests), video |
| Technological implementation | 4,779/4,779 tests; two architectures; [`common.mk`](ports/mujoco/common.mk); libc `strtod` rounding issue measured, independently checked and fixed |
| Design / completeness | qnx-ports layout, codelab, reproducible benchmark script and raw CSVs |
| Impact, and why real-time | priority-inversion experiment above: same code, Linux robot stops, QNX robot walks |
| Innovation / QNX-specific tech | pulses, `MsgSend` priority inheritance, `name_attach`, `on -p`, `SCHED_FIFO`, `mlockall` |

## Known limitations

- Timing numbers come from a nested VM. They are not representative of QNX on real hardware, and the README does not use them to claim a latency advantage.
- aarch64le is cross-built and checked (`file`, symbols) but not run on hardware.
- No OpenGL viewer: QNX has no GLFW, so `simulate` is off. Rendering for the video is done on the host from the QNX run's logged state.
- The Linux comparison uses a UNIX socket. Linux has priority-inheriting futexes, but no IPC that passes priority to a server process the way `MsgSend` does.

## Credits

MuJoCo © DeepMind (Apache-2.0). Walking policy weights from [Open_Duck_Mini](https://github.com/apirrone/Open_Duck_Mini) (Apache-2.0), by Antoine Pirrone and contributors. The robot model (MJCF) comes from [Open_Duck_Playground](https://github.com/apirrone/Open_Duck_Playground). That repo has no license file, so it is **not redistributed here**: clone it and point `-m` at `playground/open_duck_mini_v2/xmls/scene_flat_terrain.xml`. fast_float © Daniel Lemire and contributors (Apache-2.0/MIT).
