# Kit probe: import the CC0 base character, print its structure, render a toon turnaround.
#   blender -b --factory-startup -P film/kitprobe.py -- KITDIR OUTDIR
import bpy, sys, os, math, glob
argv = sys.argv[sys.argv.index('--') + 1:]
KIT, OUT = argv[0], argv[1]
os.makedirs(OUT, exist_ok=True)
files = sorted(glob.glob(os.path.join(KIT, '**', '*.gltf'), recursive=True) + glob.glob(os.path.join(KIT, '**', '*.glb'), recursive=True))
print('GLTF', len(files)); [print('  ', f) for f in files]
for f in sorted(glob.glob(os.path.join(KIT, '**', '*'), recursive=True))[:400]:
    print('FILE', f[len(KIT):], os.path.getsize(f) if os.path.isfile(f) else '')
bodies = [f for f in files if 'FullBody' in os.path.basename(f) or 'Full' in os.path.basename(f)] or files
for i, f in enumerate(bodies[:4]):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f)
    sc = bpy.context.scene
    print('=== MODEL', os.path.basename(f))
    for o in sc.objects:
        d = o.dimensions
        extra = ''
        if o.type == 'MESH':
            me = o.data
            extra = 'verts %d mats %s vgroups %d shapekeys %s' % (len(me.vertices), [m.name for m in me.materials], len(o.vertex_groups),
                    [k.name for k in me.shape_keys.key_blocks] if me.shape_keys else None)
        if o.type == 'ARMATURE':
            extra = 'bones %d: %s' % (len(o.data.bones), ' '.join(b.name for b in o.data.bones))
        print('OBJ', o.type, o.name, 'parent', o.parent.name if o.parent else None, 'dims %.3f %.3f %.3f' % tuple(d), extra)
    print('ACTIONS', [a.name for a in bpy.data.actions])
    # flat toon look for the turnaround
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        p = m.node_tree.nodes.get('Principled BSDF')
        if p:
            c = p.inputs['Base Color'].default_value
            print('MAT', m.name, 'base %.3f %.3f %.3f' % (c[0], c[1], c[2]), 'tex', any(n.type == 'TEX_IMAGE' for n in m.node_tree.nodes))
    world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.05, 0.07, 0.05, 1)
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = 3; lo = bpy.data.objects.new('sun', l); sc.collection.objects.link(lo)
    lo.rotation_euler = (math.radians(50), 0, math.radians(30))
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
    meshes = [o for o in sc.objects if o.type == 'MESH']
    zmax = max((o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices[::20])
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.device = 'CPU'
    sc.render.resolution_x, sc.render.resolution_y = 900, 1200
    for k, ang in enumerate((0, 35, 90, 180)):
        a = math.radians(ang); r = 4.2
        co.location = (r * math.sin(a), -r * math.cos(a), zmax * 0.55)
        co.rotation_euler = (math.radians(90), 0, a)
        cam.lens = 50
        sc.render.filepath = os.path.join(OUT, 'm%d_%03d.png' % (i, ang))
        bpy.ops.render.render(write_still=True)
    # head close-up front
    co.location = (0, -1.1, zmax * 0.93); co.rotation_euler = (math.radians(90), 0, 0); cam.lens = 70
    sc.render.filepath = os.path.join(OUT, 'm%d_head.png' % i); bpy.ops.render.render(write_still=True)
    # hand close-up
    arm = [o for o in sc.objects if o.type == 'ARMATURE']
    if arm:
        hb = [b for b in arm[0].data.bones if 'hand' in b.name.lower()]
        if hb:
            p = arm[0].matrix_world @ hb[0].head_local
            co.location = (p.x, p.y - 0.6, p.z); co.rotation_euler = (math.radians(90), 0, 0); cam.lens = 70
            sc.render.filepath = os.path.join(OUT, 'm%d_hand.png' % i); bpy.ops.render.render(write_still=True)
print('KITPROBE DONE')
