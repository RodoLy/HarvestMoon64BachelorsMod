"""Genera el trozo de escena del baile de la Fiesta de las Flores con un rival.

En el juego, cuando el alcalde dice que elijas pareja, si hablas con una chica
sale «Be my dance partner......» (Ask / Don't ask) y, si se lo pides, baila
contigo. Los rivales solo dicen una frase. Este trozo hace que con ellos salga
la misma pregunta; si se lo pides, te contesta con esa misma frase suya («I'm
not good at dancing.», «Dance? Sure, I'm pretty good at it!»...) y bailáis.

El trozo va detrás del banco de la fiesta (flowerFestival.cutscene) y usa sus
rutinas: la escena, la música, las demás parejas y el final son los del juego.
Los pasos de él están en pasos_baile.py.

El rey de la fiesta baila con la diosa. Si el rey es él o quien juega, van en
su lugar Basil y Lillia, como hace el juego cuando el rey elige a otra. Lo mismo
si la diosa es quien juega (5; lo pone el mod de la granjera, Farm Girl 1.0.5).

Uso (desde la raíz del repositorio):
  python3 -B herramientas/baile_rivales.py <decomp> <salida.cutscene>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pasos_baile import bucle

ORIGEN = "src/bytecode/cutscenes/flowerFestival.cutscene"
RIVALES = ["harris", "gray", "jeff", "cliff", "kai"]  # rey de la fiesta: 1 a 5
# «...... Hmphh» de Gray suena a que no: contesta con otra suya de la fiesta,
# «... Well, well.».
RESPUESTA = {74: 75}

t = open(f"{sys.argv[1]}/{ORIGEN}", encoding="utf-8").read()
frase = {}
for r in RIVALES:
    # .harris_talk: ... BRANCH_ON_SPECIAL_BIT 2, flags, .harris_talk_chosen
    m = re.search(rf"^\.{r}_talk:\n(?:    .*\n|#.*\n)*?    BRANCH_ON_SPECIAL_BIT 2, flags, (\.{r}_talk_\w+)\n", t, re.M)
    n = re.search(rf"^\{m[1]}:\n    INIT_MESSAGE_BOX_TYPE1 0, FLOWER_FESTIVAL_TEXT_INDEX, *(\d+)\n", t, re.M)
    frase[r] = RESPUESTA.get(int(n[1]), int(n[1]))
    t = t[:m.start(1)] + f".baile_{r}" + t[m.end(1):]
print("frases:", frase)

s = ["", "; ===== Bailar con un rival (herramientas/baile_rivales.py) ====="]
p = lambda *l: s.extend("    " + x for x in l)
for k, r in enumerate(RIVALES):
    s += ["", f".baile_{r}:"]
    p("SET_MESSAGE_INTERPOLATION -4, 0, 0",
      "SET_MESSAGE_BOX_ASSETS 0, 1, 0, 0",
      "SET_MESSAGE_BOX_VIEW_POSITION 0, 0, -64, 256",
      "INIT_MESSAGE_BOX_TYPE1 0, FLOWER_FESTIVAL_TEXT_INDEX, 110",
      "WAIT_MESSAGE_BOX_CLOSED 0",
      "INIT_DIALOGUE_SESSION 0, DIALOGUE_TEXT_49, 1",
      "WAIT_FOR_DIALOGUE_INPUT 0",
      "EXECUTE_SUBROUTINE .setup_message_box",
      f"BRANCH_ON_DIALOGUE 0, 0, .baile_{r}_si",
      "TOGGLE_PAUSE_ENTITY 0",
      "CLEAR_SPECIAL_BIT 0, flags",
      f"EXECUTE_SUBROUTINE .{r}_wait_loop")
    s += ["", f".baile_{r}_si:"]
    p(f"INIT_MESSAGE_BOX_TYPE1 0, FLOWER_FESTIVAL_TEXT_INDEX, {frase[r]}",
      "WAIT_MESSAGE_BOX_CLOSED 0",
      "RESET_MESSAGE_BOX_AVATAR 0",
      "DEACTIVATE_EXECUTOR 37",
      "CLEAR_SPECIAL_BIT 0, flags",
      f"UPDATE_U8_VALUE 10, 255, npcAffection[{r.upper()}]",
      "SET_AUDIO_SEQUENCE_VOLUME 0, 0, 4",
      "UPDATE_GLOBAL_RGBA 0, 0, 0, 0, 8",
      "WAIT_RGBA_FINISHED",
      # Sigue el ejecutor 1 (el de María), que es de los que quita el final del baile.
      "DEACTIVATE_EXECUTOR 1",
      f"SPAWN_EXECUTOR 1, .baile_{r}_pista",
      "EXECUTE_SUBROUTINE .wait_loop")
    s += ["", f".baile_{r}_pista:"]
    p(*[f"DEACTIVATE_EXECUTOR {n}" for n in (2, 3, 4, 5)],
      "EXECUTE_SUBROUTINE .deactivate_npc_slots",
      f"EXECUTE_SUBROUTINE .setup_{r}",
      f"BRANCH_U8_VAR_WITHIN_RANGE {k + 1}, {k + 1}, gHarvestKing, .baile_sin_rey",
      "EXECUTE_SUBROUTINE .baile_empieza")

s += ["", ".baile_empieza:"]
p("BRANCH_U8_VAR_WITHIN_RANGE KING_PLAYER, KING_PLAYER, gHarvestKing, .baile_sin_rey",
  "BRANCH_U8_VAR_WITHIN_RANGE 5, 5, gFlowerFestivalGoddess, .baile_sin_rey",
  "EXECUTE_SUBROUTINE .dance_spawn_npcs_main",
  "EXECUTE_SUBROUTINE .dance_music_start",
  "SET_OTHER_EXECUTOR_PTR 6, .dance_bachelor_wait",
  "SET_OTHER_EXECUTOR_PTR 7, .dance_goddess_partner_wait",
  "EXECUTE_SUBROUTINE .baile_alcalde")
s += ["", ".baile_sin_rey:"]
p("EXECUTE_SUBROUTINE .dance_spawn_npcs_alt",
  "EXECUTE_SUBROUTINE .dance_music_start",
  "SET_OTHER_EXECUTOR_PTR 6, .dance_basil_loop",
  "SET_OTHER_EXECUTOR_PTR 7, .dance_lillia_loop_alt")
s += ["", ".baile_alcalde:"]
p("SET_OTHER_EXECUTOR_PTR 8, .dance_mayor_loop",
  "SET_OTHER_EXECUTOR_PTR 9, .dance_lillia_loop")

s += ["", ".baile_bucle:"]
bucle(p, ".baile_bucle")
open(sys.argv[2], "w", encoding="utf-8").write(t.rstrip("\n") + "\n" + "\n".join(s) + "\n")
