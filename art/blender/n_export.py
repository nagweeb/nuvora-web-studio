"""The film's N as a small web model with its parts apart: blender -b -P n_export.py -- <out folder>
   Writes n.glb and n-art.png, a sheet with the supplied artwork for each of the five plates."""
import sys, os
folder = sys.argv[-1]; os.makedirs(folder, exist_ok=True)
sys.argv = ['x', '--', folder, 'wide', '0', '1', '64']
here = os.path.dirname(os.path.abspath(__file__)); __file__ = os.path.join(here, 'film.py')
source = open(__file__, encoding='utf8').read()
source = source[:source.index('# ---------- the liquid: a sheet')].replace('seg=96', 'seg=40').replace('range(12)', 'range(8)').replace('fillet(poly,steps=7)', 'fillet(poly,steps=5)').replace('c.bevel_resolution=2;', 'c.bevel_resolution=1;').replace('0,0,20))', '0,0,12))').replace('0,28))', '0,16))')
exec(compile(source, __file__, 'exec'))

# one sheet, three across and two down, a cell for each plate
C = 512
art = np.empty(LOGO.size[0] * LOGO.size[1] * 4, np.float32); LOGO.pixels.foreach_get(art); art = art.reshape(LOGO.size[1], LOGO.size[0], 4)
take = lambda a: a[(np.arange(C) + .5).astype(int) * 0 + ((np.arange(C) + .5) / C * a.shape[0]).astype(int)][:, ((np.arange(C) + .5) / C * a.shape[1]).astype(int)]
small = take(art)[..., :3]; sheet_ = np.ones((C * 2, C * 3, 4), np.float32)
order = {'l': 3, 'f': 4, 'd': 5, 'b': 2, 'r': 1}; cells = {k: (i % 3, i // 3) for i, k in enumerate(order)}
for key, v in order.items():
    m = mask_of(v); a = np.empty(1100 * 1100 * 4, np.float32); m.pixels.foreach_get(a); own = take(a.reshape(1100, 1100, 4))[..., 0]
    solid = own > .98
    for _ in range(3): solid = solid & np.roll(solid, 1, 0) & np.roll(solid, -1, 0) & np.roll(solid, 1, 1) & np.roll(solid, -1, 1)
    calm = (np.array([.30, .285, .27]) if v != 2 else np.array([.085, .085, .095]))
    # colours of the plate are carried outward past its edge, then settle into plain metal under its neighbours
    fill = np.where(solid[..., None], small, 0); w = solid.astype(np.float32)
    for r in (1, 2, 4, 8, 16):
        f2, w2 = fill * w[..., None], w.copy()
        for ax_ in (0, 1):
            f2 = f2 + np.roll(f2, r, ax_) + np.roll(f2, -r, ax_); w2 = w2 + np.roll(w2, r, ax_) + np.roll(w2, -r, ax_)
        grown = f2 / np.maximum(w2, 1e-4)[..., None]; new = (w < .5) & (w2 > .01); fill = np.where(new[..., None], grown, fill); w = np.where(new, 1, w)
    fill = np.where((w > .5)[..., None], fill, calm)
    x, y = cells[key]; sheet_[y * C:(y + 1) * C, x * C:(x + 1) * C, :3] = fill
im = bpy.data.images.new('n-art', C * 3, C * 2, alpha=False); im.pixels.foreach_set(sheet_.ravel()); im.filepath_raw = os.path.join(folder, 'n-art.png'); im.file_format = 'PNG'; im.save()

deps = bpy.context.evaluated_depsgraph_get(); made = []
def bake(o, name, parent_inv, uv=None):
    me = bpy.data.meshes.new_from_object(o.evaluated_get(deps)); me.transform(parent_inv @ o.matrix_world) if uv is None else None
    if uv:
        layer = me.uv_layers.new(name='UVMap') if not me.uv_layers else me.uv_layers[0]; x, y = uv
        for l in me.loops:
            c = me.vertices[l.vertex_index].co; u, v = (c.x / S + 546) / 1100, 1 - (903 - c.y / S) / 1100
            layer.data[l.index].uv = ((x + min(.995, max(.005, u))) / 3, (y + min(.995, max(.005, v))) / 2)
        me.transform(parent_inv @ o.matrix_world)
    n = bpy.data.objects.new(name, me); sc.collection.objects.link(n); made.append(n); return n
bpy.context.view_layer.update()
for part, g in (('left', left), ('front', front), ('back', back), ('right', right)):
    for o in g.children:
        if o.type == 'CURVE' and o.name[0] in cells and o.name.split('.')[0] in cells: n = bake(o, f"{part}-{o.name.split('.')[0]}", g.matrix_world.inverted(), cells[o.name.split('.')[0]])
        else: n = bake(o, f'{part}-slit', g.matrix_world.inverted())
groups = {}
for o in core: groups.setdefault(('core', o.data.materials[0].name), []).append((o, heart))
for i, r in enumerate(rotors):
    for o in r.children: groups.setdefault((f'rotor{i}', o.data.materials[0].name), []).append((o, r))
for (part, m), items in groups.items():
    bits = [bake(o, 'bit', g.matrix_world.inverted()) for o, g in items]
    for b in bits: made.remove(b)
    with bpy.context.temp_override(active_object=bits[0], object=bits[0], selected_objects=bits, selected_editable_objects=bits): bpy.ops.object.join()
    bits[0].name = f'{part}-{m}'; made.append(bits[0])
for i, r in enumerate(rotors): print('ROTOR', i, [round(v, 4) for v in r.location])
plain = {}
for o in made:
    m = o.data.materials[0].name if o.data.materials else 'x'; keep = plain.setdefault(m, bpy.data.materials.new('w-' + m)); o.data.materials.clear(); o.data.materials.append(keep)
bpy.ops.object.select_all(action='DESELECT')
for o in made: o.select_set(True)
print('TRIS', sum(len(p.vertices) - 2 for o in made for p in o.data.polygons), [o.name for o in made])
bpy.ops.export_scene.gltf(filepath=os.path.join(folder, 'n.glb'), use_selection=True, export_materials='EXPORT', export_yup=True, export_apply=False)
