# Generador de elenco: personaje(id) arma siempre el mismo personaje para el mismo id (cuerpo+cara+pelo+ropa+accesorio).
import random
import caras, cuerpos, ropa

ROPA_ARRIBA = [(92, 130, 210), (235, 95, 90), (110, 190, 120), (250, 200, 80), (170, 120, 210), (60, 60, 72),
               (245, 245, 240), (255, 150, 60), (80, 190, 200), (230, 120, 170)]
ROPA_ABAJO = [(70, 90, 150), (50, 50, 60), (120, 90, 70), (90, 110, 80), (190, 180, 160), (40, 60, 110)]
CALZADO = [(250, 240, 230), (40, 36, 40), (200, 60, 60), (120, 80, 50), (80, 120, 220)]

def ficha(pid):
    r = random.Random(f"pj-{pid}")
    tipo = r.choice(list(cuerpos.TIPOS))
    pelo_color = "gris" if tipo == "mayor" and r.random() < 0.7 else r.choice(["negro", "castano", "castano", "rubio", "colorado", "negro", "azul", "rosa"])
    if tipo == "mayor" and pelo_color == "gris" and r.random() < 0.4: pelo_color = "blanco"
    estilo = r.choice(caras.PEINADOS)
    adulto = tipo in ("adulto", "flaco", "robusto", "mayor")
    barba = r.choice([None, None, "bigote", "barba"]) if adulto and estilo not in ("largo", "colita") and r.random() < 0.45 else None
    return dict(id=pid, tipo=tipo, piel=r.choice(list(caras.PIEL)), pelo=(estilo, pelo_color), barba=barba,
                anteojos=r.random() < (0.45 if tipo == "mayor" else 0.2),
                arriba=r.choice(ROPA_ARRIBA), abajo=r.choice(ROPA_ABAJO), calzado=r.choice(CALZADO),
                traje=r.choice(["casual", "casual", "remera_short", "buzo", "campera", "camisa", "vestido", "pijama", "deportivo"]),
                gorro=r.choice(["gorra", "lana", "sombrero"]) if r.random() < 0.18 else None,
                estampado=r.choice([None, None, None, "rayas", "lunares", "cuadros"]))

def personaje(pid, loc=(0, 0, 0), **override):
    f = {**ficha(pid), **override}
    R = cuerpos.build_human(f"_{pid}", f["tipo"], f["piel"], f["pelo"], f["barba"], f["anteojos"],
                            f["arriba"], f["abajo"], f["calzado"], loc)
    libre = f["traje"] in ("casual", "remera_short", "buzo", "campera", "camisa")      # los uniformes mantienen sus colores
    ropa.vestir(R, f["traje"], f["arriba"] if libre else None, f["abajo"] if libre else None, f["gorro"],
                f["estampado"] if f["traje"] in ("casual", "remera_short", "buzo", "camisa") else None)
    R["ficha"] = f
    return R

def describir(f):
    b = f" + {f['barba']}" if f["barba"] else ""
    a = " + anteojos" if f["anteojos"] else ""
    g = f" + gorro {f['gorro']}" if f.get("gorro") else ""
    return f"#{f['id']}: {f['tipo']}, piel {f['piel']}, pelo {f['pelo'][0]} {f['pelo'][1]}{b}{a}, {f.get('traje', 'casual')}{g}"
