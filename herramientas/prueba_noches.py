"""Ejecuta las noches de pareja con los bytes de la ROM y los cambios de
mod/src/festivales.h (los mismos que pone el mod), con cada marido y cada
respuesta, siguiendo las reglas de src/system/cutscene.c. La historia tiene que
salir igual que la original de Popuri de esposa, cambiando solo quien es él.

Uso: python prueba_noches.py <decomp>
"""
import itertools, re, struct, sys
from multiprocessing import Pool
from motor_escenas import carga, ejecuta, u16, u32
R, SYM = carga(sys.argv[1])
AM = SYM["npcAffection"]
BANCO = {"granja": (0x100180, 0x109920, 0x40F8), "monte": (0x10F980, 0x115310, 4), "luciernagas": (0x136930, 0x1385E0, 8), "final": (0x14B8F0, 0x150120, 4)}
CARGA, CARGA_ANDA, BESO_CLIFF = 56, 64, 26
CAB = open("mod/src/festivales.h", encoding="utf8").read()


def banco(n, marido):
    a, z, _ = BANCO[n]; d = bytearray(R[a:z])
    if marido is None: return d
    k = marido - 6
    for o, t, v in re.findall(r"\{ 0x([0-9A-F]+), (\w+), (\d+) \}", re.search(rf"cambios_{n}\[\d+\] = (.*);", CAB)[1]):
        o, v = int(o, 16), int(v)
        if t == "PAREJA": assert d[o] == d[o+1] == 1; d[o] = d[o+1] = marido
        elif t == "DIBUJO": assert u16(d, o) == 2; d[o:o+2] = struct.pack(">H", 7 + k)
        elif t == "AMISTAD": assert u32(d, o) == AM + 1; d[o:o+4] = struct.pack(">I", AM + marido)
        elif t == "POSE": assert u16(d, o) in (37, 38); d[o:o+4] = struct.pack(">HH", 38, v)
        elif t == "ESPERA": assert u16(d, o) == 65; d[o:o+4] = struct.pack(">HH", 4, v)
        elif t == "NO_VIENE":
            assert u16(d, o) == 20
            if u32(d, o + 4) == AM + marido: d[o+2], d[o+3] = 255, 0
        elif t == "BRAZOS": assert u16(d, o) == 15 and u16(d, o+10) == 122 and u16(d, o+12) == 132; d[o+10:o+14] = struct.pack(">HH", CARGA, CARGA_ANDA)
        elif t == "BESO":
            assert (u16(d, o), u16(d, o+2), u16(d, o+4)) == (37, 142, 65)
            if marido == 9: d[o+2:o+4] = struct.pack(">H", BESO_CLIFF)
            else: d[o:o+8] = struct.pack(">HHHH", 38, CARGA, 4, 60)
        elif t == "EJECUTOR": assert u16(d, o) == 8; d[o:o+2] = struct.pack(">H", 12 + k)
        elif t == "SE_QUEDA": assert u16(d, o + 4*k) == 12 + k; d[o+4*k:o+4*k+2] = struct.pack(">H", 8)
    return d


def corre(n, escena, pareja, marido, elige, otros={}):
    d = banco(n, marido); mem = {}
    pon = lambda s, v: mem.__setitem__(SYM[s], v)
    pon("gWife", pareja); pon("gCutsceneIndex", escena); pon("gHour", 18); pon("lifeEventBits", 1)
    for i in range(48): mem[AM + i] = 230
    for s, v in otros.items(): mem[s if isinstance(s, int) else SYM[s]] = v
    habla = lambda cuadro, e, mem: cuadro % 40 == 39 and n != "luciernagas"
    # Quién lo pone y cuándo no hace falta para comparar.
    return [x[:3] if x[0] == "pone" else x[:2] if x[0] == "FIN" else x for x in ejecuta(d, BANCO[n][2], mem, elige, habla)
            if x[0] not in ("mueve", "PAUSE_ENTITY", "TOGGLE_PAUSE_ENTITY")]


# Sin bebé, la 251 cambia el ejecutor 2 aunque no exista (también la original).
def raros(h):
    return [x for x in h if x[0] in ("AVISO", "ERROR", "BUCLE", "SIN FIN", "AVISO ya hay ejecutor") or (x[0] == "AVISO sin ejecutor" and x[1] != 2)]


# Bengalas: las poses de Popuri (ejecutor 0) que tu marido hace de pie.
# Las poses de Popuri con las bengalas y las de él en su lugar: mira al cielo de
# pie, las saca como un regalo (16) y sujeta la suya con los brazos por delante.
# En los barcos y la luna, el bebé pequeño va en brazos (ejecutor 1, pose 122).
SUYAS = {("pose", 0, 37, 52): 0, ("pose", 0, 37, 54): 0, ("pose", 0, 38, 106): 16, ("pose", 0, 38, 25): CARGA, ("pose", 1, 38, 122): CARGA}


def sin_poses(h):
    return [(*x[:2], 38, SUYAS[x]) if x in SUYAS else x for x in h]


def como_popuri(h, m, n):
    o = []
    for x in h:
        if x[0] == "pone" and x[2] == m + 1 and n != "luciernagas": x = (x[0], x[1], 2)
        if x[0] == "sube" and x[1] == AM + m: x = (x[0], AM + 1, x[2])
        if n == "monte" and x == ("pose", 1, 38, 0): x = ("pose", 1, 37, 54)
        if n == "luciernagas":
            # El que vuelve contigo es él, con su propio ejecutor; Popuri se va con los demás.
            x = tuple({12 + m - 6: 8, 8: 12 + m - 6}.get(v, v) if i == 1 and x[0] in ("texto", "anda", "sitio", "pose", "quita", "fin ejecutor") else v for i, v in enumerate(x))
        o.append(x)
    return o


# --- El final (1553) ---------------------------------------------------------
# Con tu marido tiene que salir como con Popuri de esposa. Para comparar, en la
# original él no es invitado (amistad 100) y con él no lo es Popuri.
def final_como_popuri(h, m):
    o = []
    for x in h:
        if x[0] == "pone" and x[1] in (24, 25) and x[2] == m + 1: x = (x[0], x[1], 2)
        if x[0] == "poses" and x[2:] == (CARGA, CARGA_ANDA): x = (x[0], x[1], 122, 132)
        o.append(x)
    return o


def suyas(h):  # las poses que cambian, en las dos versiones
    p = {("pose", 2, 37, 55): 0, ("pose", 2, 38, 0): 0, ("pose", 2, 37, 53): 1, ("pose", 2, 38, 16): 1, ("pose", 2, 37, 142): 2, ("pose", 2, 38, CARGA): 2, ("pose", 2, 37, BESO_CLIFF): 2}
    return [("pose suya", p[x]) if x in p else x for x in h]


def caso_noche(a):
    n, escena, r, edad = a; sal = []; mal = total = 0
    print = lambda *x: sal.append(" ".join(map(str, x)))
    otros = {} if edad is None else {BEBE: 3, "gBabyAge": edad}
    base = corre(n, escena, 1, None, r, otros)
    dice = [x[3] for x in base if x[0] == "texto"]
    print(n, escena, "respuesta", r, "" if edad is None else f"bebé de {edad} días", "| textos", dice[-6:], "| acaba", base[-1])
    if base[-1][0] != "FIN" or raros(base): mal += 1; print("   OJO original:", raros(base), base[-3:])
    for m in range(6, 11):
        total += 1; h = corre(n, escena, m, m, r, otros); c = como_popuri(h, m, n)
        if n == "luciernagas":  # el arranque es igual para todos: se compara desde la despedida
            i = max(j for j, x in enumerate(base) if x[0] == "quita" and x[1] == 33); g = max(j for j, x in enumerate(c) if x[0] == "quita" and x[1] == 33)
            b2, c = base[i:], c[g:]
        else: b2 = sin_poses(base) if escena in (240, 251, 252) else base
        if c != b2:
            mal += 1; j = next((j for j, (p, q) in enumerate(zip(b2, c)) if p != q), min(len(b2), len(c)))
            print("   DISTINTO marido", m, "paso", j, b2[j-1:j+3], c[j-1:j+3])
    return total, mal, sal


BEBE = SYM["lifeEventBits"]


def caso_final(a):
    (bebe, edad), gente, r, oro, m = a; sal = []; mal = 0
    print = lambda *x: sal.append(" ".join(map(str, x)))
    otros = {"gGold": oro, "gHappiness": 250 if oro else 0, "gBabyAge": edad, BEBE: 1 | bebe << 1}
    otros.update({AM + i: gente for i in range(48)})
    a = corre("final", 1553, 1, None, r, {**otros, AM + m: 100})
    b = corre("final", 1553, m, m, r, {**otros, AM + 1: 100, AM + m: 230})
    if m == 6: print("final: bebé", edad if bebe else "no", "| amistad del pueblo", gente, "| respuesta", r, "| textos", [x[3] for x in a if x[0] == "texto"], "|", a[-1])
    x, y = suyas(a), suyas(final_como_popuri(b, m))
    if a[-1][0] != "FIN" or raros(b): mal += 1; print("   OJO", m, raros(b), b[-3:])
    if x != y:
        mal += 1; j = next((j for j, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
        print("   DISTINTO marido", m, "paso", j, x[max(0, j-2):j+3], y[max(0, j-2):j+3])
    # Y con todo el pueblo amigo, él sale una vez en cada parte y no como invitado.
    # Que venga Popuri de invitada no depende de quién sea él.
    veces = [x for x in corre("final", 1553, m, m, r, {**otros, AM + m: 255}) if x[0] == "pone" and x[2] == m + 1]
    if [x[1] for x in veces] != [24, 25]: mal += 1; print("   REPETIDO", m, veces)
    return 1, mal, sal


if __name__ == "__main__":
    noches = [(n, e, r, edad) for n, e, k in (("granja", 240, 2), ("granja", 161, 2), ("granja", 162, 2), ("granja", 245, 2), ("granja", 251, 3), ("granja", 252, 1), ("monte", 305, 1), ("luciernagas", 1050, 1)) for r in range(k)
              for edad in ((None, 10, 60, 130) if e in (251, 252) else (None, 10))]
    finales = list(itertools.product(((0, 0), (1, 10), (1, 60), (1, 130)), (0, 100, 230), (0, 1), (0, 2000000), range(6, 11)))
    with Pool() as p:
        r = p.map(caso_noche, noches, chunksize=1) + p.map(caso_final, finales, chunksize=4)
    for x in r:
        for l in x[2]: print(l)
    print(sum(x[0] for x in r), "casos;", sum(x[1] for x in r), "mal")
