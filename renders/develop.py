"""Averages independent Cycles passes (OpenEXR, linear light), removes the last noise and develops them like a film.
blender -b -P renders/develop.py -- out.png pass1.exr pass2.exr ..."""
import bpy, sys, os, struct
out, *F = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.use_nodes = True; t = S.node_tree; t.nodes.clear(); L = t.links; I = []
for f in F: q = t.nodes.new('CompositorNodeImage'); q.image = bpy.data.images.load(os.path.abspath(f)); I.append(q)
print([o.name for o in I[0].outputs])
def size(f):
    b = open(f, 'rb').read(20000); i = b.index(b'dataWindow\0box2i\0') + 21; x0, y0, x1, y1 = struct.unpack('<4i', b[i:i + 16]); return x1 - x0 + 1, y1 - y0 + 1          # Blender does not know the size of a layered file until it is used
def mean(name):
    k = I[0].outputs[name]
    for i, q in enumerate(I[1:], 2): m = t.nodes.new('CompositorNodeMixRGB'); m.blend_type = 'MIX'; m.inputs[0].default_value = 1/i; L.new(k, m.inputs[1]); L.new(q.outputs[name], m.inputs[2]); k = m.outputs[0]
    return k
n = [o.name for o in I[0].outputs]; g = lambda w: next(x for x in n if w.lower() in x.lower()); col = mean(n[0] if 'noisy' not in str(n).lower() else g('Noisy Image')); d = t.nodes.new('CompositorNodeDenoise'); d.use_hdr = True; d.prefilter = 'ACCURATE'; L.new(col, d.inputs[0]); L.new(mean(g('Denoising Normal')), d.inputs[1]); L.new(mean(g('Denoising Albedo')), d.inputs[2])
c = t.nodes.new('CompositorNodeComposite'); L.new(d.outputs[0], c.inputs[0]); w, h = size(F[0]); S.render.resolution_x, S.render.resolution_y = w, h; S.render.resolution_percentage = 100; print('size', w, h)
S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = float(os.environ.get('EXPOSURE', .55)); S.camera = bpy.data.objects.new('c', bpy.data.cameras.new('c')); S.collection.objects.link(S.camera)
S.render.image_settings.file_format = 'JPEG' if out.endswith('jpg') else 'PNG'; S.render.image_settings.quality = 95; S.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True); print('written', out)
