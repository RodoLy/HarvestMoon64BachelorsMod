"""Los sucesos de corazón de los cinco: genera su banco de escenas, entero y propio.

Las chicas tienen sus citas y sus escenas según la amistad; aquí hay las mismas para
los chicos, cinco por cada uno, en orden (pretendientes.c dice cuándo y dónde):
  0 regalo      viene a la granja con algo hecho por él
  1 propio      lo suyo: la biblioteca, tu perro, el té, Cain, las viñas
  2 confianza   algo que no cuenta a nadie; le contestas tú
  3 salida      por la tarde te invita a salir; si dices que sí, sigue la 5
  4 declara     te lo dice, y le contestas
  5 llegada     la salida, de noche; con ella acaba el día
La escena es gCutsceneIndex = 540 + 10 * (0 Harris ... 4 Kai) + el número: el juego no
usa del 532 al 599 y al leerlas carga el banco del pueblo, que se cambia por este.

Quién mueve qué: el ejecutor 0 es el jugador; el 1, él, que lleva el guion; el 2, lo
que se dan; el 3 y el 4, los bocadillos (!, ♥...) de él y del jugador; el 5, el animal.
El guion va seguido, sin rutinas que vuelvan: cada ejecutor solo recuerda una vuelta.
Las tres de la granja que no son la de tu perro son visitas como las del juego
(farmVisits.cutscene): saluda de lejos, espera delante de casa y tú sigues suelto; la
escena empieza cuando le hablas y, si no vas, se marcha a su hora. Cliff, para
declararse, espera igual en el monte, como Popuri (mountainCutscenes, 342). El bit 30
(CUTSCENE_COMPLETION_CONDITIONAL_OUTCOME) dice que se ha hecho: has hablado con él y, en
la salida, le has dicho que sí.

Uso (desde la raíz del repositorio):
  python3 -B herramientas/eventos_corazon.py <decomp> <salida.cutscene> <simbolos.txt>
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, "herramientas")
from textos_pretendientes import CORAZON, RIVALES  # noqa: E402

PRIMERA = 540
S, SO, O, NO, N, NE, E, SE = range(8)  # hacia dónde mira y anda; de frente a la cámara es SE
RUMBO = ["S", "SW", "W", "NW", "N", "NE", "E", "SE"]
# Dibujos de lo que se dan (heldItemsAnimationScripts).
TARTA, NARANJA, TORTILLA, SOPA, TE, CARTA, VINO = 6, 28, 60, 62, 109, 143, 10
# Bocadillos, por lo que se ve dibujado (los nombres de expressionBubbles.h van cambiados).
SORPRESA, CORAZON_ROJO, SUDOR, GOTA = 1, 3, 5, 7
P = "PLAYER_ANIMATION_"
ANIMACIONES = "SET_ENTITY_ANIMATIONS 0, " + ", ".join(P + a for a in ("STANDING_DIRECTIONAL", "WALKING_DIRECTIONAL", "RUNNING_DIRECTIONAL",
                                                                      "HOLDING_DIRECTIONAL", "HOLDING_WALKING_DIRECTIONAL", "HOLDING_RUNNING_DIRECTIONAL"))
FUNDIDO = 40
# Cómo saludan de lejos: lo que dicen en las visitas del juego.
SALUDO = [20, 510, 620, 620, 147]
# Hasta qué hora esperan: la de «eventos», en corazon.h.
HASTA = [[int(h) for h in re.findall(r"\{ \w+, \d+, \d+, (\d+),", fila)]
         for fila in re.findall(r"^    \{ (\{ .*?\}) \},$", open("mod/src/corazon.h", encoding="utf-8").read(), re.M | re.S)]
assert [len(f) for f in HASTA] == [5] * 5, HASTA


class Escena:
    textos = CORAZON

    def __init__(self, k, n):
        self.k, self.n, self.quien = k, n, RIVALES[k]
        self.nombre = f"{self.quien.lower()}_{n}"
        self.otros, self.cuantos = [], 0
        self.visita = self.tuyo = False
        self.guion, self.dichos = [], list(self.textos[self.quien])

    def numero(self):
        return PRIMERA + 10 * self.k + self.n

    def hasta(self):
        return HASTA[self.k][self.n]

    def __call__(self, *lineas):
        self.guion += lineas
        return self

    def rama(self, lineas):
        """Un trozo de guion para otro ejecutor; al acabar se queda quieto."""
        self.cuantos += 1
        et = f".{self.nombre}_{self.cuantos}"
        self.otros += [f"{et}:", *lineas, "EXECUTE_SUBROUTINE .quieto", ""]
        return et

    # --- Quién hay y dónde ---
    def jugador(self, x, z, mira, *anda):
        self.tuyo = True
        self.empieza = ["SETUP_ENTITY 0, ENTITY_ASSET_PLAYER, 1", ANIMACIONES,
                        "SET_BEHAVIOR_FLAGS CUTSCENE_ASSET_BEHAVIOR_TRACK_ENTITY",
                        f"SET_COORDINATES {x}, 0, {z}", f"SET_ASSET_ROTATION {mira}", *anda, "EXECUTE_SUBROUTINE .quieto"]

    def el(self, x, z, mira, pose=None):
        self(f"SETUP_ENTITY 30, ENTITY_ASSET_{self.quien.upper()}, 1", "SET_ENTITY_ANIMATIONS 30, 0, 8, 0, 0, 0, 0", "SET_BEHAVIOR_FLAGS 0",
             "SET_ENTITY_NON_COLLIDABLE", f"SET_COORDINATES {x}, 0, {z}", f"SET_ASSET_ROTATION {mira}")
        if pose is not None:
            self(f"SET_ENTITY_ANIMATION {pose}")

    def animal(self, dibujo, x, z, mira, pose, *mas):
        self("SPAWN_EXECUTOR 5, " + self.rama([f"SETUP_ENTITY 31, ENTITY_ASSET_{dibujo}, 1", f"SET_ENTITY_ANIMATIONS 31, {pose}, {pose}, 0, 0, 0, 0", "SET_BEHAVIOR_FLAGS 0",
                                             "SET_ENTITY_NON_COLLIDABLE", f"SET_COORDINATES {x}, 0, {z}", f"SET_ASSET_ROTATION {mira}",
                                             f"SET_ENTITY_DIRECTIONAL_ANIMATION {pose}", *mas]))

    def suelta(self, que, x, z):
        """Algo en el suelo."""
        self("SPAWN_EXECUTOR 2, " + self.rama(["SETUP_ENTITY 39, ENTITY_ASSET_STATIC_ITEM, 1", "SET_ENTITY_ANIMATIONS 39, 0, 0, 0, 0, 0, 0", "SET_BEHAVIOR_FLAGS 0",
                                             "SET_ENTITY_NON_COLLIDABLE", f"SET_COORDINATES {x}, 0, {z}", f"SET_ENTITY_ANIMATION {que}"]))

    # --- Qué hace él ---
    def di(self, *textos):
        for t in textos:
            self(f"INIT_MESSAGE_BOX_TYPE1 0, {self.quien.upper()}_TEXT_INDEX, {self.dichos.index(t)}", "WAIT_MESSAGE_BOX_CLOSED 0", "RESET_MESSAGE_BOX_AVATAR 0")

    def espera(self, n):
        self(f"SET_WAIT_FRAMES {n}")

    def anda(self, pasos, hacia, deprisa=2):
        self(f"ENTITY_WALK {pasos}, DIRECTION_{RUMBO[hacia]}, {deprisa}")

    def mira(self, a):
        self("SET_ENTITY_DIRECTIONAL_ANIMATION 0", f"SET_ASSET_ROTATION {a}")

    def pose(self, n, fotogramas=0):
        self(f"SET_ENTITY_ANIMATION {n}")
        if fotogramas:
            self.espera(fotogramas)

    def gesto(self):
        """Alarga la mano (16 a 23, una por lado)."""
        self("SET_ENTITY_DIRECTIONAL_ANIMATION 16", "WAIT_ENTITY_ANIMATION")

    def da(self, que, pose="HOLDING_DIRECTIONAL"):
        """Te da algo y te quedas con ello en las manos."""
        self.gesto()
        self("SPAWN_EXECUTOR 2, " + self.rama(["SETUP_ENTITY 39, ENTITY_ASSET_STATIC_ITEM, 1", "SET_ENTITY_ANIMATIONS 39, 0, 0, 0, 0, 0, 0", "SET_BEHAVIOR_FLAGS 0",
                                             "SET_ENTITY_TRACKING_TARGET 30, 0, 14, 22, 255", f"SET_ENTITY_ANIMATION {que}"]))
        self.espera(30)
        self("SET_OTHER_EXECUTOR_PTR 2, " + self.rama(["SET_ENTITY_TRACKING_TARGET 0, 0, 14, 20, 255"]))
        self.tu(f"SET_ENTITY_DIRECTIONAL_ANIMATION {P}{pose}")
        self("SET_ENTITY_DIRECTIONAL_ANIMATION 0")
        self.espera(20)

    def quita(self):
        self("DEACTIVATE_EXECUTOR 2")

    def bocadillo(self, que, tuyo=False, cuanto=50):
        ej, entidad = (4, 41) if tuyo else (3, 40)
        self(f"SPAWN_EXECUTOR {ej}, " + self.rama([f"SETUP_ENTITY {entidad}, ENTITY_ASSET_EXPRESSION_BUBBLES, 1", f"SET_ENTITY_ANIMATIONS {entidad}, 0, 0, 0, 0, 0, 0", "SET_BEHAVIOR_FLAGS 0",
                                                 f"SET_ENTITY_TRACKING_TARGET {0 if tuyo else 30}, 0, 64, 8, 0", f"SET_ENTITY_ANIMATION {que}"]))
        self.espera(cuanto)
        self(f"DEACTIVATE_EXECUTOR {ej}")

    # --- Qué haces tú ---
    def tu(self, *lineas):
        self("SET_OTHER_EXECUTOR_PTR 0, " + self.rama(lineas))

    def te_coge(self):
        """En las visitas vas suelto y solo se te para: para darte algo hay que llevarte."""
        self.tuyo = True
        self("SPAWN_EXECUTOR 0, " + self.rama(["SETUP_ENTITY 0, ENTITY_ASSET_PLAYER, 1", ANIMACIONES, "SET_BEHAVIOR_FLAGS CUTSCENE_ASSET_BEHAVIOR_TRACK_ENTITY", "TOGGLE_PAUSE_ENTITY 0"]))
        self.espera(2)

    def te_mira(self):
        """Se vuelve hacia ti, estés donde estés."""
        self("SET_ENTITY_DIRECTIONAL_ANIMATION 0", "FLIP_ENTITY_DIRECTION 0")

    def tu_miras(self, a):
        self.tu(f"SET_ENTITY_DIRECTIONAL_ANIMATION {P}STANDING_DIRECTIONAL", f"SET_ASSET_ROTATION {a}")

    def comes(self, como="EATING"):
        """Lo que tienes en las manos, como en las visitas del juego: de cara, y se acaba."""
        self("SET_OTHER_EXECUTOR_PTR 2, " + self.rama(["SET_ENTITY_TRACKING_TARGET 0, 0, 32, 16, 255", "SET_WAIT_FRAMES 10", "DEACTIVATE_SELF"]))
        self.tu("SET_ASSET_ROTATION 0", f"SET_ENTITY_ANIMATION {P}{como}", "WAIT_ENTITY_ANIMATION", f"SET_ENTITY_DIRECTIONAL_ANIMATION {P}STANDING_DIRECTIONAL",
                "FLIP_ENTITY_DIRECTION 30")
        self.espera(120)

    # --- Contestar, el tiempo y el final ---
    def pregunta(self, si, no):
        """La abre el juego; el mod pone lo que pregunta y las respuestas."""
        a, b = f".{self.nombre}_si", f".{self.nombre}_no"
        orden = (b, a) if (self.n, self.k) == (4, 3) else (a, b)  # «Muddled / Really happy»: el sí va debajo
        self("INIT_DIALOGUE_SESSION 0, DIALOGUE_FARM_VISITS, 14", "WAIT_FOR_DIALOGUE_INPUT 0", *(f"BRANCH_ON_DIALOGUE 0, {i}, {et}" for i, et in enumerate(orden)))
        self(f"{a}:")
        si()
        self(f"{b}:")
        no()

    def amistad(self, n):
        self(f"UPDATE_U8_VALUE {n}, 255, npcAffection[{self.quien.upper()}]", "UPDATE_U8_VALUE 2, 255, gHappiness")

    def pasa_un_rato(self):
        self("UPDATE_GLOBAL_RGBA 0, 0, 0, 0, 8", "WAIT_RGBA_FINISHED", f"SET_WAIT_FRAMES {FUNDIDO}")

    def y_vuelve(self, luz=255):
        # A plena luz: son de día y bajo techo o con sol. (Con 254, la luz del mapa, se quedaría
        # en negro: el fundido la cambia.) De noche, 80, como en los fuegos del juego.
        self(f"UPDATE_GLOBAL_RGBA {luz}, {luz}, {luz}, {luz}, 8", "WAIT_RGBA_FINISHED", "SET_WAIT_FRAMES 15")

    def funde(self):
        self("UPDATE_GLOBAL_RGBA 0, 0, 0, 0, 8", "WAIT_RGBA_FINISHED")
        self.fin()

    def fin(self):
        """En la granja sigues jugando donde estás."""
        if self.tuyo:
            self("SET_OTHER_EXECUTOR_PTR 0, .suelta_al_jugador", "SET_WAIT_FRAMES 2")
        self("TOGGLE_PAUSE_ENTITIES", "SET_SPECIAL_BIT 0, gCutsceneCompletionFlags", "DEACTIVATE_SELF", "")

    def hecho(self):
        self("SET_SPECIAL_BIT 30, gCutsceneCompletionFlags")

    def se_va(self, deprisa=2, adios=None, hacia=O, lejos=260):
        """De la granja, por donde ha venido. El adiós, como en las visitas: a unos pasos, volviéndose.
        Si la escena era fuera y no te esperaba, acaba en negro."""
        if adios:
            self.anda(64 // deprisa, hacia, deprisa)
            self.mira((hacia + 4) % 8)
            self.di(adios)
            lejos -= 64
        self.anda(lejos // deprisa, hacia, deprisa)
        if self.visita or hacia == O:
            self.fin()
        else:
            self.funde()

    def texto(self):
        guion = [l if l.startswith(".") else "    " + l for l in self.guion + [""] + self.otros]
        return "\n".join([f"; ----- {self.quien}, {self.n} (gCutsceneIndex {self.numero()}) -----", f".{self.nombre}:",
                          *([] if self.visita else ["    SET_SPECIAL_BIT 15, gCutsceneCompletionFlags"]), f"    SPAWN_EXECUTOR 1, .{self.nombre}_guion",
                          *("    " + l for l in (["DEACTIVATE_SELF"] if self.visita else self.empieza)), "",
                          f".{self.nombre}_guion:", *guion]).rstrip() + "\n\n"


# --- En la granja: llega por el oeste y te espera delante de casa, como en las visitas ---
def llega(e, deprisa=2, manos_libres=False):
    """manos_libres: te va a dar algo; si llevas algo, no te hace caso hasta que lo sueltes."""
    e.visita = True
    e.el(-590, 152, E)
    e.anda(68 // deprisa, E, deprisa)
    e("PAUSE_ENTITIES", "SET_MESSAGE_BOX_ASSETS 0, 1, 0, 0", "SET_MESSAGE_BOX_VIEW_POSITION 0, 0, -64, 352",
      f"INIT_MESSAGE_BOX_TYPE1 0, FARM_VISITS_TEXT_INDEX, {SALUDO[e.k]}", "WAIT_MESSAGE_BOX_CLOSED 0", "RESET_MESSAGE_BOX_AVATAR 0",
      "SET_MESSAGE_BOX_ASSETS 0, 0, 0, 0", "SET_MESSAGE_BOX_VIEW_POSITION 0, 24, -64, 352", "TOGGLE_PAUSE_ENTITIES")
    e.anda(180 // deprisa, E, deprisa)  # hasta -342, delante de la puerta
    e.mira(N)
    aguarda(e, O, manos_libres)
    e("SET_MAP_ROTATION 0, 255, 7", "WAIT_MAP_LOAD 0", "SET_U8_VALUE 0, gCameraRotationOffset")


def aguarda(e, hacia, manos_libres=False):
    """Ahí quieto hasta que le hablas o se le hace tarde."""
    n = e.nombre
    e(f".{n}_atento:", f"SET_CALLBACK_ROUTINE 0, 32768, .{n}_le_hablas",
      f".{n}_espera:", "SET_WAIT_FRAMES 1", f"BRANCH_U8_VAR_WITHIN_RANGE {e.hasta() + 1}, 23, gHour, .{n}_se_marcha", f"EXECUTE_SUBROUTINE .{n}_espera",
      f".{n}_se_marcha:", f"SET_CALLBACK_ROUTINE 65535, 32768, .{n}_le_hablas")
    e.anda(130, hacia)
    e("SET_SPECIAL_BIT 0, gCutsceneCompletionFlags", "DEACTIVATE_SELF", f".{n}_le_hablas:")
    if manos_libres:
        e(f"BRANCH_U8_VAR_WITHIN_RANGE 0, 254, gItemBeingHeld, .{n}_atento")
    e("FLIP_ENTITY_DIRECTION 0", "PAUSE_ENTITY 0")


def regalo(k, que, como):
    e = Escena(k, 0)
    llega(e, manos_libres=True)
    e.di("regalo_hola", "regalo_da")
    e.te_coge()
    e.da(que)
    e.comes(como)
    e.di("regalo_come")
    e.amistad(5)
    e.hecho()
    e.se_va(adios="regalo_adios")
    return e


def salida(k):
    e = Escena(k, 3)
    llega(e)

    def si():
        e.amistad(5)
        e.di("salida_si")
        e.hecho()
        e.funde()

    def no():
        e.di("salida_no")
        e.se_va()
    e.pregunta(si, no)
    return e


# --- Harris -----------------------------------------------------------------------------
def harris_propio():
    e = Escena(0, 1)
    e.jugador(64, -16, S, "SET_WAIT_FRAMES 30", f"ENTITY_WALK 48, DIRECTION_S, 2")  # hasta (64, 80)
    e.el(24, 80, O)
    e.espera(90)
    e.bocadillo(SORPRESA)
    e.mira(E)
    e.tu_miras(O)
    e.di("propio_hola", "propio_libro")
    e.gesto()
    e.espera(20)
    e.di("propio_cartero")
    e.mira(E)
    e.pasa_un_rato()
    e.mira(O)
    e.tu_miras(O)
    e.y_vuelve()
    e.espera(40)
    e.mira(E)
    e.bocadillo(GOTA)
    e.di("propio_tarde")
    e.amistad(5)
    e.di("propio_adios")
    e.funde()
    return e


def harris_confianza():
    e = Escena(0, 2)
    e.jugador(128, -2, O, "SET_WAIT_FRAMES 30", "ENTITY_WALK 36, DIRECTION_W, 2", f"SET_ENTITY_DIRECTIONAL_ANIMATION {P}PICKING_UP_DIRECTIONAL", "WAIT_ENTITY_ANIMATION",
              f"SET_ENTITY_DIRECTIONAL_ANIMATION {P}HOLDING_DIRECTIONAL")  # hasta (56, -2)
    e.suelta(CARTA, 40, -2)
    e.el(-170, -2, E)
    e.espera(76)
    e("SET_OTHER_EXECUTOR_PTR 2, " + e.rama(["SET_WAIT_FRAMES 10", "SET_ENTITY_TRACKING_TARGET 0, 0, 14, 20, 255"]))
    e.espera(40)
    e.anda(48, E, 4)  # corre hasta 22
    e.mira(E)
    e.bocadillo(SORPRESA)
    e.di("confianza_es_mia")

    def acaba():
        e.di("confianza_reescribe", "confianza_adios")
        e.anda(40, O, 4)
        e.funde()

    def la_coge():
        e.gesto()
        e("SET_OTHER_EXECUTOR_PTR 2, " + e.rama(["SET_ENTITY_TRACKING_TARGET 30, 0, 14, 22, 255"]))
        e.tu_miras(O)
        e.espera(30)
        e.quita()
        e.mira(E)

    def no_la_lei():
        e.amistad(6)
        la_coge()
        e.di("confianza_no")
        acaba()

    def es_para_mi():
        e.amistad(8)
        e.bocadillo(GOTA)
        e.di("confianza_para_mi")
        la_coge()
        acaba()
    e.pregunta(no_la_lei, es_para_mi)
    return e


def noche(k, tu, el, mirando, frases, antes=None, final=None):
    """La salida: ya estáis allí. frases: (texto, qué pasa antes)."""
    e = Escena(k, 5)
    e.jugador(*tu, mirando)
    e.el(*el, mirando)
    if k == 2:  # en el bar, Duke y Doug en el sitio de todas las noches (npc.c)
        e.animal("DUKE", -128, -128, S, 0)
        e("SPAWN_EXECUTOR 2, " + e.rama(["SETUP_ENTITY 32, ENTITY_ASSET_DOUG, 1", "SET_ENTITY_ANIMATIONS 32, 0, 0, 0, 0, 0, 0", "SET_BEHAVIOR_FLAGS 0",
                                         "SET_ENTITY_NON_COLLIDABLE", "SET_COORDINATES -96, 0, 48", "SET_ASSET_ROTATION 2", "SET_ENTITY_DIRECTIONAL_ANIMATION 0"]))
    e.espera(70)
    hacia_ti = E if tu[0] > el[0] else O if tu[0] < el[0] else S if tu[1] > el[1] else N
    for t, que in frases:
        if que == "te mira":
            e.espera(20)
            e.mira(hacia_ti)
            e.tu_miras((hacia_ti + 4) % 8)
        elif que == "aparta":
            e.bocadillo(GOTA)
            e.mira(mirando)
        elif que == "calla":
            e.espera(100)
        e.di(t)
    e.amistad(8)
    e.funde()
    return e


def declara(k, medio, empieza, adios=2, hacia=O, lejos=260):
    """Te lo dice y te pregunta; los dos finales son definitivos, como en las de ellas.
    empieza: cómo os encontráis; hacia, por dónde se va."""
    e = Escena(k, 4)
    empieza(e)
    medio(e)
    e.hecho()

    def tambien():
        e.bocadillo(CORAZON_ROJO, tuyo=True)
        e.amistad(10)
        e.di("declara_si")
        e.se_va(adios, "declara_adios", hacia, lejos)

    def a_otro():
        e.espera(20)
        e.di("declara_no")
        e.bocadillo(GOTA)
        e.se_va(2, None, hacia, lejos)
    e.pregunta(tambien, a_otro)
    return e


def harris_declara(e):
    e.di("declara_hola")
    e.te_coge()
    e.da(CARTA)
    e.di("declara_dice", "declara_mas")
    e.bocadillo(GOTA)
    e.quita()
    e.tu(f"SET_ENTITY_DIRECTIONAL_ANIMATION {P}STANDING_DIRECTIONAL")


# --- Gray -------------------------------------------------------------------------------
def gray_propio():
    e = Escena(1, 1)
    e.jugador(-352, 0, S, "SET_WAIT_FRAMES 30", "ENTITY_WALK 60, DIRECTION_S, 2", "SET_ASSET_ROTATION 2")  # sales de casa, hasta (-352, 120)
    e.animal("PLAYER_DOG", -408, 124, O, "DOG_ANIMATION_SITTING_HAPPY_DIRECTIONAL")
    e.el(-436, 116, E, 27)
    e.espera(120)
    e.di("propio_perro")
    e.espera(20)
    e.mira(E)
    e.bocadillo(SORPRESA)
    e.di("propio_hola", "propio_listo", "propio_bien")
    e.amistad(5)
    e.espera(30)
    e.di("propio_adios")
    e.se_va()
    return e


def gray_confianza():
    e = Escena(1, 2)
    e.jugador(16, -16, O, "SET_WAIT_FRAMES 30", "ENTITY_WALK 36, DIRECTION_W, 2")  # hasta (-56, -16)
    e.animal("SHEEP", -96, 4, E, 0)
    e.el(-128, -16, E, 27)
    e.espera(100)
    e.mira(E)
    e.di("confianza_no_come")

    def me_quedo():
        e.amistad(8)
        e.di("confianza_queda")
        e.pasa_un_rato()
        e.pose(27)
        e.tu(f"SET_ENTITY_DIRECTIONAL_ANIMATION {P}CROUCHING_2_DIRECTIONAL")
        e.y_vuelve()
        e.espera(60)
        e.di("confianza_ya")
        e.mira(E)
        e.tu_miras(O)
        e.di("confianza_gracias", "confianza_adios")
        e.funde()

    def me_voy():
        e.amistad(4)
        e.di("confianza_va")
        e.funde()
    e.pregunta(me_quedo, me_voy)
    return e


def gray_en_el_rancho(e):
    """Entras por el camino y se te acerca, como Ann (ranchCutscenes, 661)."""
    e.jugador(168, -440, S, "SET_WAIT_FRAMES 20", "ENTITY_WALK 40, DIRECTION_S, 2")  # hasta (168, -360)
    e.el(168, -112, N)
    e.anda(104, N)  # hasta (168, -320)
    e.mira(N)
    e.espera(20)


def gray_declara(e):
    e.di("declara_nada")
    e.anda(20, S)
    e.espera(40)
    e.anda(20, N)
    e.mira(N)
    e.di("declara_mentira")
    e.espera(30)
    e.di("declara_dice")


# --- Jeff -------------------------------------------------------------------------------
def jeff_propio():
    e = Escena(2, 1)
    e.jugador(48, 64, N, "SET_WAIT_FRAMES 30", "ENTITY_WALK 24, DIRECTION_N, 2", "SET_ASSET_ROTATION 2")  # hasta (48, 16)
    e.el(8, 16, S)
    e.espera(70)
    e.mira(E)
    e.di("propio_hola", "propio_secreto", "propio_prueba")
    e.pasa_un_rato()
    e.tu(f"SET_ENTITY_DIRECTIONAL_ANIMATION {P}HOLDING_DIRECTIONAL")
    e("SPAWN_EXECUTOR 2, " + e.rama(["SETUP_ENTITY 39, ENTITY_ASSET_STATIC_ITEM, 1", "SET_ENTITY_ANIMATIONS 39, 0, 0, 0, 0, 0, 0", "SET_BEHAVIOR_FLAGS 0",
                                     "SET_ENTITY_TRACKING_TARGET 0, 0, 14, 20, 255", f"SET_ENTITY_ANIMATION {TE}"]))
    e.y_vuelve()
    e("SET_OTHER_EXECUTOR_PTR 2, " + e.rama(["SET_ENTITY_TRACKING_TARGET 30, 0, 14, 22, 255", "SET_WAIT_FRAMES 30", "DEACTIVATE_SELF"]))
    e.tu_miras(O)
    e.espera(20)
    e.gesto()
    e.espera(20)
    e.di("propio_dulce")
    e.mira(E)
    e.bocadillo(SORPRESA)
    e.amistad(5)
    e.di("propio_mejor")
    e.funde()
    return e


def jeff_confianza():
    e = Escena(2, 2)
    e.jugador(-120, -152, O, "SET_WAIT_FRAMES 30", "ENTITY_WALK 26, DIRECTION_W, 2")  # hasta (-172, -152)
    e.el(-216, -128, O)
    e.espera(90)
    e.mira(E)
    e.di("confianza_hola")

    def con_el():
        e.amistad(8)
        e.pasa_un_rato()
        e.mira(O)
        e.tu(f"SET_ENTITY_DIRECTIONAL_ANIMATION {P}FISHING_DIRECTIONAL")
        e.y_vuelve()
        e.espera(60)
        e.tu(f"SET_ENTITY_DIRECTIONAL_ANIMATION {P}FISHING_LOSE_FISH_DIRECTIONAL", "WAIT_ENTITY_ANIMATION", f"SET_ENTITY_DIRECTIONAL_ANIMATION {P}STANDING_DIRECTIONAL")
        e.bocadillo(SORPRESA)
        e.mira(S)
        e.di("confianza_pica")
        e.espera(60)
        e.mira(E)
        e.tu_miras(O)
        e.di("confianza_escapa", "confianza_te")
        e.funde()

    def sin_mi():
        e.amistad(4)
        e.di("confianza_no")
        e.funde()
    e.pregunta(con_el, sin_mi)
    return e


def jeff_tras_de_ti(e):
    """Sales de la panadería y sale él detrás, como Maria (village2Cutscenes, 517)."""
    e.jugador(224, 240, S, "SET_WAIT_FRAMES 20", "ENTITY_WALK 40, DIRECTION_S, 2")  # hasta (224, 320)
    e.espera(64)
    e.el(224, 216, S)
    e.anda(28, S)  # hasta (224, 272)
    e.mira(S)
    e.bocadillo(SORPRESA, tuyo=True, cuanto=30)
    e.tu_miras(N)


def jeff_declara(e):
    e.di("declara_hola")
    e.mira(O)
    e.espera(50)
    e.te_mira()
    e.di("declara_dice", "declara_mas")


# --- Cliff ------------------------------------------------------------------------------
def cliff_propio():
    e = Escena(3, 1)
    e.jugador(-112, 192, O, "SET_WAIT_FRAMES 30", "ENTITY_WALK 22, DIRECTION_W, 2")  # hasta (-156, 192)
    e.el(-206, 192, E)
    # Cain, en su brazo, como en las escenas del juego en el monte.
    e.animal("HAWK", -206, 192, E, 0, "SET_ENTITY_TRACKING_TARGET 30, -18, 16, -4, 255")
    e.espera(80)
    e.di("propio_huevo", "propio_amigo", "propio_brazo")
    e.tu(f"SET_ENTITY_DIRECTIONAL_ANIMATION {P}HOLDING_DIRECTIONAL", f"SET_ASSET_ROTATION {S}")  # de cara: se ve a Cain en tus manos
    e.espera(20)
    e("SET_OTHER_EXECUTOR_PTR 5, " + e.rama(["SET_ENTITY_DIRECTIONAL_ANIMATION 16", "SET_ENTITY_TRACKING_TARGET 0, 0, 48, 0, 255", "SET_WAIT_FRAMES 24",
                                             "SET_ASSET_ROTATION 0", "SET_ENTITY_DIRECTIONAL_ANIMATION 0", "SET_ENTITY_TRACKING_TARGET 0, 0, 16, 18, 255"]))
    e.espera(60)
    e.bocadillo(CORAZON_ROJO, tuyo=True)
    e.di("propio_gusta")
    e.amistad(5)
    e.di("propio_adios")
    e.funde()
    return e


def cliff_confianza():
    e = Escena(3, 2)
    e.jugador(-340, -32, E, "SET_WAIT_FRAMES 30", "ENTITY_WALK 24, DIRECTION_E, 2", f"SET_ENTITY_DIRECTIONAL_ANIMATION {P}PICKING_UP_DIRECTIONAL", "WAIT_ENTITY_ANIMATION",
              f"SET_ENTITY_DIRECTIONAL_ANIMATION {P}HOLDING_DIRECTIONAL")  # hasta (-292, -32)
    e.suelta(CARTA, -274, -32)
    e.el(-332, -224, S)
    e.espera(52)
    e("SET_OTHER_EXECUTOR_PTR 2, " + e.rama(["SET_WAIT_FRAMES 10", "SET_ENTITY_TRACKING_TARGET 0, 0, 14, 20, 255"]))
    e.espera(60)
    e.anda(96, S)  # por donde entras tú, hasta (-332, -32)
    e.mira(E)
    e.tu(f"SET_ASSET_ROTATION {O}")
    e.di("confianza_mia")

    def se_la_das():
        e.gesto()
        e("SET_OTHER_EXECUTOR_PTR 2, " + e.rama(["SET_ENTITY_TRACKING_TARGET 30, 0, 14, 22, 255"]))
        e.tu_miras(O)
        e.espera(30)
        e.quita()
        e.mira(E)

    def quienes():
        e.amistad(6)
        se_la_das()
        e.di("confianza_quien", "confianza_perder", "confianza_adios")
        e.funde()

    def toma():
        e.amistad(8)
        se_la_das()
        e.di("confianza_toma", "confianza_perder", "confianza_adios")
        e.funde()
    e.pregunta(quienes, toma)
    return e


def cliff_en_el_monte(e):
    e.visita = True
    e.el(0, 0, S)
    aguarda(e, N)


def cliff_declara(e):
    e.di("declara_sur")
    e.espera(30)
    e.di("declara_palabras")
    e.espera(40)
    e.di("declara_dice")


# --- Kai --------------------------------------------------------------------------------
def kai_propio():
    e = Escena(4, 1)
    e.jugador(120, -32, O, "SET_WAIT_FRAMES 30", "ENTITY_WALK 24, DIRECTION_W, 2")  # hasta (72, -32)
    e.el(32, -32, S)
    e.espera(70)
    e.mira(E)
    e.di("propio_tierra", "propio_ayuda")
    e.pasa_un_rato()
    e.pose(38)
    e.tu(f"SET_ASSET_ROTATION {O}", f"SET_ENTITY_DIRECTIONAL_ANIMATION {P}CROUCHING_2_DIRECTIONAL")
    e.y_vuelve()
    e.espera(40)
    e.di("propio_caer")
    e.mira(E)
    e.tu_miras(O)
    e.di("propio_cara")
    e.bocadillo(GOTA)
    e.amistad(5)
    e.di("propio_adios")
    e.funde()
    return e


def kai_confianza():
    e = Escena(4, 2)
    e.jugador(64, -16, O, "SET_WAIT_FRAMES 30", "ENTITY_WALK 20, DIRECTION_W, 2")  # hasta (24, -16)
    e.el(-16, -16, N)
    e.espera(70)
    e.mira(E)
    e.di("confianza_hola")
    e.mira(N)
    e.espera(30)
    e.di("confianza_barrica")
    e.mira(E)

    def dilo():
        e.amistad(8)
        e.bocadillo(SORPRESA)
        e.di("confianza_dilo", "confianza_adios")
        e.funde()

    def a_ver():
        e.amistad(8)
        e.di("confianza_prueba")
        e.da(VINO)
        e.comes("DRINKING")
        e.bocadillo(CORAZON_ROJO, tuyo=True)
        e.di("confianza_rico", "confianza_adios")
        e.funde()
    e.pregunta(dilo, a_ver)
    return e


def kai_en_el_vinedo(e):
    """Como Karen en la playa: te espera a la entrada."""
    e.visita = True
    e.el(320, 28, S)  # al irse hacia el norte no llega al escalón de z = -120
    aguarda(e, N)


def kai_declara(e):
    e.di("declara_espera")
    e.bocadillo(SUDOR)
    e.mira(O)
    e.espera(40)
    e.te_mira()
    e.di("declara_valor")
    e.espera(20)
    e.di("declara_dice", "declara_mas")
    e.bocadillo(GOTA)


ESCENAS = [
    regalo(0, SOPA, "EATING"), harris_propio(), harris_confianza(), salida(0), declara(0, harris_declara, lambda e: llega(e, manos_libres=True), adios=4),
    noche(0, (-128, 112), (-88, 112), S, [("salida_vista", None), ("salida_luces", None), ("salida_piernas", "te mira"), ("salida_apuro", "aparta"), ("salida_adios", "calla")]),
    regalo(1, TORTILLA, "EATING"), gray_propio(), gray_confianza(), salida(1), declara(1, gray_declara, gray_en_el_rancho, hacia=S, lejos=160),
    noche(1, (248, -150), (208, -150), S, [("salida_flores", None), ("salida_callado", "calla"), ("salida_adios", "te mira")]),
    regalo(2, TARTA, "EATING"), jeff_propio(), jeff_confianza(), salida(2), declara(2, jeff_declara, jeff_tras_de_ti, adios=4, hacia=N, lejos=64),
    noche(2, (-96, -32), (-136, -32), E, [("salida_bar", None), ("salida_puerta", "te mira"), ("salida_noche", "calla")]),
    regalo(3, TE, "DRINKING"), cliff_propio(), cliff_confianza(), salida(3), declara(3, cliff_declara, cliff_en_el_monte, hacia=N),
    noche(3, (-368, 288), (-328, 288), O, [("salida_sitios", None), ("salida_estrellas", "calla"), ("salida_compania", "te mira"), ("salida_adios", "calla")]),
    regalo(4, NARANJA, "EATING"), kai_propio(), kai_confianza(), salida(4), declara(4, kai_declara, kai_en_el_vinedo, adios=4, hacia=N, lejos=112),
    noche(4, (-240, -32), (-240, -72), E, [("salida_mar", None), ("salida_casa", None), ("salida_ensenar", "te mira"), ("salida_adios", "calla")]),
]

CABECERA = """; Generado por herramientas/eventos_corazon.py (no editar a mano).
#include "entities.h"
#include "texts.h"
#include "dialogues.h"
#include "entityAnimationLabels.h"

.buffer 2

.local var0, u32, 0

.array npcAffection, u8

.dispatch:
    TOGGLE_PAUSE_ENTITIES
    SET_MESSAGE_INTERPOLATION -4, 0, 0
    SET_MESSAGE_BOX_ASSETS 0, 0, 0, 0
    SET_MESSAGE_BOX_VIEW_POSITION 0, 24, -64, 352
"""
COMUN = """    SET_SPECIAL_BIT 0, gCutsceneCompletionFlags
    DEACTIVATE_SELF

.quieto:
    SET_WAIT_FRAMES 1
    EXECUTE_SUBROUTINE .quieto

.suelta_al_jugador:
    SET_ENTITY_DIRECTIONAL_ANIMATION PLAYER_ANIMATION_STANDING_DIRECTIONAL
    SET_ENTITY_MAP_SPACE_INDEPENDENT FALSE
    DEACTIVATE_SELF

"""


SIMBOLOS = ("gCutsceneIndex", "gCutsceneCompletionFlags", "gHappiness", "npcAffection", "gHour", "gItemBeingHeld", "gCameraRotationOffset")


def escribe(escenas, cuantas, todos, comun, segmentos=()):
    """El banco y sus símbolos. segmentos: lo que lee de la ROM, con su sitio de datos/simbolos_*.txt."""
    decomp, salida_, simbolos = sys.argv[1:4]
    assert sorted((e.k, e.n) for e in escenas) == [(k, n) for k in range(5) for n in range(cuantas)]
    reparto = "".join(f"    BRANCH_U16_VAR_WITHIN_RANGE {e.numero()}, {e.numero()}, gCutsceneIndex, .{e.nombre}\n" for e in escenas)
    # El reparto y lo común van en medio: los saltos solo alcanzan 32 KB.
    m = len(escenas) // 2
    antes, luego = ("".join(e.texto() for e in es) for es in (escenas[:m], escenas[m:]))
    texto = CABECERA.replace("eventos_corazon", Path(sys.argv[0]).stem) + "    EXECUTE_SUBROUTINE .reparto\n\n" + antes + ".reparto:\n" + reparto + comun + luego
    for quien, dichos in todos.items():  # que no sobre ninguna frase
        usados = {int(n) for n in re.findall(rf"{quien.upper()}_TEXT_INDEX, (\d+)$", texto, re.M)}
        sobran = [t for i, t in enumerate(dichos) if i not in usados]
        assert not sobran, (quien, sobran)
    open(salida_, "w", encoding="utf-8", newline="\n").write(texto)
    todas = "".join(open(f"{decomp}/config/us/{f}", encoding="utf-8").read() for f in ("symbol_addrs.txt", "common_bss.ld"))
    with open(simbolos, "w", encoding="utf-8", newline="\n") as f:
        f.write("# Símbolos de la decomp (config/us/symbol_addrs.txt y common_bss.ld)\n")
        for s in SIMBOLOS:
            f.write(f"{s} = {int(re.search(rf'^{s}\s*=\s*(0x[0-9A-Fa-f]+);', todas, re.M)[1], 16):#010x}\n")
        otros = "".join(open(f"datos/simbolos_{b}.txt", encoding="utf-8").read() for b in ("village1", "house"))
        for s in segmentos:
            f.write(re.search(rf"^{s} = \w+", otros, re.M)[0] + "\n")


if __name__ == "__main__":
    escribe(ESCENAS, 6, CORAZON, COMUN)
