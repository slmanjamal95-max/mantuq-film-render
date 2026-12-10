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
        self.rest = {pb.name: pb.matrix.copy() for pb in self.arm.pose.bones}
        bpy.context.view_layer.update()
        hc, fwd, up, ec = self.head_frame(); fwd.z = 0; self.F0 = fwd.normalized()
        self._dress()
        self._add_hair()
        if cfg.get('scarf'): self._scarf()
        if cfg.get('glasses'): self._glasses()
        if cfg['legs'] == 'dress': self._skirt()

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
        cloth = [i for i, r in enumerate(vreg) if r in ('top', 'legs')]
        torso = [i for i, r in enumerate(vreg) if r == 'top' and any(k in names.get(g.group, '').lower() for g in me.vertices[i].groups if g.weight > 0.3 for k in ('spine', 'pelvis', 'clavicle'))]
        vg = self.body.vertex_groups.new(name='cloth'); vg2 = self.body.vertex_groups.new(name='torso')
        vg.add(cloth, 1.0, 'REPLACE'); vg2.add(torso, 1.0, 'REPLACE')
        sm = self.body.modifiers.new('smooth', 'SMOOTH'); sm.factor = 0.9; sm.iterations = 18 if cfg['body'] == 'Female' else 10; sm.vertex_group = 'torso'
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
        """World centre of the head, its forward and up vectors (rest pose of the current pose)."""
        hb = self.B['head']; M = self.arm.matrix_world @ hb.matrix
        eyes = next((o for o in self.meshes if 'eye' in o.name.lower() and 'brow' not in o.name.lower()), None)
        dg = bpy.context.evaluated_depsgraph_get()
        if eyes:
            ev = eyes.evaluated_get(dg); pts = [ev.matrix_world @ v.co for v in ev.data.vertices]
            ec = sum(pts, Vector()) / len(pts)
        else:
            ec = M.to_translation() + Vector((0, -0.1, 0.08))
        hc = M.to_translation() + (M.to_3x3() @ Vector((0, 0.09, 0)))  # head bone points up its y axis
        up = (M.to_3x3() @ Vector((0, 1, 0))).normalized()
        fwd = (ec - hc); fwd = (fwd - up * fwd.dot(up)).normalized()
        return hc, fwd, up, ec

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
                if ang < 62 and -0.085 < z < 0.07 and hw > 0.3: continue
                keep.add(v.index)
        dels = [v for v in bm.verts if v.index not in keep]
        bmesh.ops.delete(bm, geom=dels, context='VERTS')
        for v in bm.verts: v.co = v.co + v.normal * 0.016
        sme = bpy.data.meshes.new('scarf_' + self.key); bm.to_mesh(sme); bm.free()
        ob = core.link(bpy.data.objects.new('scarf_' + self.key, sme)); ob.matrix_world = self.body.matrix_world.copy()
        sme.materials.clear(); sme.materials.append(mat(self.cfg['scarf'])); sme.shade_smooth()
        for g in self.body.vertex_groups: ob.vertex_groups.new(name=g.name)
        ob.parent = self.arm; ob.matrix_parent_inverse = self.arm.matrix_world.inverted()
        am = ob.modifiers.new('arm', 'ARMATURE'); am.object = self.arm
        sm = ob.modifiers.new('sm', 'SMOOTH'); sm.factor = 1.0; sm.iterations = 12
        so = ob.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.006
        for m in (sm,):
            with bpy.context.temp_override(object=ob, active_object=ob):
                bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0)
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

    def sit(self, seat_z=None):
        """Thighs forward, shins down. The armature stays where it is; the caller places it on the chair."""
        f, up, side = self.basis()
        for s in ('l', 'r'):
            th, ca = self.B['th_' + s], self.B['ca_' + s]
            hip = self.head_pos(th); lt = (self.tail_pos(th) - hip).length
            knee = hip + f * lt + Vector((0, 0, -0.02)) + side * (0.05 if s == 'l' else -0.05)
            self.aim(th, knee)
            lc = (self.tail_pos(ca) - self.head_pos(ca)).length
            self.aim(ca, self.head_pos(ca) + Vector((0, 0, -lc)) + f * 0.05)
            ft = self.B['ft_' + s]; self.aim(ft, self.head_pos(ft) + f * 0.15 + Vector((0, 0, -0.02)))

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
