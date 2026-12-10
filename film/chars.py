# The four characters on one rig: the CC0 Universal Base Characters (Standard) by Quaternius, restyled to the
# toon look. Clothes are painted by bone region and loosened; Layla gets a headscarf and a long dress built here;
# the expert gets horn glasses. Posing is done in world space (aim each bone at a point), so it does not depend on
# the rig's local bone axes.
import bpy, bmesh, math, os, glob
from mathutils import Vector, Matrix, Quaternion
import core
from core import R, PAL, mat, toon, lin

KIT = None

CAST = {
    'layla':    dict(body='Female', hair='Hair_Buns', brows='Eyebrows_Female', skin='skin', top='#3F5A4A', legs='dress', shoe='shoe', scarf='scarf', hair_col='hair'),
    'omar':     dict(body='Male', hair='Hair_Buzzed', brows='Eyebrows_Regular', beard=True, skin='skin2', top='#2E3D52', legs='trousers', shoe='shoe', hair_col='hair'),
    'lecturer': dict(body='Male', hair='Hair_SimpleParted', brows='Eyebrows_Regular', beard=True, skin='skin3', top='jacket', legs='#2B2F33', shoe='shoe', hair_col='grey'),
    'expert':   dict(body='Male', hair='Hair_SimpleParted', brows='Eyebrows_Regular', skin='skin', top='sweater', legs='trousers', shoe='shoe', glasses=True, hair_col='hair'),
}

def find(pattern):
    fs = glob.glob(os.path.join(KIT, '**', pattern), recursive=True)
    return sorted(fs)[0] if fs else None

def bone(arm, *names):
    low = {b.name.lower(): b.name for b in arm.pose.bones}
    for n in names:
        if n.lower() in low: return arm.pose.bones[low[n.lower()]]
    raise KeyError(names)

def import_gltf(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]

# vertex group (bone) to clothing region
def region_of(g):
    g = g.lower()
    if any(k in g for k in ('head', 'neck')): return 'skin'
    if any(k in g for k in ('hand', 'thumb', 'index', 'middle', 'ring', 'pinky')): return 'skin'
    if any(k in g for k in ('foot', 'ball', 'toe')): return 'shoe'
    if any(k in g for k in ('thigh', 'calf', 'pelvis')): return 'legs'
    return 'top'

class Char:
    def __init__(self, key, loc=(0, 0, 0), facing=0.0, scale=1.0):
        self.key = key; cfg = CAST[key]; self.cfg = cfg
        objs = import_gltf(find('Superhero_%s_FullBody.gltf' % cfg['body']))
        drop = [o for o in objs if o.type == 'MESH' and o.name.startswith('Icosphere')]
        objs = [o for o in objs if o not in drop]
        for o in drop: bpy.data.objects.remove(o)
        self.arm = next(o for o in objs if o.type == 'ARMATURE'); self.arm.name = key
        self.meshes = [o for o in objs if o.type == 'MESH']
        self.body = max(self.meshes, key=lambda o: len(o.data.vertices))
        self.arm.location = loc; self.arm.rotation_euler = (0, 0, facing); self.arm.scale = (scale,) * 3
        self.facing = facing
        bpy.context.view_layer.update()
        self.B = dict(
            pelvis=bone(self.arm, 'pelvis'), sp1=bone(self.arm, 'spine_01'), sp2=bone(self.arm, 'spine_02'), sp3=bone(self.arm, 'spine_03'),
            neck=bone(self.arm, 'neck_01'), head=bone(self.arm, 'Head', 'head'),
            cl_l=bone(self.arm, 'clavicle_l'), ua_l=bone(self.arm, 'upperarm_l'), la_l=bone(self.arm, 'lowerarm_l'), ha_l=bone(self.arm, 'hand_l'),
            cl_r=bone(self.arm, 'clavicle_r'), ua_r=bone(self.arm, 'upperarm_r'), la_r=bone(self.arm, 'lowerarm_r'), ha_r=bone(self.arm, 'hand_r'),
            th_l=bone(self.arm, 'thigh_l'), ca_l=bone(self.arm, 'calf_l'), ft_l=bone(self.arm, 'foot_l'),
            th_r=bone(self.arm, 'thigh_r'), ca_r=bone(self.arm, 'calf_r'), ft_r=bone(self.arm, 'foot_r'))
        self.fingers = {s: [pb for pb in self.arm.pose.bones if pb.name.lower().endswith('_' + s) and any(k in pb.name.lower() for k in ('thumb', 'index', 'middle', 'ring', 'pinky'))] for s in ('l', 'r')}
        self._proportions()
        self.rest = {pb.name: pb.matrix.copy() for pb in self.arm.pose.bones}
        self._head_rest()
        self._dress()
        self._trims()
        self._add_hair()
        if cfg.get('scarf'): self._scarf()
        if cfg.get('glasses'): self._glasses()
        if cfg['legs'] == 'dress': self._skirt()

    def _proportions(self):
        """Slimmer than the kit's superhero build: girth down on the trunk and limbs (a bone's Y is its length),
        the hands, feet and head compensated, the head a touch larger for the toon look."""
        g = 0.84 if self.cfg['body'] == 'Male' else 0.9
        def sc(pb, x, z): pb.scale = (x, 1.0, z)
        B = self.B
        sc(B['sp2'], 0.92, 0.95); sc(B['sp3'], 0.9 if self.cfg['body'] == 'Male' else 0.95, 0.93)
        for s in ('l', 'r'):
            sc(B['ua_' + s], g, g); sc(B['la_' + s], 0.95, 0.95)
            sc(B['ha_' + s], 1 / (g * 0.95), 1 / (g * 0.95))
            sc(B['th_' + s], 0.9, 0.9); sc(B['ca_' + s], 0.95, 0.95); sc(B['ft_' + s], 1 / 0.855, 1 / 0.855)
        sp = B['sp3'].scale
        B['neck'].scale = (1 / (sp[0] * 0.92), 1.0, 1 / (sp[2] * 0.95))
        B['head'].scale = (1.07, 1.07, 1.07)
        bpy.context.view_layer.update()

    def _head_rest(self):
        """Eye centre, head centre, forward and up at rest, stored in the head bone's own space."""
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        eyes = next(o for o in self.meshes if 'eye' in o.name.lower() and 'brow' not in o.name.lower())
        ev = eyes.evaluated_get(dg); pts = [ev.matrix_world @ v.co for v in ev.data.vertices]
        ec = sum(pts, Vector()) / len(pts)
        # head centre: the middle of the body vertices bound mostly to the head
        hi = self.body.vertex_groups.find(self.B['head'].name)
        be = self.body.evaluated_get(dg)
        hv = [self.body.matrix_world @ self.body.data.vertices[i].co for i, v in enumerate(self.body.data.vertices) if any(g.group == hi and g.weight > 0.8 for g in v.groups)]
        lo_ = min(p.z for p in hv); hi_ = max(p.z for p in hv)
        cx = sum((p.x for p in hv)) / len(hv); cy = sum((p.y for p in hv)) / len(hv)
        hc = Vector((cx, cy, ec.z + 0.0))
        fwd = ec - hc; fwd.z = 0; fwd.normalize()
        self.F0 = fwd.copy()
        M = self.W(self.B['head']); Mi = M.inverted(); R3 = M.to_3x3().inverted()
        self._ec, self._hc = Mi @ ec, Mi @ hc
        self._fw, self._up = (R3 @ fwd), (R3 @ Vector((0, 0, 1)))
        self.head_height = (lo_, hi_)
        print('HEAD', self.key, 'eye z %.3f head z %.3f..%.3f fwd %s' % (ec.z, lo_, hi_, tuple(round(x, 2) for x in fwd)))

    # ---------- look ----------
    def _dress(self):
        cfg = self.cfg; me = self.body.data
        names = {i: g.name for i, g in enumerate(self.body.vertex_groups)}
        col = dict(skin=cfg['skin'], top=cfg['top'], legs=cfg['legs'] if cfg['legs'] != 'dress' else cfg['top'], shoe=cfg['shoe'])
        slots = {}
        me.materials.clear()
        for r, c in col.items():
            slots[r] = len(me.materials); me.materials.append(mat(c) if not c.startswith('#') else toon(c, c))
        vreg = []
        for v in me.vertices:
            best = max(v.groups, key=lambda g: g.weight, default=None)
            vreg.append(region_of(names[best.group]) if best else 'top')
        # neck skin stays only above the collar line for clothed tops
        for p in me.polygons:
            regs = [vreg[i] for i in p.vertices]
            r = max(set(regs), key=regs.count)
            p.material_index = slots[r]
        # loosen the clothes and smooth away the anatomy under them
        self._vreg = vreg
        cloth = [i for i, r in enumerate(vreg) if r in ('top', 'legs')]
        torso = [i for i, r in enumerate(vreg) if r == 'top' and any(k in names.get(g.group, '').lower() for g in me.vertices[i].groups if g.weight > 0.3 for k in ('spine', 'pelvis', 'clavicle'))]
        vg = self.body.vertex_groups.new(name='cloth'); vg2 = self.body.vertex_groups.new(name='torso')
        vg.add(cloth, 1.0, 'REPLACE'); vg2.add(torso, 1.0, 'REPLACE')
        sm = self.body.modifiers.new('smooth', 'SMOOTH'); sm.factor = 0.9 if cfg['body'] == 'Female' else 0.0; sm.iterations = 18; sm.vertex_group = 'torso'
        dp = self.body.modifiers.new('loose', 'DISPLACE'); dp.strength = 0.018 if cfg['body'] == 'Female' else 0.010; dp.mid_level = 0; dp.vertex_group = 'cloth'
        # the armature modifier must run after: move ours to the top of the stack
        self._move_to(dp, 0); self._move_to(sm, 0)   # order: smooth, displace, then the armature
        for o in self.meshes:
            if o is self.body: continue
            n = o.name.lower()
            if 'eye' in n and 'brow' not in n:
                img = None
                for s in o.material_slots:
                    if s.material and s.material.use_nodes:
                        t = next((nd for nd in s.material.node_tree.nodes if nd.type == 'TEX_IMAGE'), None)
                        if t: img = t.image
                o.data.materials.clear(); o.data.materials.append(toon('eyes_' + self.key, image=img, lo=0.95, hi=1.0) if img else mat('white'))
            elif 'brow' in n:
                o.data.materials.clear(); o.data.materials.append(mat(cfg['hair_col']))

    def _trims(self):
        """A rib collar and two cuffs laid over the jagged edges where the painted clothes meet the skin."""
        import numpy as np
        bpy.context.view_layer.update()
        me = self.body.data; dg = bpy.context.evaluated_depsgraph_get()
        ev = self.body.evaluated_get(dg).data; Mw = self.body.matrix_world
        fs = {}
        for p in me.polygons:
            fs.setdefault(p.material_index, set()).update(p.vertices)
        skin, top = fs.get(0, set()), fs.get(1, set())
        edge = [i for i in (skin & top)]
        if not edge: return
        P = {i: Mw @ ev.vertices[i].co for i in edge}
        anchors = {'neck': self.head_pos(self.B['neck']), 'l': self.head_pos(self.B['ha_l']), 'r': self.head_pos(self.B['ha_r'])}
        groups = {k: [] for k in anchors}
        for i, p in P.items():
            k = min(anchors, key=lambda a: (p - anchors[a]).length)
            if (p - anchors[k]).length < 0.16: groups[k].append(p)
        col = self.cfg['top']
        for k, pts in groups.items():
            if len(pts) < 8 or (k == 'neck' and self.cfg.get('scarf')): continue
            A = np.array([tuple(p) for p in pts]); c = A.mean(0); w, v = np.linalg.eigh(np.cov((A - c).T))
            n = Vector(v[:, 0]); c = Vector(c)
            rad = float(np.mean([((Vector(p) - c) - n * (Vector(p) - c).dot(n)).length for p in A])) + 0.004
            minor = 0.011 if k == 'neck' else 0.009
            bpy.ops.mesh.primitive_torus_add(major_radius=rad, minor_radius=minor, major_segments=48, minor_segments=10, location=c)
            t = bpy.context.active_object; t.name = 'trim_%s_%s' % (k, self.key)
            t.rotation_mode = 'QUATERNION'; t.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(n)
            t.data.materials.append(mat(col) if not col.startswith('#') else toon(col, col)); t.data.shade_smooth()
            bpy.context.view_layer.update(); mw = t.matrix_world.copy()
            t.parent = self.arm; t.parent_type = 'BONE'; t.parent_bone = (self.B['sp3'] if k == 'neck' else self.B['la_' + k]).name
            bpy.context.view_layer.update(); t.matrix_world = mw
            self.meshes.append(t)

    def _move_to(self, m, i):
        ob = self.body
        with bpy.context.temp_override(object=ob, active_object=ob):
            bpy.ops.object.modifier_move_to_index(modifier=m.name, index=i)

    def _add_hair(self):
        cfg = self.cfg
        parts = [cfg['hair']] + (['Hair_Beard'] if cfg.get('beard') else [])
        for p in parts:
            f = find(os.path.join('Rigged to Head Bone', '*', p + '.gltf'))
            if not f: print('MISSING hair', p); continue
            objs = import_gltf(f)
            harm = next((o for o in objs if o.type == 'ARMATURE'), None)
            for o in objs:
                if o.type != 'MESH': continue
                o.data.materials.clear(); o.data.materials.append(mat(cfg['hair_col']))
                if cfg.get('scarf') and p == cfg['hair']: o.hide_render = True  # under the scarf
                for md in o.modifiers:
                    if md.type == 'ARMATURE': md.object = self.arm
                o.parent = self.arm; o.matrix_parent_inverse = Matrix.Identity(4)
                self.meshes.append(o)
            if harm: bpy.data.objects.remove(harm)
        bpy.context.view_layer.update()

    def head_frame(self):
        """World head centre (eye height), forward, up and eye centre, following the head bone."""
        bpy.context.view_layer.update()
        M = self.W(self.B['head']); R3 = M.to_3x3()
        fw = (R3 @ self._fw).normalized(); up = (R3 @ self._up).normalized()
        return M @ self._hc, fw, up, M @ self._ec

    def _scarf(self):
        """Headscarf: a shell around the head and neck from the body's own vertices, open at the face, draped to the shoulders."""
        bpy.context.view_layer.update()
        me = self.body.data; names = {i: g.name.lower() for i, g in enumerate(self.body.vertex_groups)}
        hc, fwd, up, ec = self.head_frame()
        Mi = self.body.matrix_world
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
        dl = bm.verts.layers.deform.verify()
        keep = set()
        for v in bm.verts:
            ws = {names[g]: w for g, w in v[dl].items()}
            hw = sum(w for n, w in ws.items() if 'head' in n or 'neck' in n)
            sw = sum(w for n, w in ws.items() if 'spine_03' in n or 'clavicle' in n)
            p = Mi @ v.co; d = p - hc
            if hw > 0.3 or (sw > 0.4 and (p - hc).dot(up) > -0.32):
                # leave the face open: in front of the head, between chin and brow, within 62 degrees of forward
                h = d - up * d.dot(up); ang = math.degrees(h.angle(fwd)) if h.length > 1e-4 else 180
                z = d.dot(up)
                if ang < 58 and -0.115 < z < 0.055 and hw > 0.3: continue
                keep.add(v.index)
        dels = [v for v in bm.verts if v.index not in keep]
        bmesh.ops.delete(bm, geom=dels, context='VERTS')
        for v in bm.verts: v.co = v.co + v.normal * 0.02
        sme = bpy.data.meshes.new('scarf_' + self.key); bm.to_mesh(sme); bm.free()
        ob = core.link(bpy.data.objects.new('scarf_' + self.key, sme)); ob.matrix_world = self.body.matrix_world.copy()
        sme.materials.clear(); sme.materials.append(mat(self.cfg['scarf'])); sme.shade_smooth()
        for g in self.body.vertex_groups: ob.vertex_groups.new(name=g.name)
        ob.parent = self.arm; ob.matrix_parent_inverse = self.arm.matrix_world.inverted()
        am = ob.modifiers.new('arm', 'ARMATURE'); am.object = self.arm
        so = ob.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.006   # no smoothing: it shrank the cap into the head
        self.meshes.append(ob)

    def _skirt(self):
        """A long loose dress from the waist to the ankles, a surface of revolution around the legs, on the pelvis bone."""
        bpy.context.view_layer.update()
        pel = (self.arm.matrix_world @ self.B['pelvis'].matrix).to_translation()
        foot = (self.arm.matrix_world @ self.B['ft_l'].matrix).to_translation()
        top = pel.z + 0.12; bot = foot.z + 0.03
        bm = bmesh.new(); rings = []; N = 40; K = 14
        for k in range(K + 1):
            t = k / K; z = top + (bot - top) * t
            rx = 0.17 + 0.10 * t ** 0.8; ry = 0.13 + 0.09 * t ** 0.8
            ring = [bm.verts.new((pel.x + rx * math.cos(2 * math.pi * i / N), pel.y + ry * math.sin(2 * math.pi * i / N), z)) for i in range(N)]
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            for i in range(N): bm.faces.new((a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]))
        me = bpy.data.meshes.new('skirt'); bm.to_mesh(me); bm.free()
        ob = core.link(bpy.data.objects.new('skirt_' + self.key, me)); me.shade_smooth()
        me.materials.append(toon(self.cfg['top'], self.cfg['top']))
        so = ob.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.008
        ob.parent = self.arm; ob.parent_type = 'BONE'; ob.parent_bone = self.B['pelvis'].name
        ob.matrix_world = Matrix.Identity(4)
        self.skirt = ob; self.meshes.append(ob)

    def _glasses(self):
        """Matte horn frames whose temples reach the ears, on the head bone."""
        bpy.context.view_layer.update()
        hc, fwd, up, ec = self.head_frame()
        side = fwd.cross(up).normalized()
        eyes = next(o for o in self.meshes if 'eye' in o.name.lower() and 'brow' not in o.name.lower())
        dg = bpy.context.evaluated_depsgraph_get(); ev = eyes.evaluated_get(dg)
        pts = [ev.matrix_world @ v.co for v in ev.data.vertices]
        L = [p for p in pts if (p - ec).dot(side) > 0]; Rr = [p for p in pts if (p - ec).dot(side) <= 0]
        cl = sum(L, Vector()) / len(L); crr = sum(Rr, Vector()) / len(Rr)
        parts = []
        rr = 0.021
        for c, s in ((cl, 1), (crr, -1)):
            p = c + fwd * 0.022
            q = Vector((0, 0, 1)).rotation_difference(fwd)
            bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=0.0028, major_segments=40, minor_segments=8, location=p)
            g = bpy.context.active_object; g.rotation_mode = 'QUATERNION'; g.rotation_quaternion = q
            g.scale = (1.15, 0.9, 1) ; g.data.materials.append(mat('frame')); g.data.shade_smooth(); parts.append(g)
            ear = hc + side * s * 0.078 - fwd * 0.01 + up * 0.0
            parts.append(core.tube('temple%d' % s, [tuple(p + side * s * rr * 1.1), tuple(p + side * s * (rr * 1.1 + 0.01) - fwd * 0.03), tuple(ear)], 0.0026, 'frame'))
        mid = (cl + crr) / 2 + fwd * 0.024 + up * 0.004
        parts.append(core.tube('bridge', [tuple(cl + fwd * 0.022 - side * rr * 1.05), tuple(mid), tuple(crr + fwd * 0.022 + side * rr * 1.05)], 0.0026, 'frame'))
        hb = self.B['head']
        for o in parts:
            mw = o.matrix_world.copy()
            o.parent = self.arm; o.parent_type = 'BONE'; o.parent_bone = hb.name
            bpy.context.view_layer.update(); o.matrix_world = mw
        self.glasses = parts

    # ---------- pose ----------
    def reset_pose(self):
        for pb in self.arm.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)
        bpy.context.view_layer.update()

    def W(self, pb):  # world matrix of a pose bone
        return self.arm.matrix_world @ pb.matrix

    def head_pos(self, pb): return self.W(pb).to_translation()
    def tail_pos(self, pb): return self.arm.matrix_world @ pb.tail

    def aim(self, pb, target_world, roll=0.0):
        """Rotate pb so that its tail points at target_world (world space), keeping its twist as far as possible."""
        bpy.context.view_layer.update()
        Mw = self.W(pb); h = Mw.to_translation()
        cur = (self.arm.matrix_world @ pb.tail - h).normalized()
        want = (Vector(target_world) - h).normalized()
        q = cur.rotation_difference(want)
        if roll: q = Quaternion(want, roll) @ q
        Mnew = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ Mw
        pb.matrix = self.arm.matrix_world.inverted() @ Mnew
        bpy.context.view_layer.update()

    def turn(self, pb, axis_world, ang):
        bpy.context.view_layer.update()
        Mw = self.W(pb); h = Mw.to_translation()
        Mnew = Matrix.Translation(h) @ Matrix.Rotation(ang, 4, Vector(axis_world)) @ Matrix.Translation(-h) @ Mw
        pb.matrix = self.arm.matrix_world.inverted() @ Mnew
        bpy.context.view_layer.update()

    def fwd(self):  # character forward in world
        hc, fwd, up, ec = self.head_frame(); return fwd

    def basis(self):
        """forward, up, and the character's own LEFT, in world space (from the eyes at rest)."""
        f = self.F0; up = Vector((0, 0, 1))
        return f, up, up.cross(f).normalized()

    def reach(self, side, wrist, pole_dir):
        """Two-bone solve: upper arm and forearm so the wrist sits at 'wrist' (world)."""
        ua, la = self.B['ua_' + side], self.B['la_' + side]
        bpy.context.view_layer.update()
        s = self.head_pos(ua); lu = (self.tail_pos(ua) - s).length; lf = (self.tail_pos(la) - self.head_pos(la)).length
        d = Vector(wrist) - s; D = min(d.length, lu + lf - 1e-4); dn = d.normalized()
        a = (lu * lu - lf * lf + D * D) / (2 * D); hh = math.sqrt(max(lu * lu - a * a, 0))
        pole = Vector(pole_dir); pp = (pole - dn * dn.dot(pole)).normalized()
        elbow = s + dn * a + pp * hh
        self.aim(ua, elbow); self.aim(la, s + dn * D)

    def curl(self, side, amount=0.6, thumb=0.3):
        """Curl the fingers toward the palm (amount 0 open, 1 fist)."""
        bpy.context.view_layer.update()
        ha = self.B['ha_' + side]
        fl = [pb for pb in self.fingers[side]]
        idx = next((pb for pb in fl if 'index_01' in pb.name.lower()), None)
        pk = next((pb for pb in fl if 'pinky_01' in pb.name.lower()), None)
        if not idx or not pk: return
        across = (self.head_pos(idx) - self.head_pos(pk)).normalized()
        for pb in sorted(fl, key=lambda b: b.name):
            n = pb.name.lower()
            k = thumb if 'thumb' in n else amount
            ang = R(55) * k if '_01' in n else R(70) * k
            axis = across if side == 'r' else -across
            if 'thumb' in n:
                axis = (self.tail_pos(ha) - self.head_pos(ha)).normalized()
                ang = R(25) * k * (1 if side == 'l' else -1)
            self.turn(pb, axis, ang)

    def arms_down(self, spread=0.12):
        f, up, side = self.basis()
        for s, sg in (('l', 1), ('r', -1)):
            ua = self.B['ua_' + s]; sh = self.head_pos(ua)
            out = (self.head_pos(ua) - self.head_pos(self.B['neck'])); out.z = 0; out.normalize()
            self.reach(s, sh + Vector((0, 0, -0.55)) + out * spread + f * 0.06, -f * 0.3 + out)
            self.curl(s, 0.35, 0.2)

    def sit(self, seat_z=0.48):
        """Thighs forward, shins down, then the whole figure lowered so the hips rest on a seat at seat_z."""
        f, up, side = self.basis()
        for s in ('l', 'r'):
            th, ca = self.B['th_' + s], self.B['ca_' + s]
            hip = self.head_pos(th); lt = (self.tail_pos(th) - hip).length
            knee = hip + f * lt + Vector((0, 0, -0.03)) + side * (0.04 if s == 'l' else -0.04)
            self.aim(th, knee)
            lc = (self.tail_pos(ca) - self.head_pos(ca)).length
            self.aim(ca, self.head_pos(ca) + Vector((0, 0, -lc)) + f * 0.06)
            ft = self.B['ft_' + s]; self.aim(ft, self.head_pos(ft) + f * 0.15 + Vector((0, 0, -0.03)))
        bpy.context.view_layer.update()
        hz = self.head_pos(self.B['pelvis']).z
        self.arm.location.z -= hz - (seat_z + 0.09)
        bpy.context.view_layer.update()

    def look(self, target_world, amount=1.0):
        hb = self.B['head']; nk = self.B['neck']
        hc, fwd, up, ec = self.head_frame()
        want = (Vector(target_world) - ec).normalized()
        q = fwd.rotation_difference(want)
        ax, ang = q.to_axis_angle()
        self.turn(nk, ax, ang * 0.4 * amount); self.turn(hb, ax, ang * 0.6 * amount)

    def lean(self, ang):
        f, up, side = self.basis()   # positive ang leans forward
        self.turn(self.B['sp2'], side, ang * 0.5); self.turn(self.B['sp3'], side, ang * 0.5)

    def hide(self, flag=True):
        for o in self.meshes: o.hide_render = flag

def clone(src, loc, facing, top=None):
    """A cheap copy of a posed character (shares mesh and armature data, own pose and object), optional top colour."""
    arm = src.arm.copy(); core.link(arm)
    arm.location = loc; arm.rotation_euler = (0, 0, facing)
    for pb in src.arm.pose.bones: arm.pose.bones[pb.name].matrix_basis = pb.matrix_basis.copy()
    obs = [arm]
    for o in src.meshes:
        if o.hide_render: continue
        c = o.copy(); core.link(c); c.parent = arm
        if o.parent_type == 'BONE': c.parent_type = 'BONE'; c.parent_bone = o.parent_bone
        for md in c.modifiers:
            if md.type == 'ARMATURE': md.object = arm
        if top and o is src.body:
            i = 1  # slot order from _dress: skin, top, legs, shoe
            c.material_slots[i].link = 'OBJECT'; c.material_slots[i].material = toon(top, top)
        obs.append(c)
    return obs
