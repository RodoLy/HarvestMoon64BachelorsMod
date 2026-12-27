"""Genera las escenas de la llegada del bebé cuando tu pareja es un rival, y la de
la adopción, cuando sois dos chicos o dos chicas.

El juego tiene una por esposa: el día en que llega el bebé (4, 11, 18, 25 y 32),
la pantalla del nombre y, después, la noche (5, 12, 19, 26 y 33). Este trozo va
detrás del banco de la casa (houseCutscenes.cutscene) y hace las de Popuri (11 y
12) con tu marido, de dos maneras:

  ella   juegas con la chica: está embarazada. Se despierta y ya no se levanta:
         acostada donde las esposas, con él y la partera al lado; se hacen las 15 y
         es el parto, con las mismas frases y el bebé en su sitio de siempre.
  él     el chico con un rival o Claire con una de las cinco: la Diosa de la Cosecha
         aparece con un bebé en brazos y os lo da en adopción, desde las 15, al
         entrar en casa. Cada uno de los diez contesta y se mueve a su manera.

Todo lo demás (partera, bebé, música de noche, fundidos y lo que sube la
felicidad) sale de las rutinas del propio banco. Los textos son números de los
del juego; pretendientes.c pone encima los de cada uno.

El reparto del banco (.dispatch) salta por número de escena. Las dos escenas de
ella van en la 11 y la 12; las de él, en la 4 y la 5, solo para que su dirección
salga en la lista de cambios: pretendientes.c las pasa a la 11 y la 12. En la 18,
por lo mismo, el sitio de la cama, que con los dibujos del chico es otro.

Uso (desde la raíz del repositorio):
  python3 -B herramientas/hijos_casa.py <decomp> <salida.cutscene>
"""
import sys

ORIGEN = "src/bytecode/cutscenes/houseCutscenes.cutscene"
RIVALES = ["harris", "gray", "jeff", "cliff", "kai"]
RIVAL_0 = 6
CHICAS = ["maria", "popuri", "elli", "ann", "karen"]
# gWife y, de cada uno, sus dibujos con algo en brazos, parado y andando (los de las
# chicas, src/game/npc.c; los de los rivales, ANIM_CARGA de pretendientes.c), y el
# gesto con el que contesta a la Diosa: dibujos suyos y cuánto dura cada uno (0, hasta
# que acaba de hablar). SET_ENTITY_ANIMATIONS se lleva la cámara detrás de quien
# cambia, así que siempre va seguido de SET_BEHAVIOR_FLAGS 0.
PAREJAS = {
    "harris": (6, 56, 64, [(33, 0)]),  # se seca los ojos
    "gray": (7, 56, 64, [(37, 0)]),  # se cruza de brazos
    "jeff": (8, 56, 64, [(16, 0)]),  # se lleva la mano a la barbilla
    "cliff": (9, 56, 64, [(24, 40), (25, 0)]),  # se cae del susto y alza la mano
    "kai": (10, 56, 64, [(16, 0)]),  # alza el puño
    "maria": (0, 108, 118, [(48, 40), (57, 0)]),  # baja la cabeza y se pone roja
    "popuri": (1, 122, 132, [(64, 0)]),  # se ríe con los ojos cerrados
    "elli": (2, 105, 115, [(57, 0)]),  # se pone roja
    "ann": (3, 111, 121, [(63, 44), (58, 0)]),  # mira a los lados y cierra el puño
    "karen": (4, 102, 112, [(50, 0)]),  # se echa el pelo atrás
}
ESCENAS = {4: ".hijo_el_llega", 5: ".hijo_el_noche", 11: ".hijo_ella_dia", 12: ".hijo_ella_noche",
           18: ".hijo_ella_sitio"}

t = open(f"{sys.argv[1]}/{ORIGEN}", encoding="utf-8").read()
for n, etiqueta in ESCENAS.items():
    viejo = f"BRANCH_U16_VAR_WITHIN_RANGE {n}, {n}, gCutsceneIndex, .cs_{n}\n"
    assert t.count(viejo) == 1, viejo
    t = t.replace(viejo, viejo.replace(f".cs_{n}", etiqueta))

s = ["", "; ===== El bebé con un rival (herramientas/hijos_casa.py) ====="]


def p(*lineas):
    s.extend("    " + x for x in lineas)


def e(etiqueta, *lineas):
    s.extend(["", f"{etiqueta}:"])
    p(*lineas)


# Cada ejecutor guarda una sola dirección de vuelta, así que estas ramas van
# escritas donde hacen falta y no dentro de otra rutina.
def segun_pareja(rutina, quienes=PAREJAS):
    p(*[f"BRANCH_U8_VAR_WITHIN_RANGE {PAREJAS[r][0]}, {PAREJAS[r][0]}, gWife, {rutina}_{r}" for r in quienes])


def marido(x, z, mira):
    segun_pareja(".hijo_pone")
    p("SET_ENTITY_ANIMATIONS 22, 0, 8, 0, 0, 0, 0",
      "SET_BEHAVIOR_FLAGS 0",
      f"SET_COORDINATES {x}, 0, {z}",
      f"SET_ASSET_ROTATION {mira}")


def dice(n, banco="HOUSE_CUTSCENES_TEXT_INDEX"):
    p(f"INIT_MESSAGE_BOX_TYPE1 0, {banco}, {n}", "WAIT_MESSAGE_BOX_CLOSED 0")


def fundido(v, cuanto=8):
    p(f"UPDATE_GLOBAL_RGBA {v}, {v}, {v}, {v}, {cuanto}", "WAIT_RGBA_FINISHED")


def bebe_en_la_cuna(pose):
    p("SETUP_ENTITY 25, ENTITY_ASSET_BABY, 1",
      "SET_ENTITY_ANIMATIONS 25, 0, 8, 0, 0, 0, 0",
      "SET_BEHAVIOR_FLAGS 0",
      "SET_ASSET_ROTATION 0",
      f"SET_COORDINATES {CUNA[0]}, 0, {CUNA[1]}",
      f"SET_ENTITY_ANIMATION {pose}")


def musica_de_noche():
    p(*[f"BRANCH_U8_VAR_WITHIN_RANGE {n}, {n}, gSeason, {r}" for n, r in
        enumerate((".audio_night_spring", ".audio_night_summer", ".audio_night_autumn", ".audio_starry_night"), 1)])


# El final del parto del juego (.sub_birth_finale_exit): felicidad, amistad,
# fundido y a la pantalla del nombre. De 0 a 6 el juego se la salta; con las 23
# puestas sale siempre (después se acaba el día). En `quitar` no puede ir el
# ejecutor que mueve la cámara (16): al quitarlo se descarga el mapa, y la salida
# de la casa (exitLevelCallback) espera para siempre a que termine de fundirse.
def final(quitar, jugador, partera):
    assert 16 not in quitar
    p("RESET_MESSAGE_BOX_AVATAR 0", "UPDATE_U8_VALUE 30, 255, gHappiness")
    if partera:
        p("UPDATE_U8_VALUE 5, 255, npcAffection[MIDWIFE]")
    segun_pareja(".hijo_quiere")
    p("BRANCH_U8_VAR_WITHIN_RANGE 0, 5, gHour, .hijo_a_las_23",
      "SET_WAIT_FRAMES 10",
      "SET_AUDIO_SEQUENCE_VOLUME 0, 0, 8")
    fundido(0)
    p("STOP_SEQUENCE_WITH_FADE 0, 1",
      *[f"DEACTIVATE_EXECUTOR {n}" for n in quitar],
      f"SET_OTHER_EXECUTOR_PTR {jugador}, .hijo_suelta_jugador",
      "SET_WAIT_FRAMES 2",
      "IDLE_WHILE_SEQUENCE_PLAYING 0",
      "EXECUTE_SUBROUTINE .cutscene_exit")


# --- Rutinas -----------------------------------------------------------------
for r in PAREJAS:
    e(f".hijo_pone_{r}", f"SETUP_ENTITY 22, ENTITY_ASSET_{r.upper()}, 1", "RETURN_FROM_SUBROUTINE")
for r, (n, *_) in PAREJAS.items():
    e(f".hijo_quiere_{r}", f"UPDATE_U8_VALUE 8, 255, npcAffection[{n}]", "RETURN_FROM_SUBROUTINE")
for r, (_, parado, andando, gesto) in PAREJAS.items():
    e(f".hijo_carga_{r}", f"SET_ENTITY_ANIMATIONS 22, {parado}, {andando}, 0, 0, 0, 0", "SET_BEHAVIOR_FLAGS 0", "RETURN_FROM_SUBROUTINE")
    e(f".hijo_gesto_{r}", *[x for a, n in gesto for x in [f"SET_ENTITY_ANIMATION {a}"] + [f"SET_WAIT_FRAMES {n}"] * (n > 0)], "RETURN_FROM_SUBROUTINE")
e(".hijo_a_las_23", "SET_U8_VALUE 23, gHour", "RETURN_FROM_SUBROUTINE")
# Deja al jugador en pantalla, pero quieto.
e(".hijo_suelta_jugador", "SET_ENTITY_MAP_SPACE_INDEPENDENT FALSE", "PAUSE_ENTITIES", "DEACTIVATE_SELF")

# --- Ella: embarazada --------------------------------------------------------
CAMA = (-116, -136, 2)  # él, de pie junto a la cama
# Ella, acostada. Las esposas van en (-194, 32, -172) con un dibujo suyo de lado; ella
# no lo tiene, y duerme como en la siesta. Aquí la cara le cae en el mismo punto que a
# ellas, y por debajo del colchón para que la cobija la tape igual: por eso va sin
# gravedad, como ellas. El juego se la vuelve a poner al cargar cada mapa.
ACOSTADA = (-191, 15, -173)

# Quien da a luz es quien juega, así que se pasa el día en la cama: al despertar
# él y la partera ya están a su lado, y de ahí se pasa a las 15.
e(".hijo_ella_dia",
  "SET_SPECIAL_BIT 10, gCutsceneCompletionFlags",
  "SET_SPECIAL_BIT 15, gCutsceneCompletionFlags",
  "SPAWN_EXECUTOR 4, .hijo_ella_acostada",
  "SPAWN_EXECUTOR 16, .executor_16_cs0_map_setup",
  "SPAWN_EXECUTOR 2, .hijo_ella_partera_cama",
  "SPAWN_EXECUTOR 1, .hijo_ella_parto",
  "DEACTIVATE_SELF")
e(".hijo_ella_acostada",
  "EXECUTE_SUBROUTINE .setup_player_entity",
  "SET_BEHAVIOR_FLAGS 0",
  "SET_WAIT_FRAMES 1",
  "SET_ENTITY_PHYSICS_FLAGS 0",
  "SET_ENTITY_ANIMATION PLAYER_ANIMATION_NAPPING_2")
e(".hijo_ella_sitio",
  "SET_COORDINATES %d, %d, %d" % ACOSTADA,
  "EXECUTE_SUBROUTINE .wait_loop")
e(".hijo_ella_manana", "SET_WAIT_FRAMES 60")
dice(251)
dice(164)
p("RESET_MESSAGE_BOX_AVATAR 0")
fundido(0)
p("SET_U8_VALUE 15, gHour", "SET_WAIT_FRAMES 30")
fundido(255)
p("SET_WAIT_FRAMES 30", "RETURN_FROM_SUBROUTINE")

e(".hijo_ella_parto")
marido(*CAMA)
p("SET_WAIT_FRAMES 2")
fundido(255)
p("EXECUTE_SUBROUTINE .setup_msgbox_default",
  "BRANCH_U8_VAR_WITHIN_RANGE 6, 14, gHour, .hijo_ella_manana")
p("SET_MESSAGE_INTERPOLATION -4, 0, 0",
  "SET_MESSAGE_BOX_ASSETS 0, 1, 0, 0",
  "SET_MESSAGE_BOX_VIEW_POSITION 0, 0, -64, 256")
for n in range(168, 176):
    dice(n)
p("RESET_MESSAGE_BOX_AVATAR 0")
fundido(0)
p("SPAWN_EXECUTOR 3, .executor_4_baby_e25_anim_13", "SET_WAIT_FRAMES 30")
fundido(255)
dice(176)
p("RESET_MESSAGE_BOX_AVATAR 0", "EXECUTE_SUBROUTINE .setup_msgbox_default")
dice(177)
dice(178)
final((2, 3), 4, True)
e(".hijo_ella_partera_cama",
  "EXECUTE_SUBROUTINE .setup_midwife_e23",
  "SET_COORDINATES -80, 0, -144",
  "EXECUTE_SUBROUTINE .wait_loop")

e(".hijo_ella_noche",
  "SET_SPECIAL_BIT 31, gCutsceneCompletionFlags",
  "SPAWN_EXECUTOR 3, .executor_4_baby_e25_anim_13",
  "SPAWN_EXECUTOR 4, .hijo_ella_acostada",
  "SPAWN_EXECUTOR 16, .executor_16_cs0_map_setup")
marido(*CAMA)
p("EXECUTE_SUBROUTINE .hijo_noche")

# --- La adopción: la Diosa os lo trae ---------------------------------------
# Los personajes no admiten transparencia (con UPDATE_RGBA salen como una silueta
# negra), así que todo aparece y desaparece mientras el destello lo tapa.
def con_destello(*mientras):
    p(f"SET_SFX {SONIDO_BRILLO}, 128", "SPAWN_EXECUTOR 4, .hijo_el_destello", "SET_WAIT_FRAMES 3", *mientras)


CUNA = (-196, -64)
# En fila de izquierda a derecha de la pantalla, para que nadie tape a nadie: ella, en
# el suelo como vosotros (en su fuente sale en alto por el agua); tu pareja, que es quien coge al bebé; y tú. IZQ y DER, hacia dónde miran.
IZQ, DER = 1, 5
TU = (-108, -76)
JUNTO = (-132, -36)
DIOSA = (-178, 6, 8)  # 6: lo justo para que el suelo no le corte la falda
PIDE, CON_BEBE, HABLA, DESPIDE = 7, 9, 5, 3  # sus dibujos: los ojos cerrados, las manos juntas delante, hablando y como en su sueño
SONIDO_BRILLO, PIEZA_CUNA = 35, 8  # SHIMMER_SFX, y la pieza de la casa que pone HAVE_BABY_BED (src/game/level.c)
# Desde la Diosa, que mira a DER: el bebé en sus brazos y ya en los de tu pareja (lado,
# alto y cuánto delante).
BEBE_DIOSA, BEBE_LLEGA = (-7, 11, 7), (0, 2, 50)
EN_BRAZOS = "0, 8, 14, 255"  # delante del pecho, en las manos, sin taparle la cara
CABEZA_DER, CABEZA_IZQ = 6, 7  # el bebé, tumbado, con la cabeza hacia el pecho de quien lo lleva

e(".hijo_el_llega",
  "SET_SPECIAL_BIT 10, gCutsceneCompletionFlags",
  "SET_SPECIAL_BIT 15, gCutsceneCompletionFlags",
  "SPAWN_EXECUTOR 5, .hijo_el_tu",
  "SPAWN_EXECUTOR 1, .hijo_el_pareja",
  "DEACTIVATE_SELF")
e(".hijo_el_tu",
  "EXECUTE_SUBROUTINE .setup_player_entity",
  "SET_COORDINATES %d, 0, %d" % TU,
  f"SET_ASSET_ROTATION {IZQ}",
  "EXECUTE_SUBROUTINE .wait_loop")
e(".hijo_el_pareja")
marido(*JUNTO, DER)
p("SET_WAIT_FRAMES 2")
fundido(255)
p("SET_WAIT_FRAMES 30")
con_destello("SPAWN_EXECUTOR 2, .hijo_el_diosa")
p("SET_WAIT_FRAMES 30",
  f"SET_ASSET_ROTATION {IZQ}",
  "EXECUTE_SUBROUTINE .wait_loop")
e(".hijo_el_diosa",
  "SETUP_ENTITY 23, ENTITY_ASSET_HARVEST_GODDESS, 1",
  "SET_ENTITY_ANIMATIONS 23, 0, 8, 0, 0, 0, 0",
  "SET_BEHAVIOR_FLAGS 0",
  "SET_ENTITY_PHYSICS_FLAGS 0",
  f"SET_ASSET_ROTATION {DER}",
  f"SET_ENTITY_ANIMATION {HABLA}",
  "SET_COORDINATES %d, %d, %d" % DIOSA,
  "SET_WAIT_FRAMES 60")
dice(567)
# Junta las manos, y salen el bebé en sus brazos y la cuna.
p("RESET_MESSAGE_BOX_AVATAR 0", "SET_WAIT_FRAMES 10", f"SET_ENTITY_ANIMATION {PIDE}", "SET_WAIT_FRAMES 30")
con_destello(
    "SPAWN_EXECUTOR 3, .hijo_el_bebe",
    f"SET_ENTITY_ANIMATION {CON_BEBE}",
    f"INIT_MAP_ADDITION {PIEZA_CUNA}, 0",
    "SET_SPECIAL_BIT 21, lifeEventBits",  # HAVE_BABY_BED
    "SET_WAIT_FRAMES 60")
dice(177)
p("RESET_MESSAGE_BOX_AVATAR 0",
  "SET_WAIT_FRAMES 10",
  "SET_OTHER_EXECUTOR_PTR 1, .hijo_el_contesta",
  "EXECUTE_SUBROUTINE .wait_loop")
# Contesta quien está contigo.
e(".hijo_el_contesta")
segun_pareja(".hijo_gesto")
dice(164)
p("RESET_MESSAGE_BOX_AVATAR 0",
  "SET_WAIT_FRAMES 10",
  "SET_ENTITY_ANIMATIONS 22, 0, 8, 0, 0, 0, 0",
  "SET_BEHAVIOR_FLAGS 0",
  f"SET_ASSET_ROTATION {IZQ}",
  "SET_OTHER_EXECUTOR_PTR 2, .hijo_el_da",
  "EXECUTE_SUBROUTINE .wait_loop")
# Se lo da: va por el aire de sus brazos a los de tu pareja.
e(".hijo_el_da",
  "SET_OTHER_EXECUTOR_PTR 3, .hijo_el_bebe_pasa",
  "SET_WAIT_FRAMES 110",
  f"SET_ENTITY_ANIMATION {HABLA}")
dice(254)
p(f"SET_ENTITY_ANIMATION {DESPIDE}")
dice(251, "MOUNTAIN_CUTSCENES_TEXT_INDEX")
p("RESET_MESSAGE_BOX_AVATAR 0",
  "SET_WAIT_FRAMES 20")
con_destello("SET_OTHER_EXECUTOR_PTR 1, .hijo_el_pide",
             "DEACTIVATE_SELF")
e(".hijo_el_bebe",
  "SETUP_ENTITY 25, ENTITY_ASSET_BABY, 1",
  "SET_ENTITY_ANIMATIONS 25, 0, 8, 0, 0, 0, 0",
  "SET_BEHAVIOR_FLAGS 0",
  "SET_ENTITY_NON_COLLIDABLE",
  "SET_ASSET_ROTATION 6",
  "SET_ENTITY_TRACKING_TARGET 23, %d, %d, %d, 255" % BEBE_DIOSA,
  "EXECUTE_SUBROUTINE .wait_loop")
# El destello blanco de las fotos del juego (mountainCutscenes, .camera_flash_sprite),
# que se apaga más despacio.
e(".hijo_el_destello",
  "DMA_SPRITE 128, 0, _funeralIntroTextureSegmentRomStart, _funeralIntroTextureSegmentRomEnd, _funeralIntroAssetsIndexSegmentRomStart, _funeralIntroAssetsIndexSegmentRomEnd, 0, 0, 0x8028B930, 0, 0x8028DD50, 0x80290550, 0x80293A50, 0x80293C50",
  "SET_ANIM_DATA_PTR_WITH_FLAG .hijo_dibujo_destello",
  "SET_COORDINATES 0, 0, 330",
  "SET_SPRITE_SCALE 20, 20, 0",
  "SET_RGBA 255, 255, 255, 255",
  "SET_WAIT_FRAMES 4",
  "SET_SPRITE_RENDERING_LAYER 2",
  "UPDATE_RGBA 255, 255, 255, 0, 10",
  "WAIT_RGBA_FINISHED",
  "DEACTIVATE_SELF")
s.append(".hijo_dibujo_destello:\n    .anim_frame 0, 0xFE, (0, 0, 0), 255, 0\n    .anim_end\n")
e(".hijo_el_bebe_pasa", "SET_OTHER_EXECUTOR_PTR 1, .hijo_el_coge", "SET_WAIT_FRAMES 20")
VUELO = 24
for n in range(1, VUELO + 1):
    lado, alto, lejos = (round(a + (b - a) * n / VUELO) for a, b in zip(BEBE_DIOSA, BEBE_LLEGA))
    p(f"SET_ENTITY_TRACKING_TARGET 23, {lado}, {alto}, {lejos}, 255", "SET_WAIT_FRAMES 2")
p(f"SET_ENTITY_TRACKING_TARGET 22, {EN_BRAZOS}", "EXECUTE_SUBROUTINE .wait_loop")
e(".hijo_el_coge")
segun_pareja(".hijo_carga")
p("EXECUTE_SUBROUTINE .wait_loop")
e(".hijo_el_pide", "SET_WAIT_FRAMES 60", f"SET_ASSET_ROTATION {DER}", "SET_OTHER_EXECUTOR_PTR 3, .hijo_el_bebe_mira", "SET_WAIT_FRAMES 15")
dice(178)
final((3,), 5, False)
e(".hijo_el_bebe_mira", "SET_ASSET_ROTATION %d" % CABEZA_IZQ, "EXECUTE_SUBROUTINE .wait_loop")

e(".hijo_el_noche",
  "SET_SPECIAL_BIT 31, gCutsceneCompletionFlags",
  "SPAWN_EXECUTOR 3, .hijo_el_bebe_duerme",
  "SPAWN_EXECUTOR 5, .executor_5_player_naming_pos")
marido(*JUNTO, 6)
p("EXECUTE_SUBROUTINE .hijo_noche")
e(".hijo_el_bebe_duerme")
bebe_en_la_cuna(13)
p("EXECUTE_SUBROUTINE .wait_loop")

# --- La noche, después del nombre (como .cs_12) ------------------------------
e(".hijo_noche")
musica_de_noche()
p("SET_WAIT_FRAMES 2")
fundido(255)
p("SET_WAIT_FRAMES 10",
  "INIT_MESSAGE_BOX_TYPE1 0, HOUSE_CUTSCENES_TEXT_INDEX, 312",
  "EXECUTE_SUBROUTINE .sub_fade_out_exit")

open(sys.argv[2], "w", encoding="utf-8", newline="\n").write(t.rstrip("\n") + "\n" + "\n".join(s) + "\n")
