"""Downloads the licensed vehicle and prop models, normalises them (facing +X, on the ground, table scale)
and saves them to assets.blend. Credits: ../Art/model_credits.json.   python assets.py <cache dir>"""
import sys, os, re, json, gzip, urllib.request; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kit; from kit import *
SRC = 'https://huggingface.co/datasets/allenai/objaverse/resolve/main/'
# name: (model id, forward direction in degrees, length on the table, keep-only regex, drop regex)
A = {
 'Abrams': ('2577a4ec', 180, 2.0, '', ''), 'T90': ('9bb8af88', 0, 2.0, '', ''), 'Challenger': ('e70234f6', 247.3, 2.0, 'chassis|turret|barrel_barrrel_0|schraube|kedde|kette', ''),
 'BTR': ('5e4b7a1b', 270, 1.75, '', ''), 'IFV': ('b269c080', 270, 1.75, '', ''), 'Howitzer': ('7670a131', 90, 2.1, '', ''), 'HIMARS': ('8946d769', 90, 1.85, '', ''),
 'F22': ('01b4128f', 270, 2.1, '', ''), 'F16': ('4eecf423', 270, 1.9, '', ''), 'Typhoon': ('01d9a26a', 270, 2.0, '', ''), 'Su35': ('e278943c', 270, 2.2, '', ''),
 'Apache': ('3bc9b90c', 180, 2.0, '', ''), 'Hind': ('bb65bdfd', 270, 2.2, '', ''), 'Reaper': ('eff54961', 0, 1.35, '', ''), 'B1': ('59371234', 90, 2.4, '', ''), 'B2': ('a9be2ca9', 90, 1.1, '', ''), 'B52': ('3ca2f507', 180, 2.4, '', ''),
 'Soldier': ('66df4b28', 0, None, '', ''), 'Crate': ('6a834e91', 0, .30, '', ''), 'Jerrycan': ('573c8ad9', 0, .09, '', ''), 'Radio': ('f5c8f042', 0, .9, '', ''),
 'BagsA': ('e1a4c79a', 0, .75, 'Cover_1', ''), 'BagsB': ('e1a4c79a', 0, .75, 'Cover_3', ''), 'BagsC': ('e1a4c79a', 0, .95, 'Cover_5', ''), 'BagLine': ('e1a4c79a', 90, 1.0, 'Line_1', ''), 'BagLine2': ('e1a4c79a', 90, 1.0, 'Line_3', ''), 'Wire': ('e1a4c79a', 90, .8, 'Wire_Sand', ''), 'Watchtower': ('e1a4c79a', 0, .9, 'Watchtower', ''),
 'Barrier': ('0b677511', 0, 1.6, '', ''),
}
def build(cache, only=None):
    os.makedirs(cache, exist_ok=True); get = lambda u: urllib.request.urlopen(u, timeout=120).read(); paths = None; kit.reset(); done = {}
    for name, (uid, fwd, L, keep, drop) in A.items():
        if only and name not in only: continue
        f = os.path.join(cache, uid + '.glb')
        if not os.path.exists(f):
            paths = paths or json.loads(gzip.decompress(get(SRC + 'object-paths.json.gz'))); open(f, 'wb').write(get(SRC + next(p for u, p in paths.items() if u.startswith(uid))))
        before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); bpy.context.view_layer.update(); new = [o for o in bpy.data.objects if o not in before]
        ms = [o for o in new if o.type == 'MESH' and (not keep or re.search(keep, o.name)) and not (drop and re.search(drop, o.name))]
        dg = bpy.context.evaluated_depsgraph_get(); out = []
        for o in ms:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); me.transform(o.matrix_world); (me.flip_normals() if o.matrix_world.determinant() < 0 else None)
            if me.uv_layers: me.uv_layers[0].name = 'UVMap'
            q = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(q); out.append(q)
        for o in new: bpy.data.objects.remove(o)
        bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in out]; bpy.context.view_layer.objects.active = out[0]; (bpy.ops.object.join() if len(out) > 1 else None); o = bpy.context.view_layer.objects.active
        o.name = o.data.name = 'SM_' + name
        if name in ('F22', 'F16'):   # parked at an angle in the source file: square them up by their axis of symmetry
            P = [w.co.xy for w in o.data.vertices]; m = sum(P, Vector((0, 0))) / len(P); xx = sum((p.x - m.x) ** 2 for p in P); yy = sum((p.y - m.y) ** 2 for p in P); xy = sum((p.x - m.x) * (p.y - m.y) for p in P)
            t = math.degrees(.5 * math.atan2(2 * xy, xx - yy)); fwd = min((t + k * 90 for k in range(-4, 5)), key=lambda a: abs((a - (fwd - 33) + 180) % 360 - 180))
        o.data.transform(Matrix.Rotation(-R(fwd), 4, 'Z')); v = [w.co for w in o.data.vertices]; a = Vector(map(min, *v)); b = Vector(map(max, *v)); s = L / (b.x - a.x) if L else .46 / (b.z - a.z)
        o.data.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-(a.x + b.x) / 2, -(a.y + b.y) / 2, -a.z))); print('INFO', name, len(o.data.polygons), [round(x * s, 2) for x in b - a])
    bpy.data.orphans_purge(do_recursive=True); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(cache, 'assets.blend'), compress=False)
if __name__ == '__main__': build(sys.argv[1])
