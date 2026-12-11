"""Render the result charts from the CSVs in this folder. Style: black, #76B900, bold sans."""
import csv, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
G, BG, FG, DIM = "#76B900", "#000000", "#FFFFFF", "#6E6E6E"
plt.rcParams.update({"font.family": "Arial", "font.weight": "bold", "axes.facecolor": BG,
                     "figure.facecolor": BG, "text.color": FG, "axes.labelcolor": FG,
                     "xtick.color": FG, "ytick.color": DIM, "axes.edgecolor": BG})

def late(name):
    with open(os.path.join(HERE, name)) as f:
        return sorted(float(r["late_us"]) / 1000 for r in csv.DictReader(f))

def frame(ax, title, sub):
    ax.set_title(title, loc="left", fontsize=22, pad=34, color=FG)
    ax.text(0, 1.02, sub, transform=ax.transAxes, fontsize=12, color=DIM, fontweight="normal")
    for s in ax.spines.values(): s.set_visible(False)
    ax.grid(axis="y", color="#222222", lw=1); ax.set_axisbelow(True)

# 1. worst-case wake latency
runs = [("Linux\nidle", "linux_idle.csv"), ("Linux\n8 CPU hogs", "linux_load.csv"),
        ("QNX\nidle", "qnx_idle.csv"), ("QNX\n8 CPU hogs", "qnx_load.csv")]
vals = [late(f)[-1] for _, f in runs]
fig, ax = plt.subplots(figsize=(12, 6.75))
bars = ax.bar([n for n, _ in runs], vals, color=[DIM, DIM, G, G], width=0.6)
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width() / 2, v + 0.3, f"{v:.1f} ms", ha="center", fontsize=18)
ax.set_ylabel("worst timer wake-up delay (ms)")
frame(ax, "Worst-case lateness, 10,000 cycles at 500 Hz",
      "Walking-duck control loop. Same code, same machine. Lower is better.")
fig.savefig(os.path.join(HERE, "worst_latency.png"), dpi=150, bbox_inches="tight"); plt.close(fig)

# 2. tail distribution under load
fig, ax = plt.subplots(figsize=(12, 6.75))
for (n, f), c in zip(runs, ["#555555", FG, "#3d6000", G]):
    v = late(f); k = len(v)
    ax.plot(v, [1 - i / k for i in range(k)], color=c, lw=3, label=n.replace("\n", ", "))
ax.set_yscale("log"); ax.set_xscale("symlog", linthresh=1)
ax.set_xlabel("wake-up delay (ms)"); ax.set_ylabel("fraction of cycles at least this late")
ax.legend(frameon=False, fontsize=13, labelcolor=FG)
frame(ax, "The tail is where real-time lives", "Survival curve of per-cycle lateness. Left and low is better.")
fig.savefig(os.path.join(HERE, "latency_tail.png"), dpi=150, bbox_inches="tight"); plt.close(fig)

# 3. libc strtod round-trip failures
fig, ax = plt.subplots(figsize=(12, 6.75))
labels = ["double  (%.17g)", "float  (%.9g)"]
q, fx = [51.1, 34.1], [0, 0]
x = range(len(labels))
ax.bar([i - 0.2 for i in x], q, 0.38, color=DIM, label="QNX 8.0 libc")
ax.bar([i + 0.2 for i in x], fx, 0.38, color=G, label="with this port's shim")
for i, v in enumerate(q): ax.text(i - 0.2, v + 1, f"{v:.0f}%", ha="center", fontsize=20)
for i in x: ax.text(i + 0.2, 1, "0", ha="center", fontsize=20, color=G)
ax.set_xticks(list(x)); ax.set_xticklabels(labels, fontsize=15)
ax.set_ylabel("values that fail print-then-parse (%)"); ax.set_ylim(0, 58)
ax.legend(frameon=False, fontsize=13, labelcolor=FG)
frame(ax, "QNX's strtod is not correctly rounded", "200,000 random values each. Linux glibc: 0 failures.")
fig.savefig(os.path.join(HERE, "strtod_roundtrip.png"), dpi=150, bbox_inches="tight"); plt.close(fig)
print("ok")
