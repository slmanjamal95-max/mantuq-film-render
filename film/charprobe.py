# Character turnaround for the art director: the four characters, standing, plus Layla seated and hand and head close-ups.
#   blender -b --factory-startup -P film/charprobe.py -- KITDIR OUTDIR
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core, chars
from core import R, Vector
argv = sys.argv[sys.argv.index('--') + 1:]
chars.KIT, OUT = argv[0], argv[1]; os.makedirs(OUT, exist_ok=True)

core.reset(); core.C['TEX'] = OUT
core.world('#3A4636')
X = {'layla': -1.5, 'omar': -0.5, 'lecturer': 0.5, 'expert': 1.5}
CH = {}
for k, x in X.items():
    c = chars.Char(k, loc=(x, 0, 0)); CH[k] = c
    if k == 'expert':
        print('BONES', ' '.join(pb.name for pb in c.arm.pose.bones))
        print('VGROUPS', ' '.join(g.name for g in c.body.vertex_groups)[:3000])
        for o in c.meshes: print('MESH', o.name, len(o.data.vertices), [m.name for m in o.data.materials])
    c.arms_down()
    c.look(Vector((x, -3, 1.55)), 0.3)
core.box('floor', (8, 4, 0.05), (0, 0.5, -0.025), 'floor', bevel=0)
core.setup_render(1600, 900, 8)
sc = bpy.context.scene
cam, tg = core.camera('cam', 40)
shots = {
    'front': ((0, -6.2, 1.1), (0, 0, 0.95)),
    'threeq': ((3.8, -4.6, 1.4), (0, 0, 0.95)),
    'profile': ((6.4, 0, 1.2), (0, 0, 0.95)),
}
for n, (p, t) in shots.items():
    cam.location = p; tg.location = t
    sc.render.filepath = os.path.join(OUT, 'turn_%s.png' % n); bpy.ops.render.render(write_still=True)
# heads
cam.data.lens = 85
for k, x in X.items():
    hc, fwd, up, ec = CH[k].head_frame()
    for n, d in (('front', fwd), ('side', (fwd + fwd.cross(up) * 1.3).normalized())):
        cam.location = ec + d * 0.75; tg.location = ec - up * 0.02
        sc.render.filepath = os.path.join(OUT, 'head_%s_%s.png' % (k, n)); bpy.ops.render.render(write_still=True)
# hand
c = CH['expert']; hp = c.head_pos(c.B['ha_l']); f, upv, side = c.basis()
cam.location = hp + f * 0.45 + Vector((0, 0, 0.05)); tg.location = hp + Vector((0, 0, -0.06))
sc.render.filepath = os.path.join(OUT, 'hand_expert.png'); bpy.ops.render.render(write_still=True)
print('CHARPROBE DONE')
