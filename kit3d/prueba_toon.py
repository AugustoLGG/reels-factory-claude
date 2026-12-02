# Prueba 3D toon (cel-shading + contorno). Uso: python3 kit3d/prueba_toon.py SALIDA_DIR [frame_inicio frame_fin]
import bpy, math, sys
from mathutils import Vector
OUT = sys.argv[1]; F0 = int(sys.argv[2]) if len(sys.argv) > 2 else 1; F1 = int(sys.argv[3]) if len(sys.argv) > 3 else 90
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
def _l(v):
    v /= 255
    return v/12.92 if v <= 0.04045 else ((v+0.055)/1.055)**2.4
def c(r, g, b): return (_l(r), _l(g), _l(b), 1)
SKIN, HAIR, PIJ, PIJ2 = c(255,206,168), c(74,46,38), c(92,130,210), c(240,200,90)

MATS = {}
def toon(name, col, shadow=0.78, spec=True):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial"); dif = N.new("ShaderNodeBsdfDiffuse")
    s2r = N.new("ShaderNodeShaderToRGB"); ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    e = ramp.color_ramp.elements; e[0].position = 0; e[0].color = (shadow,)*3 + (1,)
    e[1].position = 0.42; e[1].color = (1, 1, 1, 1)
    if spec:
        e3 = e.new(0.75); e3.color = (1.12, 1.12, 1.12, 1)
    mul = N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1
    mul.inputs[6].default_value = col
    em = N.new("ShaderNodeEmission")
    L.new(dif.outputs[0], s2r.inputs[0]); L.new(s2r.outputs[0], ramp.inputs[0])
    L.new(ramp.outputs[0], mul.inputs[7]); L.new(mul.outputs[2], em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
    MATS[name] = m; return m

OUTL = bpy.data.materials.new("outline"); OUTL.use_nodes = True
OUTL.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = c(28, 20, 30)
OUTL.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
OUTL.use_backface_culling = True
def flat(name, col, strength=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; N.clear()
    o = N.new("ShaderNodeOutputMaterial"); e = N.new("ShaderNodeEmission"); e.inputs[0].default_value = col; e.inputs[1].default_value = strength
    m.node_tree.links.new(e.outputs[0], o.inputs[0]); return m

def finish(o, mat, outline=0.012, sub=2):
    o.data.materials.append(mat)
    if outline:
        o.data.materials.append(OUTL)
    for p in o.data.polygons: p.use_smooth = True
    if sub:
        m = o.modifiers.new("sub", "SUBSURF"); m.levels = sub; m.render_levels = sub
    if outline:
        s = o.modifiers.new("ol", "SOLIDIFY"); s.thickness = outline; s.offset = 1
        s.use_flip_normals = True; s.material_offset = 1; s.use_rim = False
    return o

def sphere(name, loc, scale, mat, parent=None, outline=0.018, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg//2, location=loc)
    o = bpy.context.object; o.name = name; o.scale = scale
    if parent: o.parent = parent; o.location = loc
    return finish(o, mat, outline, 1)

def cyl(name, loc, r, depth, mat, parent=None, rot=(0,0,0), outline=0.018):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    if parent: o.parent = parent; o.location = loc
    bv = o.modifiers.new("bv", "BEVEL"); bv.width = r*0.45; bv.segments = 4
    return finish(o, mat, outline, 1)

def box(name, loc, size, mat, outline=0.015, bev=0.03, parent=None):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.name = name; o.scale = [v/2 for v in size]
    if parent: o.parent = parent; o.location = loc
    bpy.ops.object.transform_apply(scale=True) if not parent else None
    if bev:
        b = o.modifiers.new("bv", "BEVEL"); b.width = bev; b.segments = 3
    return finish(o, mat, outline, 0)

def empty(name, loc, parent=None):
    o = bpy.data.objects.new(name, None); S.collection.objects.link(o); o.location = loc
    if parent: o.parent = parent
    return o

# ---------- PERSONAJE (rig por pivotes; cualquier cuerpo puede usar los mismos nombres) ----------
mSkin, mHair, mPij, mPij2 = toon("piel", SKIN, 0.72), toon("pelo", HAIR, 0.55), toon("pijama", PIJ), toon("botones", PIJ2)
mWhite, mBlack = toon("ojo", c(255,255,255), 0.85, False), flat("pupila", c(20,14,20))
mMouth = toon("boca", c(120,34,52), 0.7, False); mCheek = flat("cachete", c(255,150,140), 1.0)
ROOT = empty("root", (0, 0, 0)); HIPS = empty("hips", (0, 0, 0.42), ROOT)
BODY = empty("body", (0, 0, 0), HIPS)
sphere("torso", (0, 0, 0.2), (0.27, 0.22, 0.3), mPij, BODY)
for i, z in enumerate((0.33, 0.2, 0.07)): sphere(f"boton{i}", (0, -0.205, z), (0.025, 0.012, 0.025), mPij2, BODY, 0.004, 16)
HEAD = empty("head", (0, 0, 0.5), BODY)
sphere("cabeza", (0, 0, 0.3), (0.4, 0.37, 0.37), mSkin, HEAD)
sphere("pelo", (0, 0.06, 0.43), (0.42, 0.37, 0.28), mHair, HEAD)
for i, (x, z, s) in enumerate(((-0.18, 0.62, 0.12), (0.0, 0.66, 0.14), (0.17, 0.61, 0.11), (-0.31, 0.47, 0.1), (0.31, 0.47, 0.1))):
    sphere(f"mechon{i}", (x, -0.05, z), (s, s*0.9, s*0.8), mHair, HEAD, 0.01, 24)
sphere("oreja_l", (-0.39, 0.02, 0.28), (0.06, 0.05, 0.08), mSkin, HEAD)
sphere("oreja_r", (0.39, 0.02, 0.28), (0.06, 0.05, 0.08), mSkin, HEAD)
EYES = []
for sx in (-1, 1):
    ep = empty(f"ojo_piv{sx}", (0.14*sx, -0.31, 0.3), HEAD)
    sphere(f"ojo{sx}", (0, 0, 0), (0.085, 0.04, 0.105), mWhite, ep, 0.014)
    pp = empty(f"pup_piv{sx}", (0, -0.035, 0), ep)
    sphere(f"pupila{sx}", (0, 0, 0), (0.05, 0.02, 0.062), mBlack, pp, 0.006, 16)
    sphere(f"brillo{sx}", (0.018*sx, -0.015, 0.025), (0.016, 0.01, 0.016), flat("brillo", c(255,255,255), 1.2), pp, 0, 12)
    br = empty(f"ceja{sx}", (0.14*sx, -0.32, 0.46), HEAD)
    sphere(f"ceja_m{sx}", (0, 0, 0), (0.075, 0.02, 0.022), mHair, br, 0.01, 16)
    sphere(f"cachete{sx}", (0.24*sx, -0.27, 0.18), (0.05, 0.02, 0.03), mCheek, HEAD, 0, 12)
    EYES.append((ep, pp, br))
sphere("nariz", (0, -0.36, 0.22), (0.04, 0.035, 0.034), mSkin, HEAD, 0.012, 16)
MOUTH = empty("boca_piv", (0, -0.33, 0.1), HEAD)
sphere("boca", (0, 0, 0), (0.065, 0.02, 0.032), mMouth, MOUTH, 0.012, 16)
ARMS = []
for sx in (-1, 1):
    sh = empty(f"hombro{sx}", (0.25*sx, 0, 0.36), BODY)
    cyl(f"brazo{sx}", (0, 0, -0.13), 0.065, 0.26, mPij, sh)
    sphere(f"mano{sx}", (0, 0, -0.29), (0.07, 0.07, 0.075), mSkin, sh)
    ARMS.append(sh)
LEGS = []
for sx in (-1, 1):
    hp = empty(f"cadera{sx}", (0.11*sx, 0, 0.02), HIPS)
    cyl(f"pierna{sx}", (0, 0, -0.17), 0.08, 0.3, mPij, hp)
    sphere(f"pie{sx}", (0, -0.05, -0.37), (0.09, 0.13, 0.06), toon("pantufla", c(250,240,230), 0.7), hp)
    LEGS.append(hp)

# ---------- ESCENARIO: dormitorio de noche ----------
mFloor, mWall, mWall2 = toon("piso", c(176,118,82), 0.7, False), toon("pared", c(255,214,170), 0.85, False), toon("pared2", c(240,190,150), 0.85, False)
box("piso", (0, 0.5, -0.05), (8, 6, 0.1), mFloor, 0, 0)
for i in range(-8, 9):
    box(f"tabla{i}", (i*0.5, 0.5, 0.001), (0.012, 6, 0.002), flat("junta", c(120,76,52)), 0, 0)
box("pared_fondo", (0, 2.2, 1.8), (8, 0.1, 3.8), mWall, 0, 0)
box("zocalo", (0, 2.14, 0.08), (8, 0.05, 0.16), toon("zocalo", c(240,236,250), 0.8, False), 0, 0)
box("pared_izq", (-2.4, 0.5, 1.8), (0.1, 6, 3.8), mWall2, 0, 0)
# ventana con luna
box("marco", (0.9, 2.13, 1.75), (1.1, 0.08, 1.3), toon("marco", c(245,240,235), 0.8), 0.012, 0.02)
box("vidrio", (0.9, 2.08, 1.75), (0.95, 0.02, 1.15), flat("cielo", c(140,205,250), 1.2), 0, 0)
box("cruz_v", (0.9, 2.06, 1.75), (0.05, 0.03, 1.15), toon("marco", c(245,240,235)), 0.006, 0)
box("cruz_h", (0.9, 2.06, 1.75), (0.95, 0.03, 0.05), toon("marco", c(245,240,235)), 0.006, 0)
sphere("luna", (1.12, 2.065, 2.05), (0.13, 0.01, 0.13), flat("sol", c(255,240,170), 2.0), None, 0, 24)
for i, (x, z) in enumerate(((0.62, 2.1), (0.75, 1.45), (1.2, 1.6), (0.55, 1.75))):
    sphere(f"estrella{i}", (x, 2.065, z), (0.09, 0.005, 0.045), flat("nube", c(255,255,255), 1.5), None, 0, 8)
# cama
box("cama_base", (-1.35, 1.25, 0.22), (1.3, 1.9, 0.36), toon("madera", c(150,96,70), 0.65), 0.015, 0.05)
box("colchon", (-1.35, 1.25, 0.48), (1.22, 1.82, 0.2), toon("sabana", c(245,245,255), 0.75), 0.012, 0.08)
box("frazada", (-1.35, 0.95, 0.6), (1.28, 1.25, 0.08), toon("frazada", c(235,110,110), 0.65), 0.012, 0.04)
box("almohada", (-1.35, 1.95, 0.66), (0.8, 0.35, 0.14), toon("almohada", c(255,250,240), 0.8), 0.012, 0.07)
box("respaldo", (-1.35, 2.15, 0.75), (1.35, 0.1, 1.1), toon("madera", c(150,96,70)), 0.015, 0.05)
# alfombra y mesita con velador
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.9, depth=0.02, location=(0.2, 0.6, 0.01))
finish(bpy.context.object, toon("alfombra", c(240,190,90), 0.75, False), 0.01, 0)
box("mesita", (1.75, 1.7, 0.3), (0.55, 0.5, 0.6), toon("madera", c(150,96,70)), 0.012, 0.04)
cyl("velador_pie", (1.75, 1.7, 0.75), 0.04, 0.3, toon("metal", c(90,80,100)))
bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.2, radius2=0.12, depth=0.25, location=(1.75, 1.7, 0.98))
finish(bpy.context.object, flat("pantalla", c(255,220,150), 1.6), 0.01, 0)
# luces
sun = bpy.data.lights.new("sol", "SUN"); sun.energy = 3.0; sun.color = (1, 0.95, 0.85); so = bpy.data.objects.new("sol", sun); S.collection.objects.link(so)
so.rotation_euler = (math.radians(50), math.radians(-25), math.radians(-35))
pt = bpy.data.lights.new("velador", "POINT"); pt.energy = 40; pt.color = (1, 0.8, 0.55); po = bpy.data.objects.new("velador", pt); S.collection.objects.link(po); po.location = (1.75, 1.6, 1.0)
W = bpy.data.worlds.new("w"); S.world = W; W.use_nodes = True; W.node_tree.nodes["Background"].inputs[0].default_value = c(250, 235, 220); W.node_tree.nodes["Background"].inputs[1].default_value = 1.0

# ---------- CÁMARA ----------
cam = bpy.data.cameras.new("cam"); cam.lens = 30; co = bpy.data.objects.new("cam", cam); S.collection.objects.link(co); S.camera = co
tgt = empty("cam_tgt", (0, 0.6, 0.75)); tc = co.constraints.new("TRACK_TO"); tc.target = tgt

# ---------- ANIMACIÓN ----------
def sm(x): x = max(0, min(1, x)); return x*x*(3-2*x)
def lerp(a, b, t): return a + (b-a)*t
def key(o, path): o.keyframe_insert(data_path=path)
for f in range(1, 91):
    S.frame_set(f); t = (f-1)/30
    walk = t < 1.7; scare = t >= 1.95
    x = lerp(-0.75, 0.15, sm(t/1.7)) if t < 1.7 else 0.15
    ph = t*2*math.pi*1.8
    amp = 1.0 if walk else max(0, 1-(t-1.7)/0.15)
    ROOT.location = (x, 0.45, 0); ROOT.rotation_euler = (0, 0, math.radians(lerp(25, 0, sm((t-1.5)/0.4))))
    jz, sq = 0.0, 1.0
    if scare:
        u = t-1.95
        if u < 0.12: sq = 1-0.18*sm(u/0.12)                       # anticipación (squash)
        elif u < 0.5: v = (u-0.12)/0.38; jz = 0.32*math.sin(math.pi*v); sq = 1+0.16*math.sin(math.pi*v)  # salto (stretch)
        elif u < 0.62: sq = 1-0.14*math.sin(math.pi*(u-0.5)/0.12)  # aterrizaje
        else: sq = 1+0.03*math.sin((u-0.62)*25)*math.exp(-(u-0.62)*6)
    HIPS.location = (0, 0, 0.42 + jz + (0.025*abs(math.sin(ph)) if walk else 0)); HIPS.scale = (1/math.sqrt(sq), 1/math.sqrt(sq), sq)
    BODY.rotation_euler = (math.radians(4*amp*math.sin(ph*2) + (-8 if scare else 0)), 0, math.radians(5*amp*math.sin(ph)))
    look = sm((t-1.75)/0.15)  # gira la cabeza hacia la ventana / cámara
    HEAD.rotation_euler = (math.radians(-6 if scare else 0), 0, math.radians(lerp(-10, 18, look) if not scare else 0))
    for i, l in enumerate(LEGS):
        l.rotation_euler = (math.radians(30*amp*math.sin(ph + math.pi*i)), 0, 0)
    for i, a in enumerate(ARMS):
        sx = (-1, 1)[i]
        if scare:
            up = sm((t-1.95)/0.15)
            a.rotation_euler = (math.radians(lerp(0, -20, up)), math.radians(lerp(0, -150*sx, up) + 6*math.sin(t*30)*up), 0)
        else:
            a.rotation_euler = (math.radians(-28*amp*math.sin(ph + math.pi*i)), math.radians(-8*sx), 0)
    for ep, pp, br in EYES:
        big = sm((t-1.95)/0.1) if scare else 0
        blink = 0.1 if 0.9 < t < 0.97 else 1
        ep.scale = (1+0.25*big, 1, (1+0.3*big)*blink)
        pp.scale = [1-0.45*big]*3
        pp.location = (0, -0.035, 0)
        br.location.z = 0.46 + 0.07*big; br.rotation_euler = (0, math.radians(0), 0)
    om = sm((t-1.97)/0.1) if scare else 0
    MOUTH.scale = (1-0.1*om, 1, 1+2.2*om)
    for o in [ROOT, HIPS, BODY, HEAD, MOUTH] + LEGS + ARMS + [e for tr in EYES for e in tr]:
        key(o, "location"); key(o, "rotation_euler"); key(o, "scale")
    # cámara: dolly suave y punch-in al susto
    pz = sm((t-1.95)/0.25) if scare else 0
    co.location = (lerp(-0.5, 0.25, sm(t/1.9)) , lerp(-3.0, -2.7, sm(t/1.9)) + 0.6*pz, lerp(1.25, 1.2, pz)); key(co, "location")
    tgt.location = (lerp(-0.4, 0.15, sm(t/1.8)), 0.6, lerp(0.75, 0.85, pz)); key(tgt, "location")
    if scare and 1.95 <= t < 2.4: co.location.x += 0.015*math.sin(t*90); key(co, "location")

# ---------- RENDER ----------
R = S.render; R.engine = "BLENDER_EEVEE"; R.resolution_x, R.resolution_y = 1080, 1920; R.fps = 30
S.eevee.taa_render_samples = 4
S.view_settings.view_transform = "Standard"
# Contornos internos (Freestyle): separa brazos del cuerpo, ojos, boca, etc.
R.use_freestyle = True; R.line_thickness_mode = "ABSOLUTE"; R.line_thickness = 2.2
vl = S.view_layers[0]; vl.use_freestyle = True
fs = vl.freestyle_settings; fs.crease_angle = math.radians(120)
ls = fs.linesets[0] if fs.linesets else fs.linesets.new("lineas")
ls.select_by_visibility = True; ls.visibility = "VISIBLE"
ls.select_silhouette = ls.select_border = ls.select_contour = ls.select_external_contour = True
ls.select_crease = False
if ls.linestyle is None: ls.linestyle = bpy.data.linestyles.new("lin")
ls.linestyle.color = (0.01, 0.008, 0.012); ls.linestyle.thickness = 3.6; ls.linestyle.alpha = 1
R.image_settings.file_format = "PNG"
S.frame_start, S.frame_end = F0, F1
R.filepath = OUT + "/f_"
bpy.ops.render.render(animation=True)
