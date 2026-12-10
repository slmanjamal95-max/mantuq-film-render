# Film v3 render entry. Runs headless on the GitHub runner only:
#   blender -b --factory-startup -P film/film.py -- TEXDIR THUMBDIR KITDIR OUTDIR FRAMES [W H]
#   blender -b --factory-startup -P film/film.py -- TEXDIR THUMBDIR KITDIR OUTDIR thumbs
# FRAMES: "a-b" or "f1,f2,..." (all inside one beat). For every frame of a beat that shows 3D text it also renders
# the letter-mask pair and writes covered.csv: frame, letter pixels visible, letter pixels covered by an object.
import bpy, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import core, chars, beats

argv = sys.argv[sys.argv.index('--') + 1:]
TEX, THUMBS, KIT, OUT, FRS = argv[:5]
W, H = (int(argv[5]), int(argv[6])) if len(argv) > 6 else (1920, 1080)
core.C['TEX'] = TEX; core.C['THUMBS'] = THUMBS; chars.KIT = KIT
os.makedirs(OUT, exist_ok=True)
t0 = time.time()

if FRS == 'thumbs':
    beats.thumbs(OUT)
    print('RENDERED thumbs seconds %.1f' % (time.time() - t0)); sys.exit(0)

if '-' in FRS:
    a, b = FRS.split('-'); FRAMES = list(range(int(a), int(b) + 1))
else:
    FRAMES = [int(x) for x in FRS.split(',')]
bi = beats.beat_of(FRAMES[0])
assert all(beats.beat_of(f) == bi for f in FRAMES), 'frames span two beats'

core.reset()
anim, camf, has_text = beats.BEATS[bi]()
core.setup_render(W, H, 8)
sc = bpy.context.scene
print('BUILT beat', bi, 'objects', len(sc.objects), 'text planes', len(core.TEXT), 'seconds %.1f' % (time.time() - t0), flush=True)

def load(path):
    im = bpy.data.images.load(path); px = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(px); bpy.data.images.remove(im)
    return px.reshape(-1, 4)[:, 0]

rows = []
for f in FRAMES:
    t1 = time.time()
    sc.frame_set(f)
    anim(f); camf(f)
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUT, 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
    msg = ''
    if has_text and core.TEXT:
        pa = os.path.join(OUT, 'mA%04d.png' % f); pb = os.path.join(OUT, 'mB%04d.png' % f)
        core.mask_pass(pa, pb)
        A = load(pa); B = load(pb)
        letters = int((B > 0.5).sum()); covered = int(((B > 0.5) & (A < 0.5)).sum())
        rows.append('%d,%d,%d' % (f, letters, covered))
        if covered <= 3: os.remove(pa)   # keep A only as evidence of a covered frame
        msg = ' letters %d covered %d' % (letters, covered)
    print('FRAME', f, 'seconds %.1f%s' % (time.time() - t1, msg), flush=True)
if rows:
    open(os.path.join(OUT, 'covered-%04d.csv' % FRAMES[0]), 'w').write('\n'.join(rows) + '\n')
print('RENDERED', len(FRAMES), 'frames, total seconds %.1f' % (time.time() - t0))
