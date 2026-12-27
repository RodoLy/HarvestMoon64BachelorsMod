"""Ejecuta la Fiesta de las Flores entera con los bytes de la ROM y lo que le
añade el mod (mod/src/banco_baile.h y festivales.h): hablas con el alcalde, le
dices que no al rival y luego que sí, y bailáis. Prueba cada rival con cada rey
de la fiesta, cada diosa y cada situación (sin pareja, casado o prometido con él,
con otro rival o con una chica).

Uso: python prueba_baile.py <decomp>
"""
import itertools, re, sys
from multiprocessing import Pool
sys.path.insert(0, "herramientas")
from motor_escenas import carga, ejecuta
R, SYM = carga(sys.argv[1])
AM, FLAGS, SEXTO = SYM["npcAffection"], 0x802F5000, 0x802F5004
CAB, FES = open("mod/src/banco_baile.h", encoding="utf8").read(), open("mod/src/festivales.h", encoding="utf8").read()
SITIO = int(re.search(r"BANCO_BAILE_SITIO (0x\w+)", CAB)[1], 16)
NUEVO = bytes(int(x, 16) for x in re.findall(r"0x[0-9A-F]{2}\b", CAB.split("= {", 1)[1].split("};", 1)[0]))
ENTRADAS = [(int(a, 16), int(b, 16)) for a, b in re.findall(r"\{ (0x\w+), (0x\w+) \}", CAB.split("banco_baile_entradas")[1])]
CUES = [int(x, 16) for x in re.findall(r"0x([0-9A-F]+), NADIE_CAMBIA", FES)]
RESPUESTA = {0: 68, 1: 75, 2: 80, 3: 86, 4: 92}
SITUACIONES = ("soltero", "casado", "prometido", "otro rival", "chica")
assert len(ENTRADAS) == 5 and len(CUES) == 5


def banco(k, rey, situacion):
    """Lo que hace preparar_baile() de pretendientes.c."""
    d = bytearray(R[0x12FE90:0x134510]); assert len(d) >= SITIO; d[SITIO:] = NUEVO
    suyo = {"casado": k, "prometido": k, "otro rival": (k + 1) % 5}.get(situacion)
    for j in range(5):
        baila = (rey != j + 1) if situacion == "soltero" else suyo == j
        if baila: d[ENTRADAS[j][0]:ENTRADAS[j][0] + 2] = ENTRADAS[j][1].to_bytes(2, "big")
    if suyo is not None:
        for c in CUES: assert d[c] == d[c + 1] == 0; d[c + 1] = 255
    return d


def fiesta(k, rey, diosa, situacion, original=False, interes=0, cede=False):
    chica = (diosa + 1) % 4  # una que no es la diosa ni Karen
    d = bytearray(R[0x12FE90:0x134510]) if original else banco(k, rey, situacion)
    mem = {SYM["gCutsceneIndex"]: 950, SYM["gHarvestKing"]: rey, SYM["gFlowerFestivalGoddess"]: diosa, SYM["gSumGirlsWithHighAffection"]: interes}
    mem[SYM["gWife"]] = {"soltero": 255, "chica": (diosa + 2) % 5, "otro rival": 6 + (k + 1) % 5}.get(situacion, 6 + k)
    mem[SYM["lifeEventBits"]] = 2 ** 16 * 0 | (1 if situacion in ("casado", "otro rival", "chica") else 0)
    for i in range(48): mem[AM + i] = 230
    puede = not original and situacion != "chica" and situacion != "otro rival" and not (situacion == "soltero" and rey == k + 1)
    st = dict(fase=0, dichos=0)
    orden = [6] if cede else [6, 14 + k, 14 + k] if puede else [6, 14 + k, 1 + chica]

    def habla(cuadro, e, mem):
        f = mem.get(FLAGS, 0)
        if st["fase"] >= len(orden) or e != orden[st["fase"]] or f & 1 or not f & 2 or (st["fase"] and not f & 4): return False
        st["fase"] += 1
        return True

    def elige(dlg):
        if dlg == 0: return 1  # con la diosa, no
        assert dlg == 1, dlg
        st["dichos"] += 1
        return 1 if puede and st["dichos"] == 1 else 0

    return ejecuta(d, 8, mem, elige, habla, tope=9000), puede, chica


def caso(a):
    k, rey, diosa, situacion = a
    h, puede, chica = fiesta(k, rey, diosa, situacion, interes=diosa + 1 if situacion in ("casado", "prometido", "otro rival") else 0)
    if h[-1][0] != "FIN": return a, ["no acaba", h[-3:]]
    o, _, _ = fiesta(k, rey, diosa, situacion, original=True)
    # Al rey lo crea dos veces también el juego, y la segunda no hace nada.
    mal = [x for x in h if (x[0] in ("ERROR", "BUCLE") or x[0].startswith("AVISO")) and x not in o]
    textos = [x[3] for x in h if x[0] == "texto"]
    sube = [(x[1] - AM, x[2]) for x in h if x[0] == "sube" and x[2] == 10]
    i = next(j for j, x in enumerate(h) if x[0] == "sube" and x[2] == 10)
    baile = h[i:]
    if puede:
        if textos[-5:] != [110, 1, 110, 1, RESPUESTA[k]]: mal.append(("textos", textos))
        if sube != [(6 + k, 10)]: mal.append(("amistad", sube))
    else:
        if textos[-2:] != [110, 1] or RESPUESTA[k] not in [75 if t == 74 else t for t in textos]: mal.append(("textos", textos))
        if sube != [(chica, 10)]: mal.append(("amistad", sube))
    sale = sorted(x[2] for x in baile if x[0] == "pone" and x[2] != 0)
    pareja = 7 + k if puede else 1 + chica
    solo = rey == 0 or (puede and rey == k + 1)
    quienes = None if solo else {1: 7, 2: 8, 3: 9, 4: 10, 5: 11}.get(rey, "tendero")
    if sale.count(7 + k) != (1 if puede or quienes == 7 + k else 0): mal.append(("él sale", sale.count(7 + k), sale))
    if len(sale) != (5 if puede else 4) : mal.append(("personajes", sale))
    if not solo and quienes != "tendero" and quienes not in sale: mal.append(("falta el rey", sale))
    if not solo and diosa + 1 not in sale: mal.append(("falta la diosa", sale))
    # Vuelve siempre al mismo sitio y no se aleja más de 48.
    x = z = lejos = 0
    for y in baile:
        if y[0] == "mueve" and y[1] == (1 if puede else 1 + chica):
            x += y[2] * y[5]; z += y[4] * y[5]; lejos = max(lejos, abs(x), abs(z))
    if lejos > 48: mal.append(("se aleja", lejos))
    # Cuánto dura y qué queda en marcha al acabar, como en el baile con la chica.
    j = next(j for j, x in enumerate(o) if x[0] == "sube" and x[2] == 10)
    if o[-1][:2] != h[-1][:2]: mal.append(("acaba distinto", o[-1], h[-1]))
    if [e for e in h[-1][2] if e not in o[-1][2]]: mal.append(("ejecutores que quedan", o[-1][2], h[-1][2]))
    if puede and [x for x in baile if x[0] == "TOGGLE_PAUSE_ENTITY"] != [x for x in o[j:] if x[0] == "TOGGLE_PAUSE_ENTITY"]: mal.append(("pausa del jugador",))
    return a, mal


if __name__ == "__main__":
    casos = list(itertools.product(range(5), range(7), range(5), SITUACIONES))
    with Pool() as p: r = p.map(caso, casos, chunksize=16)
    malos = [x for x in r if x[1]]
    for x in malos[:12]: print("OJO", x)
    # Quien juega sin pareja y tiene una chica preferida que es la diosa: el rey le cede el baile, como siempre.
    for rey in range(1, 6):
        h, o = (fiesta(0, rey, 2, "soltero", original=x, interes=3, cede=True)[0] for x in (False, True))
        if h != o: malos.append(rey); print("OJO el rey cede", rey)
    print(len(casos) + 5, "casos;", len(malos), "mal")
