// Pretendientes: casarse con los rivales de las chicas (Harris, Gray, Jeff,
// Cliff y Kai), jugando con el chico o con la granjera (hm64_granjera_btn).
//
// El marido se guarda como la esposa: gWife = índice del rival (6 a 10), con
// los mismos bits ENGAGED y MARRIED del juego. Así la partida no necesita
// datos nuevos (gWife ya va en la partida guardada) y todo lo que el juego hace
// con «la esposa» y no conoce a los rivales sale por su caso «default».
//
// Qué hace:
//   - corazón de amistad al hablar con un rival, como con las chicas;
//   - Rick vende la pluma azul cuando un rival llega a 201 de amistad;
//   - la pluma: el rival acepta con 201 o más, si no estás casado ni
//     prometido, no se ha casado con su chica y sigue en el pueblo;
//   - la boda, el domingo siguiente: escena propia (banco_boda.h), con él de
//     novio en su sitio de siempre y el jugador en el de la novia;
//   - los rivales se casan con su chica solo al llegar a 255 de amistad
//     (opción «Rival wedding friendship»: 255 o 200, la original), y tu
//     prometido o marido nunca;
//   - casados: de 18 a 9 él está en casa, y también en sus días libres y los
//     de festival, y de noche duerme en la cama; las noches de pareja del
//     juego (bengalas, barcos de bambú, luna, estrellas y luciérnagas) y el
//     final son con él; el resto del día sigue con su trabajo. Lo que te dice
//     cada día cambia por frases de casado, y Cliff y Kai no se van del pueblo;
//   - en la Fiesta de las Flores puedes bailar con un rival;
//   - hijos, con las reglas del juego: la granjera se queda embarazada y al
//     chico se lo trae la Diosa de la Cosecha (opción «Having a baby»);
//   - antes de todo eso, cinco sucesos de corazón con cada uno (corazon.h).

#include "modding.h"
#include "recomputils.h"
#include "recompconfig.h"

#include "game/game.h"
#include "game/gameStatus.h"
#include "game/npc.h"
#include "game/level.h"
#include "game/cutscenes.h"
#include "game/time.h"
#include "game/weather.h"
#include "system/entity.h"
#include "system/globalSprites.h"
#include "system/message.h"
#include "system/graphic.h"
#include "system/spriteDMAManager.h"
#include "game/player.h"
#include "game/animals.h"
#include "game/groundObjects.h"
#include "game/items.h"
#include "game/cutsceneCompletionFlags.h"
#include "mainLoop.h"
#include "buffers/buffers.h"
#include "buffers/sramBuffer.h"
#include "assetIndices/cutscenes.h"
#include "assetIndices/entities.h"
#include "assetIndices/maps.h"
#include "assetIndices/dialogues.h"
#include "assetIndices/texts.h"

#include "banco_boda.h"
#include "banco_baile.h"
#include "banco_cosecha.h"
#include "banco_hijos.h"
#include "banco_corazon.h"
#include "banco_fechas.h"
#include "textos_pretendientes.h"
#include "charla_rivales.h"
#include "dormir_rivales.h"
#include "festivales.h"
#include "claire_acostada.h"

// src/system/message.c (no está en message.h).
extern u8 countTextLines(u16 index, u16 textIndex);
extern void setBabyLocation(void);
// src/system/spriteDMAManager.c (tampoco está en su .h).
extern SpriteAssetDescriptor spriteAssetDescriptors[MAX_SPRITE_ASSET_DESCRIPTORS];

#define CUANTOS(t) ((int)(sizeof(t) / sizeof((t)[0])))
#define RIVAL_0 HARRIS                 // 6; Gray 7, Jeff 8, Cliff 9, Kai 10
#define AMISTAD_PEDIDA 201             // corazón rosa: acepta la pluma
#define AMISTAD_BODA_RIVAL_ORIGINAL 200
#define AMISTAD_MAXIMA 255
#define ESCENA_BODA_0 400              // CUTSCENE_VILLAGE1_MARIA_WEDDING
#define TEXTO_MAX 0x400                // búfer de texto de cada caja
#define ANIM_BODA_DE_PIE_E 477         // PLAYER_ANIMATION_WEDDING_STANDING_E
#define ANIM_ESPEJO 0x8000             // bit de espejo en animationScripts
#define ANIM_BUCLE 0x2000              // ANIM_TYPE_LOOP
#define ANIM_BESO_CLIFF 26             // CLIFF_ANIMATION_KISS_E, con su ropa de cada día
// Acostado con el bebé, con los dibujos del chico: la cara en el mismo punto que
// las esposas (la granjera, en ACOSTADA de herramientas/hijos_casa.py).
#define CAMA_CHICO_X ((u16)-197)
#define CAMA_CHICO_Y 11
#define CAMA_CHICO_Z ((u16)-165)

// Iconos de los diálogos (corazones, flecha): segmentos de la ROM US
// dialogueButtonIconsTexture y dialogueButtonIconsAssetsIndex (los mismos que
// usa getBlueFeatherResponse, src/game/npc.c).
#define ICONOS_TEXTURA_INI 0x00D47F00
#define ICONOS_TEXTURA_FIN 0x00D49B80
#define ICONOS_INDICE_INI 0x00D49B80
#define ICONOS_INDICE_FIN 0x00D49BA0

_Static_assert(BANCO_BODA_TAM <= FONT_TEXTURE_BUFFER - CUTSCENE_BYTECODE_BUFFER_2,
               "el banco de la boda no cabe en su búfer");
_Static_assert(BANCO_BAILE_SITIO + BANCO_BAILE_TAM <= FONT_TEXTURE_BUFFER - CUTSCENE_BYTECODE_BUFFER_2,
               "el baile no cabe detrás del banco de la Fiesta de las Flores");
_Static_assert(BANCO_COSECHA_SITIO + BANCO_COSECHA_TAM <= FONT_TEXTURE_BUFFER - CUTSCENE_BYTECODE_BUFFER_2,
               "el baile no cabe detrás del banco de la Fiesta de la Cosecha");
_Static_assert(CUANTOS(banco_cosecha_entradas) == 6, "baile_cosecha.py cambia seis saltos del banco de la fiesta");
_Static_assert(BANCO_HIJOS_SITIO + BANCO_HIJOS_TAM <= FONT_TEXTURE_BUFFER - CUTSCENE_BYTECODE_BUFFER_2,
               "las escenas del bebé no caben detrás del banco de la casa");
_Static_assert(BANCO_CORAZON_TAM <= FONT_TEXTURE_BUFFER - CUTSCENE_BYTECODE_BUFFER_2,
               "las escenas de corazón no caben en su búfer");
_Static_assert(CUANTOS(banco_hijos_entradas) == 5, "hijos_casa.py cambia cinco saltos del banco de la casa");

static const u16 bancoTextoRival[5] = { HARRIS_TEXT_INDEX, GRAY_TEXT_INDEX, JEFF_TEXT_INDEX, CLIFF_TEXT_INDEX, KAI_TEXT_INDEX };
// Lo que dice cada rival al enseñarle la pluma (rama USED_BLUE_FEATHER_DIALOGUE
// de su banco de diálogo).
static const u16 textoPlumaRival[5] = { 43, 43, 58, 42, 40 };
static const u8* const charlaRival[5] = { charla_harris, charla_gray, charla_jeff, charla_cliff, charla_kai };

static void copiar(u8* dst, const u8* src, u32 n) {
    u32 i;
    for (i = 0; i < n; i++) {
        dst[i] = src[i];
    }
}

// --- Solo en las partidas empezadas con el mod --------------------------------
//
// El mod solo hace algo en las partidas que se empezaron con él puesto; en las demás
// queda el juego original. La marca va en el diario, en un hueco que el juego no usa
// (SramBuffer.padding_118) y que entra en la suma de control. El mod de la granjera
// tiene la suya en el mismo hueco, en 0x2F0.
#define MARCA_SITIO 0x2F8
#define MARCA 0x42 // 'B'
#define MARCA_VERSION 1

#define VISTO_0 384   // lifeEventBits: el juego llega al 217; los sucesos vistos, 8 por chico (corazon.h)
#define VISTO_FIN (VISTO_0 + 8 * 5)

static u8 partidaDelMod;

static int es_rival(u8 npc) {
    return partidaDelMod && npc >= RIVAL_0 && npc < RIVAL_0 + 5;
}

RECOMP_HOOK("initializeNewGameState")
void pret_partida_nueva(void) {
    partidaDelMod = 1;
}

RECOMP_HOOK("saveGameToSram")
void pret_guardar(void) {
    u8* partida = (u8*)SRAM_BUFFER;

    if (partidaDelMod) {
        partida[MARCA_SITIO] = MARCA;
        partida[MARCA_SITIO + 1] = MARCA_VERSION;
    }
}

// Las partidas de antes de la 0.8.0 no tienen marca: siguen con el mod las que ya lo
// habían usado, es decir, con un rival de pareja o con algún suceso de los chicos visto.
static int ya_usaba_el_mod(void) {
    int i;

    if (gWife >= RIVAL_0 && gWife < RIVAL_0 + 5) {
        return 1;
    }
    for (i = VISTO_0; i < VISTO_FIN; i++) {
        if (checkLifeEventBit(i)) {
            return 1;
        }
    }
    return 0;
}

RECOMP_HOOK_RETURN("loadGameFromSram")
void pret_cargar(void) {
    u8* partida = (u8*)SRAM_BUFFER;

    partidaDelMod = partida[MARCA_SITIO] == MARCA || ya_usaba_el_mod();
}

static int casado_con_rival(void) {
    return es_rival(gWife) && checkLifeEventBit(MARRIED);
}

static int prometido_con_rival(void) {
    return es_rival(gWife) && checkLifeEventBit(ENGAGED);
}

// El rival se ha casado con su chica (MARIA_HARRIS_MARRIED ... KAREN_KAI_MARRIED).
static int rival_casado_con_su_chica(u8 rival) {
    return checkLifeEventBit(MARIA_HARRIS_MARRIED + (rival - RIVAL_0));
}

static int rival_en_el_pueblo(u8 rival) {
    if (rival == CLIFF && checkLifeEventBit(CLIFF_GONE)) {
        return 0;
    }
    if (rival == KAI && checkLifeEventBit(KAI_GONE)) {
        return 0;
    }
    return 1;
}

static int rival_acepta_pluma(u8 rival) {
    return npcAffection[rival] >= AMISTAD_PEDIDA && !rival_casado_con_su_chica(rival) && rival_en_el_pueblo(rival) &&
           !checkLifeEventBit(MARRIED) && !checkLifeEventBit(ENGAGED);
}

// --- Corazón de amistad ------------------------------------------------------
//
// Con las chicas, el juego cambia la flecha del final de cada mensaje por un
// corazón del color de su amistad (checkNPCInteraction y
// getBlueFeatherResponse, src/game/npc.c). Con los rivales lo pone el mod al
// abrirse cada texto suyo fuera de una escena (pret_texto_antes, más abajo):
// el juego lee el dibujo del corazón al final de cada mensaje, y al acabar la
// conversación vuelve a poner la flecha (handleDialogueCallback).

static void poner_corazon(u8 rival) {
    u16 dibujo = (npcAffection[rival] / 52) + 5;
    u16 i;

    for (i = 0; i < 2; i++) {
        setOverlayIconSprite(i, 0x78, ICONOS_TEXTURA_INI, ICONOS_TEXTURA_FIN, ICONOS_INDICE_INI, ICONOS_INDICE_FIN,
                             (u8*)DIALOGUE_ICON_TEXTURE_BUFFER, (u16*)DIALOGUE_ICON_PALETTE_BUFFER,
                             (AnimationFrameMetadata*)DIALOGUE_ICON_ANIMATION_FRAME_METADATA_BUFFER,
                             (u8*)DIALOGUE_ICON_TEXTURE_TO_PALETTE_LOOKUP_BUFFER, 0, dibujo, 0xFE, 106.0f, -15.0f, 0.0f);
    }
}

// --- La pluma azul -----------------------------------------------------------

// Rick la vende si alguna chica llega a 220 (el juego) o algún rival a 201.
RECOMP_PATCH bool checkBacheloretteReadyForMarriage(void) {
    bool result = FALSE;
    u8 i;

    for (i = MARIA; i <= KAREN; i++) {
        if (npcAffection[i] >= MARRIAGE_READY_AFFECTION_THRESHOLD) {
            result = TRUE;
        }
    }
    for (i = RIVAL_0; partidaDelMod && i < RIVAL_0 + 5; i++) {
        if (npcAffection[i] >= AMISTAD_PEDIDA && !rival_casado_con_su_chica(i) && rival_en_el_pueblo(i)) {
            result = TRUE;
        }
    }
    return result;
}

// Rival al que se le acaba de dar la pluma (para elegir su respuesta), y si
// acepta. El texto puede salir antes o después de que vuelva
// handleBlueFeatherUse, así que se decide antes.
static u8 plumaDadaA = 0xFF;
static u8 plumaAceptada = 0;

RECOMP_HOOK("handleBlueFeatherUse")
void pret_pluma_antes(void) {
    u8 n = npcTalkingTo;

    plumaDadaA = 0xFF;
    plumaAceptada = 0;
    if (n == 0xFF || !es_rival(n) || !(npcs[n].flags & NPC_ENTITY_LOADED)) {
        return;
    }
    plumaDadaA = n;
    plumaAceptada = rival_acepta_pluma(n);
}

// Como el juego con las chicas: gasta la pluma y quedáis prometidos.
RECOMP_HOOK_RETURN("handleBlueFeatherUse")
void pret_pluma_despues(void) {
    if (plumaDadaA == 0xFF || !plumaAceptada) {
        return;
    }
    gWife = plumaDadaA;
    setDailyEventBit(SUCCESSFULLY_USED_CONSUMABLE_TOOL);
    setLifeEventBit(ENGAGED);
}

// --- Principio del día: su boda y las de los rivales -------------------------
//
// handleStartOfDayCutscenes (src/game/cutscenes.c) hace la boda el domingo si
// estás prometido: con gWife de una chica pone su escena (400 a 404); con un
// rival no pone ninguna, así que el mod la pone antes: 400 + (gWife - 6).
// La escena la cambia luego pret_escena_cargada.
//
// En la misma función, un rival se casa con su chica si su amistad llega a
// 200 (y otras condiciones). El mod le baja la amistad a 199 durante la
// llamada si no llega al mínimo de la opción o si es tu prometido o marido, y
// se la devuelve al volver.

static u8 amistadGuardada[5];
static u8 amistadBajada[5];
static u16 escenaAntes;
static u8 bodaPuesta;

RECOMP_HOOK("handleStartOfDayCutscenes")
void pret_dia_antes(void) {
    u32 minimo = recomp_get_config_u32("boda_rival") == 1 ? AMISTAD_BODA_RIVAL_ORIGINAL : AMISTAD_MAXIMA;
    int suyo = checkLifeEventBit(MARRIED) || checkLifeEventBit(ENGAGED);
    int k;

    for (k = 0; k < 5; k++) {
        u8 rival = RIVAL_0 + k;
        amistadBajada[k] = 0;
        if (!partidaDelMod || npcAffection[rival] < AMISTAD_BODA_RIVAL_ORIGINAL) {
            continue;
        }
        if ((suyo && gWife == rival) || npcAffection[rival] < minimo) {
            amistadGuardada[k] = npcAffection[rival];
            npcAffection[rival] = AMISTAD_BODA_RIVAL_ORIGINAL - 1;
            amistadBajada[k] = 1;
        }
    }

    bodaPuesta = 0;
    if (prometido_con_rival()) {
        escenaAntes = gCutsceneIndex;
        gCutsceneIndex = ESCENA_BODA_0 + (gWife - RIVAL_0);
        bodaPuesta = 1;
    }
}

RECOMP_HOOK_RETURN("handleStartOfDayCutscenes")
void pret_dia_despues(void) {
    int k;

    for (k = 0; k < 5; k++) {
        u8 rival = RIVAL_0 + k;
        if (amistadBajada[k]) {
            // Lo que haya cambiado durante la llamada, sobre su amistad de antes.
            int v = amistadGuardada[k] + (npcAffection[rival] - (AMISTAD_BODA_RIVAL_ORIGINAL - 1));
            npcAffection[rival] = v < 0 ? 0 : (v > AMISTAD_MAXIMA ? AMISTAD_MAXIMA : v);
            amistadBajada[k] = 0;
        }
    }
    // Si hoy no hubo boda, se deja gCutsceneIndex como estaba.
    if (bodaPuesta && checkLifeEventBit(ENGAGED) && gCutsceneIndex == ESCENA_BODA_0 + (gWife - RIVAL_0)) {
        gCutsceneIndex = escenaAntes;
    }
    bodaPuesta = 0;
}

// --- La escena de la boda ----------------------------------------------------
//
// loadCutscene (src/game/cutscenes.c) lee de la ROM el banco del pueblo en
// CUTSCENE_BYTECODE_BUFFER_2 y deja preparado el ejecutor que lo empieza. Al
// volver, si es tu boda con él, el mod pone encima su banco (banco_boda.h,
// herramientas/boda_marido.py), que empieza en el mismo sitio.

static int boda_con_el(void) {
    return casado_con_rival() && gCutsceneIndex == ESCENA_BODA_0 + (gWife - RIVAL_0);
}

static u8 escenasCargadas;
static void preparar_noche(void);
static void preparar_baile(void);
static void preparar_cosecha(void);
static int preparar_hijos(void);
static int preparar_corazon(void);
static void suenas_con_el(void);
static void ya_suenas(void);
static void visita_al_enfermo(void);

RECOMP_HOOK_RETURN("loadCutscene")
void pret_escena_cargada(void) {
    escenasCargadas++;
    if (!partidaDelMod || preparar_corazon()) {
        return;
    }
    if (boda_con_el()) {
        copiar((u8*)CUTSCENE_BYTECODE_BUFFER_2, banco_boda, BANCO_BODA_TAM);
    } else if (gCutsceneIndex == CUTSCENE_FLOWER_FESTIVAL) {
        preparar_baile();
    } else if (gCutsceneIndex == CUTSCENE_HARVEST_FESTIVAL) {
        preparar_cosecha();
    } else if (!preparar_hijos() && casado_con_rival()) {
        preparar_noche();
    }
}

// En la boda el jugador está en el sitio de la novia y tiene que mirar al
// oeste, hacia él; su animación de boda de pie solo mira al este (477), así
// que mientras dura se pinta en espejo. updateEntities (src/system/entity.c)
// pone el espejo de cada animación solo cuando cambia; el mod lo cambia
// después, en cada frame.
RECOMP_HOOK_RETURN("updateEntities")
void pret_espejo_boda(void) {
    Entity* e = &entities[0];
    u16 anim;
    u16 espejo;

    if (!(gCutsceneFlags & CUTSCENE_ACTIVE) || !boda_con_el() || !(e->flags & ENTITY_ACTIVE)) {
        return;
    }
    anim = e->animationIndices.animationIndex;
    if (e->flags & ENTITY_ANIMATION_TRACKS_DIRECTION) {
        anim += e->direction;
    }
    if (anim != ANIM_BODA_DE_PIE_E) {
        return;
    }
    espejo = entityAssetDescriptors[e->entityAssetIndex].animationScripts[anim] & ANIM_ESPEJO;
    setSpriteFlip(e->globalSpriteIndex, !espejo, FALSE);
}

// --- Casados -----------------------------------------------------------------

// Nombre del marido en [WIFE_NAME] y en la clasificación de granjas.
static u8 nombreDe = 0xFF;
static const u8 nombresRival[5][6] = {
    { char_H, char_a, char_r, char_r, char_i, char_s },
    { char_G, char_r, char_a, char_y, 0xFF, 0xFF },
    { char_J, char_e, char_f, char_f, 0xFF, 0xFF },
    { char_C, char_l, char_i, char_f, char_f, 0xFF },
    { char_K, char_a, char_i, 0xFF, 0xFF, 0xFF },
};

RECOMP_HOOK("setWifeNameString")
void pret_nombre_antes(u8 wife) {
    nombreDe = wife;
}

RECOMP_HOOK_RETURN("setWifeNameString")
void pret_nombre_despues(void) {
    if (es_rival(nombreDe)) {
        copiar(gWifeName, nombresRival[nombreDe - RIVAL_0], 6);
    }
    nombreDe = 0xFF;
}

// Dónde está él. Las funciones set<Rival>Location (src/game/npc.c) lo ponen en
// su trabajo según el día, la hora y el tiempo; casado, está en vuestra casa
// de 18 a 9, y también a cualquier hora en que el juego no lo ponga en ningún
// sitio (su día libre, los días de lluvia o de festival...). Los sitios y las
// horas son los de la esposa: de 22 a 6 está en la cama (más abajo).
#define CAMA_X -192.0f
#define CAMA_Z -160.0f

static void sitio(npcInfo* n, u8 mapa, f32 x, f32 z, u8 direccion, u8 modo) {
    n->levelIndex = mapa;
    n->startingCoordinates.x = x;
    n->startingCoordinates.y = 0.0f;
    n->startingCoordinates.z = z;
    n->direction = direccion;
    // Las funciones del juego copian el modo a animationMode antes de volver,
    // así que hay que cambiar los dos: si no, sigue con el de su trabajo.
    n->defaultAnimationMode = modo;
    n->animationMode = modo;
    n->idleAnimation = 0;
    n->movingAnimation = 8;
    n->wanderRadiusX = 64;
    n->wanderRadiusZ = 64;
    n->flags |= NPC_ACTIVE;
}

static const u16 tabernaRival[5] = { HARRIS_AT_TAVERN_DIALOGUE, GRAY_AT_TAVERN_DIALOGUE, JEFF_AT_TAVERN_DIALOGUE,
                                     CLIFF_AT_TAVERN_DIALOGUE, KAI_AT_TAVERN_DIALOGUE };

// Charlas de soltero que acaban en un menú de respuestas (Harris te pregunta en
// la taberna qué hacer con María; Jeff, qué piensas de Elli; Gray y Cliff, sobre
// Popuri y la confianza). Con tu prometido o marido no salen: el menú no pega
// con lo que dice ahora. Se dan por habladas con las marcas del propio juego.
static void sin_menus(u8 rival) {
    if (gWife != rival || !(casado_con_rival() || prometido_con_rival())) {
        return;
    }
    clearSpecialDialogueBit(tabernaRival[rival - RIVAL_0]);
    switch (rival) {
        case HARRIS:
            setSpecialDialogueBit(HARRIS_CONFESSION_DIALOGUE);
            break;
        case GRAY:
            setSpecialDialogueBit(GRAY_POOR_TALKER_DIALOGUE);
            break;
        case CLIFF:
            setSpecialDialogueBit(CLIFF_TRUST_ISSUES_5_DIALOGUE);
            break;
    }
}

// Si no le haces caso se va, como ellas («Si se va de casa», más abajo).
static u8 leDijisteQueNo; // has ido a buscarlo y sigues allí con él

static const struct {
    u8 mapa;
    s16 x;
    s16 z;
    u8 mira;
} dondeSeFue[5] = {
    { ROAD, 16, -2, DIRECTION_W }, { RANCH_BARN, -96, -16, DIRECTION_W }, { BAKERY, 48, -24, DIRECTION_W },
    { CAVE, -228, -128, DIRECTION_S }, { VINEYARD_CELLAR, -16, -16, DIRECTION_N },
};

static int se_ha_ido(void) {
    return casado_con_rival() && checkLifeEventBit(WIFE_LEFT);
}

static void en_casa(u8 rival) {
    npcInfo* n = &npcs[rival];
    int cocina;

    sin_menus(rival);
    if (!casado_con_rival() || gWife != rival) {
        return;
    }
    if (se_ha_ido()) {
        n->flags &= ~NPC_ACTIVE;
        if (leDijisteQueNo) {
            if (rival == GRAY) {
                setSpecialDialogueBit(GREETED_GRAY_DIALOGUE); // si no, saca su menú de «What do you want?»
            }
            sitio(n, dondeSeFue[rival - RIVAL_0].mapa, dondeSeFue[rival - RIVAL_0].x, dondeSeFue[rival - RIVAL_0].z, dondeSeFue[rival - RIVAL_0].mira, NPC_ANIMATION_IDLE);
        }
        return;
    }
    // El día en que nace el bebé está contigo: lo pone la escena.
    if (checkDailyEventBit(BIRTH_EVENT_DAILY)) {
        n->flags &= ~NPC_ACTIVE;
        return;
    }
    // Ese día Kai sale en un suceso de Karen y el juego no lo pone en el mapa.
    if (rival == KAI && checkDailyEventBit(KAREN_YELLOW_HEART_EVENT_DAILY)) {
        return;
    }
    if (8 < gHour && gHour < 18 && (n->flags & NPC_ACTIVE)) {
        return; // en su trabajo
    }

    cocina = checkLifeEventBit(HAVE_KITCHEN) && (gHour == 12 || gHour == 18 || gHour == 19);
    if (cocina) {
        sitio(n, KITCHEN, -160.0f, -64.0f, DIRECTION_W, NPC_ANIMATION_IDLE);
    } else if (5 < gHour && gHour < 9) {
        sitio(n, HOUSE, -128.0f, -64.0f, DIRECTION_SE, NPC_ANIMATION_IDLE);
    } else if (8 < gHour && gHour < 20) {
        sitio(n, HOUSE, 0.0f, 0.0f, DIRECTION_S, NPC_ANIMATION_WANDER);
    } else if (19 < gHour && gHour < 22) {
        sitio(n, HOUSE, -128.0f, -112.0f, DIRECTION_E, NPC_ANIMATION_IDLE);
    } else {
        sitio(n, HOUSE, CAMA_X, CAMA_Z, DIRECTION_S, NPC_ANIMATION_SLEEPING);
    }
}

RECOMP_HOOK_RETURN("setHarrisLocation") void pret_casa_harris(void) { en_casa(HARRIS); }
RECOMP_HOOK_RETURN("setGrayLocation") void pret_casa_gray(void) { en_casa(GRAY); }
RECOMP_HOOK_RETURN("setJeffLocation") void pret_casa_jeff(void) { en_casa(JEFF); }
RECOMP_HOOK_RETURN("setCliffLocation") void pret_casa_cliff(void) { en_casa(CLIFF); }
RECOMP_HOOK_RETURN("setKaiLocation") void pret_casa_kai(void) { en_casa(KAI); }

// Los días de festival el juego solo coloca a las chicas y al bebé
// (setNPCSpawningLocations, src/game/npc.c); a él lo pone el mod. Y al bebé lo
// coloca antes que a él: con los dos puestos, el mod lo vuelve a colocar.
static void colocar_bebe(void);

RECOMP_HOOK_RETURN("setNPCSpawningLocations")
void pret_casa_festivo(void) {
    if (checkDailyEventBit(FESTIVAL) && es_rival(gWife)) {
        en_casa(gWife);
    }
    colocar_bebe();
}

// --- Dormir ------------------------------------------------------------------
//
// Las esposas tienen un dibujo de dormir (animación 24) y sus funciones
// handle<Chica>Animation lo ponen con NPC_ANIMATION_SLEEPING; los rivales, no.
// dormir_rivales.h trae uno para cada uno, montado con sus propios dibujos
// (herramientas/dormir_rivales.py). Va en el lugar de un fotograma de aplaudir,
// solo en la memoria y solo mientras duerme: el juego vuelve a cargar los
// suyos cada vez que carga al personaje.

#define ANIM_DORMIR 16 // su animación de aplaudir: DORMIR_ANIM, sin espejo

static u8 dormido; // ya lleva puesto el dibujo de dormir

static Entity* entidad_del_marido(void) {
    if (!casado_con_rival() || !(npcs[gWife].flags & NPC_ENTITY_LOADED) || npcs[gWife].levelIndex != HOUSE ||
        gBaseMapIndex != HOUSE) {
        return NULL;
    }
    return &entities[npcs[gWife].entityIndex];
}

// Deja la animación de aplaudir en un solo fotograma, el de dormir. Los datos
// de las animaciones van como en la ROM, con los números al revés (bajo, alto).
static void preparar_animacion(Entity* e) {
    const DormirRival* d = &dormirRival[gWife - RIVAL_0];
    u32* tabla = (u32*)e->vaddrAnimationMetadata;
    u8* a = (u8*)tabla + tabla[DORMIR_ANIM];

    a[4] = 1; // un fotograma
    a[5] = 0;
    a[8] = 1; // de un trozo
    a[9] = 0;
    a[10] = 1; // duración
    a[11] = 0; // sin sonido
    a[12] = d->dibujo & 0xFF;
    a[13] = d->dibujo >> 8;
    a[16] = d->anclaX & 0xFF;
    a[17] = (d->anclaX >> 8) & 0xFF;
    a[18] = d->anclaY & 0xFF;
    a[19] = (d->anclaY >> 8) & 0xFF;
}

RECOMP_HOOK("deactivateNPCEntities")
void pret_levantar(void) {
    dormido = 0;
}

// Lo que hacen las funciones de las esposas con NPC_ANIMATION_SLEEPING.
static void dormir(void) {
    Entity* e = entidad_del_marido();
    npcInfo* n;

    if (e == NULL) {
        dormido = 0;
        return;
    }
    n = &npcs[gWife];
    if (n->animationMode != NPC_ANIMATION_SLEEPING) {
        return;
    }
    if (checkEntityAnimationStateChanged(n->entityIndex) && n->animationTimer == 0) {
        preparar_animacion(e);
        dormido = 1;
        setEntityAnimation(n->entityIndex, ANIM_DORMIR);
        e->coordinates.x = CAMA_X;
        e->coordinates.y = 0.0f;
        e->coordinates.z = CAMA_Z;
    }
}

static void llevar_bebe(void);

RECOMP_HOOK_RETURN("setNPCAnimations")
void pret_animaciones(void) {
    dormir();
    llevar_bebe();
}

// Si te acuestas entre las 20 y las 22, él se acuesta también
// (handleGetIntoBedAnimation, src/game/player.c, solo conoce a las chicas).
RECOMP_HOOK_RETURN("handleGetIntoBedAnimation")
void pret_acostarse(void) {
    if (gPlayer.actionPhase > 1 && 19 < gHour && gHour < 22 && entidad_del_marido() != NULL) {
        npcs[gWife].animationMode = NPC_ANIMATION_SLEEPING;
    }
}

// dmaSprites (src/system/spriteDMAManager.c) trae de la ROM los dibujos que
// hacen falta en cada frame. Cuando trae el fotograma de aplaudir de tu marido
// dormido, el mod pone encima el de dormir (la cabecera se queda, con su tamaño).
static u8* destinoDormir[MAX_SPRITE_ASSET_DESCRIPTORS];
static int destinosDormir;

RECOMP_HOOK("dmaSprites")
void pret_dibujo_antes(void) {
    Entity* e;
    const DormirRival* d;
    u8* rom;
    int i;

    destinosDormir = 0;
    if (!dormido || (e = entidad_del_marido()) == NULL) {
        return;
    }
    d = &dormirRival[gWife - RIVAL_0];
    rom = (u8*)entityAssetDescriptors[e->entityAssetIndex].romTextureStart + e->vaddrSpritesheetIndex[d->dibujo];
    for (i = 0; i < MAX_SPRITE_ASSET_DESCRIPTORS; i++) {
        if ((spriteAssetDescriptors[i].flags & NEED_DMA) && (u8*)spriteAssetDescriptors[i].romAddr == rom) {
            destinoDormir[destinosDormir++] = (u8*)spriteAssetDescriptors[i].vaddr;
        }
    }
}

static void acostar_a_la_granjera(void);

RECOMP_HOOK_RETURN("dmaSprites")
void pret_dibujo_despues(void) {
    int i;

    for (i = 0; i < destinosDormir; i++) {
        const DormirRival* d = &dormirRival[gWife - RIVAL_0];
        u8* p = destinoDormir[i];
        p[4] = d->ancho;
        p[5] = 0;
        p[6] = d->alto;
        p[7] = 0;
        copiar(p + 8, d->datos, (u32)d->ancho * d->alto);
    }
    destinosDormir = 0;
    acostar_a_la_granjera();
}

// Tu prometido o marido no se va del pueblo: Cliff y Kai se van en invierno
// con poca amistad (setFarmVisitCutscenes, src/game/cutscenes.c), salvo si ya
// tienen puesto CLIFF_LEAVING / KAI_LEAVING. El mod se lo pone durante la
// llamada.
static u8 marcaPuesta;
static u8 visitaTemprano;
static void noche_de_pareja(void);

RECOMP_HOOK("setFarmVisitCutscenes")
void pret_visitas_antes(bool morningVisit) {
    u16 bit;

    marcaPuesta = 0;
    visitaTemprano = morningVisit;
    escenasCargadas = 0;
    if (!casado_con_rival() && !prometido_con_rival()) {
        return;
    }
    if (gWife == CLIFF) {
        bit = CLIFF_LEAVING;
    } else if (gWife == KAI) {
        bit = KAI_LEAVING;
    } else {
        return;
    }
    if (!checkLifeEventBit(bit)) {
        setLifeEventBit(bit);
        marcaPuesta = 1;
    }
}

RECOMP_HOOK_RETURN("setFarmVisitCutscenes")
void pret_visitas_despues(void) {
    if (marcaPuesta) {
        clearLifeEventBit(gWife == CLIFF ? CLIFF_LEAVING : KAI_LEAVING);
    }
    marcaPuesta = 0;
    if (!visitaTemprano && !escenasCargadas && casado_con_rival()) {
        noche_de_pareja();
    }
}

// --- Llevar algo en brazos ---------------------------------------------------
//
// Las esposas tienen dibujos con los brazos por delante en las ocho direcciones
// (para el bebé). Los rivales tienen los suyos, pero la lista de animaciones de
// cada uno (animationScripts) solo nombra los que el juego usa: el 10 y el 11
// (en diagonal, parado y andando) y, Gray y Jeff, el 12 y el 13 (de lado). El
// mod les pone una copia de su lista con dos series más de ocho direcciones:
// ANIM_CARGA y ANIM_CARGA_ANDA. De espaldas los brazos no se ven, así que ahí
// van sus dibujos normales.

#define GUIONES_SUYOS 56 // los de cada rival llegan a 54
#define ANIM_CARGA 56
#define ANIM_CARGA_ANDA 64

static u16 guiones[5][ANIM_CARGA_ANDA + 8];

static void serie_en_brazos(u16* g, const u16* espaldas, u16 diagonal, u16 lado) {
    g[0] = diagonal | ANIM_BUCLE;               // S
    g[1] = diagonal | ANIM_BUCLE;               // SW
    g[2] = lado | ANIM_BUCLE;                   // W
    g[3] = espaldas[3];                         // NW
    g[4] = espaldas[4];                         // N
    g[5] = espaldas[5];                         // NE
    g[6] = lado | ANIM_BUCLE | ANIM_ESPEJO;     // E
    g[7] = diagonal | ANIM_BUCLE | ANIM_ESPEJO; // SE
}

RECOMP_HOOK("updateEntities")
void pret_guiones(void) {
    int k;
    int i;

    for (k = 0; k < 5; k++) {
        u16* suyos = entityAssetDescriptors[ENTITY_ASSET_HARRIS + k].animationScripts;
        int de_lado = k == GRAY - RIVAL_0 || k == JEFF - RIVAL_0;

        if (suyos == NULL || suyos == guiones[k]) {
            continue;
        }
        for (i = 0; i < GUIONES_SUYOS; i++) {
            guiones[k][i] = suyos[i];
        }
        serie_en_brazos(&guiones[k][ANIM_CARGA], &suyos[0], 10, de_lado ? 12 : 10);
        serie_en_brazos(&guiones[k][ANIM_CARGA_ANDA], &suyos[8], 11, de_lado ? 13 : 11);
        entityAssetDescriptors[ENTITY_ASSET_HARRIS + k].animationScripts = guiones[k];
    }
}

// --- Noches de pareja --------------------------------------------------------
//
// El juego hace con la esposa cinco noches que con un rival no saltarían:
//   verano 1    fuegos y bengalas en la granja: 240 (la llama «sea festival»)
//   verano 7    barcos de bambú: 161 en la granja y 251 en la montaña
//   otoño 9     la luna: 162 en la granja y 252 en la montaña
//   invierno 24 noche estrellada: 245 en la granja y 305 en la montaña
//   festival de las luciérnagas: la vuelta a casa juntos (1050)
// y el final del juego (1553), donde la esposa recibe contigo a tu padre y
// habla contigo esa noche.
// Son las de Popuri de esposa con tu marido en su sitio: las condiciones son
// las de setFarmVisitCutscenes y los cambios, los de festivales.h (sacados de
// la ROM con herramientas/festivales.py).

static int noche_en_curso(void) {
    switch (gCutsceneIndex) {
        case CUTSCENE_FARM_VISIT_POPURI_WIFE_SEA_FESTIVAL:
        case CUTSCENE_FARM_VISIT_POPURI_WIFE_FIREWORKS_FESTIVAL:
        case CUTSCENE_FARM_VISIT_POPURI_WIFE_MOON_VIEWING:
        case CUTSCENE_FARM_VISIT_POPURI_WIFE_STARRY_NIGHT:
        case CUTSCENE_FARM_VISIT_WIFE_FIREWORKS_FESTIVAL_TRANSITION:
        case CUTSCENE_FARM_VISIT_WIFE_MOON_VIEWING_TRANSITION:
            return 1;
        case CUTSCENE_MOUNTAIN_STARRY_NIGHT_MOON:
            return 2;
        case CUTSCENE_FIREFLY_FESTIVAL:
            return 3;
        case CUTSCENE_CREDITS: // el final: la visita de tu padre y la noche de después
            return 4;
    }
    return 0;
}

static void pon16(u8* p, u16 v) {
    p[0] = v >> 8;
    p[1] = v & 0xFF;
}


static void cambiar_escena(const CambioEscena* c, int n) {
    u8* banco = (u8*)CUTSCENE_BYTECODE_BUFFER_2;
    int k = gWife - RIVAL_0;
    int i;

    for (i = 0; i < n; i++) {
        u8* p = banco + c[i].sitio;
        switch (c[i].tipo) {
            case PAREJA:
                p[0] = gWife;
                p[1] = gWife;
                break;
            case DIBUJO:
                pon16(p, ENTITY_ASSET_HARRIS + k);
                break;
            case AMISTAD:
                *(u32*)p = (u32)&npcAffection[gWife];
                break;
            case POSE:
                pon16(p, 38); // SET_ENTITY_DIRECTIONAL_ANIMATION
                pon16(p + 2, c[i].valor);
                break;
            case ESPERA:
                pon16(p, 4); // SET_WAIT_FRAMES
                pon16(p + 2, c[i].valor);
                break;
            case EJECUTOR:
                pon16(p, 12 + k);
                break;
            case SE_QUEDA:
                pon16(p + 4 * k, 8);
                break;
            case NADIE_CAMBIA: // «si es 0»: entre 0 y 255, siempre
                p[1] = 255;
                break;
            case VIENE: // «si su amistad está entre 100 y 255»: entre 0 y 255, siempre
                if (*(u32*)(p + 4) == (u32)&npcAffection[gWife]) {
                    p[2] = 0;
                }
                break;
            case NO_VIENE: // «si su amistad está entre 160 y 255»: entre 255 y 0, nunca
                if (*(u32*)(p + 4) == (u32)&npcAffection[gWife]) {
                    p[2] = 255;
                    p[3] = 0;
                }
                break;
            case BRAZOS: // SET_ENTITY_ANIMATIONS: parado y andando con algo en brazos
                pon16(p + 10, ANIM_CARGA);
                pon16(p + 12, ANIM_CARGA_ANDA);
                break;
            case BESO: // SET_ENTITY_ANIMATION y esperar a que acabe
                if (gWife == CLIFF) {
                    pon16(p + 2, ANIM_BESO_CLIFF);
                } else {
                    pon16(p, 38);
                    pon16(p + 2, ANIM_CARGA);
                    pon16(p + 4, 4);
                    pon16(p + 6, 60);
                }
                break;
        }
    }
}

static void preparar_noche(void) {
    switch (noche_en_curso()) {
        case 1:
            cambiar_escena(cambios_granja, CUANTOS(cambios_granja));
            break;
        case 2:
            cambiar_escena(cambios_monte, CUANTOS(cambios_monte));
            break;
        case 3:
            cambiar_escena(cambios_luciernagas, CUANTOS(cambios_luciernagas));
            break;
        case 4:
            cambiar_escena(cambios_final, CUANTOS(cambios_final));
            break;
    }
}

// --- Fiesta de las Flores ----------------------------------------------------
//
// Cuando el alcalde dice que elijas pareja de baile puedes pedírselo también a
// un rival: a los cinco si no tienes pareja, o solo a la tuya. Detrás del banco
// de la fiesta va el trozo de escena del mod (banco_baile.h,
// herramientas/baile_rivales.py), y aquí se enlaza con lo que hace cada uno al
// hablarle. Sube 10 su amistad, como con las chicas.

// La diosa es quien juega: lo pone el mod de la granjera (Farm Girl 1.0.5) mientras
// dura la fiesta. Entonces elige pareja ella: cualquiera, también el rey, y
// aunque esté casada con otro.
#define DIOSA_QUIEN_JUEGA 5

static int baila_contigo(u8 rival, int hayRey) {
    if (hayRey && gFlowerFestivalGoddess == DIOSA_QUIEN_JUEGA) {
        return TRUE;
    }
    if (checkLifeEventBit(MARRIED) || checkLifeEventBit(ENGAGED)) {
        return gWife == rival;
    }
    return !hayRey || gHarvestKing != rival - RIVAL_0 + 1; // el rey baila con la diosa
}

static void preparar_baile(void) {
    u8* banco = (u8*)CUTSCENE_BYTECODE_BUFFER_2;
    int k;

    copiar(banco + BANCO_BAILE_SITIO, banco_baile, BANCO_BAILE_TAM);
    for (k = 0; k < 5; k++) {
        if (baila_contigo(RIVAL_0 + k, 1)) {
            pon16(banco + banco_baile_entradas[k].sitio, banco_baile_entradas[k].valor);
        }
    }
    if (casado_con_rival() || prometido_con_rival()) {
        cambiar_escena(cambios_flores, CUANTOS(cambios_flores));
    }
}

// --- Fiesta de la Cosecha -----------------------------------------------------
//
// Otoño 12. Cuando el alcalde anuncia al rey, el juego deja sacar a bailar a las
// chicas; con el mod, también a los rivales: a los que hayan venido si no tienes
// pareja, o solo a la tuya (banco_cosecha.h, herramientas/baile_cosecha.py). Tu
// marido viene siempre, y dice las frases de casado que el juego ya tiene ahí.

static void preparar_cosecha(void) {
    u8* banco = (u8*)CUTSCENE_BYTECODE_BUFFER_2;
    int k;

    copiar(banco + BANCO_COSECHA_SITIO, banco_cosecha, BANCO_COSECHA_TAM);
    pon16(banco + banco_cosecha_entradas[0].sitio, banco_cosecha_entradas[0].valor);
    for (k = 0; k < 5; k++) {
        if (baila_contigo(RIVAL_0 + k, 0)) {
            pon16(banco + banco_cosecha_entradas[1 + k].sitio, banco_cosecha_entradas[1 + k].valor);
        }
    }
    if (casado_con_rival() || prometido_con_rival()) {
        cambiar_escena(cambios_cosecha, CUANTOS(cambios_cosecha));
    }
}

// --- Hijos -------------------------------------------------------------------
//
// updateFamilyStates (src/game/game.c) lleva la cuenta con cualquier gWife: con
// la cuna en casa, 250 de amistad y un mes de casados empieza la espera, y a los
// 60 días llega el bebé. Lo que no hace con un rival son las escenas de ese día,
// que son una por esposa. El mod usa las de Popuri (11, la llegada, y 12, la
// noche, después de la pantalla del nombre) con las suyas puestas encima
// (banco_hijos.h, herramientas/hijos_casa.py):
//   ella   la granjera: está embarazada, y ese día no se levanta de la cama;
//   él     la adopción, si sois dos chicos (el chico y un rival) o dos chicas (la
//          granjera y una de las cinco): la Diosa de la Cosecha, que os ha visto
//          quereros, viene a casa con un bebé en brazos y os lo da, también desde
//          las 15, al entrar. Nadie está embarazada ni avisa: es una sorpresa.

#define ESPERA_BEBE 60
#define AVISADO 500   // bits libres de specialDialogueBits (se guardan en el diario)
#define ADOPTADO 501
#define EMBARAZO_AVISADO 10 // el día de la cuenta en que las esposas dan la noticia

static u8 nacido;         // el bebé ha llegado hoy
static u8 eligiendoCasa;  // dentro de setHouseCutscenes
static u8 esperaGuardada; // la cuenta de verdad, mientras se le esconde al juego
static u8 adoptando;      // hoy viene la Diosa con el bebé
static u8 partoDelJuego;  // hoy da a luz tu esposa, como en el juego
static u8 cunaPrestada;   // dentro de updateFamilyStates, si vais a adoptar y no tenéis cuna
static u8 maridoFiebre;   // tu marido, mientras setDreamCutscenes cree que es Elli
static u8 maridoCena;     // tu marido, mientras setKitchenCutscenes cree que es Popuri
static u8 amistadPopuri;  // la de verdad, mientras tanto
static u8 maridoNota;     // tu marido, mientras setHouseCutscenes cree que es Popuri

// Quién juega no lo dice nadie, pero el mod de la granjera pinta de morado la
// regadera verde: en getPalettePtrType2 (src/system/graphic.c) cambia estas dos
// decenas de colores justas, y solo cuando juega ella. Si vuelven cambiados, es
// ella; sin ese mod, el chico.
static const u8 paletaRegadera[40] = { 0x34, 0x36, 0x64, 0x10, 0x23, 0x09, 0x33, 0x8B, 0x3C, 0x0D, 0x3C, 0x4F, 0x44, 0x8F,
                                       0x44, 0xD1, 0x4D, 0x11, 0x4D, 0x53, 0x4D, 0x53, 0x55, 0x93, 0x55, 0xD5, 0x5E, 0x15,
                                       0x66, 0x97, 0x6F, 0x19, 0x5B, 0xD5, 0x63, 0x94, 0xFF, 0xFF, 0xFF, 0xFF };

static int juega_la_granjera(void) {
    struct {
        u32 donde[2];
        u8 paleta[40];
    } prueba;
    u8 cual[8] = { 0 };

    prueba.donde[0] = sizeof(prueba.donde);
    prueba.donde[1] = sizeof(prueba);
    copiar(prueba.paleta, paletaRegadera, sizeof(paletaRegadera));
    // Si a la granjera le quedaba una paleta suya por dar, la primera vez da esa.
    if (getPalettePtrType2(0, prueba.donde, cual) != prueba.paleta) {
        getPalettePtrType2(0, prueba.donde, cual);
    }
    return prueba.paleta[4] != paletaRegadera[4];
}

static int casada_con_chica(void) {
    return partidaDelMod && gWife <= KAREN && checkLifeEventBit(MARRIED) && juega_la_granjera();
}

// Opción «Having a baby»: 0 según la pareja, 1 embarazo, 2 la Diosa. El chico con
// una de las cinco es siempre el juego original.
static int adoptan(void) {
    u32 opcion = recomp_get_config_u32("hijos");

    if (casado_con_rival()) {
        return opcion == 0 ? !juega_la_granjera() : opcion == 2;
    }
    if (partoDelJuego || opcion == 1 || !casada_con_chica()) {
        return 0;
    }
    // Si ya te había dado la noticia (de antes de poner el mod), se queda como estaba.
    return opcion == 2 || gWifePregnancyCounter < EMBARAZO_AVISADO ||
           !checkSpecialDialogueBit(WIFE_PREGNANT_MARIA_DIALOGUE + gWife);
}

// Tu marido y tú, sin la Diosa: la embarazada es quien juega.
static int embarazada(void) {
    return casado_con_rival() && !adoptan();
}

static int le_toca_nacer(void) {
    return (casado_con_rival() || adoptan()) && !checkLifeEventBit(HAVE_BABY) && checkLifeEventBit(WIFE_PREGNANT) &&
           gWifePregnancyCounter >= ESPERA_BEBE;
}

// Si ese día no se llegó a ver la escena, el juego daría el bebé por nacido, sin
// nombre: se queda en la víspera y vuelve a tocar al día siguiente.
RECOMP_HOOK("updateFamilyStates")
void pret_familia_antes(void) {
    cunaPrestada = 0;
    if (le_toca_nacer() && !nacido) {
        gWifePregnancyCounter = ESPERA_BEBE - 1;
    }
    // La cuna la trae la Diosa: para adoptar no hace falta tenerla ya.
    if (adoptan() && !checkLifeEventBit(HAVE_BABY) && !checkLifeEventBit(HAVE_BABY_BED)) {
        setLifeEventBit(HAVE_BABY_BED);
        cunaPrestada = 1;
    }
}

RECOMP_HOOK_RETURN("updateFamilyStates")
void pret_familia_despues(void) {
    if (cunaPrestada) {
        clearLifeEventBit(HAVE_BABY_BED);
        cunaPrestada = 0;
    }
    if (nacido && adoptando) {
        setSpecialDialogueBit(ADOPTADO);
    }
    nacido = 0;
    adoptando = 0;
    partoDelJuego = 0;
    if (casado_con_rival() && !checkLifeEventBit(WIFE_PREGNANT)) {
        clearSpecialDialogueBit(AVISADO);
    }
    // Lo que dicen tu mujer, la partera y su familia del embarazo depende de esto.
    if (casada_con_chica() && checkLifeEventBit(WIFE_PREGNANT)) {
        if (adoptan()) {
            clearSpecialDialogueBit(WIFE_PREGNANT_MARIA_DIALOGUE + gWife);
        } else {
            setSpecialDialogueBit(WIFE_PREGNANT_MARIA_DIALOGUE + gWife);
        }
    }
}

// El noveno día la partera ve a tu mujer en el pueblo y le dice que está embarazada
// (setVillage2Cutscenes, src/game/cutscenes.c): si vais a adoptar, no. Si quien está
// embarazada es quien juega, se entera a su manera (se_despierta_mal, fechas.h).
static u8 esperaPueblo;

RECOMP_HOOK("setVillage2Cutscenes")
void pret_pueblo_antes(void) {
    esperaPueblo = 0;
    if (gWifePregnancyCounter == 9 && !casado_con_rival() && adoptan()) {
        esperaPueblo = gWifePregnancyCounter;
        gWifePregnancyCounter = 0;
    }
}

RECOMP_HOOK_RETURN("setVillage2Cutscenes")
void pret_pueblo_despues(void) {
    if (esperaPueblo != 0) {
        gWifePregnancyCounter = esperaPueblo;
        esperaPueblo = 0;
    }
}

// --- Si se va de casa ---------------------------------------------------------
//
// El cariño de las esposas baja un punto al día (decrementFamilyAndPetAffection,
// src/game/game.c) y, si llega a menos de 100, se van y dejan una nota
// (setHouseCutscenes). Con él, igual: la escena es la de Popuri (47). Mientras
// esperáis un bebé no se va. Para que vuelva hay que ir a buscarlo (fechas.h, VUELVE).
#define AMISTAD_SE_VA 100

RECOMP_HOOK_RETURN("decrementFamilyAndPetAffection")
void pret_carino_de_cada_dia(void) {
    if (casado_con_rival() && npcAffection[gWife] > 0) {
        npcAffection[gWife]--;
    }
}

static void a_punto_de_irse(void) {
    if (casado_con_rival() && !se_ha_ido() && npcAffection[gWife] < AMISTAD_SE_VA &&
        (checkLifeEventBit(HAVE_BABY) || !checkLifeEventBit(WIFE_PREGNANT))) {
        maridoNota = gWife;
        amistadPopuri = npcAffection[POPURI];
        npcAffection[POPURI] = npcAffection[gWife];
        gWife = POPURI;
    }
}

// Ella se pasa el día en la cama: de los animales y del huerto se ocupa él. El
// juego también da de comer a los animales los días que se van en una escena
// (handleStartOfDayCutscenes), y riega el huerto entero si llueve.
static void cuidar_la_granja(void) {
    u8 tiempo = gWeather;

    feedAllAnimals();
    if (gSeason != WINTER) {
        gWeather = RAIN;
        updateCropsIfRain();
        gWeather = tiempo;
    }
}

// setHouseCutscenes (src/game/cutscenes.c), cada vez que entras en casa ese día:
// marca el día del bebé y carga gCutsceneIndex, que con un rival no cambia.
RECOMP_HOOK("setHouseCutscenes")
void pret_casa_antes(void) {
    eligiendoCasa = 1;
    esperaGuardada = 0;
    maridoNota = 0;
    if (!le_toca_nacer()) {
        if (casada_con_chica() && !checkLifeEventBit(HAVE_BABY) && checkLifeEventBit(WIFE_PREGNANT) &&
            gWifePregnancyCounter >= ESPERA_BEBE) {
            partoDelJuego = 1; // el juego quita ahora el aviso del que depende adoptan()
        }
        a_punto_de_irse();
        return;
    }
    if (se_ha_ido() || (embarazada() ? checkDailyEventBit(FESTIVAL_DAY_CUTSCENE_GUARD) : 5 < gHour && gHour < 15)) {
        // Si él se ha ido, no hay bebé hasta que vuelva. Con ella, si hay fiesta se
        // espera al día siguiente, para no perdérsela;
        // la Diosa viene por la tarde: hasta entonces es un día normal.
        esperaGuardada = gWifePregnancyCounter;
        gWifePregnancyCounter = ESPERA_BEBE - 1;
        return;
    }
    adoptando = adoptan();
    gCutsceneIndex = CUTSCENE_HOUSE_POPURI_BIRTH;
}

RECOMP_HOOK_RETURN("setHouseCutscenes")
void pret_casa_despues(void) {
    if (esperaGuardada != 0) {
        gWifePregnancyCounter = esperaGuardada;
        esperaGuardada = 0;
    }
    if (maridoNota != 0) {
        gWife = maridoNota;
        npcAffection[POPURI] = amistadPopuri;
        maridoNota = 0;
    }
    eligiendoCasa = 0;
}

// La noche de después del nombre: con un rival el juego no la elige; con una de las
// cinco pone la suya.
static int toca_la_noche(void) {
    switch (gCutsceneIndex) {
        case CUTSCENE_HOUSE_POPURI_BIRTH:
            return casado_con_rival();
        case CUTSCENE_HOUSE_MARIA_AFTER_BABY_NAMING:
        case CUTSCENE_HOUSE_POPURI_AFTER_BABY_NAMING:
        case CUTSCENE_HOUSE_ELLI_AFTER_BABY_NAMING:
        case CUTSCENE_HOUSE_ANN_AFTER_BABY_NAMING:
        case CUTSCENE_HOUSE_KAREN_AFTER_BABY_NAMING:
            return adoptando;
    }
    return 0;
}

// setHouseCutscenes pone el parto de tu mujer: si viene la Diosa, es esa. Y al salir
// de la pantalla del nombre (src/game/namingScreen.c) toca la noche.
RECOMP_HOOK("loadCutscene")
void pret_escena_antes(void) {
    visita_al_enfermo();
    if (eligiendoCasa) {
        if (adoptando && !casado_con_rival() && le_toca_nacer()) {
            gCutsceneIndex = CUTSCENE_HOUSE_POPURI_BIRTH;
        }
    } else if (toca_la_noche()) {
        gCutsceneIndex = CUTSCENE_HOUSE_POPURI_AFTER_BABY_NAMING;
        nacido = 1;
    }
}

// Una noche el bebé tiene fiebre (setDreamCutscenes, src/game/cutscenes.c): con
// un rival es la de Elli, con él en su sitio.
RECOMP_HOOK("setDreamCutscenes")
void pret_suenos_antes(void) {
    maridoFiebre = 0;
    if (casado_con_rival() && !se_ha_ido() && checkLifeEventBit(HAVE_BABY)) {
        maridoFiebre = gWife;
        gWife = ELLI;
    }
    suenas_con_el();
}

RECOMP_HOOK_RETURN("setDreamCutscenes")
void pret_suenos_despues(void) {
    if (maridoFiebre != 0) {
        gWife = maridoFiebre;
        maridoFiebre = 0;
    }
    ya_suenas();
}

// Tu cumpleaños, el aniversario y el cumpleaños del bebé: al entrar en la cocina
// desde las cinco de la tarde, quien se ha casado contigo ha hecho la cena y te
// pregunta qué día es (setKitchenCutscenes, src/game/cutscenes.c). Con un rival son
// las de Popuri (13, 14 y 15) con él en su sitio. Y en Acción de Gracias, la tarta
// (la 53): te la da al hablarle y luego te pregunta qué tal.
static int hay_cena(void) {
    if (checkDailyEventBit(POPURI_CUTSCENE_DAILY)) {
        return 0;
    }
    if (checkLifeEventBit(HAVE_BABY) && !checkDailyEventBit(BIRTH_EVENT_DAILY) && babyBirthdaySeason == gSeason &&
        babyBirthdayDate == gDayOfMonth) {
        return 1;
    }
    if (gSeason == WINTER && gDayOfMonth == 10 && 16 < gHour && gHour < 20) {
        return 1;
    }
    if (gPlayerBirthdaySeason == gSeason && gDayOfMonth == 25 && npcAffection[gWife] >= 100) {
        return 1;
    }
    return anniversarySeason == gSeason && anniversaryDate == gDayOfMonth;
}

RECOMP_HOOK("setKitchenCutscenes")
void pret_cocina_antes(void) {
    maridoCena = 0;
    if (casado_con_rival() && !se_ha_ido() && hay_cena()) {
        maridoCena = gWife;
        amistadPopuri = npcAffection[POPURI];
        npcAffection[POPURI] = npcAffection[gWife];
        gWife = POPURI;
    }
}

RECOMP_HOOK_RETURN("setKitchenCutscenes")
void pret_cocina_despues(void) {
    if (maridoCena != 0) {
        gWife = maridoCena;
        npcAffection[POPURI] = amistadPopuri;
        maridoCena = 0;
    }
}

static int escena_de_cena(void) {
    return gCutsceneIndex == CUTSCENE_HOUSE_POPURI_MARRIED_PLAYER_BIRTHDAY || gCutsceneIndex == CUTSCENE_HOUSE_POPURI_MARRIED_THANKSGIVING ||
           gCutsceneIndex == CUTSCENE_HOUSE_POPURI_ANNIVERSARY || gCutsceneIndex == CUTSCENE_HOUSE_POPURI_BABY_BIRTHDAY;
}

// El cumpleaños de él. En HM64 los rivales no tienen; son los de Harvest Moon: Back
// to Nature. Como con las chicas, no hay escena: le hace ilusión que le des un
// regalo ese día (cinco puntos más de amistad). La primera vez que le hablas te lo
// dice, porque en HM64 no hay otra manera de saberlo.
#define AMISTAD_CUMPLE 5
static const u8 cumpleRival[5][2] = { { SUMMER, 4 }, { WINTER, 6 }, { WINTER, 29 }, { SUMMER, 6 }, { SUMMER, 22 } };
static const u8 graciasRival[5][5] = { { 38, 0xFF }, { 0, 27, 30, 35, 0xFF }, { 53, 83, 0xFF }, { 38, 76, 0xFF }, { 36, 0xFF } };
static u8 cumpleDicho;

static int es_su_cumple(int k) {
    return cumpleRival[k][0] == gSeason && cumpleRival[k][1] == gDayOfMonth;
}

static int es_regalo(void) { // lo que aceptan todos: los números de sus diálogos (<rival>Dialogue, .segment_1)
    return (gItemBeingHeld >= 1 && gItemBeingHeld <= 40) || gItemBeingHeld == 67;
}

// El día en que llega el bebé y su noche.
static int escena_del_bebe(void) {
    return (casado_con_rival() || adoptando) &&
           (gCutsceneIndex == CUTSCENE_HOUSE_POPURI_BIRTH || gCutsceneIndex == CUTSCENE_HOUSE_POPURI_AFTER_BABY_NAMING);
}

// Recién cargada la escena: devuelve 1 si era una de estas.
static int preparar_hijos(void) {
    u8* banco = (u8*)CUTSCENE_BYTECODE_BUFFER_2;
    int ella;
    int i;

    if (maridoFiebre != 0 && gCutsceneIndex == CUTSCENE_HOUSE_ELLI_BABY_FEVER) {
        gWife = maridoFiebre;
        cambiar_escena(cambios_casa, CUANTOS(cambios_casa));
        gWife = ELLI;
        return 1;
    }
    if (maridoCena != 0 && escena_de_cena()) {
        gWife = maridoCena;
        cambiar_escena(cambios_cena, CUANTOS(cambios_cena));
        gWife = POPURI;
        return 1;
    }
    if (maridoNota != 0 && gCutsceneIndex == CUTSCENE_HOUSE_POPURI_LEAVES_MARRIAGE) {
        // Los 50 puntos que baja la escena van a la cuenta de él al ejecutarse.
        gWife = maridoNota;
        cambiar_escena(cambios_nota, CUANTOS(cambios_nota));
        gWife = POPURI;
        return 1;
    }
    if (!escena_del_bebe()) {
        return 0;
    }
    // Cada salto se cuenta desde su propio sitio. Los dos primeros son los de la Diosa,
    // apuntados en las escenas 4 y 5; los siguientes, los de la 11 y la 12.
    ella = !adoptando;
    copiar(banco + BANCO_HIJOS_SITIO, banco_hijos, BANCO_HIJOS_TAM);
    for (i = 0; i < 2; i++) {
        u16 sitio = banco_hijos_entradas[2 + i].sitio;
        u16 suya = banco_hijos_entradas[i].sitio + banco_hijos_entradas[i].valor;
        pon16(banco + sitio, ella ? banco_hijos_entradas[2 + i].valor : suya - sitio);
    }
    if (ella && !juega_la_granjera()) {
        // Embarazo con los dibujos del chico: el último salto dice dónde está el
        // SET_COORDINATES de la cama.
        banco += (u16)(banco_hijos_entradas[4].sitio + banco_hijos_entradas[4].valor);
        pon16(banco + 2, CAMA_CHICO_X);
        pon16(banco + 4, CAMA_CHICO_Y);
        pon16(banco + 6, CAMA_CHICO_Z);
    }
    if (ella && gCutsceneIndex == CUTSCENE_HOUSE_POPURI_BIRTH) {
        cuidar_la_granja();
    }
    return 1;
}

// Acostada con su bebé, la granjera sale con la imagen de echar la siesta, que
// tiene una mano detrás de la cabeza. Cuando el juego acaba de traer los dibujos
// del fotograma se le pone, de la barbilla para abajo, la otra que tiene acostada,
// con los brazos a los lados (herramientas/claire_acostada.py). Si no es esa imagen
// (el chico, u otra versión de su mod), no se toca.
//
// Se mira en la memoria del dibujo y no en la lista bitmaps: Harvest Moon 64:
// Recompiled usa una suya más grande (patches/sprites.c) y deja vacía la del juego.
static void acostar_a_la_granjera(void) {
    SpriteObject* s = &globalSprites[entities[0].globalSpriteIndex];
    u32 huella;
    int i, k;

    if (!(gCutsceneFlags & CUTSCENE_ACTIVE) || !escena_del_bebe()) {
        return;
    }
    for (i = 0; i < 2; i++) {
        // Delante va su cabecera: el ancho en el byte 4 y el alto en el 6.
        u8* t = s->texturePtr[i];
        if (t == NULL || t[4] != ACOSTADA_ANCHO || t[6] != ACOSTADA_ALTO) {
            continue;
        }
        t += 8 + ACOSTADA_DESDE;
        huella = 0;
        for (k = 0; k < CUANTOS(acostada); k++) {
            huella = huella * 31 + t[k];
        }
        if (huella == ACOSTADA_HUELLA) {
            copiar(t, acostada, sizeof(acostada));
        }
    }
}

// Dónde está el bebé depende de dónde esté él (setBabyLocation, src/game/npc.c):
// con menos de un mes, si no está en casa lo lleva en brazos, como las esposas.
static void colocar_bebe(void) {
    npcInfo* n = &npcs[gWife];

    if (!casado_con_rival() || !checkLifeEventBit(HAVE_BABY)) {
        return;
    }
    npcs[BABY].flags &= ~(NPC_ACTIVE | NPC_ATTACHED);
    setBabyLocation();
    if (!(npcs[BABY].flags & NPC_ATTACHED)) {
        return;
    }
    n->idleAnimation = ANIM_CARGA;
    n->movingAnimation = ANIM_CARGA_ANDA;
    if (n->animationMode != NPC_ANIMATION_WANDER) {
        n->defaultAnimationMode = NPC_ANIMATION_IDLE; // Gray con el caballo, Jeff pescando
        n->animationMode = NPC_ANIMATION_IDLE;
    }
}

// setupNPCEntity (src/game/npc.c) hace que el bebé en brazos siga al personaje
// 35, que es donde van las esposas; tu marido va en el que le toque.
static void llevar_bebe(void) {
    npcInfo* b = &npcs[BABY];

    if (!casado_con_rival() || !(b->flags & NPC_ATTACHED) || !(b->flags & NPC_ENTITY_LOADED) ||
        !(npcs[gWife].flags & NPC_ENTITY_LOADED)) {
        return;
    }
    if (entities[b->entityIndex].targetEntityIndex != npcs[gWife].entityIndex) {
        setEntityTrackingTarget(b->entityIndex, npcs[gWife].entityIndex, 0xFE);
    }
}

// Las palabras de la adopción, y después las que hablaban del parto o de a quién se
// parece el bebé.
static const TextoPret* texto_de_adopcion(u16 banco, u16 mensaje) {
    int ella = gWife <= KAREN;
    int k;

    if (escena_del_bebe() && adoptando && banco == HOUSE_CUTSCENES_TEXT_INDEX && (gCutsceneFlags & CUTSCENE_ACTIVE)) {
        switch (mensaje) {
            case 567: return &txt_hijo_diosa[0];
            case 177: return &txt_hijo_diosa[1];
            case 164: return &txt_hijo_adopta[ella ? 5 + gWife : gWife - RIVAL_0];
            case 254: return &txt_hijo_diosa[2];
            case 178: return ella ? &txt_hijo_ellas_nombre[gWife] : NULL;
            case 312: return ella ? &txt_hijo_ellas_noche[gWife] : NULL;
        }
    }
    if (checkSpecialDialogueBit(ADOPTADO)) {
        if (casado_con_rival() && banco == bancoTextoRival[gWife - RIVAL_0]) {
            return NULL; // tu marido tiene las suyas
        }
        for (k = 0; k < CUANTOS(cual_hijo_adoptado); k++) {
            if (cual_hijo_adoptado[k][0] == banco && cual_hijo_adoptado[k][1] == mensaje) {
                return &txt_hijo_adoptado[k];
            }
        }
    }
    return NULL;
}

// Lo que se dice en esas escenas, y los vecinos que hablan de «your wife».
static const TextoPret* texto_de_hijos(u16 banco, u16 mensaje) {
    int k = gWife - RIVAL_0;

    if (banco == DUKE_TEXT_INDEX && mensaje == 19) {
        return &txt_vecinos[0];
    }
    if (banco == ELLEN_TEXT_INDEX && mensaje == 31) {
        return &txt_vecinos[1];
    }
    if (banco == MIDWIFE_TEXT_INDEX && mensaje == 36) {
        return &txt_vecinos[2];
    }
    if (banco == SHIPPER_TEXT_INDEX && mensaje == 31) {
        return &txt_vecinos[3];
    }
    if (banco == FARM_VISITS_TEXT_INDEX && mensaje == 19) {
        return &txt_vecinos[4];
    }
    if (banco == BABY_TEXT_INDEX && (mensaje == 15 || mensaje == 17)) {
        return &txt_hijo_papa[0]; // tu hijo no dice «Ma ma» ni «Maddur» por tu marido
    }
    if (banco != HOUSE_CUTSCENES_TEXT_INDEX || !(gCutsceneFlags & CUTSCENE_ACTIVE)) {
        return NULL;
    }
    switch (gCutsceneIndex) {
        case CUTSCENE_HOUSE_POPURI_BIRTH:
            switch (mensaje) {
                case 251: return &txt_hijo_dia[k];
                case 164: return &txt_hijo_partera[0];
                case 178: return &txt_hijo_nombre[k];
            }
            break;
        case CUTSCENE_HOUSE_POPURI_AFTER_BABY_NAMING:
            return mensaje == 312 ? &txt_hijo_noche[k] : NULL;
        case CUTSCENE_HOUSE_ELLI_BABY_FEVER:
            switch (mensaje) {
                case 351: return &txt_hijo_fiebre[k];
                case 353: return &txt_hijo_cuida[k];
                case 354: return &txt_hijo_sarampion[k];
            }
            break;
        case CUTSCENE_HOUSE_POPURI_LEAVES_MARRIAGE:
            return mensaje != 283 ? NULL : checkLifeEventBit(HAVE_BABY) ? &txt_nota_bebe[k] : &txt_nota[k];
        case CUTSCENE_HOUSE_POPURI_MARRIED_THANKSGIVING:
            return mensaje == 58 ? &txt_tarta_da[k] : mensaje == 59 ? &txt_tarta_come[k] : NULL;
        case CUTSCENE_HOUSE_POPURI_MARRIED_PLAYER_BIRTHDAY:
        case CUTSCENE_HOUSE_POPURI_ANNIVERSARY:
        case CUTSCENE_HOUSE_POPURI_BABY_BIRTHDAY:
            switch (mensaje) {
                case 258: return &txt_cena_pregunta[k];
                case 259: return &txt_cena_menu[0];
                case 260: return &txt_cena_acierta[k];
                case 261: return &txt_cena_olvida[k];
                case 273: return &txt_cena_tuyo[k];
                case 262: return &txt_cena_aniversario[k];
                case 277: return &txt_cena_bebe[k];
            }
            break;
    }
    return NULL;
}

static int con_bebe_en_brazos(void) {
    return gPlayer.heldItem >= BABY_HELD_ITEM && gPlayer.heldItem < LIBRARY_BOOK_HELD_ITEM;
}

static u8 turnoHijos;

static const TextoPret* por_turno(const TextoPret* const* frases, const u8* cuantas, int k) {
    return &frases[k][turnoHijos++ % cuantas[k]];
}

static const TextoPret* frase_de_hijos(int k) {
    if (!checkLifeEventBit(HAVE_BABY)) {
        return checkLifeEventBit(WIFE_PREGNANT) && checkSpecialDialogueBit(AVISADO) && embarazada() ? por_turno(txt_hijos_espera, cuantas_hijos_espera, k) : NULL;
    }
    if (gHour < 6 || gHour > 19) {
        return &txt_hijo_duerme[k];
    }
    if (gBabyAge < 30) {
        return por_turno(txt_hijos_chico, cuantas_hijos_chico, k);
    }
    if (gBabyAge < 120) {
        return por_turno(txt_hijos_gatea, cuantas_hijos_gatea, k);
    }
    return por_turno(txt_hijos_anda, cuantas_hijos_anda, k);
}

// --- Noches de pareja: cuándo ------------------------------------------------

// Al final de setFarmVisitCutscenes, si no ha puesto ninguna escena.
static void noche_de_pareja(void) {
    u16 escena;

    if (checkDailyEventBit(POPURI_CUTSCENE_DAILY) || gWeather != SUNNY || gHour > 20) {
        return;
    }
    if (gSeason == SUMMER && gDayOfMonth == 1 && gHour > 17) {
        escena = CUTSCENE_FARM_VISIT_POPURI_WIFE_SEA_FESTIVAL;
    } else if (gSeason == WINTER && gDayOfMonth == 24 && gHour > 17) {
        escena = CUTSCENE_FARM_VISIT_POPURI_WIFE_STARRY_NIGHT;
    } else if (gSeason == SUMMER && gDayOfMonth == 7 && gHour > 16 && npcAffection[gWife] >= 220) {
        escena = CUTSCENE_FARM_VISIT_POPURI_WIFE_FIREWORKS_FESTIVAL;
    } else if (gSeason == AUTUMN && gDayOfMonth == 9 && gHour > 16 && npcAffection[gWife] >= 220) {
        escena = CUTSCENE_FARM_VISIT_POPURI_WIFE_MOON_VIEWING;
    } else {
        return;
    }
    setDailyEventBit(POPURI_CUTSCENE_DAILY);
    gCutsceneIndex = escena;
    loadCutscene(FALSE);
    gCutsceneFlags |= CUTSCENE_SUPPRESS_NPC_SETUP;
}

// Lo que dice Popuri de esposa en esas escenas, dicho por tu marido.
static const TextoPret* texto_de_noche(u16 banco, u16 mensaje) {
    int k = gWife - RIVAL_0;

    if (!noche_en_curso() || !(gCutsceneFlags & CUTSCENE_ACTIVE)) {
        return NULL;
    }
    if (banco == FARM_VISITS_TEXT_INDEX) {
        switch (mensaje) {
            case 258: return &txt_noche_barcos_invita[k];
            case 259:
            case 252: return &txt_noche_acepta[k];
            case 260:
            case 253: return &txt_noche_rechaza[k];
            case 261: return &txt_noche_barcos_barco[k];
            case 262: return &txt_noche_barcos_deseo[k];
            case 264: return &txt_noche_luna_invita[k];
            case 265: return &txt_noche_luna_mira[k];
            case 266: return &txt_noche_luna_bebe[k];
            case 251: return &txt_noche_estrellas_invita[k];
            case 245: return &txt_noche_bengalas_invita[k];
            case 246: return &txt_noche_bengalas_si[k];
            case 247: return &txt_noche_rechaza[k];
            case 248: return &txt_noche_bengalas_mira[k];
            case 249: return &txt_noche_bengalas_enciende[k];
            case 250: return &txt_noche_bengalas_fin[k];
        }
    } else if (banco == MOUNTAIN_CUTSCENES_TEXT_INDEX && mensaje == 203) {
        return &txt_noche_estrellas_mira[k];
    } else if (banco == FIREFLY_FESTIVAL_TEXT_INDEX && mensaje == 26) {
        return &txt_noche_luciernagas_casa[k];
    } else if (banco == SEA_FESTIVAL_AND_EVALUATION_TEXT_INDEX) {
        switch (mensaje) {
            case 107: return &txt_final_llama[k];
            case 108: return &txt_final_padre[k];
            case 155: return &txt_final_faltan[k];
            case 109: return &txt_final_deseo[k];
            case 110: return &txt_final_palabras[k];
            case 111: return &txt_final_averiguaste[k];
            case 112: return &txt_final_si_bebe[k];
            case 113: return &txt_final_si[k];
            case 114: return &txt_final_no[k];
            case 115: return &txt_final_sol[k];
        }
    }
    return NULL;
}

// --- Textos ------------------------------------------------------------------
//
// Igual que el mod de la granjera: todos los textos pasan por
// initializeMessageBox (src/system/message.c), y al volver de ella el mod pone
// el suyo en el búfer de la caja, vuelve a contar las líneas y deja la lectura
// al principio.

static u16 cajaTexto = 0xFFFF;
static u16 bancoTexto;
static u16 mensajeTexto;
static u8 charlasCasado; // sube cada vez que hablas con él; empieza por el día que es
static u8 turnoCasado;
static u8 empezado;

static int en_lista(const u8* p, u16 mensaje) {
    for (; *p != 0xFF; p++) {
        if (*p == mensaje) {
            return 1;
        }
    }
    return 0;
}

// Una vez sí y otra no, si lo que el juego le iba a hacer decir (según la
// estación, el tiempo, la hora y la amistad) también vale para tu marido, lo
// dice él tal cual. Las demás veces, por turno, una de sus frases de casado o,
// si hay bebé o lo esperáis, una del bebé. El primer turno sale del día, para que
// al abrir la partida no empiece siempre por la misma.
static const TextoPret* frase_de_casado(int k, u16 mensaje) {
    const TextoPret* t = NULL;
    u8 n;

    if (se_ha_ido()) {
        return &txt_fechas[k][cuantas_fechas[k] - 1];
    }
    if (!es_su_cumple(k)) {
        cumpleDicho = 0;
    } else if (!cumpleDicho) {
        cumpleDicho = 1;
        if (!checkSpecialDialogueBit(GAVE_GIFT_HARRIS_DIALOGUE + k)) {
            return &txt_cena_suyo_dice[k];
        }
    }
    if (!empezado) {
        empezado = 1;
        charlasCasado = gDayOfMonth;
        turnoCasado = gDayOfMonth / 2;
        turnoHijos = gDayOfMonth / 4;
    }
    n = charlasCasado++;
    if ((n & 1) && en_lista(vale_casado[k], mensaje)) {
        return NULL;
    }
    if (n & 2) {
        t = frase_de_hijos(k);
    }
    return t != NULL ? t : &txt_casado[k][turnoCasado++ % cuantas_casado[k]];
}

#include "corazon.h"

static const TextoPret* texto_del_mod(u16 banco, u16 mensaje) {
    const TextoPret* deCorazon;
    int k;

    if (!partidaDelMod) {
        return NULL;
    }
    deCorazon = texto_de_corazon(banco, mensaje);
    if (deCorazon != NULL) {
        return deCorazon;
    }

    // Final de la boda: «Married with <él> on the ...».
    if (banco == VILLAGE1_CUTSCENES_TEXT_INDEX && casado_con_rival() && mensaje == gWife - RIVAL_0) {
        return &txt_boda[mensaje];
    }
    if (checkLifeEventBit(MARRIED)) {
        const TextoPret* t = texto_de_adopcion(banco, mensaje);
        if (t != NULL) {
            return t;
        }
    }
    if (casado_con_rival()) {
        const TextoPret* t = texto_de_noche(banco, mensaje);
        if (t == NULL) {
            t = texto_de_hijos(banco, mensaje);
        }
        if (t == NULL && banco == bancoTextoRival[gWife - RIVAL_0] && con_bebe_en_brazos()) {
            t = &txt_hijo_ensena[gWife - RIVAL_0]; // le enseñas al bebé
        }
        if (t == NULL && banco == bancoTextoRival[gWife - RIVAL_0] && es_su_cumple(gWife - RIVAL_0) && es_regalo() &&
            en_lista(graciasRival[gWife - RIVAL_0], mensaje)) {
            npcAffection[gWife] += MIN(AMISTAD_CUMPLE, AMISTAD_MAXIMA - npcAffection[gWife]);
            t = &txt_cena_suyo_regalo[gWife - RIVAL_0];
        }
        if (t != NULL) {
            return t;
        }
    }
    // Tu prometido o marido no suspira por su chica en los festivales: dice
    // otra frase suya del mismo festival. Y el alcalde no te manda elegir chica.
    if (casado_con_rival() || prometido_con_rival()) {
        if (banco == FLOWER_FESTIVAL_TEXT_INDEX && mensaje == 5) {
            return &txt_baile_alcalde[0];
        }
        // Si la diosa eres tú, en vez de sus tres frases de siempre, desde que
        // desfilas hasta que el alcalde dice que elijas pareja (avisos 1 y 2).
        k = 64 + 6 * (gWife - RIVAL_0);
        if (banco == FLOWER_FESTIVAL_TEXT_INDEX && mensaje >= k && mensaje <= k + 2 && gCutsceneIndex == CUTSCENE_FLOWER_FESTIVAL &&
            gFlowerFestivalGoddess == DIOSA_QUIEN_JUEGA && (*(u32*)CUTSCENE_BYTECODE_BUFFER_2 & 6) == 2) {
            return &txt_diosa_flores[gWife - RIVAL_0];
        }
        if (banco == HARVEST_FESTIVAL_TEXT_INDEX && mensaje == 18) {
            return &txt_cosecha_jeff[0]; // «Elli se enfada si dejo algo en el plato»
        }
        for (k = 0; k < CUANTOS(frasesFestival); k++) {
            const FraseFestival* f = &frasesFestival[k];
            if (f->banco == banco && f->mensaje == mensaje && RIVAL_0 + f->rival == gWife) {
                return &f->texto;
            }
        }
    }
    for (k = 0; k < 5; k++) {
        u8 rival = RIVAL_0 + k;
        if (banco != bancoTextoRival[k]) {
            continue;
        }
        if (mensaje == textoPlumaRival[k]) {
            // Ese mensaje sale al darle la pluma y, el resto del día, al
            // hablarle (también si se la diste a otra persona).
            if (plumaDadaA == rival) {
                plumaDadaA = 0xFF;
                if (plumaAceptada) {
                    return &txt_acepta[k];
                }
                return rival_casado_con_su_chica(rival) ? NULL : &txt_rechaza[k];
            }
        } else if (!en_lista(charlaRival[k], mensaje)) {
            return NULL;
        }
        if (gWife != rival) {
            return NULL;
        }
        if (checkLifeEventBit(ENGAGED)) {
            return &txt_prometido[k];
        }
        if (checkLifeEventBit(MARRIED)) {
            return frase_de_casado(k, mensaje);
        }
        return NULL;
    }
    return NULL;
}

RECOMP_HOOK("initializeMessageBox")
void pret_texto_antes(u16 messageBoxIndex, u16 textAddressesIndex, u16 textIndex, u32 mode) {
    int k;

    cajaTexto = messageBoxIndex;
    bancoTexto = textAddressesIndex;
    mensajeTexto = textIndex;

    // Corazón: texto de un rival en la caja de las conversaciones (la 0),
    // fuera de las escenas.
    if (!partidaDelMod || messageBoxIndex != 0 || (gCutsceneFlags & CUTSCENE_ACTIVE)) {
        return;
    }
    for (k = 0; k < 5; k++) {
        if (textAddressesIndex == bancoTextoRival[k] && (npcs[RIVAL_0 + k].flags & NPC_ENTITY_LOADED)) {
            poner_corazon(RIVAL_0 + k);
            return;
        }
    }
}

// Pone en la caja una frase del propio juego, de cualquier banco. Es lo que hace
// initializeMessageBox con la suya; el búfer de la caja sirve también para leer
// dónde empieza y acaba la frase.
static int leer_del_juego(MessageBox* caja, u16 banco, u16 mensaje) {
    TextAddresses* t = &textAddresses[banco];
    u32* sitio = (u32*)caja->textBufferBase;
    u32 desde;
    u32 hasta;

    nuPiReadRom(t->romIndexStart + mensaje * 4, sitio, 8);
    desde = sitio[0];
    hasta = sitio[1];
    if (hasta <= desde || hasta - desde > TEXTO_MAX) {
        return 0;
    }
    nuPiReadRom(t->romTextStart + desde, caja->textBufferBase, hasta - desde);
    return 1;
}

RECOMP_HOOK_RETURN("initializeMessageBox")
void pret_texto_despues(void) {
    u16 c = cajaTexto;
    MessageBox* caja;
    const TextoPret* texto;

    cajaTexto = 0xFFFF;
    if (c >= MAX_MESSAGE_BOXES) {
        return;
    }
    caja = &messageBoxes[c];
    if (!(caja->flags & MESSAGE_BOX_ACTIVE) || caja->textAddressesIndex != bancoTexto || caja->textIndex != mensajeTexto) {
        return;
    }
    texto = texto_del_mod(bancoTexto, mensajeTexto);
    if (texto == NULL || texto->largo > TEXTO_MAX) {
        return;
    }
    if (texto->largo != 0) {
        copiar(caja->textBufferBase, texto->datos, texto->largo);
    } else if (!leer_del_juego(caja, texto->banco, texto->mensaje)) {
        // No debería pasar: se vuelve a poner la que había pedido el juego.
        leer_del_juego(caja, bancoTexto, mensajeTexto);
    }
    caja->totalLinesToPrint = countTextLines(c, mensajeTexto);
    caja->currentCompressionControlByte = 0;
    caja->compressionBitIndex = 0;
    caja->currentCharPtr = caja->textBufferBase;
}
