"""Cómo se escribe un texto del mod (lo usan textos_pretendientes.py y textos_fechas.py)."""
import re

RIVALES = ["Harris", "Gray", "Jeff", "Cliff", "Kai"]
W = "[WAIT_WITH_ICON]"


def juego(banco, n):
    """Una frase del juego, tal cual y con su cara: se lee de la ROM."""
    return ("juego", banco, n)


def di(rival, texto, origen):
    """Un texto del mod. | cambia de línea, // de página, <n> de cara y <*> pone el
    emblema del juego, que sale en lo que no es hablar: «(Looks happy)»."""
    texto = texto.replace("<*>", "[CHARACTER_AVATAR:PLAYER_ENGRAVING_LOGO_1]")
    texto = re.sub(r"<(\d)>", lambda m: f"[CHARACTER_AVATAR:{rival.upper()}_{m[1]}]", texto)
    texto = texto.replace(" // ", W + "\n").replace("|", "\n").replace("'", "’")
    return ("mod", texto + " ", origen)


def H(t, o): return di("Harris", t, o)
def G(t, o): return di("Gray", t, o)
def J(t, o): return di("Jeff", t, o)
def C(t, o): return di("Cliff", t, o)
def K(t, o): return di("Kai", t, o)


def narra(texto, origen):
    """Lo que no dice nadie: sin cara, como los sueños y las notas del juego."""
    return di("nadie", texto, origen)
