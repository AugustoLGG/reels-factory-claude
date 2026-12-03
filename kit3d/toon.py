# Base del estilo 3D toon: materiales cel-shading, contornos (casco invertido + Freestyle), primitivas y render.
import bpy, math

def _l(v):
    v /= 255
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

def c(r, g, b): return (_l(r), _l(g), _l(b), 1)

INK = (28, 20, 30)
MATS = {}

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()
    return bpy.context.scene

def toon(name, rgb, shadow=0.78, spec=True):
    """Material cel-shading: 2-3 tonos planos según la luz."""
    key = (name, rgb, shadow, spec)
    if key in MATS: return MATS[key]
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial"); dif = N.new("ShaderNodeBsdfDiffuse")
    s2r = N.new("ShaderNodeShaderToRGB"); ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    e = ramp.color_ramp.elements; e[0].position = 0; e[0].color = (shadow,) * 3 + (1,)
    e[1].position = 0.42; e[1].color = (1, 1, 1, 1)
    if spec: e.new(0.75).color = (1.1, 1.1, 1.1, 1)
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1
    mul.inputs[6].default_value = c(*rgb)
    em = N.new("ShaderNodeEmission")
    L.new(dif.outputs[0], s2r.inputs[0]); L.new(s2r.outputs[0], ramp.inputs[0])
    L.new(ramp.outputs[0], mul.inputs[7]); L.new(mul.outputs[2], em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
    MATS[key] = m; return m

def pattern(name, rgb, rgb2, kind="rayas", freq=8.0, shadow=0.78):
    """Material toon con estampado en coordenadas del objeto: rayas, lunares o cuadros."""
    key = ("pat", name, rgb, rgb2, kind, freq)
    if key in MATS: return MATS[key]
    m = toon(name + "_base", rgb, shadow, False).copy(); m.name = name
    N = m.node_tree.nodes; L = m.node_tree.links
    mul = [n for n in N if n.type == "MIX"][0]
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs[6].default_value = c(*rgb); mix.inputs[7].default_value = c(*rgb2)
    if kind == "lunares":
        vor = N.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = freq
        L.new(tc.outputs["Object"], vor.inputs["Vector"])
        lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = 0.28
        L.new(vor.outputs["Distance"], lt.inputs[0]); fac = lt.outputs[0]
    else:
        def band(axis):
            mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = freq
            L.new(sep.outputs[axis], mm.inputs[0])
            md = N.new("ShaderNodeMath"); md.operation = "PINGPONG"; md.inputs[1].default_value = 1.0
            L.new(mm.outputs[0], md.inputs[0])
            gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5
            L.new(md.outputs[0], gt.inputs[0]); return gt.outputs[0]
        fac = band("Z")
        if kind == "cuadros":
            xo = N.new("ShaderNodeMath"); xo.operation = "COMPARE"; xo.inputs[2].default_value = 0.1
            L.new(fac, xo.inputs[0]); L.new(band("X"), xo.inputs[1]); fac = xo.outputs[0]
    L.new(fac, mix.inputs[0]); L.new(mix.outputs[2], mul.inputs[6])
    MATS[key] = m; return m

def flat(name, rgb, strength=1.0):
    key = ("flat", name, rgb, strength)
    if key in MATS: return MATS[key]
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; N.clear()
    o = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission")
    e.inputs[0].default_value = c(*rgb); e.inputs[1].default_value = strength
    m.node_tree.links.new(e.outputs[0], o.inputs[0]); MATS[key] = m; return m

def outline_mat():
    if "outline" in MATS: return MATS["outline"]
    m = bpy.data.materials.new("outline"); m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]; p.inputs["Base Color"].default_value = c(*INK); p.inputs["Roughness"].default_value = 1
    m.use_backface_culling = True; MATS["outline"] = m; return m

def finish(o, mat, outline=0.018, sub=1):
    o.data.materials.append(mat)
    if outline: o.data.materials.append(outline_mat())
    if hasattr(o.data, "polygons"):
        for p in o.data.polygons: p.use_smooth = True
    if sub:
        m = o.modifiers.new("sub", "SUBSURF"); m.levels = sub; m.render_levels = sub
    if outline:
        s = o.modifiers.new("ol", "SOLIDIFY"); s.thickness = outline; s.offset = 1
        s.use_flip_normals = True; s.material_offset = 1; s.use_rim = False
    return o

def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    o.location = loc; return o

def sphere(name, loc, scale, mat, parent=None, outline=0.018, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=(0, 0, 0))
    o = bpy.context.object; o.name = name; o.scale = scale
    if parent: o.parent = parent
    o.location = loc
    return finish(o, mat, outline, 0)

def capsule(name, top, length, r, mat, parent=None, outline=0.018):
    """Cilindro redondeado que cuelga hacia -z desde 'top' (ideal para brazos y piernas)."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=length, location=(0, 0, 0))
    o = bpy.context.object; o.name = name
    if parent: o.parent = parent
    o.location = (top[0], top[1], top[2] - length / 2)
    bv = o.modifiers.new("bv", "BEVEL"); bv.width = r * 0.45; bv.segments = 4
    return finish(o, mat, outline, 0)

def box(name, loc, size, mat, outline=0.015, bev=0.03, parent=None):
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0)); o = bpy.context.object; o.name = name
    o.scale = [v / 2 for v in size]; bpy.ops.object.transform_apply(scale=True)
    if parent: o.parent = parent
    o.location = loc
    if bev:
        b = o.modifiers.new("bv", "BEVEL"); b.width = bev; b.segments = 3
    return finish(o, mat, outline, 0)

def polyline(name, pts, mat, width, parent=None):
    """Línea gruesa (boca, cejas, ojos cerrados). Sus puntos se mueven con set_poly."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (q[0], q[1], q[2], 1)
    cu.bevel_depth = width; cu.bevel_resolution = 3; cu.use_fill_caps = True
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o

def set_poly(o, pts):
    for p, q in zip(o.data.splines[0].points, pts): p.co = (q[0], q[1], q[2], 1)

def setup_render(S, w=1080, h=1920, samples=4, lines=True, line_px=3.6):
    R = S.render; R.engine = "BLENDER_EEVEE"; R.resolution_x, R.resolution_y = w, h; R.fps = 30
    S.eevee.taa_render_samples = samples
    S.view_settings.view_transform = "Standard"
    R.image_settings.file_format = "PNG"
    if lines:
        R.use_freestyle = True; R.line_thickness_mode = "ABSOLUTE"; R.line_thickness = 1.0
        vl = S.view_layers[0]; vl.use_freestyle = True
        fs = vl.freestyle_settings; fs.crease_angle = math.radians(120)
        ls = fs.linesets[0] if fs.linesets else fs.linesets.new("lineas")
        ls.select_by_visibility = True; ls.visibility = "VISIBLE"
        ls.select_silhouette = ls.select_border = ls.select_contour = ls.select_external_contour = True
        ls.select_crease = False
        if ls.linestyle is None: ls.linestyle = bpy.data.linestyles.new("lin")
        ls.linestyle.color = (0.01, 0.008, 0.012); ls.linestyle.thickness = line_px
        ls.select_by_collection = True; ls.collection = sin_lineas(); ls.collection_negation = "EXCLUSIVE"

def sin_lineas(*objs):
    """Colección de objetos sin contorno Freestyle (lluvia, confeti, brillos)."""
    col = bpy.data.collections.get("sin_lineas")
    if col is None:
        col = bpy.data.collections.new("sin_lineas"); bpy.context.scene.collection.children.link(col)
    for o in objs:
        for x in [o] + list(o.children_recursive):
            if x.name not in col.objects: col.objects.link(x)
    return col

def daylight(S, sky=(250, 235, 220)):
    sun = bpy.data.lights.new("sol", "SUN"); sun.energy = 3.0; sun.color = (1, 0.95, 0.85)
    so = bpy.data.objects.new("sol", sun); S.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), math.radians(-25), math.radians(-35))
    W = bpy.data.worlds.new("w"); S.world = W; W.use_nodes = True
    W.node_tree.nodes["Background"].inputs[0].default_value = c(*sky)
    W.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    return so

def render_still(S, path):
    S.render.filepath = path
    bpy.ops.render.render(write_still=True)
