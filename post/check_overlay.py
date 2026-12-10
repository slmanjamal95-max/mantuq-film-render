# Second half of the covered-letters check, run in each render job: a 2D overlay (caption, cue) lying over a 3D
# letter also covers it. For every mask frame mB####.png (3D letters visible, white), count letter pixels under an
# overlay pixel with alpha over 0.25. Appends the count to covered-*.csv as a fourth column.
# Usage: python3 check_overlay.py FRAMEDIR TEXDIR
import glob, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline

FD, TEX = sys.argv[1], sys.argv[2]
cache = {}
def ov(name):
    if name not in cache: cache[name] = np.asarray(Image.open(os.path.join(TEX, 'o_%s.png' % name)).convert('RGBA'))[..., 3].astype(np.float32) / 255
    return cache[name]
for csv in glob.glob(os.path.join(FD, 'covered-*.csv')):
    rows = []
    for line in open(csv).read().split():
        f, letters, cov = [int(x) for x in line.split(',')[:3]]
        mb = os.path.join(FD, 'mB%04d.png' % f)
        L = np.asarray(Image.open(mb).convert('L')) > 127
        under = 0
        for name, a, dy in timeline.overlays(f):
            name = name.partition('@')[0]
            if name in ('E1', 'E2', 'E3'): continue
            al = np.roll(ov(name), dy, axis=0) * a
            under += int((L & (al > 0.25)).sum())
        rows.append('%d,%d,%d,%d' % (f, letters, cov, under))
        os.remove(mb)
    open(csv, 'w').write('\n'.join(rows) + '\n')
    print(os.path.basename(csv), 'frames', len(rows), 'covered by objects', sum(int(r.split(',')[2]) > 3 for r in rows), 'covered by overlays', sum(int(r.split(',')[3]) > 3 for r in rows))
