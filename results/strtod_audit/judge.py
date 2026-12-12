"""Judge a dump.c log with Python's float() (correctly rounded, per IEEE 754 / CPython dtoa).
For each case it separates two questions:
  printf_ok : does the printed string denote a value that rounds back to the original?  (printf correctness)
  parse_ok  : are the parsed bits equal to the correctly rounded value of the string?   (strtod/strtof correctness)
Floats are rounded from the exact decimal with fractions.Fraction, so no double-rounding shortcut."""
import struct, sys
from fractions import Fraction
from decimal import Decimal

def f32_round(s):
    x = Fraction(Decimal(s))
    # nearest-even float32 via exhaustive neighbours around the float32 cast of the double
    c = struct.unpack('<f', struct.pack('<f', float(x)))[0]
    b = struct.unpack('<I', struct.pack('<f', c))[0]
    cands = [struct.unpack('<f', struct.pack('<I', (b + k) & 0xffffffff))[0] for k in (-1, 0, 1)]
    best = min(cands, key=lambda v: (abs(Fraction(v) - x), struct.unpack('<I', struct.pack('<f', v))[0] & 1))
    return struct.unpack('<I', struct.pack('<f', best))[0]

def judge(path):
    st = {'D': [0, 0, 0, 0], 'F': [0, 0, 0, 0]}  # n, printf_bad, parse_bad, maxulp
    ex = {'D': [], 'F': []}
    for line in open(path):
        k, o, s, p = line.split()
        o, p = int(o, 16), int(p, 16)
        if k == 'D':
            ref = struct.unpack('<Q', struct.pack('<d', float(s)))[0]
        else:
            ref = f32_round(s)
        a = st[k]; a[0] += 1
        if ref != o: a[1] += 1
        if p != ref:
            a[2] += 1; a[3] = max(a[3], abs(p - ref))
            if len(ex[k]) < 5: ex[k].append((s, hex(ref), hex(p)))
    for k, name in (('D', 'double strtod'), ('F', 'float strtof')):
        n, pb, xb, mu = st[k]
        print(f'{name}: n={n} printf_wrong={pb} parse_wrong={xb} ({100*xb/n:.1f}%) max_ulp_error={mu}')
        for e in ex[k]: print('   e.g.', e[0], 'correct', e[1], 'got', e[2])

if __name__ == '__main__':
    for p in sys.argv[1:]:
        print('==', p); judge(p)
