# Decimal parsing on QNX 8.0: `strtod` / `strtof` results differ from correctly rounded values

A reproducible observation, with data, so anyone can check it. We report what we measured and how; we do not claim more than that.

## Summary

On a QNX 8.0.0 x86_64 target, parsing decimal strings with libc `strtod` and `strtof` returned a value different from the correctly rounded (IEEE 754 round-to-nearest) result for:

| | cases | differ from correctly rounded | max error |
|---|---|---|---|
| `strtod` (double, `%.17g` strings) | 200,000 | **102,248 (51.1%)** | 4 ulp |
| `strtof` (float, `%.9g` strings) | 200,000 | **68,186 (34.1%)** | 3 ulp |
| glibc on Linux, same strings | 200,000 + 200,000 | 0 | 0 |

The printed strings themselves were checked separately: all 400,000 strings produced by QNX `snprintf` denote values that round back to the original number. So the differences come from parsing, not printing.

Every string here has at most 17 significant digits, which is within `DECIMAL_DIG`. For such strings C17 7.22.1.3 (recommended practice) says the result should be correctly rounded, and IEEE 754-2008 requires correctly rounded conversion for that many digits. glibc and musl provide it. Software that saves and reloads numbers as text (model files, config, CSV, JSON) silently changes values when the parser is not correctly rounded. A simple example: `strtof("2.1")` returns `0x40066667` (2.10000014) instead of `0x40066666` (2.0999999).

## Environment

- QNX SDP 8.0 (non-commercial), target image built with `mkqnximage`, `uname`: `QNX 8.0.0 2026/10/30 x86pc x86_64`, run under QEMU/KVM.
- Compiled with `qcc -Vgcc_ntox86_64 -O2`, default libc.
- Reference: glibc (Ubuntu 24.04, WSL2) and Python `float()` (correctly rounded); float32 reference computed exactly with `fractions.Fraction`.

## Method

1. [`dump.c`](dump.c) generates 200,000 finite random doubles and floats from a fixed xorshift seed (same inputs as [`../strtod_roundtrip.c`](../strtod_roundtrip.c)). It prints each with `%.17g` / `%.9g`, parses it back with `strtod` / `strtof`, and logs `original bits, string, parsed bits`.
2. Run on QNX: [`qnx_dump.txt.gz`](qnx_dump.txt.gz) is the raw log.
3. [`judge.py`](judge.py) recomputes the correctly rounded value of every string independently of either libc, then reports separately (a) printing errors and (b) parsing errors.

```
gunzip -k qnx_dump.txt.gz && python3 judge.py qnx_dump.txt
cc -O2 -o dump dump.c && ./dump > linux_dump.txt && python3 judge.py linux_dump.txt
```

Example cases (string, correctly rounded bits, bits returned on QNX):

```
2.5973481493288907e-92   0x2ceb16e0a1c54aec   0x2ceb16e0a1c54aeb
-1.603964615428183e+143  0xddaa4e85b0d6e28b   0xddaa4e85b0d6e28c
796888.875 (float)       0x49428d8e           0x49428d8f   (exactly representable input)
```

## Workaround used in this port

MuJoCo parses model files with `strtod`/`strtof`. On QNX the port routes these through a correctly rounded parser (see `ports/mujoco/qnx-port.patch`). With it, the same test gives 0 differences for both doubles and floats (`../strtod_results.txt`), and all 4,779 upstream MuJoCo tests pass.

## Limits

- One QNX build, x86_64 only, under virtualization (parsing is deterministic integer/FP code, so virtualization is not expected to matter, but aarch64 was not tested).
- Inputs are random bit patterns, which over-represent very large and very small magnitudes compared with typical data. The `2.1` and `796888.875` cases show it also affects ordinary values; we did not measure the rate for any particular real-world distribution.
- This has not yet been confirmed by QNX. It is shared as data, and we are happy to be corrected.
