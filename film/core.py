# Shared toolkit for the film: palette, toon materials, text planes with letter masks, geometry helpers,
# render settings, and the two render passes (beauty, and the letter-mask pair for the covered-letters check).
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

R = math.radians
FPS = 25
C = dict(TEX=None, THUMBS=None, MASK=False, DIM=1.0, LIGHT=Vector((0.55, -0.6, 0.75)).normalized(), SKINLIGHT=Vector((-0.6, -0.65, 0.45)).normalized())
TEXT = []     # (object, material) of every text plane
NOLINE = []   # objects kept out of the ink lines
VALS = {}     # named value nodes, set per frame: VALS[name] = [node, ...]

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)

PAL = dict(green='#354131', gold='#B0925E', ivory='#F3F0E7', skin='#C8946E', skin2='#A9744F', skin3='#D9A981',
           hair='#2B211B', grey='#8E8A82', sweater='#ECE4D1', trousers='#262E24', shoe='#1C1D1A', floor='#5A4234',
           desk='#6E4A3A', chair='#2C3628', monitor='#191D18', leaf='#55703F', white='#F7F3EA', ink='#1F271D',
           frame='#3A2C22', iris='#2A1E17', wall='#3A4636', sea='#2E4A5C', sky='#C9A77A', stone='#8C8274',
           scarf='#6B3A3A', dress='#2F3B4A', jacket='#3B4A3A', shirt='#DCD3BF', navy='#25303D', rug='#D8C7A3',
           seat='#7A3B32', wood2='#4E3A2E', lamp='#E8D2A0', dark='#151A14', lip='#8A4A3C')

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    TEXT.clear(); NOLINE.clear(); VALS.clear()
    sc = bpy.context.scene; sc.render.fps = FPS
    return sc

def scene():
    return bpy.context.scene

def link(ob):
    scene().collection.objects.link(ob); return ob

def val(name, v=0.0):
    nt = bpy.data.node_groups.get('VAL_' + name)
    return nt

def setval(name, v):
    for n in VALS.get(name, []): n.outputs[0].default_value = v

def _valnode(N, name, v=0.0):
    n = N.new('ShaderNodeValue'); n.name = name; n.outputs[0].default_value = v
    VALS.setdefault(name, []).append(n); return n

def sock(socks, name, typ):
    return next(x for x in socks if x.name == name and x.type == typ)

# ---------------- toon (style B): flat emission ramp on the normal against a fixed light vector ----------------
MATS = {}
def toon(name, hexcol=None, image=None, light=None, step=0.45, lo=0.62, hi=1.1, rgb=None):
    key = (name, hexcol, image, step, lo, tuple(light) if light else None, C['DIM'], tuple(rgb) if rgb else None)
    if key in MATS: return MATS[key]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    light = light or C['LIGHT']
    geo = N.new('ShaderNodeNewGeometry'); dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = light
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1; mr.inputs['From Max'].default_value = 1
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0.0; cr.elements[0].color = (lo, lo, lo, 1)
    cr.elements[1].position = step; cr.elements[1].color = (1, 1, 1, 1)
    e = cr.elements.new(0.92); e.color = (hi, hi, hi, 1)
    L.new(geo.outputs['Normal'], dot.inputs[0]); L.new(dot.outputs['Value'], mr.inputs['Value'])
    L.new(mr.outputs['Result'], ramp.inputs['Fac'])
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    sock(mul.inputs, 'Factor', 'VALUE').default_value = 1.0
    L.new(ramp.outputs['Color'], sock(mul.inputs, 'A', 'RGBA'))
    if image:
        t = N.new('ShaderNodeTexImage'); t.image = image
        L.new(t.outputs['Color'], sock(mul.inputs, 'B', 'RGBA'))
    else:
        c = rgb or lin(hexcol or '#888888'); d = C['DIM']
        sock(mul.inputs, 'B', 'RGBA').default_value = (c[0] * d, c[1] * d, c[2] * d, 1)
    em = N.new('ShaderNodeEmission'); out = N.new('ShaderNodeOutputMaterial')
    L.new(sock(mul.outputs, 'Result', 'RGBA'), em.inputs['Color']); L.new(em.outputs['Emission'], out.inputs['Surface'])
    MATS[key] = m
    return m

def mat(kind, **kw):
    if kind == 'skin' or kind.startswith('skin'):
        return toon(kind, PAL[kind], light=C['SKINLIGHT'], step=0.3, **kw)
    return toon(kind, PAL.get(kind, kind if kind.startswith('#') else '#888888'), **kw)

def flat(name, hexcol, strength=1.0, alpha_val=None):
    """Unlit flat colour (screens, glows, gold lines). alpha_val: name of a value node for alpha."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = lin(hexcol); em.inputs['Strength'].default_value = strength
    out = N.new('ShaderNodeOutputMaterial')
    if alpha_val:
        v = _valnode(N, alpha_val, 0.0)
        tr = N.new('ShaderNodeBsdfTransparent'); ms = N.new('ShaderNodeMixShader')
        L.new(v.outputs[0], ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
        L.new(ms.outputs[0], out.inputs['Surface'])
    else:
        L.new(em.outputs[0], out.inputs['Surface'])
    return m

def image(path):
    i = bpy.data.images.load(path, check_existing=True); i.alpha_mode = 'STRAIGHT'; return i

def tex_path(name):
    return os.path.join(C['TEX'], name + '.png')

# ---------------- text planes ----------------
def text_mat(name, texname, show=None, wipe=None, wipe_dir=1, axis='X'):
    """Emission of a text texture. 'show' (value node) multiplies alpha; 'wipe' reveals along u
    (wipe_dir 1: left to right, -1: right to left). In mask mode the colour and alpha switch to NAME_m.png."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    a = N.new('ShaderNodeTexImage'); a.image = image(tex_path(texname)); a.interpolation = 'Cubic'
    k = N.new('ShaderNodeTexImage'); k.image = image(tex_path(texname + '_m')); k.interpolation = 'Closest'
    msw = _valnode(N, 'MASKSW', 1.0 if C['MASK'] else 0.0)
    mc = N.new('ShaderNodeMix'); mc.data_type = 'RGBA'
    L.new(msw.outputs[0], sock(mc.inputs, 'Factor', 'VALUE')); L.new(a.outputs['Color'], sock(mc.inputs, 'A', 'RGBA')); L.new(k.outputs['Color'], sock(mc.inputs, 'B', 'RGBA'))
    ma = N.new('ShaderNodeMix'); ma.data_type = 'FLOAT'
    L.new(msw.outputs[0], sock(ma.inputs, 'Factor', 'VALUE')); L.new(a.outputs['Alpha'], sock(ma.inputs, 'A', 'VALUE')); L.new(k.outputs['Alpha'], sock(ma.inputs, 'B', 'VALUE'))
    alpha = sock(ma.outputs, 'Result', 'VALUE')
    if show:
        v = _valnode(N, show, 0.0); mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'
        L.new(alpha, mm.inputs[0]); L.new(v.outputs[0], mm.inputs[1]); alpha = mm.outputs[0]
    if wipe:
        tc = N.new('ShaderNodeTexCoord'); sx = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['UV'], sx.inputs[0])
        v = _valnode(N, wipe, 0.0)
        u = sx.outputs[axis]
        if wipe_dir < 0:
            inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
            L.new(u, inv.inputs[1]); u = inv.outputs[0]
        d = N.new('ShaderNodeMath'); d.operation = 'SUBTRACT'; L.new(v.outputs[0], d.inputs[0]); L.new(u, d.inputs[1])
        g = N.new('ShaderNodeMath'); g.operation = 'MULTIPLY'; g.inputs[1].default_value = 40.0; g.use_clamp = True
        L.new(d.outputs[0], g.inputs[0])
        mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; L.new(alpha, mm.inputs[0]); L.new(g.outputs[0], mm.inputs[1]); alpha = mm.outputs[0]
    em = N.new('ShaderNodeEmission'); L.new(sock(mc.outputs, 'Result', 'RGBA'), em.inputs['Color'])
    tr = N.new('ShaderNodeBsdfTransparent'); ms = N.new('ShaderNodeMixShader')
    L.new(alpha, ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
    out = N.new('ShaderNodeOutputMaterial'); L.new(ms.outputs[0], out.inputs['Surface'])
    m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    return m

def text_plane(name, texname, width, loc=(0, 0, 0), rot=(R(90), 0, 0), show=None, wipe=None, wipe_dir=1, parent=None, axis='X'):
    img = image(tex_path(texname)); w, h = img.size
    bpy.ops.mesh.primitive_plane_add(size=1)
    ob = bpy.context.active_object; ob.name = name
    ob.scale = (width, width * h / w, 1); ob.location = loc; ob.rotation_euler = rot
    m = text_mat(name, texname, show, wipe, wipe_dir, axis); ob.data.materials.append(m)
    if parent: ob.parent = parent
    TEXT.append(ob); NOLINE.append(ob)
    return ob

def image_plane(name, path, width, loc=(0, 0, 0), rot=(R(90), 0, 0), show=None, strength=1.0):
    img = image(path); w, h = img.size
    bpy.ops.mesh.primitive_plane_add(size=1)
    ob = bpy.context.active_object; ob.name = name
    ob.scale = (width, width * h / w, 1); ob.location = loc; ob.rotation_euler = rot
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    t = N.new('ShaderNodeTexImage'); t.image = img
    em = N.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = strength; L.new(t.outputs['Color'], em.inputs['Color'])
    out = N.new('ShaderNodeOutputMaterial')
    if show:
        v = _valnode(N, show, 0.0); tr = N.new('ShaderNodeBsdfTransparent'); ms = N.new('ShaderNodeMixShader')
        L.new(v.outputs[0], ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], out.inputs['Surface'])
    else:
        L.new(em.outputs[0], out.inputs['Surface'])
    ob.data.materials.append(m); NOLINE.append(ob)
    return ob

# ---------------- geometry ----------------
def obj_from_bm(name, bm, m, smooth=True, sub=0, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = link(bpy.data.objects.new(name, me))
    ob.location = loc; ob.rotation_euler = rot; ob.scale = scale
    if smooth: me.shade_smooth()
    me.materials.append(m if not isinstance(m, str) else mat(m))
    if sub:
        md = ob.modifiers.new('sub', 'SUBSURF'); md.levels = sub; md.render_levels = sub
    return ob

def box(name, size, loc, m, rot=(0, 0, 0), bevel=0.012):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=min(bevel, min(size) * 0.45), segments=3, affect='EDGES', profile=0.5)
    ob = obj_from_bm(name, bm, m, smooth=True, loc=loc, rot=rot)
    try: ob.data.set_sharp_from_angle(angle=R(40))
    except Exception: pass
    return ob

def ball(name, r, loc, m, scale=(1, 1, 1), rot=(0, 0, 0), seg=32):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    return obj_from_bm(name, bm, m, smooth=True, loc=loc, rot=rot, scale=scale)

def cyl(name, r1, r2, depth, loc, m, rot=(0, 0, 0), seg=40, caps=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=depth)
    ob = obj_from_bm(name, bm, m, smooth=True, loc=loc, rot=rot)
    try: ob.data.set_sharp_from_angle(angle=R(50))
    except Exception: pass
    return ob

def tube(name, pts, r, m, radii=None, res=12):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for i, (bp, p) in enumerate(zip(sp.bezier_points, pts)):
        bp.co = Vector(p); bp.handle_left_type = bp.handle_right_type = 'AUTO'
        bp.radius = radii[i] if radii else 1.0
    cu.bevel_depth = r; cu.use_fill_caps = True; cu.bevel_resolution = 4; cu.resolution_u = res
    sp.use_smooth = True
    ob = link(bpy.data.objects.new(name, cu))
    cu.materials.append(m if not isinstance(m, str) else mat(m))
    return ob

def torus(name, R1, r, loc, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R1, minor_radius=r, major_segments=64, minor_segments=10, location=loc, rotation=rot)
    ob = bpy.context.active_object; ob.name = name; ob.data.materials.append(m if not isinstance(m, str) else mat(m)); ob.data.shade_smooth()
    return ob

def empty(name, loc=(0, 0, 0)):
    e = link(bpy.data.objects.new(name, None)); e.location = loc; return e

def brackets(name, w, h, size, thick, loc, rot, m='gold', parent=None):
    """Four gold corner brackets around a w x h rectangle (in the plane's local XY)."""
    obs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for horiz in (True, False):
                sz = (size, thick, thick) if horiz else (thick, size, thick)
                px = sx * (w / 2 - (size / 2 if horiz else 0)) ; py = sy * (h / 2 - (0 if horiz else size / 2))
                b = box('%s_%d%d%d' % (name, sx, sy, horiz), sz, (px, py, 0), m, bevel=0.0)
                obs.append(b)
    root = empty(name, loc); root.rotation_euler = rot
    for b in obs: b.parent = root; NOLINE.append(b)
    if parent: root.parent = parent
    return root

# ---------------- motion helpers ----------------
def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def eout(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3
def ein(t): t = max(0.0, min(1.0, t)); return t ** 3
def back(t, s=1.4):
    t = max(0.0, min(1.0, t)) - 1; return 1 + (s + 1) * t ** 3 + s * t ** 2
def track(keys, f, fn=ease):
    if f <= keys[0][0]: return keys[0][1]
    for (fa, va), (fb, vb) in zip(keys, keys[1:]):
        if f <= fb:
            k = fn((f - fa) / (fb - fa)) if fb > fa else 1.0
            if isinstance(va, Vector): return va.lerp(vb, k)
            if isinstance(va, tuple): return tuple(a + (b - a) * k for a, b in zip(va, vb))
            return va + (vb - va) * k
    return keys[-1][1]
def sec(t): return int(round(t * FPS))

# ---------------- camera ----------------
def camera(name='cam', lens=35):
    cam = bpy.data.cameras.new(name); co = link(bpy.data.objects.new(name, cam))
    tg = empty(name + '_t')
    c = co.constraints.new('TRACK_TO'); c.target = tg; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    cam.lens = lens; cam.clip_start = 0.02; cam.clip_end = 200
    scene().camera = co
    return co, tg

# ---------------- world and render ----------------
def world(hexcol, strength=1.0):
    w = bpy.data.worlds.new('w'); scene().world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = lin(hexcol); bg.inputs['Strength'].default_value = strength
    return bg

def sky_world(top, bottom):
    w = bpy.data.worlds.new('sky'); scene().world = w; w.use_nodes = True; nt = w.node_tree; N = nt.nodes; L = nt.links
    bg = N['Background']; tc = N.new('ShaderNodeTexCoord'); sx = N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Generated'], sx.inputs[0])
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    cr.elements[0].position = 0.45; cr.elements[0].color = lin(bottom); cr.elements[1].position = 0.75; cr.elements[1].color = lin(top)
    L.new(sx.outputs['Z'], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], bg.inputs['Color'])
    return bg

def setup_render(W=1920, H=1080, samples=8):
    sc = scene()
    sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'
    cy.samples = samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03
    cy.use_denoising = False; cy.max_bounces = 2; cy.transparent_max_bounces = 16
    cy.seed = 7; cy.use_animated_seed = False
    sc.render.use_persistent_data = True
    sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
    sc.view_settings.view_transform = 'Standard'
    sc.render.use_freestyle = True; sc.render.line_thickness_mode = 'ABSOLUTE'
    vl = bpy.context.view_layer; vl.use_freestyle = True
    fs = vl.freestyle_settings
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new('lines')
    ls.select_by_visibility = True; ls.select_silhouette = True; ls.select_border = True; ls.select_crease = False
    noline = bpy.data.collections.new('noline'); sc.collection.children.link(noline)
    for o in NOLINE:
        if o.name in sc.collection.objects: sc.collection.objects.unlink(o)
        if o.name not in noline.objects: noline.objects.link(o)
    ls.select_by_collection = True; ls.collection = noline; ls.collection_negation = 'EXCLUSIVE'
    sty = ls.linestyle or bpy.data.linestyles.new('ink'); ls.linestyle = sty
    sty.color = lin(PAL['ink'])[:3]; sty.thickness = 2.2 * W / 1600

# ---------------- the covered-letters check: letter-mask pair ----------------
BLACK = None
def mask_pass(path_a, path_b):
    """A: every object black, text planes show white letters on their own opaque areas (black).
    B: the same with every non-text object hidden. Letters in B that are not in A are covered."""
    global BLACK
    sc = scene()
    if BLACK is None: BLACK = flat('BLACK', '#000000')
    textset = set(o.name for o in TEXT)
    saved, hidden = {}, []
    for o in sc.objects:
        if o.type in ('MESH', 'CURVE') and o.name not in textset:
            saved[o.name] = [s.material for s in o.material_slots]
            for s in o.material_slots: s.material = BLACK
    setval('MASKSW', 1.0)
    st = (sc.cycles.samples, sc.render.use_freestyle, sc.cycles.filter_width if hasattr(sc.cycles, 'filter_width') else None, sc.world)
    sc.cycles.samples = 1; sc.render.use_freestyle = False
    try: sc.cycles.filter_width = 0.01
    except Exception: pass
    wb = bpy.data.worlds.get('maskworld') or bpy.data.worlds.new('maskworld'); wb.use_nodes = True
    wb.node_tree.nodes['Background'].inputs['Color'].default_value = (0, 0, 0, 1); sc.world = wb
    sc.render.filepath = path_a; bpy.ops.render.render(write_still=True)
    for o in sc.objects:
        if o.name in saved and not o.hide_render:
            o.hide_render = True; hidden.append(o)
    sc.render.filepath = path_b; bpy.ops.render.render(write_still=True)
    for o in hidden: o.hide_render = False
    for n, ms in saved.items():
        o = sc.objects[n]
        for s, m in zip(o.material_slots, ms): s.material = m
    setval('MASKSW', 0.0)
    sc.cycles.samples, sc.render.use_freestyle = st[0], st[1]
    if st[2] is not None: sc.cycles.filter_width = st[2]
    sc.world = st[3]
