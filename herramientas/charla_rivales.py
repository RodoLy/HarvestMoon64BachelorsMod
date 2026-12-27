"""Mensajes de charla diaria de cada rival, sacados de sus bancos de diálogo
de la decomp. Son los que el mod cambia por frases de casado cuando ese rival
es tu marido.

Desde la entrada (segmento 0) se siguen solo:
  - las ramas por variable (afecto, hora, tiempo, día de la semana...);
  - la rama de «ya hablasteis hoy» (bit que se pone justo en la línea
    siguiente);
  - lo que cuelga de ellas (saltos y ramas), sin volver a la entrada ni ir
    al final (.fallthrough) ni a la presentación.
Quedan fuera la pluma azul, las invitaciones a festivales y los sucesos
marcados con bits especiales.

Uso: python3 charla_rivales.py <decomp>/src/bytecode/dialogues [--c]
"""
import re
import sys

RIVALES = ["harris", "gray", "jeff", "cliff", "kai"]

# Mensajes que ya cambia el mod de la granjera (hm64_granjera_btn, textos en
# femenino). Los dos mods cambian el texto al volver de initializeMessageBox y
# no se sabe cuál va después; para no pisarse, este mod deja estos tal cual.
DE_LA_GRANJERA = {"gray": {16, 17}, "jeff": {45, 47}, "cliff": {19}}

# La pregunta de Gray con tres respuestas (amistad de 51 a 150: si tu marido
# llega ahí, está enfadado) y lo que contesta: se queda como en el juego, que
# una frase de casado no pega con el menú.
CON_MENU = {"gray": {7, 10, 11, 12, 13, 14, 15, 18, 19, 21}}

# Sucesos en los que habla de su chica como si fuera a por ella: Cliff y Kai el
# día de Acción de Gracias; Kai cuando se anima a hablarle al padre de Karen.
DE_SU_CHICA = {"cliff": {77}, "kai": {27, 29, 43}}


def leer(ruta):
    alias = {}
    segs = {}
    orden = []
    actual = None
    for linea in open(ruta, encoding="utf-8"):
        linea = linea.split(";")[0].rstrip()
        m = re.match(r"\.define \.(\w+) (\d+)", linea)
        if m:
            alias[m.group(1)] = "segment_" + m.group(2)
            continue
        m = re.match(r"^\.(\w+):", linea)
        if m:
            actual = alias.get(m.group(1), m.group(1))
            segs[actual] = []
            orden.append(actual)
            continue
        if actual and linea.strip():
            segs[actual].append(linea.strip())
    return alias, segs, orden


def destino(nombre, alias):
    nombre = nombre.lstrip(".")
    return alias.get(nombre, nombre)


def main():
    base = sys.argv[1]
    salida_c = "--c" in sys.argv
    for r in RIVALES:
        alias, segs, orden = leer(f"{base}/{r}Dialogue.dialogue")
        entrada = orden[0]
        fin = alias.get("fallthrough", "segment_15")
        intro = alias.get("introduction")
        textos = {}
        pendientes = []
        lineas = segs[entrada]
        for i, l in enumerate(lineas):
            t = l.split(None, 1)
            if t[0] == "DIALOGUE_VARIABLE_BRANCH":
                pendientes.append(destino(t[1].split(",")[-1].strip(), alias))
            elif t[0] == "SPECIAL_DIALOGUE_BIT_BRANCH" and i + 1 < len(lineas):
                bit = t[1].split(",")[0].strip()
                if lineas[i + 1] == f"SET_SPECIAL_DIALOGUE_BIT {bit}":
                    pendientes.append(destino(t[1].split(",")[-1].strip(), alias))
            elif t[0] == "JUMP_TO_DIALOGUE":
                pendientes.append(destino(t[1], alias))
        vistos = set()
        while pendientes:
            s = pendientes.pop()
            if s in vistos or s in (entrada, fin, intro) or s not in segs:
                continue
            vistos.add(s)
            for l in segs[s]:
                t = l.split(None, 1)
                if t[0] == "SHOW_TEXT":
                    textos[int(t[1])] = s
                elif t[0].endswith("_BRANCH"):
                    args = [a.strip() for a in t[1].split(",")]
                    if args[-2].isdigit():
                        textos[int(args[-2])] = s
                    pendientes.append(destino(args[-1], alias))
                elif t[0] == "JUMP_TO_DIALOGUE":
                    pendientes.append(destino(t[1], alias))
        for n in DE_LA_GRANJERA.get(r, set()) | CON_MENU.get(r, set()):
            textos.pop(n, None)
        textos.update({n: "suceso" for n in DE_SU_CHICA.get(r, ())})
        if salida_c:
            print(f"// {r}: segmentos {sorted(vistos)}")
            print(f"static const u8 charla_{r}[] = {{ " + ", ".join(str(x) for x in sorted(textos)) + ", 0xFF };")
        else:
            print(r, sorted(vistos))
            print("   ", sorted(textos))


main()
