"""Genera el banco de escenas de la boda con un rival de novio.

Parte del banco del pueblo de la decomp (village1Cutscenes.cutscene) y:
  - se queda solo con las bodas (escenas 400 a 409); el resto del banco no
    hace falta, porque este banco solo se carga para la boda con él;
  - las escenas 400 a 404 pasan a ser «boda con el rival de esa chica»
    (400 Harris, 401 Gray, 402 Jeff, 403 Cliff, 404 Kai): el mod pone
    gCutsceneIndex = 400 + (gWife - 6) y así el juego termina la escena como
    una boda propia (END_OF_DAY_1);
  - cada una es la boda del rival con su chica (405 a 409) con dos cambios:
      * en el sitio de la novia está el jugador, con sus animaciones de boda
        (476 de pie, 478 andando, 477 de pie mirando al otro). La 477 mira al
        este; el mod la pinta en espejo (pretendientes.c) para que mire al
        oeste, hacia él;
      * en el sitio del jugador invitado (ejecutor 7) está la chica del rival,
        aplaudiendo como las chicas invitadas de las demás bodas (38 y 42).
        Si Karen se fue del pueblo, en su lugar va la mujer del alcalde;
  - el final es el de la boda propia: fundido y «Married with ...» (textos 0
    a 4 del banco de textos del pueblo, que el mod cambia por el nombre de él).

Uso (desde la raíz del repositorio):
  python3 -B herramientas/boda_marido.py <decomp> <salida.cutscene>
"""
import re
import sys

ORIGEN = "src/bytecode/cutscenes/village1Cutscenes.cutscene"

# Por chica (0 Maria ... 4 Karen): datos de la boda de su rival (405 + chica).
CHICAS = ["MARIA", "POPURI", "ELLI", "ANN", "KAREN"]
NOVIO_PREPARA = [".executor_11_11AB94", ".executor_11_11AF98", ".executor_11_11B134", ".executor_11_11B2FC", ".executor_11_11B4BC"]
NOVIO_ANDA = [".executor_11_11ABC8", ".executor_11_11AFCC", ".executor_11_11B168", ".executor_11_11B32C", ".executor_11_11B4F0"]
NOVIO_BESA = [".executor_11_11ABDC", ".executor_11_11AFE0", ".executor_11_11B17C", ".executor_11_11B33C", ".executor_11_11B504"]
INVITADOS = [  # ejecutores 9, 10, 12 y 13
    [".executor_9_11A03C", ".executor_10_11A068", ".executor_12_11A0C0", ".executor_13_11A0EC"],
    [".executor_9_11A25C", ".executor_10_11A288", ".executor_12_11A0C0", ".executor_13_11AFE8"],
    [".executor_9_11B184", ".executor_10_11B1B0", ".executor_12_11A524", ".executor_13_11A0EC"],
    [".executor_9_11A6C0", ".executor_10_11A6EC", ".executor_12_11B344", ".executor_13_11B370"],
    [".executor_9_11A900", ".executor_10_11A92C", ".executor_12_11B50C", ".executor_13_11A9B0"],
]
# Lo que hacen los invitados 9, 10, 12 y 13 tras el beso en las escenas 405 a
# 409 (tablas .wedding_slotN_guest_dispatch del banco).
APLAUSOS = [
    [".branch_119790", ".branch_119798", ".branch_1197B0", ".branch_1197C0"],
    [".branch_11A338", ".branch_11A33C", ".branch_1197B0", ".branch_119798"],
    [".branch_11A558", ".branch_11A568", ".branch_11A578", ".branch_1197C0"],
    [".branch_11A79C", ".branch_11A34C", ".branch_11A7A4", ".branch_11A568"],
    [".branch_11A9DC", ".branch_11A9E4", ".branch_119798", ".branch_11A9F4"],
]
KAREN = 4
KAREN_GONE_EN_LIFE1 = 47 - 32  # lifeEventBits[1], bit 15

ESPERA_BESO = 60  # frames entre el beso de él y la reacción de los invitados


def escena(k):
    i9, i10, i12, i13 = INVITADOS[k]
    a9, a10, a12, a13 = APLAUSOS[k]
    t = f"""
; ----- Boda con el rival de {CHICAS[k].capitalize()} de novio (gCutsceneIndex {400 + k}) -----

.marido_{400 + k}:
    SET_SPECIAL_BIT 31, gCutsceneCompletionFlags
    STOP_SEQUENCE_WITH_FADE 0, 8
    IDLE_WHILE_SEQUENCE_PLAYING 0
    SET_AUDIO_SEQUENCE 0, _weddingSegmentRomStart, _weddingSegmentRomEnd
    SET_AUDIO_SEQUENCE_VOLUME 0, 128, 128
    UPDATE_U8_VALUE 30, 255, gHappiness
    SET_SPECIAL_BIT 15, gCutsceneCompletionFlags
    SET_SPECIAL_BIT 12, gCutsceneCompletionFlags
    SPAWN_EXECUTOR 1, .marido_{400 + k}_jugador
    SPAWN_EXECUTOR 11, {NOVIO_PREPARA[k]}
    SPAWN_EXECUTOR 2, .wedding_mayor_setup
    SPAWN_EXECUTOR 3, .wedding_pastor_setup
    SPAWN_EXECUTOR 4, .wedding_kent_setup
    SPAWN_EXECUTOR 5, .wedding_stu_setup
    SPAWN_EXECUTOR 6, .wedding_may_setup
    SPAWN_EXECUTOR 8, .wedding_photographer_setup
    SPAWN_EXECUTOR 9, {i9}
    SPAWN_EXECUTOR 10, {i10}
    SPAWN_EXECUTOR 7, .marido_{400 + k}_invitada
    SPAWN_EXECUTOR 12, {i12}
    SPAWN_EXECUTOR 13, {i13}
    SPAWN_EXECUTOR 14, .wedding_camera_setup
    DEACTIVATE_SELF

.marido_{400 + k}_jugador:
    EXECUTE_SUBROUTINE .setup_player
    SET_BEHAVIOR_FLAGS 0
    SET_ENTITY_NON_COLLIDABLE
    SET_ENTITY_PHYSICS_FLAGS 0
    SET_COORDINATES -64, 96, -136
    SET_ASSET_ROTATION 0
    SET_ENTITY_ANIMATION PLAYER_ANIMATION_WEDDING_STAND_SW
    SET_WAIT_FRAMES 1
    UPDATE_GLOBAL_RGBA 255, 255, 255, 255, 8
    WAIT_RGBA_FINISHED
    SET_WAIT_FRAMES 120
    SET_OTHER_EXECUTOR_PTR 11, {NOVIO_ANDA[k]}
    SET_OTHER_EXECUTOR_PTR 14, .executor_14_11ABE4
    SET_ENTITY_ANIMATION PLAYER_ANIMATION_WEDDING_WALKING_SW
    SET_FRAME_DELTA 0, 0, 1, 64
    SET_ENTITY_ANIMATION PLAYER_ANIMATION_WEDDING_STAND_SW
    SET_WAIT_FRAMES 30
    SET_ENTITY_ANIMATION PLAYER_ANIMATION_WEDDING_STANDING_E
    SET_WAIT_FRAMES 30
    SET_OTHER_EXECUTOR_PTR 11, {NOVIO_BESA[k]}
    SET_WAIT_FRAMES 16
    SET_OTHER_EXECUTOR_PTR 4, .executor_4_1197D0
    SET_OTHER_EXECUTOR_PTR 5, .executor_5_1197D8
    SET_OTHER_EXECUTOR_PTR 6, .executor_6_1197EC
    SET_WAIT_FRAMES {ESPERA_BESO}
    SET_OTHER_EXECUTOR_PTR 2, .executor_2_1197C8
    SET_OTHER_EXECUTOR_PTR 9, {a9}
    SET_OTHER_EXECUTOR_PTR 10, {a10}
    SET_OTHER_EXECUTOR_PTR 7, .marido_{400 + k}_invitada_aplaude
    SET_OTHER_EXECUTOR_PTR 12, {a12}
    SET_OTHER_EXECUTOR_PTR 13, {a13}
    SET_OTHER_EXECUTOR_PTR 14, .marido_final
    EXECUTE_SUBROUTINE .wait_loop
"""
    if k == KAREN:
        t += f"""
.marido_{400 + k}_invitada:
    BRANCH_ON_SPECIAL_BIT {KAREN_GONE_EN_LIFE1}, lifeEventBits[1], .marido_{400 + k}_invitada_otra
    SETUP_ENTITY 22, ENTITY_ASSET_{CHICAS[k]}, 1
    EXECUTE_SUBROUTINE .marido_invitada_sitio

.marido_{400 + k}_invitada_otra:
    SETUP_ENTITY 22, ENTITY_ASSET_MAYOR_WIFE, 1
    EXECUTE_SUBROUTINE .marido_invitada_sitio

.marido_{400 + k}_invitada_aplaude:
    BRANCH_ON_SPECIAL_BIT {KAREN_GONE_EN_LIFE1}, lifeEventBits[1], .branch_119790
    EXECUTE_SUBROUTINE .branch_119798
"""
    else:
        t += f"""
.marido_{400 + k}_invitada:
    SETUP_ENTITY 22, ENTITY_ASSET_{CHICAS[k]}, 1
    EXECUTE_SUBROUTINE .marido_invitada_sitio

.marido_{400 + k}_invitada_aplaude:
    EXECUTE_SUBROUTINE .branch_119798
"""
    return t


COMUN = """
; ----- Partes comunes de las bodas con él de novio -----

; Cada ejecutor guarda un solo punto de vuelta (returnPtr), así que una
; subrutina que vuelve no puede llamar a otra que también vuelve: al volver de
; la segunda se pierde la vuelta de la primera y el ejecutor da vueltas sin fin
; en el mismo frame (el juego se queda en negro). Por eso la preparación del
; jugador va escrita dentro de cada .marido_40k_jugador, y aquí solo hay
; trozos a los que se salta (EXECUTE_SUBROUTINE sin RETURN_FROM_SUBROUTINE).

; La invitada, donde se pone el jugador en las bodas de los rivales.
.marido_invitada_sitio:
    SET_ENTITY_ANIMATIONS 22, 0, 8, 0, 0, 0, 0
    SET_BEHAVIOR_FLAGS 0
    SET_COORDINATES -144, 0, 0
    SET_ASSET_ROTATION 6
    EXECUTE_SUBROUTINE .wait_loop

; Final: la cámara se aleja como en las bodas de los rivales (sin quitar al
; novio, ejecutor 11) y acaba como la boda propia, con «Married with ...».
.marido_final_halcon:
    SPAWN_EXECUTOR 13, .executor_13_11ACE0
    EXECUTE_SUBROUTINE .marido_final_resto

.marido_final:
    SET_WAIT_FRAMES 120
    SET_FRAME_DELTA 0, 0, -1, 80
    DEACTIVATE_EXECUTOR 8
    DEACTIVATE_EXECUTOR 13
    SET_FRAME_DELTA 0, 0, -1, 2
    BRANCH_U16_VAR_WITHIN_RANGE 403, 403, gCutsceneIndex, .marido_final_halcon
    SPAWN_EXECUTOR 13, .executor_13_119B50

.marido_final_resto:
    SPAWN_EXECUTOR 8, .executor_8_119AD0
    SET_FRAME_DELTA 0, 0, -1, 38
    DEACTIVATE_EXECUTOR 6
    DEACTIVATE_EXECUTOR 12
    SET_FRAME_DELTA 0, 0, -1, 2
    SPAWN_EXECUTOR 6, .executor_6_119BC4
    SET_FRAME_DELTA 0, 0, -1, 38
    DEACTIVATE_EXECUTOR 5
    DEACTIVATE_EXECUTOR 10
    SET_FRAME_DELTA 0, 0, -1, 2
    SPAWN_EXECUTOR 5, .executor_5_119CAC
    SPAWN_EXECUTOR 10, .executor_10_119D20
    SET_FRAME_DELTA 0, 0, -1, 38
    DEACTIVATE_EXECUTOR 4
    DEACTIVATE_EXECUTOR 9
    SET_FRAME_DELTA 0, 0, -1, 2
    SPAWN_EXECUTOR 4, .executor_4_119E08
    SPAWN_EXECUTOR 9, .executor_9_119E7C
    SET_FRAME_DELTA 0, 0, -1, 38
    SET_WAIT_FRAMES 150
    UPDATE_GLOBAL_RGBA 0, 0, 0, 0, 4
    SET_WAIT_FRAMES 80
    DEACTIVATE_EXECUTOR 1
    DEACTIVATE_EXECUTOR 2
    DEACTIVATE_EXECUTOR 3
    DEACTIVATE_EXECUTOR 4
    DEACTIVATE_EXECUTOR 5
    DEACTIVATE_EXECUTOR 6
    DEACTIVATE_EXECUTOR 7
    DEACTIVATE_EXECUTOR 8
    DEACTIVATE_EXECUTOR 9
    DEACTIVATE_EXECUTOR 10
    DEACTIVATE_EXECUTOR 11
    DEACTIVATE_EXECUTOR 12
    DEACTIVATE_EXECUTOR 13
    SET_WAIT_FRAMES 20
    EXECUTE_SUBROUTINE .setup_message_box_window1
    BRANCH_U16_VAR_WITHIN_RANGE 400, 400, gCutsceneIndex, .c400_finale_text0_maria
    BRANCH_U16_VAR_WITHIN_RANGE 401, 401, gCutsceneIndex, .c401_finale_text1_popuri
    BRANCH_U16_VAR_WITHIN_RANGE 402, 402, gCutsceneIndex, .c402_finale_text2_elli
    BRANCH_U16_VAR_WITHIN_RANGE 403, 403, gCutsceneIndex, .c403_finale_text3_ann
    BRANCH_U16_VAR_WITHIN_RANGE 404, 404, gCutsceneIndex, .c404_finale_text4_karen
    WAIT_MESSAGE_BOX_CLOSED 0
    RESET_MESSAGE_BOX_AVATAR 0
    EXECUTE_SUBROUTINE .setup_message_box_window0
    SET_AUDIO_SEQUENCE_VOLUME 0, 0, 4
    SET_WAIT_FRAMES 32
    STOP_SEQUENCE_WITH_FADE 0, 1
    IDLE_WHILE_SEQUENCE_PLAYING 0
    EXECUTE_SUBROUTINE .exit_cleanup
"""


def main():
    decomp, salida = sys.argv[1], sys.argv[2]
    lineas = open(f"{decomp}/{ORIGEN}", encoding="utf-8").read().split("\n")
    corte = next(i for i, l in enumerate(lineas) if l.startswith("; ----- Cutscene 410"))
    lineas = lineas[:corte]
    salida_lineas = []
    for linea in lineas:
        m = re.match(r"\s*BRANCH_U16_VAR_WITHIN_RANGE (\d+), \1, gCutsceneIndex, \.cutscene_\d+_\w+$", linea)
        if m:
            n = int(m.group(1))
            if n >= 410:
                continue
            if n <= 404:
                linea = re.sub(r"\.cutscene_\d+_\w+$", f".marido_{n}", linea)
        salida_lineas.append(linea)
    texto = "\n".join(salida_lineas)
    if texto.count(".marido_40") != 5:
        sys.exit("no se cambiaron las 5 entradas de la tabla")
    texto += "\n" + COMUN + "".join(escena(k) for k in range(5))
    open(salida, "w", encoding="utf-8").write(texto)


main()
