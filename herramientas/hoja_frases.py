"""Monta una hoja para repasar las frases del mod: cada una con el retrato del
juego que sale en ese momento, partida en páginas como en la caja de texto y con
su origen. Lee lo que escribe textos_pretendientes.py --hoja y los retratos de
retratos.py.

Uso (desde la raíz del repositorio): python hoja_frases.py <hoja.json> <retratos/> <salida.html> [--corazon | --fechas <fotos/>]
Con --corazon, solo los sucesos de corazón, escena por escena. Con --fechas, solo los
de la 0.7.0 (fechas señaladas, apuros y de casados), con una foto de cada uno.
"""
import base64
import html
import json
import re
import sys
from pathlib import Path

SECCIONES = {
    "Pedida y boda": {
        "txt_acepta": "Le das la pluma azul y acepta",
        "txt_rechaza": "Le das la pluma con poca amistad",
        "txt_prometido": "Prometidos, hasta el domingo",
    },
    "Casados": {"txt_casado": "En casa"},
    "Hijos": {
        "txt_hijos_espera": "Esperando al bebé",
        "txt_hijo_adopta": "La Diosa os pide que lo cuidéis: lo que contesta",
        "txt_hijo_dia": "El día que nace, con ella en la cama",
        "txt_hijo_nombre": "Al verlo: te pide el nombre",
        "txt_hijo_noche": "Esa noche, con el nombre puesto",
        "txt_hijo_duerme": "De noche, con el bebé en la cuna",
        "txt_hijo_ensena": "Le enseñas al bebé en brazos",
        "txt_hijos_chico": "Con menos de un mes",
        "txt_hijos_gatea": "Cuando gatea",
        "txt_hijos_anda": "Cuando ya anda",
        "txt_hijo_fiebre": "Noche de fiebre: te despierta",
        "txt_hijo_sarampion": "Noche de fiebre: viene alguien, y es sarampión",
        "txt_hijo_cuida": "Noche de fiebre: os apañáis solos",
    },
    "Cumpleaños y aniversario": {
        "txt_cena_pregunta": "La cena está hecha: te pregunta qué día es",
        "txt_cena_acierta": "Aciertas",
        "txt_cena_olvida": "No te acuerdas",
        "txt_cena_tuyo": "Tu cumpleaños (le vuelves a hablar)",
        "txt_cena_aniversario": "El aniversario (le vuelves a hablar)",
        "txt_cena_bebe": "El cumpleaños del bebé (le vuelves a hablar)",
        "txt_cena_suyo_dice": "Su cumpleaños: la primera vez que hablas con él",
        "txt_cena_suyo_regalo": "Su cumpleaños: le das un regalo",
    },
    "Noches de pareja": {
        "txt_noche_acepta": "Dices que sí",
        "txt_noche_rechaza": "Dices que no",
        "txt_noche_barcos_invita": "Barcos de bambú: te invita",
        "txt_noche_barcos_barco": "Barcos: te da el tuyo",
        "txt_noche_barcos_deseo": "Barcos: su deseo",
        "txt_noche_luna_invita": "Luna: te invita",
        "txt_noche_luna_mira": "Luna: mirándola",
        "txt_noche_luna_bebe": "Luna: mirándola, con el bebé",
        "txt_noche_estrellas_invita": "Noche estrellada: te invita",
        "txt_noche_estrellas_mira": "Noche estrellada: la estrella fugaz",
        "txt_noche_bengalas_invita": "Bengalas: te invita",
        "txt_noche_bengalas_si": "Bengalas: dices que sí",
        "txt_noche_bengalas_mira": "Bengalas: mirando los fuegos",
        "txt_noche_bengalas_enciende": "Bengalas: las enciende",
        "txt_noche_bengalas_fin": "Bengalas: al final",
        "txt_noche_luciernagas_casa": "Luciérnagas: volvéis a casa",
    },
    "Fiesta de las Flores": {"txt_baile": "Lo sacas a bailar", "txt_diosa_flores": "La diosa es Claire y él es su novio o marido"},
    "Final del juego": {
        "txt_final_llama": "Os llama a tu padre y a ti",
        "txt_final_padre": "Hace pasar a tu padre",
        "txt_final_faltan": "Lo mismo, con diez invitados",
        "txt_final_deseo": "De noche, sobre tu abuelo",
        "txt_final_palabras": "No entendiste sus palabras",
        "txt_final_averiguaste": "¿Lo averiguaste?",
        "txt_final_si_bebe": "Dices que sí, con hijo",
        "txt_final_si": "Dices que sí, sin hijo",
        "txt_final_no": "Dices que no",
        "txt_final_sol": "La última frase",
    },
}
# Los sucesos de corazón: cada escena con sus frases en orden; la pregunta y las
# respuestas, donde salen.
CORAZON = {
    "regalo": "1. Viene a la granja con algo hecho por él",
    "propio": "2. Lo suyo: le encuentras en su sitio",
    "confianza": "3. Lo que no cuenta a nadie",
    "salida": "4. Te invita a salir",
    "declara": "5. Te lo dice",
}
ANTES_DE_PREGUNTAR = {"Harris": 1, "Gray": 1, "Jeff": 1, "Cliff": 1, "Kai": 2}
CONTESTAS = {
    "Harris": {"no": "«No»", "para_mi": "«Is it for me?»"},
    "Gray": {"queda": "«I’ll stay»", "ya": "«I’ll stay»", "gracias": "«I’ll stay»", "adios": "«I’ll stay»", "va": "«I’ll go home»"},
    "Jeff": {"pica": "«OK»", "escapa": "«OK»", "te": "«OK»", "no": "«I’m busy»"},
    "Cliff": {"quien": "«Who are they?»", "toma": "«Here you are»"},
    "Kai": {"dilo": "«Tell him»", "prueba": "«Let me try it»", "rico": "«Let me try it»"},
}


def sucesos(q, grupos):
    from textos_pretendientes import CORAZON as TODAS, CORAZON_DECLARA_MENU
    i = RIVALES.index(q)
    frases = dict(zip(TODAS[q], grupos["txt_corazon"]))
    t = []
    for clave, titulo in CORAZON.items():
        t.append(f"<h3>{titulo}</h3><div class='reja'>")
        suyas = [(k[len(clave) + 1:], f) for k, f in frases.items() if k.startswith(clave + "_")]
        pregunta = [("te pregunta", grupos["txt_corazon_" + clave][0])] if clave in ("confianza", "salida") else []
        if clave == "confianza":
            n = ANTES_DE_PREGUNTAR[q]
            suyas = suyas[:n] + pregunta + [(CONTESTAS[q].get(k, "contestes lo que contestes"), f) for k, f in suyas[n:]]
        elif clave == "declara":
            si, no = (f"«{x}»" for x in CORAZON_DECLARA_MENU[i][1].split("\n")[::-1 if q == "Cliff" else 1])
            suyas = [("", f) for k, f in suyas if k not in ("si", "no", "adios")] + [("te pregunta", grupos["txt_corazon_declara"][0])] + [
                ({"si": si, "no": no, "adios": f"{si}, al irse"}[k], f) for k, f in sorted(suyas, key=lambda x: x[0] == "no") if k in ("si", "no", "adios")]
        elif clave == "salida":
            suyas = pregunta + [({"si": "«OK»", "no": "«I’m busy»"}.get(k, "ya allí, de noche"), f) for k, f in suyas]
        else:
            suyas = [("", f) for _, f in suyas]
        t += [tarjeta(f"{n}. {k}".strip(), *f) for n, (k, f) in enumerate(suyas, 1)]
        t.append("</div>")
    t.append("<h3>Si caes enfermo y te aprecia más que ninguna chica</h3><div class='reja'>")
    t += [tarjeta(k, *grupos[n][0]) for k, n in (("Al llegar", "txt_corazon_enfermo"), ("Al irse", "txt_corazon_enfermo_adios"))]
    return "".join(t) + "</div>"


# Los de la 0.7.0: título, cuándo, y sus frases en orden (de FECHAS, o de otro grupo).
FECHAS_TITULOS = (
    ("cumple", "Tu cumpleaños", "Viene a la granja con un regalo. Con más amistad añade algo.",
     (("hola", "Te felicita"), ("da", "Te lo da"), ("come", "Al probarlo"), ("mas", "Con más amistad"), ("adios", "Al irse"))),
    ("fuegos", "Fuegos artificiales (1 de verano)", "Viene a invitarte de día y esa noche los veis juntos.",
     (("?", "Te invita"), ("si", "Dices que sí"), ("no", "Dices que no"), ("antes", "Ya allí"), ("mira", "Mirándolos"), ("acaba", "Al acabar"), ("bengala", "Con las bengalas"))),
    ("gracias", "Acción de Gracias (10 de invierno)", "Viene con algo hecho por él.",
     (("da", "Te lo da"), ("come", "Al probarlo"), ("adios", "Al irse"))),
    ("estrellas", "Noche de las Estrellas (24 de invierno)", "Cada uno la pasa en un sitio suyo.",
     (("?", "Te invita"), ("si", "Dices que sí"), ("no", "Dices que no"), ("camino", "Al llegar"), ("te", "Te da té"), ("cielo", "Mirando el cielo"), ("deseo", "El deseo"))),
    ("alba", "Primer amanecer del año", "Te invita el 30 de invierno y subís a la montaña.",
     (("?", "Te invita"), ("si", "Dices que sí"), ("no", "Dices que no"), ("frio", "Esperando"), ("sol", "Sale el sol"), ("cartas", "Después"))),
    ("sueno", "El sueño", "Una noche sueñas con un niño que conociste de pequeña.", (("sueno", "Narrado, sin cara"),)),
    ("tobillo", "Se tuerce el tobillo", "Te lo encuentras y eliges: «Help him walk» o «Get somebody».",
     (("?", "Te lo encuentras"), ("a", "Le ayudas a andar"), ("b", "Buscas a alguien"), ("gracias", "Al final"))),
    ("malo", "Está enfermo y le ayudas", "Eliges: «Go to bed» o «I’ll help you».",
     (("?", "Te lo encuentras"), ("a", "Le mandas a la cama"), ("b", "Le ayudas"), ("gracias", "Al final"))),
    ("tarta", "Casados: cena de Acción de Gracias", "En la cocina, el 10 de invierno.", (("txt_tarta_da", "Te la da"), ("txt_tarta_come", "Después"))),
    ("cuida", "Casados: te cuida si caes en cama", "", (("txt_cuida", "Con la sopa"), ("txt_cuida_adios", "Al dejarte dormir"))),
    ("partera", "Casados: te levantas mal y vais a la partera", "Al noveno día de esperar un bebé (jugando como Claire). Antes no lo sabe nadie.",
     (("mal", "Al levantarte, sin cara"), ("vamos", "Lo que dice él"), ("bebe", "Cuando os lo dice la partera"))),
    ("se_va", "Casados: se va de casa y vas a buscarlo", "Solo si dejas de hacerle caso y la amistad baja de 100. Eliges: «Let’s go home» o «I’ll come later».",
     (("txt_nota", "La nota que deja"), ("txt_nota_bebe", "La nota, si hay bebé"), ("?", "Lo encuentras"), ("pena", "Te lo cuenta"), ("si", "«Let’s go home»"), ("no", "«I’ll come later»"))),
)


def fechas(q, grupos, fotos):
    from textos_fechas import FECHAS, PREGUNTAS, SUENOS
    i, suyas, t = RIVALES.index(q), dict(FECHAS[q]), []
    hechas = set()
    for clave, titulo, nota, frases in FECHAS_TITULOS:
        raiz = "vuelve" if clave == "se_va" else clave
        g = next(fotos.glob(f"{clave}_{q.lower()}.png"))
        t.append(f"<h3>{titulo}</h3><div class='suceso'><img alt='' src='data:image/png;base64,{base64.b64encode(g.read_bytes()).decode()}'><p class='nota'>{nota}</p></div><div class='reja'>")
        n = 0
        for k, cuando in frases:
            if k == "?":
                f = PREGUNTAS[raiz][i]
            elif k == "sueno":
                f = SUENOS[i]
            elif k.startswith("txt_"):
                f = grupos[k][0]
            elif f"{raiz}_{k}" in suyas:
                f = suyas[f"{raiz}_{k}"]
                hechas.add(f"{raiz}_{k}")
            else:
                continue
            n += 1
            if f[0] == "juego":
                f = grupos["txt_fechas"][list(suyas).index(f"{raiz}_{k}")]
            else:
                f = (f[0], f[2], f[1]) if not k.startswith("txt_") else f
            t.append(tarjeta(f"{n}. {cuando}", *f))
        t.append("</div>")
    assert hechas == set(suyas), set(suyas) - hechas
    return "".join(t)


PUEBLO = {
    "txt_cosecha_jeff": ["Fiesta de la Cosecha, si le dices que ha engordado"],
    "txt_baile_alcalde": ["El alcalde, si eres el rey de las Flores y no bailas con la diosa"],
    "txt_hijo_partera": ["La partera, el día que nace (con ella)"],
    "txt_hijo_diosa": ["La Diosa, al aparecer en casa", "La Diosa, con el bebé en brazos", "La Diosa, al dároslo"],
    "txt_hijo_papa": ["Tu hijo, cuando llama a tu marido"],
    "txt_vecinos": ["Duke, en la taberna", "Ellen", "La partera", "El repartidor", "El repartidor, el día que nace"],
}
RIVALES = ("Harris", "Gray", "Jeff", "Cliff", "Kai")
hoja = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
caras = Path(sys.argv[2])
usadas = {}


def cara(q, n):
    c = f"{q}_{n}"
    if c not in usadas:
        d = (caras / f"{c}.png").read_bytes()
        usadas[c] = base64.b64encode(d).decode(), int.from_bytes(d[16:20], "big"), int.from_bytes(d[20:24], "big")
    return f'<i class="r {c}" role="img" aria-label="{q} {n}"></i>'


def paginas(texto):
    """[(cara, [líneas])] como las va enseñando el juego."""
    actual, sal, lineas = None, [], []
    for trozo in re.split(r"(\[CHARACTER_AVATAR:\w+_\d+\]|\[WAIT_WITH_ICON\]|\[SOFTBREAK\]|\n)", texto):
        m = re.match(r"\[CHARACTER_AVATAR:(\w+)_(\d+)\]", trozo)
        if m:
            if any(x.strip() for x in lineas):
                sal.append((actual, lineas))
                lineas = []
            actual = (m[1], int(m[2]))
        elif trozo in ("\n", "[SOFTBREAK]"):
            if len(lineas) >= 3:
                sal.append((actual, lineas))
                lineas = []
            elif lineas:
                lineas.append("")
        elif trozo == "[WAIT_WITH_ICON]":
            sal.append((actual, lineas))
            lineas = []
        elif trozo:
            t = re.sub(r"\[WAIT:\d+\]", "", trozo)
            for var, v in (("PLAYER", "tu nombre"), ("BABY", "bebé"), ("WIFE", "tu marido")):
                t = t.replace(f"[{var}_NAME]", f"({v})")
            if lineas:
                lineas[-1] += t
            else:
                lineas = [t]
    if any(x.strip() for x in lineas):
        sal.append((actual, lineas))
    return sal


def tarjeta(titulo, clase, origen, texto):
    if clase == "mod" and origen.startswith("nuestra"):
        clase, origen = "nuestra", origen[len("nuestra"):].strip(" ;,")
    cajas = "".join(f'<div class="caja">{cara(*c) if c else ""}<pre>{html.escape(chr(10).join(x.strip() for x in l if x.strip()))}</pre></div>' for c, l in paginas(texto))
    etiqueta = {"original": "del juego, tal cual", "mod": "sale de", "nuestra": "nuestra"}[clase]
    return f'<section><h4>{html.escape(titulo)}</h4>{cajas}<p class="{clase}"><b>{etiqueta}</b> {html.escape(origen)}</p></section>'


def limpio(t):
    return re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", "", t.replace("[WAIT_WITH_ICON]", " "))).strip()


cuerpo, vistas = [], set()
for q in RIVALES:
    grupos = {}
    for nombre, quien, clase, origen, texto in hoja:
        if quien == q:
            grupos.setdefault(re.sub(rf"_{q.lower()}$", "", nombre), []).append((clase, origen, texto))
    if "--corazon" in sys.argv:
        cuerpo.append(f'<article id="{q}"><h2>{q}</h2>' + sucesos(q, grupos) + "</article>")
        continue
    if "--fechas" in sys.argv:
        cuerpo.append(f'<article id="{q}"><h2>{q}</h2>' + fechas(q, grupos, Path(sys.argv[sys.argv.index("--fechas") + 1])) + "</article>")
        continue
    t = [f'<article id="{q}"><h2>{q}</h2><p class="nota">Además se quedan {len(grupos["vale"])} frases suyas de cada día (estaciones, lluvia, su trabajo), que alternan con las de casado.</p>']
    for seccion, situaciones in SECCIONES.items():
        t.append(f'<h3>{seccion}</h3><div class="reja">')
        for nombre, titulo in situaciones.items():
            g = grupos[nombre]
            vistas.add(nombre)
            t += [tarjeta(titulo + (f", frase {i + 1}" if len(g) > 1 else ""), *f) for i, f in enumerate(g)]
        t.append("</div>")
    faltan = set(grupos) - vistas - {"vale", "txt_boda", "txt_hijo_adoptado", "txt_cosecha"}
    faltan = {n for n in faltan if not n.startswith(("txt_corazon", "txt_fechas", "txt_tarta", "txt_cuida", "txt_nota", "txt_menu", "txt_pide", "txt_sueno"))}
    if faltan:
        sys.exit(f"sin título: {sorted(faltan)}")
    cuerpo.append("".join(t) + "</article>")
t = ['<article id="Pueblo"><h2>El pueblo</h2><p class="nota">Lo que dicen los demás cuando estás casado con uno de ellos.</p><div class="reja">']
for nombre, titulos in PUEBLO.items():
    g = [x for x in hoja if x[0] == nombre]
    assert len(g) == len(titulos), nombre
    t += [tarjeta(titulo, *x[2:]) for titulo, x in zip(titulos, g)]
if "--corazon" in sys.argv:
    hoja = [x for x in hoja if x[0].startswith("txt_corazon")]
elif "--fechas" not in sys.argv:
    cuerpo.append("".join(t) + "</div></article>")

indice = "".join(f'<a href="#{q}">{q.replace("Pueblo", "El pueblo")}</a>' for q in RIVALES + (() if {"--corazon", "--fechas"} & set(sys.argv) else ("Pueblo",)))
retratos = "".join(f".{c}{{width:{w + w // 4}px;height:{h + h // 4}px;background-image:url(data:image/png;base64,{d})}}\n" for c, (d, w, h) in usadas.items())
Path(sys.argv[3]).write_text("""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Frases de los pretendientes</title>
<style>
body{margin:0;padding:0 20px 40px;background:#efe9dc;color:#2c241b;font:15px/1.4 Georgia,serif}
nav{position:sticky;top:0;display:flex;flex-wrap:wrap;gap:6px 16px;padding:10px 0;background:#efe9dc;font:600 15px system-ui,sans-serif}nav a{color:#6a4b2a}
article{scroll-margin-top:44px}
h2{margin:22px 0 4px;font-size:26px}h3{margin:20px 0 8px;font-size:18px;border-bottom:1px solid #d8cbb3}h4{margin:0 0 6px;font:600 13px/1.3 system-ui,sans-serif;color:#6a4b2a}
.nota{margin:0 0 12px;font:13px system-ui,sans-serif;color:#6b5f50}
.reja{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(330px,100%),1fr));gap:12px}
.suceso{display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin:0 0 12px}.suceso img{width:320px;max-width:100%;border-radius:6px}.suceso .nota{flex:1 1 240px;font-size:14px}
section{background:#fffdf7;border:1px solid #d8cbb3;border-radius:8px;padding:10px;break-inside:avoid}
.caja{display:flex;gap:10px;align-items:center;background:#3f5e8c;border:2px solid #e8d9a8;border-radius:8px;padding:5px 10px;margin:0 0 6px;min-height:62px}
.r{flex:none;background-size:100% 100%;image-rendering:pixelated}
pre{margin:0;color:#fff;font:600 15px/1.3 Consolas,"Courier New",monospace;white-space:pre-wrap}
p.original,p.mod,p.nuestra{margin:2px 0 0;font:12px/1.4 system-ui,sans-serif;color:#5d5245}
p b{display:inline-block;border-radius:4px;padding:0 6px;margin-right:4px;color:#fff}
.original b{background:#2f7d4f}.mod b{background:#8a6a2f}.nuestra b{background:#9b4638}
""" + retratos + "</style><nav>" + indice + "</nav>" + "".join(cuerpo) + "</html>", encoding="utf-8")
n = [x for x in hoja if x[0] not in ("vale", "txt_boda")]
print("hoja:", sys.argv[3], len(n), "frases:", sum(x[2] == "original" for x in n), "del juego tal cual,", sum(x[3].startswith("nuestra") for x in n), "nuestras")
