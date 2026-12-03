# Cuerpos base con un rig común (mismos pivotes en todos): root > hips > body > head/hombros, hips > caderas.
# Cualquier animación de animaciones.py funciona en cualquier cuerpo porque usa estos nombres y las medidas de 'dims'.
import math
from toon import toon, sphere, capsule, empty
import caras

# hr=radio cabeza, tw/td/th=semiejes torso, L=largo pierna, lr=radio pierna, A=largo brazo, ar=radio brazo, hunch=encorvado
TIPOS = {
    "nino":        dict(hr=0.40, tw=0.27, td=0.22, th=0.30, L=0.30, lr=0.080, A=0.26, ar=0.065, hunch=0),
    "adolescente": dict(hr=0.36, tw=0.26, td=0.20, th=0.38, L=0.46, lr=0.075, A=0.36, ar=0.060, hunch=0),
    "adulto":      dict(hr=0.34, tw=0.31, td=0.23, th=0.44, L=0.56, lr=0.090, A=0.44, ar=0.070, hunch=0),
    "flaco":       dict(hr=0.33, tw=0.22, td=0.17, th=0.47, L=0.62, lr=0.065, A=0.48, ar=0.055, hunch=0),
    "robusto":     dict(hr=0.35, tw=0.42, td=0.34, th=0.44, L=0.48, lr=0.110, A=0.42, ar=0.085, hunch=0),
    "mayor":       dict(hr=0.34, tw=0.30, td=0.25, th=0.41, L=0.48, lr=0.085, A=0.40, ar=0.068, hunch=10),
}

def build_human(tag, tipo="nino", piel="durazno", pelo=("corto", "castano"), barba=None, anteojos=False,
                arriba=(92, 130, 210), abajo=(70, 90, 150), calzado=(250, 240, 230), loc=(0, 0, 0)):
    d = TIPOS[tipo]; skin = caras.PIEL[piel] if isinstance(piel, str) else tuple(piel)
    hair = caras.PELO[pelo[1]] if isinstance(pelo[1], str) else tuple(pelo[1])
    mTop, mBot, mShoe = toon("arriba", arriba, 0.75), toon("abajo", abajo, 0.75), toon("calzado", calzado, 0.7)
    mSkin = toon("piel", skin, 0.72)
    R = dict(tag=tag, tipo=tipo, d=d)
    R["root"] = root = empty("root" + tag, loc)
    hz = d["L"] + 0.08
    R["hips"] = hips = empty("hips" + tag, (0, 0, hz), root)
    R["body"] = body = empty("body" + tag, (0, 0, 0), hips)
    sphere("torso" + tag, (0, 0, d["th"] * 0.95), (d["tw"], d["td"], d["th"]), mTop, body)
    sphere("cadera" + tag, (0, 0, d["th"] * 0.22), (d["tw"] * 0.86, d["td"] * 0.9, d["th"] * 0.42), mBot, hips)
    R["head"] = head = empty("head" + tag, (0, 0, d["th"] * 1.68), body)
    hc = empty("head_c" + tag, (0, 0, d["hr"] * 0.88), head)
    sphere("cabeza" + tag, (0, 0, 0), (d["hr"], d["hr"] * 0.925, d["hr"] * 0.925), mSkin, hc)
    R["face"] = f = caras.build_face(hc, skin, hair, d["hr"] / 0.4, tag)
    caras.build_hair(f["root"], pelo[0], hair, tag)
    if barba: caras.build_beard(f["root"], barba, hair, tag)
    if anteojos: caras.build_glasses(f["root"], tag=tag)
    # Brazos y piernas en 2 segmentos (codo y rodilla) para movimiento natural
    R["arms"], R["elbows"] = [], []
    ua = d["A"] * 0.5
    for sx in (-1, 1):
        sh = empty(f"hombro{sx}{tag}", (d["tw"] * 0.9 * sx, 0, d["th"] * 1.45), body)
        capsule(f"brazo{sx}{tag}", (0, 0, 0.02), ua + 0.02, d["ar"], mTop, sh)
        el = empty(f"codo{sx}{tag}", (0, 0, -ua), sh)
        sphere(f"codo_m{sx}{tag}", (0, 0, 0), (d["ar"] * 0.98,) * 3, mTop, el, 0)
        capsule(f"antebrazo{sx}{tag}", (0, 0, 0.0), ua, d["ar"] * 0.92, mTop, el)
        sphere(f"mano{sx}{tag}", (0, 0, -ua - 0.03), (d["ar"] * 1.1,) * 3, mSkin, el)
        R["arms"].append(sh); R["elbows"].append(el)
    R["legs"], R["knees"] = [], []
    lt = (d["L"] + d["th"] * 0.25) * 0.5
    for sx in (-1, 1):
        hp = empty(f"cadera{sx}{tag}", (d["tw"] * 0.42 * sx, 0, d["th"] * 0.25), hips)
        capsule(f"muslo{sx}{tag}", (0, 0, 0), lt + 0.02, d["lr"], mBot, hp)
        kn = empty(f"rodilla{sx}{tag}", (0, 0, -lt), hp)
        sphere(f"rodilla_m{sx}{tag}", (0, 0, 0), (d["lr"] * 0.98,) * 3, mBot, kn, 0)
        capsule(f"pierna{sx}{tag}", (0, 0, 0), lt, d["lr"] * 0.95, mBot, kn)
        sphere(f"pie{sx}{tag}", (0, -0.05, -lt - 0.02), (d["lr"] * 1.15, d["lr"] * 1.6, 0.06), mShoe, kn)
        R["legs"].append(hp); R["knees"].append(kn)
    d = dict(d, ua=ua, lt=lt)
    R["d"] = d
    R["base"] = dict(hz=hz, loc=tuple(loc), hunch=d["hunch"])
    return R
