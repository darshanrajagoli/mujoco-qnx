#!/usr/bin/env python3
"""Recompute every headline number in the README from the raw logs in this repo.

No QNX licence, no build, no dependencies: Python 3.8+ standard library only.
    python3 results/verify.py
"""
import glob
import json
import os
import re
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ok = True


def check(label, got, want):
    global ok
    good = got == want
    ok &= good
    print(f"  [{'ok' if good else 'MISMATCH'}] {label}: {got}" + ("" if good else f"  (README says {want})"))


print("1. Priority inversion: medians of 4 runs x 20 s (results/inversion/*.json)")
med = {}
for cond in ("linux", "linux_fix", "qnx"):
    runs = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(HERE, "inversion", f"{cond}_[0-9].json")))]
    med[cond] = dict(
        n=len(runs),
        walked=st.median(r["walked_m"] for r in runs),
        misses=st.median(r["deadline_misses"] for r in runs),
        stall_ms=st.median(r["worst_wake_late_us"] for r in runs) / 1000,
    )
for cond, name in (("linux", "Linux default"), ("linux_fix", "Linux, brain hand-raised to 70"), ("qnx", "QNX default")):
    m = med[cond]
    print(f"  {name:32s} n={m['n']}  walked {m['walked']:.2f} m  misses {m['misses']:.0f}/10000  worst stall {m['stall_ms']:.1f} ms")
check("Linux walked (m)", f"{med['linux']['walked']:.2f}", "0.12")
check("QNX walked (m)", f"{med['qnx']['walked']:.2f}", "1.84")
check("Linux worst stall (s)", f"{med['linux']['stall_ms'] / 1000:.1f}", "22.0")
check("QNX worst stall (ms)", f"{med['qnx']['stall_ms']:.1f}", "6.4")
mr = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(HERE, "inversion_matched", "qnx_[0-9].json")))]
print(f"  QNX, matched load (8 vCPU, 10 hogs) n={len(mr)}")
check("QNX matched: walked (m)", f"{st.median(r['walked_m'] for r in mr):.2f}", "1.74")
check("QNX matched: misses", f"{st.median(r['deadline_misses'] for r in mr):.0f}", "566")
check("QNX matched: worst stall (ms)", f"{st.median(r['worst_wake_late_us'] for r in mr) / 1000:.1f}", "24.2")

print("\n2. Upstream MuJoCo tests on QNX 8.0 (results/qnx-tests/*.log)")
passed = failed = skipped = 0
logs = [f for f in glob.glob(os.path.join(HERE, "qnx-tests", "*.log"))]
for f in logs:
    t = open(f, errors="replace").read()
    for pat, add in ((r"\[  PASSED  \] (\d+) test", "p"), (r"\[  FAILED  \] (\d+) test", "f"), (r"\[  SKIPPED \] (\d+) test", "s")):
        for n in re.findall(pat, t):
            if add == "p":
                passed += int(n)
            elif add == "f":
                failed += int(n)
            else:
                skipped += int(n)
print(f"  {len(logs)} test binaries: {passed} passed, {failed} failed, {skipped} skipped")
check("tests passed", passed, 4779)
check("tests failed", failed, 0)

print("\n3. QNX libc strtod round-trip (results/strtod_results.txt)")
t = open(os.path.join(HERE, "strtod_results.txt"), errors="replace").read()
print("  " + "\n  ".join(l for l in t.splitlines() if l.strip())[:800])
check("102,248 wrong doubles reported", "102248" in t.replace(",", ""), True)
print("  To reproduce the Linux side yourself:  cc -O2 results/strtod_roundtrip.c -o rt && ./rt")

print("\nAll numbers match the README." if ok else "\nSome numbers do not match. Please open an issue.")
sys.exit(0 if ok else 1)
