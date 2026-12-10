# Render matrix from film/MODE: "probe" (6 frames per beat, one job per beat) or "full" (every 3D frame,
# chunks of at most N frames inside one beat). Optional third word: a comma list of beats to render (fix rounds).
import json, sys
CUT = [0.0, 3.6, 6.0, 9.6, 13.8, 18.0, 22.2, 27.0, 31.8, 35.4, 38.4, 41.4, 46.8, 49.51]
FR = [int(round(t * 25)) for t in CUT]
words = [w for w in open('film/MODE').read().split() if not w.startswith('reuse=')]
mode = words[0]; N = int(words[1]) if len(words) > 1 and words[1].isdigit() else 28
only = [int(x) for x in words[2].split(',')] if len(words) > 2 else list(range(13))
inc = []
for b in only:
    a, z = FR[b], FR[b + 1] - 1
    if mode == 'probe':
        n = z - a
        fr = sorted(set(a + round(n * k / 5) for k in range(6)))
        inc.append({'frames': ','.join(map(str, fr)), 'part': '%04d' % a})
    else:
        k = -(-(z - a + 1) // N); size = -(-(z - a + 1) // k)
        for i in range(k):
            s, e = a + i * size, min(z, a + (i + 1) * size - 1)
            inc.append({'frames': '%d-%d' % (s, e), 'part': '%04d' % s})
print(json.dumps({'include': inc}))
