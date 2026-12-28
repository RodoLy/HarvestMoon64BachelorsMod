"""Juega las escenas del mod de principio a fin en el código del juego de verdad.

Las demás pruebas miran una pieza cada una; esta es la que ve si algo se queda
colgado, que es lo que pasó con el nombre del bebé en la 0.2.0: la escena acababa
bien, pero descargaba el mapa y la salida de la casa lo esperaba para siempre.
Usa ejecutor.py: la ROM, el mod compilado y una copia de una partida.

Con cada uno de los cinco:
  ella        nace el bebé con Claire: despierta en la cama, no se mueve de ella
              aunque se toque el mando, nace a las 15, el nombre, la noche y el día
              siguiente; los animales han comido y el huerto está regado; si ese
              día hay fiesta, se espera al otro
  el          lo mismo con el chico: de día, un día normal; a las 15, la Diosa
  boda        el domingo de la boda y el día siguiente, ya casados
  fuegos, barcos, luna, estrellas (y con _no: le dices que no)   las noches de
              pareja, desde que él llega a la granja hasta que acaba
  luciernagas la noche de las luciérnagas, en la playa
  flores      la Fiesta de las Flores: eliges pareja, se lo pides y bailáis
  cosecha     la Fiesta de la Cosecha: habláis, comes el pastel y bailáis
  fiebre0/1/2 la noche de la fiebre del bebé, con cada respuesta
  final, final_bebe   la visita de tu padre, los créditos y seguir jugando
  cena_tuya, cena_boda, cena_bebe (y con _mal: no te acuerdas; y con 2: hay un bebé)
              tu cumpleaños, el aniversario y el cumpleaños del bebé, en la cocina
  cumple      el cumpleaños de él: te lo dice, le das un regalo y le gusta
  diosa, diosa_rey, diosa_otro
              la Fiesta de las Flores con Claire de Diosa: con su marido, que es el rey; soltera, con
              el rey; y casada, con otro (DIOSA=1 en el entorno: con la parte de Farm Girl 1.0.5)
  dia         un día entero de casados, hablándole a cada hora

Va con el mod de la granjera también cargado, si está compilado al lado: cambia la
pantalla del nombre, los textos y a quien juega, y es como lo juega quien lleva a
Claire. Así, además, el mod tiene que saber él solo quién juega (opción «hijos» en
automático). Con --solo va sin ella, diciéndoselo en la opción.

Uso (desde la raíz del repositorio):
  python3 -B herramientas/prueba_juego.py <decomp> <partida.bin> [escena|marido ...] [--ver] [--solo]
"""
import hashlib
import multiprocessing
import os
import struct
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hijos_diario
from ejecutor import A, CARGA, FIN_DE_DIA, JUEGO, NOMBRE, START, Fallo, Juego

ELF = os.environ.get("MOD_ELF", "mod/build/mod.elf")
GRANJERA = os.environ.get("GRANJERA_ELF", "../HarvestMoon64FarmGirlMod/mod/build/mod.elf")
CON_ELLA = os.path.exists(GRANJERA) and "--solo" not in sys.argv
RIVALES = ["harris", "gray", "jeff", "cliff", "kai"]
CHICAS = ["maria", "popuri", "elli", "ann", "karen"]  # con ella, la adopción; con el chico, el juego original
# lifeEventBits y specialDialogueBits (src/game/gameStatus.h)
MARRIED, HAVE_BABY, ENGAGED, WIFE_PREGNANT, ANIMAL_DIED, BABY_FEVER = 0, 1, 15, 31, 43, 216
MARRIED_DIALOGUE, HAVE_BABY_DIALOGUE = 3, 4
PRIMAVERA, VERANO, OTONO, INVIERNO = 1, 2, 3, 4
GRANJA, CASA, COCINA, PLAYA, PLAZA = 0, 10, 15, 39, 97  # puntos de entrada (src/assetIndices/maps.h)
HELD_ITEM = 0x2C  # en gPlayer
PARADO = 1500  # fotogramas (25 s) sin que cambie nada, ni esperar a que acabe un sonido: colgado
VER = "--ver" in sys.argv


# --- El que juega ------------------------------------------------------------
def sigue(j, hasta, que, tope=12000, cada=12, siempre=None, elige=(), anda=False, habla_con=False):
    """Avanza tocando A de vez en cuando hasta que se cumple; si se para, falla.
    elige: la fila que se escoge en cada menú que salga (si no, la primera).
    anda: además empuja la palanca a ratos.
    habla_con: le habla a quien esté esperando a que le hables en la escena."""
    antes, quieto, vistos, menus, abierto = None, 0, len(j.dichos), 0, False
    for k in range(tope):
        if hasta(j):
            return
        if menu(j) != abierto:
            abierto = not abierto
            menus += abierto
        if abierto and menus <= len(elige):
            j.p8("dialogues", elige[menus - 1], SESION + 0x17)
        j.fotograma(A if k % cada == 0 else 0, *((60, 60) if anda and k % 90 > 60 else (0, 0)))
        if habla_con and k % 60 == 30 and tranquilo(j):
            e = espera_que_le_hablen(j)
            if e is not None:
                habla(j, e)
        if siempre:
            siempre(j)
        if VER:
            for d in j.dichos[vistos:]:
                print(f"    f{d[0]} [{d[2]}:{d[3]}] {d[4]}")
        vistos = len(j.dichos)
        if k % 20 == 0:
            ahora = (j.L.queda_sonido(), j.pantalla, j.escena, vistos, j.u8("gHour"), j.lee("messageBoxes", 0xA8), j.lee("cutsceneExecutors", 42 * 0x70))
            quieto = quieto + 20 if ahora == antes else 0
            antes = ahora
            if quieto > PARADO:
                break
    raise Fallo(f"no llega a «{que}»: {j}")


SESION = 0xD8  # dialogues[0].sessionManager


def menu(j):
    return bool(j.u16("dialogues", SESION + 0x1A) & 0x20 and j.u8("dialogues", SESION + 0x16) > 1)


def libre(j):
    """Con el mando en la mano, y sin nada a medias (al despertar, el desayuno: gPlayer.actionHandler)."""
    return j.pantalla == JUEGO and j.escena is None and j.u16("gPlayer", 0x64) == 0 and bool(j.llama("checkEntityMapSpaceDependent", 0)) and not j.llama("checkEntityPaused", 0)


def numeros(j, desde):
    return [d[3] for d in j.dichos[desde:] if d[1] == 0]


def jugador(j):
    return j.f32("entities", 0x28), j.f32("entities", 0x30)


def habla(j, entidad):
    """Te pone a su lado, mirándole, toca A y te devuelve a tu sitio."""
    e = 0x6C * entidad
    guion = lambda: [j.ejecutor(i)["ptr"] for i in range(42) if j.u16("cutsceneExecutors", 0x70 * i + 0x64) == entidad]
    for _ in range(6):
        j.avanza(12)  # suelta A, y que acabes lo que estuvieras haciendo
        antes = j.pantalla, len(j.dichos), guion()
        tuyo, mirabas = j.lee("entities", 12, 0x28), j.u8("entities", 0x67)
        if ponte_al_lado(j, e):
            j.fotograma(A)
        j.pon("entities", tuyo, 0x28)
        j.p8("entities", mirabas, 0x67)
        if (j.pantalla, len(j.dichos), guion()) != antes:
            return
    raise Fallo(f"la entidad {entidad} no contesta: {j}")


def ponte_al_lado(j, e):
    x, y, z = struct.unpack(">3f", j.lee("entities", 12, e + 0x28))
    for dx, dz in ((0, 1), (1, 0), (-1, 0), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)):
        for mira in range(8):
            j.pon("entities", struct.pack(">3f", x + 16 * dx, y, z + 16 * dz), 0x28)
            j.p8("entities", mira, 0x67)
            j.llama("checkEntityProximity", 0, 0, 0x41000000, 0)  # 8.0 hacia delante, como handlePlayerInput
            if j.u16("entities", e + 0x58) == 0:
                return True
    return False


def espera_que_le_hablen(j):
    """El personaje de la escena que al hablarle con A sigue con lo suyo (SET_CALLBACK_ROUTINE)."""
    for i in range(42):
        b = 0x70 * i
        if j.u16("cutsceneExecutors", b + 0x6C) & 1 and j.u16("cutsceneExecutors", b + 0x1C) == 0 and j.u16("cutsceneExecutors", b + 0x1E) & A:
            return j.u16("cutsceneExecutors", b + 0x64)


def habla_en_la_fiesta(j, ejecutor, marcas, que):
    """Espera a que la Fiesta de las Flores llegue a ese punto (sus marcas) y le habla."""
    sigue(j, lambda j: j.u32(0x802F5000) & 7 in marcas and tranquilo(j), que, 4000)
    habla(j, j.u16("cutsceneExecutors", 0x70 * ejecutor + 0x64))


def tranquilo(j):
    """Sin nadie hablando: la caja de texto está cerrada (MESSAGE_BOX_TEXT_COMPLETE)."""
    return not j.llama("checkEntityPaused", 0) and j.u32("messageBoxes", 0xA4) & 6 != 2


def fecha(j, estacion, dia, semana=None, ano=None):
    """Se acuesta la víspera: el juego empieza ese día como siempre."""
    j.p8("gSeason", estacion if dia > 1 else (estacion - 2) % 4 + 1)
    j.p8("gDayOfMonth", dia - 1 or 30)
    if semana is not None:
        j.p8("gDayOfWeek", (semana - 1) % 7)
    if ano is not None:
        j.p8("gYear", ano)
    acuesta(j)


def ve(j, sitio, hora):
    j.p8("gHour", hora)
    j.p8("gMinutes", 0)
    j.llama("setSpawnPoint", sitio)
    j.llama("setMainLoopCallbackFunctionIndex", CARGA)
    j.fotograma()


def cura(j):
    """Todos los animales sanos y comidos: que no haya un funeral en medio."""
    for tabla, tam, cuantos, estado, dias in (("gChickens", 0x24, 12, 0x1D, 0x1F), ("gFarmAnimals", 0x30, 8, 0x20, 0x22)):
        for i in range(cuantos):
            j.p8(tabla, 0, tam * i + estado)
            j.p8(tabla, 0, tam * i + dias)
    j.llama("feedAllAnimals")
    j.llama("clearLifeEventBit", ANIMAL_DIED)


def acuesta(j):
    cura(j)
    j.llama("setMainLoopCallbackFunctionIndex", FIN_DE_DIA)
    j.fotograma()


def bautiza(j):
    j.avanza(120)
    for _ in range(3):  # tres letras, y START lleva a OK
        j.pulsa(A, 10)
    j.pulsa(START, 10)
    j.pulsa(A, 60)
    sigue(j, lambda j: j.pantalla != NOMBRE, "salir de la pantalla del nombre", 1500, cada=40)
    assert j.lee("gBabyName", 1) != b"\xff", "el bebé se queda sin nombre"


base = None


def arranca(decomp, partida):
    """El juego encendido y con los mods puestos. Tarda más que muchas escenas, así que
    se hace una vez y cada caso sigue en una copia del proceso (fork)."""
    global base
    base = Juego(decomp, [GRANJERA, ELF] if CON_ELLA else ELF, open(partida, "rb").read())


def empieza(decomp, partida, marido, hijos=1):
    """hijos: 1, juega ella; 2, el chico."""
    if base is None:
        arranca(decomp, partida)
    j = base
    assert j.fotogramas == 0, "esta copia ya se ha jugado"
    with tempfile.TemporaryDirectory() as t:
        hijos_diario.main(partida, f"{t}/p.bin", "4", marido, callado=True)
        datos = bytearray(open(f"{t}/p.bin", "rb").read())
    if CON_ELLA:  # la marca de la granjera en el diario: 1 la chica, 2 el chico
        diario = datos[0x3000:0x4000]
        diario[0x2F0:0x2F2] = 0x47, hijos
        diario[0xFFE:] = struct.pack(">H", hijos_diario.suma(diario))
        datos[0x3000:0x4000] = diario
    j.sram[:] = bytes(datos[:len(j.sram)])
    j.L.opcion(b"hijos", 0 if CON_ELLA else hijos)
    j.abre_diario(4)
    cura(j)
    sigue(j, libre, "el primer día en casa")
    return j


def vida(j, **bits):
    for n, v in bits.items():
        j.llama("setLifeEventBit" if v else "clearLifeEventBit", globals()[n])


def con_bebe(j, edad):
    vida(j, HAVE_BABY=1, WIFE_PREGNANT=0)
    j.llama("setSpecialDialogueBit", HAVE_BABY_DIALOGUE)
    j.p8("gBabyAge", edad)
    j.pon("gBabyName", b"\x0a\x0b\x0c\xff\xff\xff")


# --- Las escenas -------------------------------------------------------------
# En la cama: quien da a luz (con el dibujo de ella o con el del chico) y el bebé,
# donde lo pone el juego con las esposas (.executor_4_baby_e25_anim_13).
def cama():
    return (-191.0, 15.0, -173.0, 481) if CON_ELLA else (-197.0, 11.0, -165.0, 481)


BEBE_CAMA = (-164.0, 24.0, -168.0, 13)


def esta(j, e):
    s = 0x6C * e
    return (*(j.f32("entities", s + o) for o in (0x28, 0x2C, 0x30)), j.u16("entities", s + 0x54))


def ella(j, k):
    if k == 0:  # la víspera de una fiesta: se espera un día
        fecha(j, PRIMAVERA, 23)
        sigue(j, libre, "la fiesta, sin parto")
        assert j.u8("gDayOfMonth") == 23, j
    j.p8("farmFieldTiles", PLANTADO, HUERTO)
    acuesta(j)
    dia = 24 if k == 0 else 22
    sigue(j, lambda j: j.escena == 11, "el parto al despertar", 600)
    assert j.u8("gHour") == 6 and j.u8("gDayOfMonth") == dia, j
    n = len(j.dichos)
    visto, bebe = set(), set()

    def mira(j):  # desde que se empieza a ver la casa (5: se abre)
        if j.pantalla in (5, JUEGO):
            visto.add(esta(j, 0))
        if 177 in numeros(j, n) and j.pantalla == JUEGO:
            bebe.add(esta(j, 25))

    sigue(j, lambda j: j.pantalla == NOMBRE, "la pantalla del nombre", anda=True, siempre=mira)
    assert numeros(j, n) == [251, 164, *range(168, 179)], numeros(j, n)
    assert visto == {cama()} and bebe == {BEBE_CAMA}, (visto, bebe)
    assert j.u8("gHour") == 15 and j.u8("gWeather") == SOL, j
    assert j.u8("farmFieldTiles", HUERTO) == PLANTADO + 1, j.u8("farmFieldTiles", HUERTO)
    comidos = [j.u16("gFarmAnimals", 0x30 * i + 0x2C) for i in range(8)]
    assert all(x & COMIDO for x in comidos), comidos
    bautiza(j)
    sigue(j, lambda j: j.escena == 12 and j.pantalla == JUEGO, "la noche", 3000)
    assert (esta(j, 0), esta(j, 25)) == (cama(), BEBE_CAMA), (esta(j, 0), esta(j, 25))
    nombre_y_noche(j, dia, bautizado=True)
    assert not j.u16("entities", 0x6A) & SIN_GRAVEDAD, "sigue sin gravedad al día siguiente"


COMIDO = 8  # FARM_ANIMAL_FED
SIN_GRAVEDAD = 0x80  # ENTITY_Y_MOVEMENT
SOL = 1
PLANTADO, HUERTO = 8, 5 * 20 + 5  # TURNIP_PLANTED_STAGE_1 (el 9 es regado), en la casilla 5, 5


def el(j, k):
    acuesta(j)
    sigue(j, libre, "una mañana normal")
    assert j.u8("gDayOfMonth") == 22, j
    ve(j, CASA, 15)
    n = len(j.dichos)
    sigue(j, lambda j: j.pantalla == NOMBRE, "la pantalla del nombre")
    assert numeros(j, n) == [567, 177, 164, 254, 251, 178], numeros(j, n)
    assert k >= 5 or sum("GODDESS" in d[4] for d in j.dichos[n:]) == 4, j.dichos[n:]
    nombre_y_noche(j, 22)


ADOPTADO = 501  # pretendientes.c
AVISO_PARTERA, PUEBLO_2, MIDWIFE = 500, 62, 22  # CUTSCENE_VILLAGE2_MARIA_PREGNANT_MIDWIFE y las cuatro siguientes
CUNA = 21  # HAVE_BABY_BED


def noveno_dia(j, k, viene):
    """La partera, el noveno día en el pueblo: solo si tu mujer está embarazada."""
    j.p8("gWifePregnancyCounter", 8)
    j.p8("npcAffection", 200, MIDWIFE)
    j.llama("setSpecialDialogueBit" if viene else "clearSpecialDialogueBit", 332 + k)
    acuesta(j)
    sigue(j, libre, "el noveno día")
    assert j.u8("gWifePregnancyCounter") == 9 and bool(j.llama("checkSpecialDialogueBit", 332 + k)) == viene, j
    j.p8("gWeather", SOL)
    ve(j, PUEBLO_2, 10)
    vistas = set()
    if viene:
        sigue(j, lambda j: j.escena == AVISO_PARTERA + k, "la partera", 900)
        sigue(j, libre, "acaba la partera")
    else:
        sigue(j, lambda j: libre(j) and tranquilo(j), "el pueblo, sin partera", 900, siempre=lambda j: vistas.add(j.escena))
        assert AVISO_PARTERA + k not in vistas, vistas
    assert j.u8("gWifePregnancyCounter") == 9 + viene, j  # su visita se lleva el día
    j.p8("gWifePregnancyCounter", 59)
    ve(j, CASA, 18)
    sigue(j, libre, "de vuelta en casa")


def ellas(j, k):
    """La granjera con una de las cinco: nadie está embarazada y la Diosa trae al bebé, y la cuna."""
    noveno_dia(j, k, False)
    vida(j, CUNA=0)
    acuesta(j)
    sigue(j, libre, "una mañana normal")
    dia = j.u8("gDayOfMonth")
    ve(j, CASA, 15)
    n = len(j.dichos)
    sigue(j, lambda j: j.pantalla == NOMBRE, "la pantalla del nombre")
    assert numeros(j, n) == [567, 177, 164, 254, 251, 178], numeros(j, n)
    assert j.bit("lifeEventBits", CUNA), "no trae la cuna"
    nombre_y_noche(j, dia)
    assert j.llama("checkSpecialDialogueBit", ADOPTADO) and not j.llama("checkSpecialDialogueBit", 332 + k), j
    assert j.llama("checkSpecialDialogueBit", 337 + k), "el juego no sabe que tenéis un bebé"


def original(j, k):
    """El chico con una de las cinco: el embarazo y el parto del juego, sin tocar."""
    noveno_dia(j, k, True)
    acuesta(j)
    n = len(j.dichos)
    vistas = set()
    # La partera te echa de casa por la mañana: sales y vuelves a las tres.
    sigue(j, lambda j: j.escena == 4 + 7 * k and j.pantalla == JUEGO, "el parto al despertar", 900)
    ve(j, 0, 7)  # FARM_SPAWN_POINT_1
    sigue(j, lambda j: j.pantalla == JUEGO and tranquilo(j), "fuera de casa", 900)
    ve(j, CASA, 15)
    sigue(j, lambda j: 176 in numeros(j, n) and tranquilo(j), "que nazca", 6000, siempre=lambda j: vistas.add(j.escena))
    j.avanza(30)

    def toca_la_cama(j):  # y con eso ella te pide el nombre
        if j.pantalla == JUEGO and 178 not in numeros(j, n):
            j.p8("interactedWithLevelInteractionIndex", 33)
    sigue(j, lambda j: j.pantalla == NOMBRE, "la pantalla del nombre", 6000, siempre=toca_la_cama)
    assert 4 + 7 * k in vistas and not {567, 254} & set(numeros(j, n)) - ({254} if k == 1 else set()), (vistas, numeros(j, n))
    assert not any("GODDESS" in d[4] for d in j.dichos[n:]), j.dichos[n:]
    bautiza(j)
    sigue(j, lambda j: j.escena == 5 + 7 * k and j.pantalla == JUEGO, "su noche", 3000)
    sigue(j, lambda j: j.bit("lifeEventBits", HAVE_BABY), "el día siguiente", 9000)
    assert not j.llama("checkSpecialDialogueBit", ADOPTADO), "no es adoptado"


def nombre_y_noche(j, dia, bautizado=False):
    if not bautizado:
        bautiza(j)
    n = len(j.dichos)
    sigue(j, lambda j: j.escena == 12 and j.pantalla == JUEGO, "la noche", 3000)
    sigue(j, lambda j: j.u8("gDayOfMonth") == dia + 1, "el día siguiente")
    assert numeros(j, n) == [312], numeros(j, n)
    sigue(j, libre, "el bebé en casa")
    assert j.bit("lifeEventBits", HAVE_BABY) and not j.bit("lifeEventBits", WIFE_PREGNANT) and j.u8("gHour") == 6, j


def boda(j, k):
    vida(j, MARRIED=0, ENGAGED=1, WIFE_PREGNANT=0)
    j.llama("clearSpecialDialogueBit", MARRIED_DIALOGUE)
    fecha(j, PRIMAVERA, 21, semana=0)
    sigue(j, lambda j: j.escena == 400 + k, "la boda", 600)
    sigue(j, lambda j: j.u8("gDayOfMonth") == 22, "el día siguiente", 20000)
    sigue(j, libre, "ya casados")
    assert j.bit("lifeEventBits", MARRIED) and not j.bit("lifeEventBits", ENGAGED), j


def noche(estacion, dia, hora, si, dice):
    def juega(j, k):
        vida(j, WIFE_PREGNANT=0)
        fecha(j, estacion, dia)
        sigue(j, libre, "ese día")
        assert (j.u8("gSeason"), j.u8("gDayOfMonth")) == (estacion, dia), j
        for _ in range(12):  # las visitas que esa partida tenga pendientes van antes
            ve(j, GRANJA, 10)
            if j.escena is None:
                break
            j.avanza(60)
        ve(j, CASA, 17)  # a las 17 pasa el camión de los envíos
        sigue(j, libre, "la tarde en casa")
        n = len(j.dichos)
        ve(j, GRANJA, hora)
        sigue(j, lambda j: j.escena in (161, 162, 240, 245), "la escena de la noche", 300)
        sigue(j, lambda j: libre(j) and not j.escena or j.u8("gDayOfMonth") != dia, "el final de la noche", 20000,
              elige=(0 if si else 1,), habla_con=True)
        assert numeros(j, n)[:len(dice)] == dice, numeros(j, n)
        assert j.u8("gDayOfMonth") == (dia + 1 if si else dia), j
        sigue(j, libre, "seguir jugando")
    return juega


def luciernagas(j, k):
    vida(j, WIFE_PREGNANT=0)
    fecha(j, VERANO, 17)
    sigue(j, libre, "ese día")
    ve(j, PLAYA, 18)
    sigue(j, lambda j: j.escena == 1050, "las luciérnagas", 300)
    sigue(j, lambda j: j.u8("gDayOfMonth") == 18 or libre(j), "el final de la noche", 30000)
    sigue(j, libre, "seguir jugando")


def flores(j, k):
    vida(j, WIFE_PREGNANT=0)
    fecha(j, PRIMAVERA, 23)
    sigue(j, libre, "ese día")
    amistad = j.u8("npcAffection", 6 + k)
    j.p8("npcAffection", 230, 6 + k)
    ve(j, PLAZA, 10)
    sigue(j, lambda j: j.escena == 950, "la Fiesta de las Flores", 300)
    n = len(j.dichos)
    habla_en_la_fiesta(j, 6, (2, 6), "poder hablar con el alcalde")
    habla_en_la_fiesta(j, 14 + k, (4, 6), "poder pedírselo")
    sigue(j, lambda j: not menu(j) and tranquilo(j) and len(numeros(j, n)) > 3, "decirle que no", 3000, elige=(1,))
    habla_en_la_fiesta(j, 14 + k, (4, 6), "volver a pedírselo")
    sigue(j, lambda j: j.u8("gDayOfMonth") == 24, "el día siguiente", 30000)
    assert {0: 68, 1: 75, 2: 80, 3: 86, 4: 92}[k] in numeros(j, n), numeros(j, n)
    assert j.u8("npcAffection", 6 + k) >= 239, (amistad, j.u8("npcAffection", 6 + k))
    sigue(j, libre, "seguir jugando")


def diosa(soltera, rey):
    """La Fiesta de las Flores con Claire de Diosa (5): elige a quien quiera, también al rey.
    La urna, el desfile y las chicas son de Farm Girl 1.0.5; si la que va cargada no los
    tiene, aquí se hace lo justo para llegar al baile: desfila Maria y el rey no se mete."""
    def juega(j, k):
        vida(j, WIFE_PREGNANT=0)
        fecha(j, PRIMAVERA, 23)
        sigue(j, libre, "ese día")
        if soltera:
            vida(j, MARRIED=0)
            j.p8("gWife", 0xFF)
        else:
            j.p8("npcAffection", 230, 6 + k)
        pide = (k + 1) % 5 if rey == "otro" else k  # otro: casada con uno, se lo pide a otro
        j.p8("npcAffection", 200, 6 + pide)
        j.p8("gHarvestKing", pide + 1 if rey else 6)
        j.p8("gFlowerFestivalGoddess", 5)
        ve(j, PLAZA, 10)
        sigue(j, lambda j: j.escena == 950, "la Fiesta de las Flores", 300)
        if not DIOSA_DE_VERDAD:
            j.p8("gFlowerFestivalGoddess", 0)
        n = len(j.dichos)
        avisos = lambda j: j.u32(0x802F5000) & 7
        sigue(j, lambda j: avisos(j) == 2 and tranquilo(j), "acabar el desfile", 4000)
        if not DIOSA_DE_VERDAD:
            j.p8("gFlowerFestivalGoddess", 5)
            j.p8("gHarvestKing", 6)
        habla_en_la_fiesta(j, 14 + k, (2,), "hablar antes con tu marido")
        sigue(j, lambda j: avisos(j) == 2 and tranquilo(j) and len(numeros(j, n)) > 1, "lo que te dice", 1500)
        if not soltera:
            dice = [d[4] for d in j.dichos[n:] if d[1] == 0][-1]
            assert ("so beautiful", "....", "your grandpa could", "The Goddess, huh", "glad I decided")[k] in dice, dice
        habla_en_la_fiesta(j, 6, (2,), "hablar con el alcalde")
        habla_en_la_fiesta(j, 14 + pide, (4, 6), "poder pedírselo")
        sigue(j, lambda j: j.u32("cutsceneExecutors", 0x70 * 33 + 0x6C) >> 16 & 1, "que empiece el baile", 3000)
        # con ella de diosa el rey no baila aparte: en su sitio están Basil y Lillia
        basil = j.u16("cutsceneExecutors", 0x70 * 6 + 0x64), j.u16("cutsceneExecutors", 0x70 * 7 + 0x64)
        assert basil == (8, 7), f"en el sitio del rey y la diosa: {basil}"
        sigue(j, lambda j: j.u8("gDayOfMonth") == 24, "el día siguiente", 30000)
        assert {0: 68, 1: 75, 2: 80, 3: 86, 4: 92}[pide] in numeros(j, n), numeros(j, n)
        assert j.u8("npcAffection", 6 + pide) >= 209, j.u8("npcAffection", 6 + pide)
        sigue(j, libre, "seguir jugando")
        if DIOSA_DE_VERDAD:
            assert j.u8("gHarvestKing") == (pide + 1 if rey else 6), f"el rey se ha quedado en {j.u8('gHarvestKing')}"
    return juega


DIOSA_DE_VERDAD = "DIOSA" in os.environ  # con Farm Girl 1.0.5 o posterior


FRASES_COSECHA = {0: ({10, 11},), 1: ({12}, {13}), 2: ({16}, {15}), 3: ({20},), 4: ({71}, {69, 70})}


def cosecha(engordado):
    """La Fiesta de la Cosecha: le hablas dos veces, os comen el pastel, le dices que no y luego bailáis."""
    def juega(j, k):
        vida(j, WIFE_PREGNANT=0)
        fecha(j, OTONO, 12)
        sigue(j, libre, "ese día")
        ejecutor = lambda e, d: j.u16("cutsceneExecutors", 0x70 * e + d)
        el, vino = 12 + k, lambda: ejecutor(3, 0x6C) & 1 and ejecutor(3, 0x1E) & A
        ve(j, PLAZA, 10)
        sigue(j, lambda j: j.escena == 1200, "la Fiesta de la Cosecha", 300)
        n = len(j.dichos)
        for valen in FRASES_COSECHA[k]:
            sigue(j, tranquilo, "poder hablarle", 3000)
            j.avanza(30)
            m = len(j.dichos)
            habla(j, ejecutor(el, 0x64))
            j.avanza(20)
            sigue(j, lambda j: tranquilo(j) and not menu(j), "que acabe de hablar", 2000, elige=(engordado,))
            assert set(numeros(j, m)[:1]) <= valen and len(numeros(j, m)) >= 1, (valen, numeros(j, m))
            if numeros(j, m)[0] == 16:
                assert numeros(j, m)[1:] in ([[18], [19]][engordado], [17, [18, 19][engordado]]), numeros(j, m)
        sigue(j, lambda j: vino() and tranquilo(j), "que llegue Elli con el pastel", 6000, cada=10**9)
        habla(j, ejecutor(3, 0x64))
        sigue(j, lambda j: j.u32(0x802F5000) & 1 and tranquilo(j), "el pastel", 9000)
        amistad = j.u8("npcAffection", 6 + k)
        for respuesta in (1, 0):
            j.avanza(30)
            habla(j, ejecutor(el, 0x64))
            sigue(j, menu, "el menú para sacarlo a bailar", 600)
            sigue(j, lambda j: not menu(j) and (tranquilo(j) or not respuesta), "contestar", 1500, elige=(respuesta,))
            assert j.u8("gDayOfMonth") == 12
        sigue(j, lambda j: ejecutor(33, 0x6C) & 1 and not ejecutor(el, 0x6C) & 1, "que empiece el baile", 1500)
        sigue(j, lambda j: j.u8("gDayOfMonth") == 13, "el día siguiente", 30000)
        assert j.u8("npcAffection", 6 + k) >= min(255, amistad + 10) - 1, (amistad, j.u8("npcAffection", 6 + k))
        sigue(j, libre, "seguir jugando")
    return juega


def fiebre(respuesta):
    def juega(j, k):
        con_bebe(j, 40)
        for _ in range(90):  # una noche de cada once
            acuesta(j)
            sigue(j, lambda j: libre(j) or j.escena == 23, "la noche")
            if j.escena == 23:
                break
            j.p8("gBabyAge", 40)
        assert j.escena == 23, "en 90 noches no ha tenido fiebre"
        n, dia = len(j.dichos), j.u8("gDayOfMonth")
        sigue(j, lambda j: j.u8("gDayOfMonth") != dia, "el día siguiente", 30000, elige=(respuesta,))
        assert 351 in numeros(j, n) and {354, 353}.intersection(numeros(j, n)), numeros(j, n)
        sigue(j, libre, "seguir jugando")
        assert j.u8("gWife") == 6 + k
    return juega


def final(bebe):
    def juega(j, k):
        vida(j, WIFE_PREGNANT=0)
        if bebe:
            con_bebe(j, 100)
        fecha(j, VERANO, 1, ano=3)
        vistas = set()
        sigue(j, lambda j: j.escena == 1553, "los créditos", 60000, siempre=lambda j: vistas.add(j.escena))
        sigue(j, lambda j: libre(j) or j.pantalla == 0x32, "acabar los créditos", 60000)
        assert {1550, 1551, 1552} <= vistas, vistas
        assert j.u8("gWife") == 6 + k and j.pantalla != 0x32, j
    return juega


def dia(j, k):
    vida(j, WIFE_PREGNANT=0)
    fecha(j, VERANO, 11)
    sigue(j, libre, "por la mañana")
    veces = 0
    for hora in (*range(6, 24), *range(0, 6)):
        ve(j, CASA, hora)
        sigue(j, libre, f"en casa a las {hora}")
        n = len(j.dichos)
        if j.u16("npcs", 0x28 * (6 + k) + 0x26) & 4:
            habla(j, j.u16("npcs", 0x28 * (6 + k) + 0x18))
            sigue(j, lambda j: libre(j) and tranquilo(j), f"hablarle a las {hora}", 1500)
            veces += len(j.dichos) > n
    assert veces >= 8, f"solo se le puede hablar a {veces} horas"


def cena(que, acierta, edad):
    """que: 13 tu cumpleaños, 14 el aniversario, 15 el cumpleaños del bebé."""
    def juega(j, k):
        vida(j, WIFE_PREGNANT=0)
        if edad:
            con_bebe(j, edad)
        dia = 25 if que == 13 else 14
        j.p8("gPlayerBirthdaySeason", OTONO if que == 13 else PRIMAVERA)
        for nombre, cual in (("anniversary", 14), ("babyBirthday", 15)):
            j.p8(nombre + "Season", OTONO if que == cual else PRIMAVERA)
            j.p8(nombre + "Date", dia if que == cual else 2)
        fecha(j, OTONO, dia)
        sigue(j, libre, "ese día")
        ve(j, COCINA, 16)
        sigue(j, libre, "la cocina a las 16")  # todavía no
        ve(j, CASA, 18)
        sigue(j, libre, "la casa a las 18")
        n, popuri = len(j.dichos), j.u8("npcAffection", 1)
        ve(j, COCINA, 18)
        sigue(j, lambda j: j.escena == que, "la cena", 300)
        assert (j.u8("gWife"), j.u8("npcAffection", 1)) == (6 + k, popuri), "no es quien era"
        listo = lambda j: tranquilo(j) and not menu(j) and espera_que_le_hablen(j) is not None
        sigue(j, listo, "que espere", 600)
        for veces, dice in ((1, [258, 260 if acierta else 261]), (2, [{13: 273, 14: 262, 15: 277}[que]]), (3, [{13: 273, 14: 262, 15: 277}[que]])):
            m = len(j.dichos)
            habla(j, 22)
            buena = {13: 1, 14: 3, 15: 2}[que]
            sigue(j, listo, f"hablarle {veces}", 3000, elige=(buena if acierta else 0,))
            assert numeros(j, m) == dice, (numeros(j, m), dice)
        ve(j, CASA, 19)
        sigue(j, libre, "salir de la cocina")
        ve(j, COCINA, 19)
        sigue(j, libre, "volver a la cocina")  # una vez al día
        assert len(numeros(j, n)) == 4, numeros(j, n)
        acuesta(j)
        sigue(j, lambda j: libre(j) and j.u8("gDayOfMonth") == dia + 1, "el día siguiente")
    return juega


CUMPLE = ((VERANO, 4), (INVIERNO, 6), (INVIERNO, 29), (VERANO, 6), (VERANO, 22))
NABO = 13  # TURNIP_HELD_ITEM; en los diálogos, el 1


def cumple(j, k):
    vida(j, WIFE_PREGNANT=0)
    fecha(j, *CUMPLE[k])
    sigue(j, libre, "ese día")

    def dile(que):
        n = len(j.dichos)
        habla(j, j.u16("npcs", 0x28 * (6 + k) + 0x18))
        sigue(j, lambda j: libre(j) and tranquilo(j), que, 1500)
        return [d for d in j.dichos[n:] if d[1] == 0]

    ve(j, COCINA, 18)
    sigue(j, libre, "la cocina a las 18")
    assert j.u16("npcs", 0x28 * (6 + k) + 0x26) & 4, "no está en la cocina"
    j.p8("npcAffection", 210, 6 + k)
    textos = [dile("saludarle"), dile("otra vez")]
    antes = j.u8("npcAffection", 6 + k)
    j.p8("gPlayer", NABO, HELD_ITEM)
    j.llama("initializePlayerHeldItem")
    j.p8("gItemBeingHeld", 1)
    textos.append(dile("darle un regalo"))
    assert j.u8("npcAffection", 6 + k) - antes in range(5, 10), (antes, j.u8("npcAffection", 6 + k), textos)
    assert j.u8("gPlayer", HELD_ITEM) == 0, "no se ha quedado el regalo"
    textos.append(dile("darle las buenas tardes"))
    if VER:
        print(textos)


ESCENAS = {"ella": ella, "el": el, "boda": boda, "luciernagas": luciernagas, "flores": flores, "dia": dia, "cosecha": cosecha(0), "cosecha_no": cosecha(1),
           "final": final(False), "final_bebe": final(True)}
DE_CHICAS = {"ellas": ellas, "original": original}
# Con los números de lo que se dice en cada una (los del juego con Popuri de esposa).
for n_, d_, si_, no_ in (("fuegos", (VERANO, 1, 18), [245, 246, 248, 249, 250], [245, 247]),
                         ("barcos", (VERANO, 7, 17), [258, 259, 261, 262], [258, 260]),
                         ("luna", (OTONO, 9, 17), [264, 259, 265], [264, 260]),
                         ("estrellas", (INVIERNO, 24, 18), [251, 252, 203], [251, 253])):
    ESCENAS[n_] = noche(*d_, True, si_)
    ESCENAS[n_ + "_no"] = noche(*d_, False, no_)
for n_, q_ in (("tuya", 13), ("boda", 14), ("bebe", 15)):
    ESCENAS[f"cena_{n_}"] = cena(q_, True, 40 if q_ == 15 else 0)
    ESCENAS[f"cena_{n_}_mal"] = cena(q_, False, 10 if q_ == 15 else 0)
    if q_ != 15:
        ESCENAS[f"cena_{n_}2"] = cena(q_, True, 100)
ESCENAS["cumple"] = cumple
ESCENAS["diosa"], ESCENAS["diosa_rey"], ESCENAS["diosa_otro"] = diosa(False, "él"), diosa(True, "él"), diosa(False, "otro")
for r_ in range(3):
    ESCENAS[f"fiebre{r_}"] = fiebre(r_)


def prueba(caso):
    decomp, partida, escena, marido = caso
    j, t = None, time.process_time()
    try:
        j = empieza(decomp, partida, marido, 2 if escena in ("el", "original") else 1)
        {**ESCENAS, **DE_CHICAS}[escena](j, (CHICAS if escena in DE_CHICAS else RIVALES).index(marido))
        return f"{escena} con {marido}: bien ({j.fotogramas} fotogramas, {time.process_time() - t:.1f} s, huella {hashlib.md5(bytes(j.ram)).hexdigest()[:8]})", 0
    except (Fallo, AssertionError) as e:
        return f"{escena} con {marido}: MAL: {e}" + (f"\n    lo último: {j.dichos[-3:]}" if j else ""), 1


def main():
    decomp, partida = sys.argv[1:3]
    pide = [x for x in sys.argv[3:] if not x.startswith("--")]
    escenas = [x for x in ESCENAS if x in pide] or list(ESCENAS)
    maridos = [x for x in RIVALES if x in pide] or RIVALES
    casos = [(decomp, partida, e, m) for e in escenas for m in maridos] if not {*pide} & {*DE_CHICAS, *CHICAS} else []
    casos += [(decomp, partida, e, m) for e in DE_CHICAS if CON_ELLA or e == "original" for m in CHICAS
              if not pide or e in pide or m in pide]
    arranca(decomp, partida)
    with multiprocessing.get_context("fork").Pool(1 if VER else min(int(os.environ.get("PROCESOS", 6)), len(casos)), maxtasksperchild=1) as varios:
        mal = 0
        for texto, m in varios.imap_unordered(prueba, casos, chunksize=1):
            mal += m
            if m or len(casos) < 40:
                print(texto, flush=True)
    print(f"{len(casos)} casos {'con la granjera' if CON_ELLA else 'sin la granjera'}, mal: {mal}")
    sys.exit(mal != 0)


if __name__ == "__main__":
    main()
