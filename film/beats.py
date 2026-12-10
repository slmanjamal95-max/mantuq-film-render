# The 13 beats of film v3 (style B), as 3D scenes. Frame numbers are film frames at 25 fps; cuts and caption
# timings follow v2 (Film2.tsx T): B0 0, B1 3.6, B2 6.0, B3 9.6, B4 13.8, B5 18.0, B6 22.2, B7 27.0, B8 31.8,
# B9 35.4, B10 38.4, B11 41.4, B12 46.8, logo 49.51. Each beat builds only its own set, so a render job loads one beat.
import bpy, math, os, random
from mathutils import Vector, Matrix
import core, chars
from core import R, PAL, mat, toon, flat, box, ball, cyl, tube, empty, text_plane, image_plane, setval, ease, eout, back, track, sec, lin

CUT = [0.0, 3.6, 6.0, 9.6, 13.8, 18.0, 22.2, 27.0, 31.8, 35.4, 38.4, 41.4, 46.8, 49.51]
FR = [sec(t) for t in CUT]          # first frame of each beat
LAST3D = sec(49.51) - 1             # 1237
def beat_of(f):
    for i in range(12, -1, -1):
        if f >= FR[i]: return i
    return 0

def th(name):
    return os.path.join(core.C['THUMBS'], name + '.png')

def look_cam(cam, tg, pos, at):
    cam.location = Vector(pos); tg.location = Vector(at)

# ======================================================================== shared sets
def room_dark():
    """B0: a small dark room; Layla at a desk lit by her screen."""
    core.C['DIM'] = 0.62; core.C['LIGHT'] = Vector((0.25, -0.9, 0.35)).normalized(); core.C['SKINLIGHT'] = Vector((0.35, -0.85, 0.4)).normalized()
    core.world('#10150F')
    box('floor', (8, 8, 0.1), (0, 0, -0.05), 'floor', bevel=0)
    box('wall', (8, 0.1, 3.2), (0, 2.2, 1.6), 'wall', bevel=0)
    box('wall2', (0.1, 8, 3.2), (-2.4, 0, 1.6), 'wall', bevel=0)
    box('desk', (1.5, 0.7, 0.045), (0, -0.55, 0.75), 'desk')
    for i, (x, y) in enumerate([(-0.7, -0.85), (0.7, -0.85), (-0.7, -0.25), (0.7, -0.25)]):
        box('leg%d' % i, (0.045, 0.045, 0.72), (x, y, 0.36), 'desk', bevel=0.006)
    # monitor seen from behind, its screen faces Layla (+y)
    box('mon', (0.7, 0.035, 0.42), (0.0, -0.72, 1.0), 'monitor', bevel=0.01)
    box('neck', (0.07, 0.04, 0.2), (0.0, -0.74, 0.82), 'monitor')
    scr = core.image_plane('screen', th('harbour'), 0.66, (0.0, -0.700, 1.0), (R(90), 0, R(180)), strength=1.0)
    box('shelf', (1.0, 0.22, 0.035), (-1.2, 2.06, 1.7), 'desk')
    for i in range(6):
        box('book%d' % i, (0.05, 0.17, 0.24 + 0.03 * (i % 2)), (-1.6 + i * 0.07, 2.06, 1.84), ['#5E2A22', '#B8AE98', '#7A6640', '#25303D', '#B8AE98', '#2B3A2A'][i], bevel=0.004)
    cyl('lamp', 0.07, 0.06, 0.02, (-0.55, -0.45, 0.78), 'gold')
    core.C['DIM'] = 0.75
    layla = chars.Char('layla', loc=(0, 0.05, 0), facing=R(0))
    core.C['DIM'] = 1.0
    layla.sit(); layla.lean(R(10))
    f, up, left = layla.basis()
    hp = layla.head_pos(layla.B['ha_l'])
    for s, sg in (('l', 1), ('r', -1)):
        sh = layla.head_pos(layla.B['ua_' + s])
        layla.reach(s, sh + f * 0.38 + left * sg * 0.06 + Vector((0, 0, -0.33)), Vector((0, 0, -1)) + left * sg)
        layla.curl(s, 0.45, 0.25)
    # chair
    box('seat', (0.46, 0.46, 0.07), (0, 0.15, 0.44), 'chair', bevel=0.02)
    box('back', (0.44, 0.06, 0.5), (0, 0.42, 0.78), 'chair', bevel=0.02)
    # a soft pool of screen light on the desk
    gl = flat('glow', '#9FB3A0', 1.0, alpha_val='GLOW'); setval('GLOW', 0.10)
    return layla

def harbour(people=True, cam_side=1):
    """B3, B4, B10 and thumbnails: an old harbour at dusk."""
    core.C['LIGHT'] = Vector((-0.55, -0.5, 0.65)).normalized(); core.C['SKINLIGHT'] = Vector((-0.6, -0.6, 0.5)).normalized()
    core.sky_world('#3E5165', '#E6BE85')
    box('sea', (80, 60, 0.1), (0, 32, -0.65), 'sea', bevel=0)
    for i in range(14):  # light on the water
        box('glint%d' % i, (0.6 + 0.4 * (i % 3), 0.04, 0.005), (3.5 + (i % 5) * 0.4 - 1, 9 + i * 1.6, -0.59), core.flat('gl%d' % i, '#E9C98F'), bevel=0)
    box('quay', (30, 6, 0.6), (0, -1.5, -0.3), 'stone', bevel=0.02)
    box('edge', (30, 0.3, 0.12), (0, 1.38, 0.06), '#A39886', bevel=0.02)
    for i, x in enumerate((-4.5, -1.6, 3.8, 6.6)):
        cyl('bollard%d' % i, 0.13, 0.11, 0.42, (x, 1.1, 0.21), '#2B2F2A')
        ball('bcap%d' % i, 0.13, (x, 1.1, 0.42), '#2B2F2A', scale=(1, 1, 0.5))
    for i, x in enumerate((-5.5, 2.2, 8.5)):
        cyl('post%d' % i, 0.05, 0.04, 3.2, (x, 0.9, 1.6), '#232822')
        ball('lampg%d' % i, 0.16, (x, 0.9, 3.25), core.flat('lampm%d' % i, '#F2D6A0'))
    # hills and a far shore
    for i, (x, w, h) in enumerate([(-30, 30, 4), (-6, 24, 6.5), (18, 30, 5)]):
        ball('hill%d' % i, 1, (x, 58, -1), '#3D4A45', scale=(w, 6, h))
    for i in range(9):
        box('house%d' % i, (1.4, 1.2, 1.2 + (i % 3) * 0.5), (-12 + i * 2.6, 52, 0.6 + (i % 3) * 0.25), ['#C9B89B', '#B7A27F', '#D8CBB0'][i % 3], bevel=0.02)
    ball('sun', 2.2, (5, 75, 4.2), core.flat('sunm', '#F6E2B6'))
    for i, (x, y) in enumerate([(-3, 9), (5.5, 14)]):  # boats
        box('hull%d' % i, (2.6, 0.9, 0.35), (x, y, -0.45), '#6E4A3A', bevel=0.12)
        cyl('mast%d' % i, 0.03, 0.025, 2.6, (x + 0.3, y, 0.9), '#2B2F2A')
    out = {}
    if people:
        out['layla'] = chars.Char('layla', loc=(-0.45, 0.2, 0), facing=R(62))
        out['omar'] = chars.Char('omar', loc=(0.5, 0.25, 0), facing=R(-62))
        for c in out.values(): c.arms_down(0.1)
        out['layla'].look(out['omar'].head_frame()[3], 0.8); out['omar'].look(out['layla'].head_frame()[3], 0.8)
    return out

def hall(audience=True):
    """B5 and thumbnails: a lecture hall with tiered seats, a lecturer, a projection screen."""
    core.C['LIGHT'] = Vector((0.3, -0.7, 0.65)).normalized(); core.C['SKINLIGHT'] = Vector((0.2, -0.8, 0.55)).normalized()
    core.world('#2B3329')
    box('floor', (20, 30, 0.1), (0, 0, -0.05), '#5A4234', bevel=0)
    box('front_wall', (16, 0.2, 7), (0, 6.2, 3.5), '#C9BFA8', bevel=0)
    box('lwall', (0.2, 30, 7), (-7, -6, 3.5), '#B7AC94', bevel=0)
    box('rwall', (0.2, 30, 7), (7, -6, 3.5), '#B7AC94', bevel=0)
    for i in range(5):
        box('win%d' % i, (0.05, 1.4, 2.4), (-6.88, 3 - i * 3.2, 3.2), core.flat('winm%d' % i, '#E8DCC0'), bevel=0)
    scr = text_plane('lecscreen', 'LEC', 5.4, (0, 6.05, 3.3))
    box('scrframe', (5.6, 0.06, 3.2), (0, 6.09, 3.3), '#232822', bevel=0.01)
    box('stage', (9, 3, 0.4), (0, 4.3, 0.2), 'desk', bevel=0.02)
    box('podium', (0.8, 0.5, 1.15), (2.2, 3.9, 0.98), '#4E3A2E', bevel=0.02)
    rows = []
    for r in range(6):
        z = 0.0 + r * 0.38; y = 1.2 - r * 1.05
        box('tier%d' % r, (11, 1.05, 0.38), (0, y - 0.1, z - 0.19 + 0.19), '#6E4A3A', bevel=0.01) if r else None
        for k in range(9):
            x = -4.4 + k * 1.1
            box('seat%d_%d' % (r, k), (0.62, 0.55, 0.12), (x, y, z + 0.45), 'seat', bevel=0.03)
            box('sback%d_%d' % (r, k), (0.62, 0.1, 0.55), (x, y + 0.27, z + 0.75), 'seat', bevel=0.03)
        rows.append((y, z))
    out = {'rows': rows}
    lec = chars.Char('lecturer', loc=(1.2, 4.2, 0.4), facing=R(20))
    lec.arms_down(0.1)
    f, up, left = lec.basis()
    sh = lec.head_pos(lec.B['ua_r'])
    lec.reach('r', sh + f * 0.35 - left * 0.25 + Vector((0, 0, -0.1)), Vector((0, 0, -1)) - left)
    lec.curl('r', 0.2, 0.1)
    out['lecturer'] = lec
    if audience:
        base_m = chars.Char('omar', loc=(-30, 0, 0), facing=R(0)); base_m.sit()
        base_f = chars.Char('layla', loc=(-32, 0, 0), facing=R(0)); base_f.sit()
        for b in (base_m, base_f):
            for s in ('l', 'r'):
                sh = b.head_pos(b.B['ua_' + s]); fb, upb, lb = b.basis()
                b.reach(s, sh + fb * 0.3 + lb * (0.1 if s == 'l' else -0.1) + Vector((0, 0, -0.38)), Vector((0, 0, -1)))
            b.hide(True)
        tops = ['#3F5A4A', '#2E3D52', '#7A3B32', '#B7A27F', '#4A4A58', '#2B3A2A', '#8E6E4E']
        rnd = random.Random(4); out['aud'] = []
        for r, (y, z) in enumerate(rows[:5]):
            for k in range(9):
                if rnd.random() < 0.45: continue
                src = base_f if rnd.random() < 0.45 else base_m
                obs = chars.clone(src, (-4.4 + k * 1.1, y - 0.1, z), R(180), top=rnd.choice(tops))
                out['aud'].append(obs)
        for b in (base_m, base_f):
            for o in b.meshes: o.hide_render = True
    return out

def desk_room():
    """B6: the expert's room from the B r2 test (locked look), with the real character."""
    core.C['LIGHT'] = Vector((0.55, -0.6, 0.75)).normalized(); core.C['SKINLIGHT'] = Vector((-0.6, -0.65, 0.45)).normalized()
    core.world('#3A4636')
    box('floor', (8, 8, 0.1), (0.3, 0, -0.05), 'floor', bevel=0)
    box('wall_back', (8, 0.1, 3.4), (0.3, 1.42, 1.7), 'green', bevel=0)
    box('wall_left', (0.1, 8, 3.4), (-1.68, -1.5, 1.7), 'green', bevel=0)
    box('rug', (2.2, 1.6, 0.012), (0.35, 0.25, 0.006), 'rug', bevel=0.006)
    box('shelf', (1.0, 0.22, 0.035), (-0.95, 1.27, 1.86), 'desk')
    x = -1.38
    for i, (w, h, k) in enumerate([(0.05, 0.26, '#8E3B2E'), (0.04, 0.22, 'ivory'), (0.06, 0.28, '#2E4A5C'), (0.045, 0.24, 'ivory'), (0.05, 0.27, 'green')]):
        box('book%d' % i, (w, 0.17, h), (x + w / 2, 1.27, 1.88 + h / 2), k, bevel=0.004); x += w + 0.008
    for i, dx in enumerate((-0.27, 0, 0.27)):
        box('diamond%d' % i, (0.13, 0.025, 0.13), (0.95 + dx, 1.36, 1.66), 'gold', rot=(0, R(45), 0), bevel=0.005)
    cyl('pot', 0.17, 0.14, 0.34, (1.2, 0.95, 0.17), 'ivory')
    for i in range(9):
        a = i * 2 * math.pi / 9; tilt = R(28 + 10 * (i % 3))
        ball('leaf%d' % i, 0.05, (1.2 + 0.16 * math.cos(a), 0.95 + 0.16 * math.sin(a), 0.58 + 0.05 * (i % 2)), 'leaf', scale=(1.0, 0.45, 4.6), rot=(tilt * math.sin(a) * -1, tilt * math.cos(a), 0))
    DZ = 0.775
    box('desk_top', (1.45, 0.62, 0.045), (-0.52, 0.76, DZ - 0.0225), 'desk')
    for i, (lx, ly) in enumerate([(-1.2, 0.5), (0.16, 0.5), (-1.2, 1.02), (0.16, 1.02)]):
        box('leg%d' % i, (0.045, 0.045, DZ - 0.045), (lx, ly, (DZ - 0.045) / 2), 'desk', bevel=0.006)
    box('keyboard', (0.42, 0.13, 0.018), (-0.42, 0.56, DZ + 0.009), 'monitor', bevel=0.005)
    cyl('mug', 0.042, 0.04, 0.1, (0.07, 0.6, DZ + 0.05), 'gold')
    MZ = 1.15; th8 = R(8)
    box('mon_body', (1.05, 0.04, 0.65), (-0.3, 0.752, MZ), 'monitor', rot=(0, 0, th8), bevel=0.01)
    box('mon_neck', (0.07, 0.04, 0.14), (-0.3, 0.8, 0.83), 'monitor', rot=(0, 0, th8))
    cyl('mon_base', 0.15, 0.14, 0.016, (-0.3, 0.79, DZ + 0.008), 'monitor')
    NRM = Vector((math.sin(th8), -math.cos(th8), 0)); RIGHT = Vector((math.cos(th8), math.sin(th8), 0))
    SC = Vector((-0.3, 0.752, MZ)) + NRM * 0.0215
    scr = {}
    for k in ('S0', 'S1', 'S2'):
        scr[k] = text_plane('scr' + k, k, 1.0, tuple(SC), (R(90), 0, th8), show='SHOW_' + k)
    def spt(u, v, off):  # screen (u, v) in 0..1 to world, off metres in front of the glass
        return SC + RIGHT * (u - 0.5) * 1.0 + Vector((0, 0, (v - 0.5) * 0.6)) + NRM * off
    # chair to the right of the monitor, turned to the screen (locked from the test: he sits beside it, not in front)
    CR, CTH = Vector((0.45, 0.5, 0)), R(244)
    fw = Vector((math.sin(CTH), -math.cos(CTH), 0))
    box('seat', (0.46, 0.46, 0.07), CR + Vector((0, 0, 0.44)), 'chair', rot=(0, 0, CTH), bevel=0.02)
    box('cback', (0.44, 0.06, 0.42), CR - fw * 0.25 + Vector((0, 0, 0.74)), 'chair', rot=(R(-8), 0, CTH), bevel=0.02)
    cyl('stem', 0.025, 0.025, 0.4, CR + Vector((0, 0, 0.22)), 'monitor'); cyl('cbase', 0.25, 0.25, 0.03, CR + Vector((0, 0, 0.02)), 'monitor')
    ex = chars.Char('expert', loc=tuple(CR - fw * 0.05), facing=CTH)
    return dict(SC=SC, NRM=NRM, RIGHT=RIGHT, spt=spt, ex=ex, scr=scr, MZ=MZ, th8=th8, CR=CR, CTH=CTH)

def void(col='#1E271D'):
    core.C['LIGHT'] = Vector((0.4, -0.7, 0.6)).normalized()
    core.world(col)
    box('ground', (60, 60, 0.1), (0, 0, -1.6), '#26301F', bevel=0)

def gold_ribbon(name, n=120, length=3.2, amp=0.12, r=0.012, m='gold'):
    """A waveform as a curve with a bevel, drawn left to right by bevel_factor_end."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(n - 1)
    rnd = random.Random(11)
    for i, p in enumerate(sp.points):
        x = -length / 2 + length * i / (n - 1)
        env = 0.25 + 0.75 * abs(math.sin(i * 0.11)) * (0.6 + 0.4 * rnd.random())
        p.co = (x, 0, amp * env * math.sin(i * 1.7), 1)
    cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
    ob = core.link(bpy.data.objects.new(name, cu)); cu.materials.append(flat(name + 'm', '#D9B46F') if m == 'gold' else flat(name + 'm', m))
    core.NOLINE.append(ob)
    return ob

# ======================================================================== beats
def b0():
    layla = room_dark()
    cam, tg = core.camera('cam', 50)
    hc, fwd, up, ec = layla.head_frame()
    side = fwd.cross(up).normalized()
    def anim(f): pass
    def camf(f):
        k = ease(f / 89.0)
        d = 1.15 - 0.12 * k
        look_cam(cam, tg, ec + fwd * d - side * 0.55 + Vector((0, 0, 0.05)), ec + Vector((0, 0, -0.08)) - side * 0.12)
    return anim, camf, False

def b1():
    void('#141B13')
    cam, tg = core.camera('cam', 40)
    names = ['harbour', 'hall', 'audience', 'street', 'phone', 'two']
    frames = []
    W = 1.6; gap = 0.18
    strip = empty('strip')
    for i, n in enumerate(names):
        x = (i - 2.5) * (W + gap)
        ip = image_plane('fr%d' % i, th(n), W, (x, 0, 0.55), show='FR%d' % i)
        bk = box('film%d' % i, (W + gap, 0.02, W * 9 / 16 + 0.34), (x, 0.03, 0.55), '#0E120D', bevel=0)
        for j in range(5):
            for sz in (-1, 1):
                box('hole%d_%d_%d' % (i, j, sz), (0.08, 0.025, 0.06), (x - W / 2 + 0.16 + j * 0.32, 0.015, 0.55 + sz * (W * 9 / 32 + 0.11)), core.flat('holem', '#3A4636'), bevel=0.01)
        ip.parent = strip; bk.parent = strip; frames.append(ip)
    rib = gold_ribbon('wave', 160, 9.0, 0.22, 0.016)
    rib.location = (0, -0.1, -0.35)
    def anim(f):
        t = (f - FR[1]) / 25.0
        for i in range(6):
            setval('FR%d' % i, 1.0 if i == 0 else ease((t - 0.3 * i) / 0.25))
        rib.data.bevel_factor_end = ease((t - 0.4) / 1.6)
        strip.location.x = -0.25 * ease(t / 2.4)
    def camf(f):
        t = (f - FR[1]) / 25.0; k = eout(t / 1.0)
        x0 = (0 - 2.5) * (W + gap)
        p0 = Vector((x0, -1.05, 0.55)); p1 = Vector((-0.6, -9.0, 0.45))
        look_cam(cam, tg, p0.lerp(p1, k), Vector((x0, 0, 0.55)).lerp(Vector((-0.6, 0, 0.25)), k))
    return anim, camf, False

def b2():
    void('#18201A')
    cam, tg = core.camera('cam', 38)
    rib = gold_ribbon('wave', 200, 3.4, 0.16, 0.012); rib.location = (0.4, 0, -0.15)
    rib2 = gold_ribbon('wave2', 200, 3.4, 0.16, 0.0125, '#F3F0E7'); rib2.location = (0.4, -0.002, -0.15)
    tr = text_plane('tr', 'TRL', 3.4, (0.4, 0, 0.6), show='TRS', wipe='TRW', wipe_dir=-1)
    # busts: two real characters behind round plinths, small
    L = chars.Char('layla', loc=(-2.6, 0.6, -1.25), facing=R(10), scale=0.62)
    O = chars.Char('omar', loc=(-1.85, 0.7, -1.25), facing=R(-10), scale=0.62)
    for c in (L, O): c.arms_down(0.08)
    cyl('plinth1', 0.3, 0.3, 1.0, (-2.6, 0.6, -0.92), '#2B3A2A'); cyl('plinth2', 0.3, 0.3, 1.0, (-1.85, 0.7, -0.92), '#2B3A2A')
    s1 = text_plane('spk1', 'SPK1', 0.6, (-2.6, 0.27, -0.62), show='SP1')
    s2 = text_plane('spk2', 'SPK2', 0.6, (-1.85, 0.37, -0.62), show='SP2')
    def anim(f):
        t = (f - FR[2]) / 25.0
        setval('TRS', ease(t / 0.3)); setval('TRW', min(1.05, 0.05 + 0.168 * math.floor(t / 0.3 + 1)))  # one word per 0.3 s
        rib.data.bevel_factor_start = 0.0; rib.data.bevel_factor_end = 1.0
        rib2.data.bevel_factor_end = ease((t - 1.6) / 1.2) * 0.5  # Omar's stretch recolours ivory from 7.6 s
        setval('SP1', eout((t - 1.8) / 0.3)); setval('SP2', eout((t - 2.4) / 0.3))
        s1.location.z = -0.62 - 0.05 * (1 - eout((t - 1.8) / 0.3)); s2.location.z = -0.62 - 0.05 * (1 - eout((t - 2.4) / 0.3))
    def camf(f):
        t = (f - FR[2]) / 25.0; k = ease(t / 3.6)
        look_cam(cam, tg, Vector((-0.6, -6.6, 0.35)).lerp(Vector((-0.45, -6.0, 0.3)), k), Vector((-0.5, 0, 0.0)))
    return anim, camf, True

def b3():
    P = harbour(True)
    cam, tg = core.camera('cam', 42)
    L, O = P['layla'], P['omar']
    lh = L.head_frame()[3]
    def anim(f): pass
    def camf(f):
        t = (f - FR[3]) / 25.0; k = ease(t / 4.2)
        look_cam(cam, tg, Vector((-1.6, -4.2, 1.45)).lerp(Vector((-1.15, -3.6, 1.42)), k), Vector((0.0, 0.3, 1.25)))
    return anim, camf, False

def b4():
    P = harbour(True)
    cam, tg = core.camera('cam', 40)
    names = ['LAR', 'LEN', 'LTR', 'LFR', 'LID']
    panels = []
    for i, n in enumerate(names):
        p = text_plane('p' + n, n, 1.5, (-0.45, -2.2, 1.9), show='PS%d' % i); panels.append(p)
    def anim(f):
        t = (f - FR[4]) / 25.0
        for i, p in enumerate(panels):
            k = 1.0 if i == 0 else eout((t - 0.3 * i) / 0.45)
            p.location = (-0.45, -2.2 - 0.04 * i, 1.9 - 0.24 * i * k)
            p.rotation_euler = (R(90), 0, R(-4) * (i - 2) * k)
            setval('PS%d' % i, k * (0.6 if (t > 2.4 and i != 1) else 1.0))
    def camf(f):
        t = (f - FR[4]) / 25.0; k = ease(t / 4.2)
        look_cam(cam, tg, Vector((0.25, -5.2, 1.5)).lerp(Vector((0.25, -5.0, 1.47)), k), Vector((0.25, 0, 1.45)))
    return anim, camf, True

def b5():
    H = hall(True)
    cam, tg = core.camera('cam', 34)
    br = core.brackets('brk', 3.5, 0.66, 0.26, 0.035, (-0.81, 5.98, 2.27), (R(90), 0, 0))
    def anim(f):
        t = (f - FR[5]) / 25.0
        k = back((t - 0.6) / 0.35)
        s = 1.6 - 0.6 * k if t >= 0.6 else 0.0001
        br.scale = (s, s, s)
    def camf(f):
        t = (f - FR[5]) / 25.0; k = ease(t / 4.2)
        look_cam(cam, tg, Vector((1.5, -4.6, 3.2)).lerp(Vector((0.2, -1.0, 2.7)), k), Vector((0.2, 6.0, 2.6)).lerp(Vector((-0.5, 6.0, 2.75)), k))
    return anim, camf, True

def b6():
    D = desk_room()
    ex, spt, NRM, RIGHT = D['ex'], D['spt'], D['NRM'], D['RIGHT']
    cam, tg = core.camera('cam', 35)
    # cards: EN card over the upper left of the screen, AR card over the upper right; the tap lands on each card's right border
    ke0 = text_plane('ke0', 'KE0', 0.3, tuple(spt(0.36, 0.72, 0.006)), (R(90), 0, D['th8']), show='KE0S')
    ke1 = text_plane('ke1', 'KE1', 0.3, tuple(spt(0.36, 0.72, 0.007)), (R(90), 0, D['th8']), show='KE1S', wipe='KE1W', wipe_dir=1)
    ka0 = text_plane('ka0', 'KA0', 0.3, tuple(spt(0.66, 0.72, 0.006)), (R(90), 0, D['th8']), show='KA0S')
    ka1 = text_plane('ka1', 'KA1', 0.3, tuple(spt(0.66, 0.72, 0.007)), (R(90), 0, D['th8']), show='KA1S', wipe='KA1W', wipe_dir=-1)
    ok = text_plane('ok', 'OK', 0.3, tuple(spt(0.5, 0.47, 0.008)), (R(90), 0, D['th8']), show='OKS')
    sty = cyl('stylus', 0.0045, 0.0028, 1.0, (0, 0, 0), 'gold', seg=16)
    ringm = flat('ringm', '#D9B46F', 1.0, alpha_val='RING')
    rg = core.torus('ring', 1.0, 0.07, (0, 0, 0), ringm, rot=(R(90), 0, D['th8'])); core.NOLINE.append(rg)
    # tap targets: the middle of each card's right border (no letter there)
    TE = spt(0.36 + 0.15 + 0.006, 0.72, 0.008)
    TA = spt(0.66 + 0.15 + 0.006, 0.72, 0.008)
    ex.sit(); ex.lean(R(14))
    f0, up0, left0 = ex.basis()
    REST = ex.head_pos(ex.B['ua_l']) + f0 * 0.36 + left0 * 0.02 + Vector((0, 0, -0.30))
    ex.reach('r', ex.head_pos(ex.B['ua_r']) + f0 * 0.32 - left0 * 0.05 + Vector((0, 0, -0.33)), Vector((0, 0, -1)) - left0)
    ex.curl('r', 0.4, 0.2)
    base = {pb.name: pb.matrix_basis.copy() for pb in ex.arm.pose.bones}
    OFF = TE + NRM * 0.06 + RIGHT * 0.12 - Vector((0, 0, 0.06))
    TIP = [(FR[6], REST), (sec(22.9), OFF), (sec(23.25), TE + NRM * 0.03 + RIGHT * 0.012), (sec(23.4), TE + RIGHT * 0.012 + NRM * 0.004),
           (sec(23.6), TE + NRM * 0.04 + RIGHT * 0.05), (sec(24.4), TA + NRM * 0.05 + RIGHT * 0.06 - Vector((0, 0, 0.04))),
           (sec(24.95), TA + NRM * 0.03 + RIGHT * 0.012), (sec(25.1), TA + RIGHT * 0.012 + NRM * 0.004), (sec(25.35), TA + NRM * 0.05 + RIGHT * 0.06),
           (sec(26.0), REST), (FR[7], REST)]
    TAPS = [sec(23.4), sec(25.1)]
    STL = 0.15
    def anim(f):
        t = f / 25.0
        for n, m in base.items(): ex.arm.pose.bones[n].matrix_basis = m.copy()
        bpy.context.view_layer.update()
        tip = track(TIP, f)
        sh = ex.head_pos(ex.B['ua_l'])
        hand = tip - (tip - (sh + Vector((0, 0, -0.25)))).normalized() * STL
        ex.reach('l', hand, Vector((0, 0, -1)) + left0 * 0.6)
        ex.curl('l', 0.55, 0.45)
        u = (tip - hand).normalized()
        sty.matrix_world = Matrix.Translation((hand + tip) / 2 + u * 0.005) @ Vector((0, 0, 1)).rotation_difference(u).to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, (tip - hand).length, 1))
        # EN card
        setval('KE0S', ease((t - 22.8) / 0.15)); setval('KE1S', 1.0 if t >= 23.42 else 0.0); setval('KE1W', 1.05 * ease((t - 23.42) / 0.4))
        setval('SHOW_S0', 1.0 if t < 24.0 else 0.0); setval('SHOW_S1', 1.0 if 24.0 <= t < 25.6 else 0.0); setval('SHOW_S2', 1.0 if t >= 25.6 else 0.0)
        setval('KA0S', ease((t - 24.3) / 0.15)); setval('KA1S', 1.0 if t >= 25.12 else 0.0); setval('KA1W', 1.05 * ease((t - 25.12) / 0.4))
        setval('OKS', eout((t - 26.4) / 0.2))
        for c, s in ((ke0, 'KE0S'), (ka0, 'KA0S')):
            k = eout(((t - 22.8) if c is ke0 else (t - 24.3)) / 0.25); c.scale.x = 0.3 * (0.85 + 0.15 * k); c.scale.y = c.scale.x * 250 / 820
        ringv = 0.0; rr = 0.001
        for tf in TAPS:
            rk = (f - tf) / 8.0
            if 0 <= rk <= 1: ringv = 0.9 * (1 - ease(rk)); rr = 0.008 + 0.03 * ease(rk); rg.location = (TE if tf == TAPS[0] else TA) + NRM * 0.003
        setval('RING', ringv); rg.scale = (rr, rr, rr * 0.4)
    def camf(f):
        t = f / 25.0
        if t < 22.9:
            k = ease((t - 22.2) / 0.7)
            hc = ex.head_frame()[3]
            look_cam(cam, tg, Vector((-0.95, -1.5, 1.5)).lerp(Vector((-0.8, -1.25, 1.45)), k), (hc + spt(0.6, 0.5, 0)) / 2)
            cam.data.lens = 35
        else:
            k = ease((t - 22.9) / 4.1)
            aim = spt(0.53, 0.58, 0.0)
            look_cam(cam, tg, aim + NRM * (0.95 - 0.12 * k) + RIGHT * 0.05 + Vector((0, 0, 0.03)), aim)
            cam.data.lens = 35
    return anim, camf, True

def b7():
    void('#18201A')
    cam, tg = core.camera('cam', 36)
    gate = empty('gate', (0.2, 0, 0.6))
    for nm, sz, p in (('gl', (0.06, 0.06, 2.4), (-0.95, 0, 0)), ('gr', (0.06, 0.06, 2.4), (0.95, 0, 0)), ('gt', (1.96, 0.06, 0.06), (0, 0, 1.2)), ('gb', (1.96, 0.06, 0.06), (0, 0, -1.2))):
        b = box(nm, sz, p, 'gold', bevel=0.01); b.parent = gate
    door = box('door', (1.84, 0.03, 0.05), (0.2, 0, 1.75), 'gold', bevel=0.01)
    fl = text_plane('file', 'FILE', 1.25, (-3.5, -0.05, 0.6), show='FILES')
    gauges = []
    for i in range(3):
        x = 1.75; z = 1.7 - i * 0.75
        bgc = core.torus('gbg%d' % i, 0.3, 0.022, (x, 0.2, z), '#2D3A2C', rot=(R(90), 0, 0))
        cu = bpy.data.curves.new('arc%d' % i, 'CURVE'); cu.dimensions = '3D'
        sp = cu.splines.new('POLY'); n = 64; sp.points.add(n)
        for j, p in enumerate(sp.points):
            a = R(90) - 2 * math.pi * j / n; p.co = (0.3 * math.cos(a), 0, 0.3 * math.sin(a), 1)
        cu.bevel_depth = 0.026; cu.bevel_resolution = 3
        arc = core.link(bpy.data.objects.new('arc%d' % i, cu)); arc.location = (x, 0.18, z); cu.materials.append(flat('arcm%d' % i, '#D9B46F'))
        core.NOLINE.append(arc)
        lab = text_plane('g%d' % i, 'G%d' % (i + 1), 0.72, (x + 0.8, 0.18, z), show='GS%d' % i)
        gauges.append(arc)
    cnt = text_plane('cnt', 'CNT', 1.2, (0.2, -0.05, -0.62), show='CNTS')
    def anim(f):
        t = (f - FR[7]) / 25.0
        setval('FILES', ease(t / 0.3))
        fl.location.x = -3.4 + 3.6 * ease((t - 0.2) / 2.4)
        for i, a in enumerate(gauges):
            k = ease((t - 0.6 - 0.6 * i) / 0.6)
            a.data.bevel_factor_end = max(0.001, k)
            setval('GS%d' % i, ease((t - 0.6 - 0.6 * i) / 0.3))
            lock = (t - 2.4) / 0.25
            s = 1 + 0.08 * math.sin(math.pi * max(0, min(1, lock)))
            a.scale = (s, s, s)
        door.location.z = 1.75 - 0.55 * eout((t - 3.6) / 0.3) if t < 3.9 else 1.2 + 0.0
        door.scale.x = 1.0
        setval('CNTS', ease((t - 3.0) / 0.4))
    def camf(f):
        t = (f - FR[7]) / 25.0; k = ease(t / 4.8)
        look_cam(cam, tg, Vector((0.9, -5.6, 0.9)).lerp(Vector((0.6, -5.2, 0.8)), k), Vector((0.8, 0, 0.55)))
    return anim, camf, True

def b8():
    void('#1A221A')
    cam, tg = core.camera('cam', 38)
    img = image_plane('thumb', th('two'), 1.9, (1.25, 0, 0.75))
    for nm, sz, p in (('fl', (0.08, 0.08, 1.23), (0.26, 0, 0.75)), ('fr', (0.08, 0.08, 1.23), (2.24, 0, 0.75)), ('ft', (2.06, 0.08, 0.08), (1.25, 0, 1.33)), ('fb', (2.06, 0.08, 0.08), (1.25, 0, 0.17))):
        box(nm, sz, p, '#6E4A3A', bevel=0.01)
    mt = text_plane('meta', 'META', 1.6, (-0.95, -0.05, 0.62), show='MS', wipe='MW', wipe_dir=-1, axis='Y')
    def anim(f):
        t = (f - FR[8]) / 25.0
        setval('MS', ease(t / 0.3))
        setval('MW', min(1.04, 0.12 + 0.15 * math.floor(t / 0.3 + 1)))
    def camf(f):
        t = (f - FR[8]) / 25.0; k = ease(t / 3.6)
        look_cam(cam, tg, Vector((-0.5, -4.6, 0.85)).lerp(Vector((-0.2, -4.4, 0.8)), k), Vector((0.1, 0, 0.6)))
    return anim, camf, True

def b9():
    void('#18201A')
    cam, tg = core.camera('cam', 36)
    hub = empty('hub', (0, 3.0, 0.4))
    names = ['two', 'hall', 'audience', 'street', 'phone']
    Rr = 3.0
    items = []
    for i, n in enumerate(names):
        a = R(-36 + 18 * i)
        holder = empty('h%d' % i); holder.parent = hub
        holder.location = (Rr * math.sin(a), -Rr * math.cos(a), 0); holder.rotation_euler = (0, 0, a)
        ip = image_plane('t%d' % i, th(n), 1.05, (0, 0, 0.3), (R(90), 0, 0), show='T%d' % i); ip.parent = holder
        bk = box('tb%d' % i, (1.12, 0.02, 0.66), (0, 0.015, 0.3), '#0E120D', bevel=0.005); bk.parent = holder
        ch = text_plane('c%d' % i, 'SH%d' % (i + 1), 1.0, (0, -0.01, -0.28), show='C%d' % i); ch.parent = holder
        items.append(holder)
    def anim(f):
        t = (f - FR[9]) / 25.0
        hub.rotation_euler.z = R(10) - R(14) * ease(t / 3.0)
        for i in range(5):
            setval('T%d' % i, ease((t - 0.15 - 0.3 * i) / 0.2)); setval('C%d' % i, eout((t - 0.3 - 0.3 * i) / 0.2))
    def camf(f):
        t = (f - FR[9]) / 25.0
        look_cam(cam, tg, Vector((0, -3.6, 0.45)), Vector((0, 3.0, 0.25)))
    return anim, camf, True

def b10():
    P = harbour(False)
    O = chars.Char('omar', loc=(0, 0, 0), facing=R(180 + 12))
    O.arms_down(0.1)
    cam, tg = core.camera('cam', 70)
    base = {pb.name: pb.matrix_basis.copy() for pb in O.arm.pose.bones}
    hc, fwd, up, ec = O.head_frame(); side = fwd.cross(up).normalized()
    brows = next((o for o in O.meshes if 'brow' in o.name.lower()), None)
    # a gold curve under the face, drawn left to right, with two markers
    cu = bpy.data.curves.new('emo', 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY'); n = 90; sp.points.add(n - 1)
    for i, p in enumerate(sp.points):
        x = -0.36 + 0.72 * i / (n - 1); y = 0.03 * math.sin(i / (n - 1) * 5.2) + 0.025 * math.exp(-((i / (n - 1) - 0.72) / 0.08) ** 2)
        p.co = (x, 0, y, 1)
    cu.bevel_depth = 0.0028; cu.bevel_resolution = 2
    curve = core.link(bpy.data.objects.new('emo', cu)); cu.materials.append(flat('emom', '#D9B46F')); core.NOLINE.append(curve)
    def anim(f):
        t = (f - FR[10]) / 25.0
        for nme, m in base.items(): O.arm.pose.bones[nme].matrix_basis = m.copy()
        bpy.context.view_layer.update()
        relief = 1 - ease((t - 1.0) / 0.8)
        O.turn(O.B['head'], side, R(-4) * relief + R(7) * (1 - relief))
        O.turn(O.B['neck'], up, R(6) * (1 - relief))
        if brows: brows.delta_location = (0, 0, 0.004 * relief - 0.002 * (1 - relief))
        cu.bevel_factor_end = ease((t - 0.2) / 2.2)
    mk1 = text_plane('mk1', 'MK1', 0.17, (0, 0, 0), show='MK1S'); mk2 = text_plane('mk2', 'MK2', 0.17, (0, 0, 0), show='MK2S')
    def camf(f):
        t = (f - FR[10]) / 25.0; k = ease(t / 3.0)
        pos = ec + fwd * (0.95 - 0.08 * k) + side * 0.08 + Vector((0, 0, 0.0))
        look_cam(cam, tg, pos, ec + Vector((0, 0, -0.12)))
        # the curve and markers ride in front of the camera, lower part of the frame
        bpy.context.view_layer.update()
        cm = cam.matrix_world; d = (ec - pos).length * 0.55
        base_pt = cm @ Vector((-0.02, -0.085, -d * 0.62))
        curve.matrix_world = Matrix.Translation(base_pt) @ cm.to_3x3().to_4x4() @ Matrix.Rotation(R(90), 4, 'X') @ Matrix.Diagonal((0.55, 0.55, 0.55, 1))
        for mk, u, st, key in ((mk1, 0.30, 1.2, 'MK1S'), (mk2, 0.72, 1.8, 'MK2S')):
            mk.matrix_world = Matrix.Translation(cm @ Vector((-0.02 - 0.198 + 0.396 * u, -0.042, -d * 0.62))) @ cm.to_3x3().to_4x4() @ Matrix.Diagonal((0.075, 0.075 * 170 / 620, 1, 1))
            setval(key, eout((t - st) / 0.25))
    return anim, camf, True

def b11():
    void('#141B13')
    cam, tg = core.camera('cam', 36)
    rnd = random.Random(7)
    centres = [Vector((-1.6, 0.6, 0.9)), Vector((-0.2, 1.2, 0.3)), Vector((1.2, 0.4, 1.0)), Vector((0.4, 0.9, -0.4))]
    gm = flat('ptg', '#D9B46F'); im = flat('pti', '#F3F0E7')
    pts = []
    for i in range(140):
        c = centres[i % 4]
        end = c + Vector((rnd.gauss(0, 0.32), rnd.gauss(0, 0.2), rnd.gauss(0, 0.26)))
        start = Vector((rnd.uniform(-4, 4), rnd.uniform(-1, 2), rnd.uniform(-2.2, 2.6)))
        b = ball('pt%d' % i, 0.035, start, gm, seg=12); core.NOLINE.append(b)
        pts.append((b, start, end, i % 4 == 2))
    q = text_plane('q', 'Q', 2.4, (0.0, -0.6, 1.95), show='QS', wipe='QW')
    res = text_plane('res', 'RES', 2.4, (0.0, -0.8, 0.65), show='RS')
    tl = text_plane('tl', 'TL', 2.5, (0.0, -0.8, -0.05), show='TLS')
    bar = box('tlbar', (2.42, 0.01, 0.012), (0.0, -0.79, 0.03), '#5A6A55', bevel=0)
    head = box('playhead', (0.02, 0.012, 0.12), (-1.21, -0.81, 0.03), '#E6C892', bevel=0.003)
    def anim(f):
        t = (f - FR[11]) / 25.0
        for b, s, e, hot in pts:
            k = eout((t - rnd.random() * 0 - 0.0) / 1.2)
            b.location = s.lerp(e, k)
            if hot and t > 3.4:
                b.active_material = im; b.scale = (1.0 + 0.6 * ease((t - 3.4) / 0.3),) * 3
        setval('QS', ease((t - 0.9) / 0.3))
        words = [0.06, 0.18, 0.37, 0.52, 0.66, 1.02]  # wipe stops after each word of the query
        nw = max(0, min(5, int((t - 1.2) / 0.6) + 1)) if t >= 1.2 else 0
        setval('QW', words[nw])
        setval('RS', eout((t - 3.6) / 0.3)); setval('TLS', ease((t - 3.6) / 0.3))
        res.location.z = 0.65 - 0.15 * (1 - eout((t - 3.6) / 0.3))
        bar.hide_render = t < 3.6; head.hide_render = t < 3.6
        head.location.x = -1.21 + 2.42 * (41.2 / 48.0) * eout((t - 3.8) / 0.25)
        dim = 1 - 0.75 * ease((t - 3.4) / 0.4)
        for b, s, e, hot in pts:
            if not hot: b.scale = (max(0.4, dim),) * 3
    def camf(f):
        t = (f - FR[11]) / 25.0; k = ease(t / 5.4)
        look_cam(cam, tg, Vector((0.3, -6.8, 0.9)).lerp(Vector((0.1, -5.9, 0.8)), k), Vector((0.0, 0, 0.75)))
    return anim, camf, True

def b12():
    void('#1A231A')
    cam, tg = core.camera('cam', 36)
    slabs = []
    for i in range(12):
        z = 1.05 - i * 0.185
        bx = box('slab%d' % i, (1.54, 0.04, 0.16), (-0.75, 0.03, z), '#1E2A1D', bevel=0.01)
        tp = text_plane('y%d' % i, 'Y%02d' % (i + 1), 1.5, (-0.75, 0.0, z), show='YS%d' % i)
        slabs.append((bx, tp, z))
    line = box('gline', (1.56, 0.02, 0.012), (-0.75, -0.02, 0.05), core.flat('glm', '#D9B46F'), bevel=0)
    dia = [box('dia%d' % i, (0.09, 0.02, 0.09), (x - 0.75, -0.03, 0.05), core.flat('diam', '#D9B46F'), rot=(0, R(45), 0), bevel=0.0) for i, x in enumerate((-0.16, 0, 0.16))]
    for d in dia: core.NOLINE.append(d)
    core.NOLINE.append(line)
    def anim(f):
        t = (f - FR[12]) / 25.0
        press = ease((t - 1.8) / 0.5)
        for i, (bx, tp, z) in enumerate(slabs):
            k = eout((t - 0.15 * i) / 0.25)
            setval('YS%d' % i, k * (1 - press))
            zz = (z + 0.3 * (1 - k)) * (1 - press) + 0.05 * press
            bx.location.z = zz; tp.location.z = zz
            bx.scale.z = max(0.02, 1 - press); bx.hide_render = k <= 0.001 or press >= 0.98
        s = 1 - ease((t - 2.4) / 0.25)
        line.hide_render = press < 0.6; line.scale.x = max(0.01, s)
        for d in dia:
            d.hide_render = t < 2.4
            d.scale = (eout((t - 2.4) / 0.2),) * 3
    def camf(f):
        t = (f - FR[12]) / 25.0; k = ease(t / 2.7)
        look_cam(cam, tg, Vector((0.1, -4.8, 0.1)).lerp(Vector((0.0, -4.5, 0.05)), k), Vector((0.0, 0, 0.0)))
    return anim, camf, True

BEATS = [b0, b1, b2, b3, b4, b5, b6, b7, b8, b9, b10, b11, b12]

# ======================================================================== thumbnails (rendered first, used by B0, B1, B8, B9)
def thumbs(out, W=960, H=540):
    jobs = []
    def shot(name, build, pos, at, lens=40):
        core.reset(); build_out = build()
        cam, tg = core.camera('cam', lens); look_cam(cam, tg, pos, at)
        core.setup_render(W, H, 8)
        bpy.context.scene.render.filepath = os.path.join(out, name + '.png'); bpy.ops.render.render(write_still=True)
        print('THUMB', name, flush=True)
    shot('harbour', lambda: harbour(True), (-2.6, -6.0, 1.8), (0.4, 2.0, 1.1), 32)
    shot('two', lambda: harbour(True), (-1.3, -3.7, 1.45), (0.0, 0.3, 1.25), 42)
    def phone():
        P = harbour(False); L = chars.Char('layla', loc=(0, 0, 0), facing=R(180 + 20)); L.arms_down(0.1)
        f, up, left = L.basis(); sh = L.head_pos(L.B['ua_l'])
        L.reach('l', sh + f * 0.3 + Vector((0, 0, -0.25)) - left * 0.05, Vector((0, 0, -1)) + left); L.curl('l', 0.6, 0.4)
        hp = L.head_pos(L.B['ha_l'])
        box('phone', (0.075, 0.01, 0.15), hp + f * 0.08 + Vector((0, 0, 0.05)), '#1B1F1C', bevel=0.008)
        L.look(hp + f * 0.08, 0.7)
        return L
    shot('phone', phone, (0.9, -1.9, 1.5), (0, 0, 1.3), 45)
    shot('hall', lambda: hall(True), (1.5, -5.0, 3.4), (0.0, 5.5, 2.2), 30)
    shot('audience', lambda: hall(True), (0.4, 3.6, 2.2), (-0.6, -1.5, 1.2), 40)
    def street():
        core.C['LIGHT'] = Vector((-0.5, -0.6, 0.6)).normalized()
        core.sky_world('#3E5165', '#E6BE85')
        box('road', (60, 8, 0.1), (0, 4, -0.05), '#3A3D3A', bevel=0)
        box('walk', (60, 3, 0.2), (0, -0.5, 0.0), '#8C8274', bevel=0.01)
        box('walk2', (60, 3, 0.2), (0, 8.5, 0.0), '#8C8274', bevel=0.01)
        rnd = random.Random(3)
        for i in range(14):
            h = rnd.uniform(5, 12); x = -24 + i * 3.6
            box('bl%d' % i, (3.4, 4, h), (x, 12, h / 2), rnd.choice(['#C9B89B', '#B7A27F', '#8E7A62', '#A99C85']), bevel=0.03)
            for r in range(int(h / 1.4)):
                for c in range(2):
                    box('w%d_%d_%d' % (i, r, c), (0.7, 0.05, 0.8), (x - 0.8 + c * 1.6, 9.97, 1.2 + r * 1.4), core.flat('wm', '#F0D7A2' if rnd.random() < 0.5 else '#4A5560'), bevel=0)
        for i in range(5):
            x = -8 + i * 4.2
            box('car%d' % i, (2.0, 0.9, 0.55), (x, 2.2 + (i % 2) * 3.2, 0.42), rnd.choice(['#7A3B32', '#2E3D52', '#B8AE98', '#2B3A2A']), bevel=0.15)
            box('cart%d' % i, (1.1, 0.85, 0.4), (x - 0.1, 2.2 + (i % 2) * 3.2, 0.85), '#1B1F1C', bevel=0.12)
        for i in range(6):
            cyl('sl%d' % i, 0.05, 0.04, 4, (-10 + i * 5, 0.6, 2), '#232822'); ball('slg%d' % i, 0.18, (-10 + i * 5, 0.6, 4.05), core.flat('slm', '#F2D6A0'))
    shot('street', street, (-3, -5.5, 2.0), (4, 9, 2.2), 30)
