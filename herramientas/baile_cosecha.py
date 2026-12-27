"""Genera el trozo de escena de la Fiesta de la Cosecha (otoño 12) para un rival.

En el juego, cuando el alcalde anuncia al rey y empieza el baile, al hablar con
una chica sale el menú «Ask / Do not ask» y, si se lo pides, baila contigo. Los
rivales solo repiten su frase. Con este trozo sale con ellos el mismo menú y
bailáis; la música, las demás parejas y el final son los del juego.

Además, tu marido dice ahí lo que el juego ya tiene escrito para cuando está
casado (Gray 13, Jeff 16, Kai 71), la primera o la segunda vez que le hablas; y
Kai viene aunque Karen se haya ido del pueblo.

El trozo va detrás del banco de la fiesta (harvestFestival.cutscene). En la parte
original solo cambia a dónde se salta al hablarle a cada uno (y, si Karen se ha
ido, quién más viene). pretendientes.c los enlaza.

Uso (desde la raíz del repositorio):
  python3 -B herramientas/baile_cosecha.py <decomp> <salida.cutscene>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pasos_baile import bucle

ORIGEN = "src/bytecode/cutscenes/harvestFestival.cutscene"
# Personaje: (ejecutor y entidad, bit de var1 «hoy ya le has hablado»)
RIVALES = {"harris": (12, 11), "gray": (13, 12), "jeff": (14, 13), "cliff": (15, 14), "kai": (16, 15)}
GWIFE = {"harris": 6, "gray": 7, "jeff": 8, "cliff": 9, "kai": 10}
# Su frase de casado, si es tu marido: la primera vez que le hablas («nueva») o
# desde la segunda («luego»).
CASADO = {"gray": ("luego", ".gray_talk_look_healthy"), "jeff": ("nueva", ".jeff_dialogue_prompt"), "kai": ("nueva", ".kai_talk_drink_wine")}

t = open(f"{sys.argv[1]}/{ORIGEN}", encoding="utf-8").read()


def cambia(viejo, nuevo):
    global t
    assert t.count(viejo) == 1, (t.count(viejo), viejo)
    t = t.replace(viejo, nuevo)


cambia("BRANCH_ON_SPECIAL_BIT 15, lifeEventBits[1], .spawn_remaining_npcs", "BRANCH_ON_SPECIAL_BIT 15, lifeEventBits[1], .cosecha_sin_karen")
for r in RIVALES:
    cambia(f"SET_CALLBACK_ROUTINE 0, 32768, .{r}_on_interact", f"SET_CALLBACK_ROUTINE 0, 32768, .cosecha_{r}")

s = ["", "; ===== La Fiesta de la Cosecha con un rival (herramientas/baile_cosecha.py) ====="]
p = lambda *l: s.extend("    " + x for x in l)
eti = lambda e: s.extend(["", f"{e}:"])

eti(".cosecha_sin_karen")
p("BRANCH_U8_VAR_WITHIN_RANGE 10, 10, gWife, .cosecha_viene_kai", "EXECUTE_SUBROUTINE .spawn_remaining_npcs")
eti(".cosecha_viene_kai")
p("SPAWN_EXECUTOR 16, .kai_setup", "RETURN_FROM_SUBROUTINE")

for r, (ent, bit) in RIVALES.items():
    N = r.upper()
    eti(f".cosecha_{r}")
    p(f"BRANCH_ON_SPECIAL_BIT 0, var0, .cosecha_{r}_pide")
    if r in CASADO:
        p(f"BRANCH_U8_VAR_WITHIN_RANGE {GWIFE[r]}, {GWIFE[r]}, gWife, .cosecha_{r}_tuyo")
    p(f"EXECUTE_SUBROUTINE .{r}_on_interact")
    if r in CASADO:
        cuando, frase = CASADO[r]
        eti(f".cosecha_{r}_tuyo")
        p(f"BRANCH_ON_SPECIAL_BIT MARRIED, lifeEventBits[0], .cosecha_{r}_marido", f"EXECUTE_SUBROUTINE .{r}_on_interact")
        eti(f".cosecha_{r}_marido")
        if cuando == "nueva":
            p(f"BRANCH_ON_SPECIAL_BIT {bit}, var1, .{r}_dialogue_dispatch", f"UPDATE_U8_VALUE 2, 255, npcAffection[{N}]", f"SET_SPECIAL_BIT {bit}, var1",
              f"EXECUTE_SUBROUTINE .cosecha_{r}_frase")
        else:
            p(f"BRANCH_ON_SPECIAL_BIT {bit}, var1, .cosecha_{r}_frase", f"EXECUTE_SUBROUTINE .{r}_on_interact")
        eti(f".cosecha_{r}_frase")
        p("PAUSE_ENTITY 0", "FLIP_ENTITY_DIRECTION 0", "EXECUTE_SUBROUTINE .setup_message_box", "SET_SPECIAL_BIT 6, var0", f"EXECUTE_SUBROUTINE {frase}")
    eti(f".cosecha_{r}_pide")
    p("PAUSE_ENTITY 0", "FLIP_ENTITY_DIRECTION 0", "EXECUTE_SUBROUTINE .setup_message_box",
      "INIT_DIALOGUE_SESSION 0, DIALOGUE_TEXT_56, 3",
      "WAIT_FOR_DIALOGUE_INPUT 0",
      f"BRANCH_ON_DIALOGUE 0, 0, .cosecha_{r}_si",
      "TOGGLE_PAUSE_ENTITY 0",
      f"EXECUTE_SUBROUTINE .{r}_wait")
    eti(f".cosecha_{r}_si")
    p(f"UPDATE_U8_VALUE 10, 255, npcAffection[{N}]",
      "SET_AUDIO_SEQUENCE_VOLUME 0, 0, 4",
      "UPDATE_GLOBAL_RGBA 0, 0, 0, 0, 8",
      "WAIT_RGBA_FINISHED",
      # Sigue el ejecutor 1 (el de María), que es de los que quita el final del baile.
      "DEACTIVATE_EXECUTOR 1",
      f"SPAWN_EXECUTOR 1, .cosecha_{r}_pista",
      "EXECUTE_SUBROUTINE .wait_loop")
    eti(f".cosecha_{r}_pista")
    p(*[f"DEACTIVATE_EXECUTOR {n}" for n in (2, 3, 4, 5)],
      "EXECUTE_SUBROUTINE .deactivate_non_dancer_npcs",
      f"SETUP_ENTITY {ent}, ENTITY_ASSET_{N}, 1",
      f"SET_ENTITY_ANIMATIONS {ent}, 0, 8, 0, 0, 0, 0",
      "SET_BEHAVIOR_FLAGS 0",
      "EXECUTE_SUBROUTINE .cosecha_baila")

eti(".cosecha_baila")
p("EXECUTE_SUBROUTINE .restore_player_post_fade", "EXECUTE_SUBROUTINE .start_dance_phase")
eti(".cosecha_bucle")
bucle(p, ".cosecha_bucle")
open(sys.argv[2], "w", encoding="utf-8").write(t.rstrip("\n") + "\n" + "\n".join(s) + "\n")
