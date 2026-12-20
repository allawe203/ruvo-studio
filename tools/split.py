"""Split a frame range between machines by speed.
usage: python3 tools/split.py <start> <end_inclusive> name=weight [name=weight ...]
weight = how fast the machine is (e.g. frames per hour, or 1/seconds-per-frame, or core count)
example: python3 tools/split.py 0 239 cloud=4 vps=8   ->  cloud 0..79, vps 80..239"""
import sys
if len(sys.argv) < 4:
    print(__doc__); sys.exit(1)
a, b = int(sys.argv[1]), int(sys.argv[2])
parts = [(p.split("=")[0], float(p.split("=")[1])) for p in sys.argv[3:]]
total, n, s = sum(w for _, w in parts), b - a + 1, a
for i, (name, w) in enumerate(parts):
    cnt = n - (s - a) if i == len(parts) - 1 else round(n * w / total)
    print(f"{name}: {s} {s + cnt - 1}   ({cnt} frames)")
    s += cnt
