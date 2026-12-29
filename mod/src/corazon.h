// Los sucesos de corazón de los cinco chicos (va dentro de pretendientes.c).
//
// Las chicas del juego tienen escenas propias según su amistad; aquí, cinco por
// chico y en orden. Las escenas las hace herramientas/eventos_corazon.py en un
// banco propio (banco_corazon.h) y se numeran 540 + 10 * chico + número: el juego
// usa del 500 al 531 y para las demás de ese centenar carga el banco del pueblo,
// que se cambia por este (pret_escena_cargada).
//
// Salen al entrar en un sitio, como las de las chicas (setLevelCutscene): si es su
// hora, llega la amistad, has visto la anterior y ni tú ni él estáis comprometidos.
// La salida son dos: la invitación en la granja y, si dices que sí, el sitio ya de
// noche, donde acaba el día.
//
// El regalo y la invitación son visitas como las del juego: saluda de lejos, espera
// delante de casa y la escena empieza cuando le hablas. Si no vas, se marcha a su hora
// («hasta») y volverá otro día. Así trae también Harris su carta.
// Los demás se declaran en su sitio, como ellas: Gray se te acerca en el rancho (Ann),
// Jeff sale detrás de ti de la panadería (Maria), Cliff te espera en el monte (Popuri)
// y Kai viene corriendo por la viña.
//
// Además, si caes enfermo y él te aprecia más que ninguna chica, la visita que
// hacen ellas (escena 3 de la casa) la hace él. Y si estáis casados, te cuida él.

#define EVENTO_0 540
#define EVENTO(k, n) (EVENTO_0 + 10 * (k) + (n))
#define VISTO_0 384 // lifeEventBits: el juego llega al 217; van en el diario
#define YA_HOY 400  // dailyEventBits: el juego llega al 95 y los borra cada mañana y al cargar
#define AMISTAD_ENFERMO 120
#define PREGUNTA_VISITA 293 // la de Elli, y su «OK / I'm busy»: las abre el diálogo 14 de las visitas
#define MENU_VISITA 149

enum { REGALO, PROPIO, CONFIANZA, SALIDA, DECLARA, LLEGADA };

#define DIAS_TODOS 0x7F
#define DIA(d) (1 << (d))
#define L_A_S (DIAS_TODOS & ~DIA(SUNDAY))

typedef struct {
    u8 mapa;
    u8 amistad;
    u8 desde; // horas, las dos incluidas
    u8 hasta;
    u8 dias;
    u8 conSol;
    u8 entrada; // solo si llegas por ahí; 0, por donde sea
} Evento;

// Fuera de la granja, los días y las horas en que el juego lo tiene ahí
// (setHarrisLocation y las demás, src/game/npc.c).
static const Evento eventos[5][5] = {
    { { FARM, 80, 12, 16, L_A_S, 1 }, { LIBRARY, 130, 12, 16, DIA(SUNDAY), 0 }, { ROAD, 155, 12, 17, L_A_S, 1 },
      { FARM, 175, 17, 19, DIAS_TODOS, 1 }, { FARM, 195, 6, 11, L_A_S, 1 } },
    { { FARM, 80, 12, 16, DIAS_TODOS, 1 }, { FARM, 130, 6, 11, DIAS_TODOS, 1 }, { RANCH_BARN, 155, 8, 11, DIAS_TODOS & ~DIA(THURSDAY), 0 },
      { FARM, 175, 17, 19, DIAS_TODOS, 1 }, { RANCH, 195, 12, 17, DIAS_TODOS & ~DIA(THURSDAY), 1, RANCH_SPAWN_POINT_1 } },
    { { FARM, 80, 12, 16, DIAS_TODOS, 1 }, { BAKERY, 130, 9, 16, DIAS_TODOS & ~DIA(MONDAY), 0 }, { MOUNTAIN_1, 155, 8, 16, DIA(MONDAY), 1 },
      { FARM, 175, 17, 19, DIAS_TODOS, 1 }, { VILLAGE_1, 195, 9, 16, DIAS_TODOS & ~DIA(MONDAY), 1, VILLAGE_1_SPAWN_POINT_4 } },
    { { FARM, 80, 12, 16, DIAS_TODOS, 1 }, { MOUNTAIN_2, 130, 9, 16, DIA(SUNDAY) | DIA(THURSDAY), 1 }, { BEACH, 155, 9, 16, DIA(TUESDAY), 1 },
      { FARM, 175, 17, 19, DIAS_TODOS, 1 }, { MOUNTAIN_1, 195, 9, 16, DIA(FRIDAY) | DIA(SATURDAY), 1 } },
    { { FARM, 80, 12, 16, DIAS_TODOS, 1 }, { VINEYARD, 130, 9, 16, DIAS_TODOS, 1 }, { VINEYARD_CELLAR, 155, 9, 16, DIAS_TODOS, 0 },
      { FARM, 175, 17, 19, DIAS_TODOS, 1 }, { VINEYARD, 195, 9, 16, DIAS_TODOS, 1 } },
};

// Adónde vais en la salida: la montaña, el rancho, el bar, la Montaña de la Luna y la playa.
static const u8 sitioSalida[5] = { TOP_OF_MOUNTAIN_1_SPAWN_POINT_1, RANCH_SPAWN_POINT_3, TAVERN_SPAWN_POINT_1, MOON_MOUNTAIN_SPAWN_POINT_1, BEACH_SPAWN_POINT_1 };

static u16 eventoPendiente; // la segunda parte de la salida: sale al cargar el sitio
static u16 eventoAcabado;
static u8 diceQueSi;
static u8 visitaEnfermo;    // 1 + el que viene
static u8 bloqueada;        // la escena del juego que saldría en ese sitio
static u8 amistadMaria;

static int es_evento(u16 escena) {
    return escena >= EVENTO_0 && escena < EVENTO(5, 0) && (escena - EVENTO_0) % 10 <= LLEGADA;
}

static int con_corazon(void) {
    return recomp_get_config_u32("corazon") == 0 && !checkLifeEventBit(MARRIED) && !checkLifeEventBit(ENGAGED);
}

static int esta_libre(int k) {
    return !rival_casado_con_su_chica(RIVAL_0 + k) && rival_en_el_pueblo(RIVAL_0 + k) &&
           (RIVAL_0 + k != CLIFF || (checkLifeEventBit(CLIFF_ARRIVED) && !checkLifeEventBit(CLIFF_LEAVING)));
}

static int le_toca(int k, int n) {
    const Evento* e = &eventos[k][n];

    return gBaseMapIndex == e->mapa && npcAffection[RIVAL_0 + k] >= e->amistad && gHour >= e->desde && gHour <= e->hasta &&
           (e->dias >> gDayOfWeek & 1) && (!e->conSol || gWeather == SUNNY) && gSpawnPointIndex != FARM_SPAWN_POINT_11 &&
           (e->entrada == 0 || gSpawnPointIndex == e->entrada) &&
           // Gray viene a ver a tu perro, y Kai no trabaja la tierra en invierno.
           (k != GRAY - RIVAL_0 || n != PROPIO || (dogInfo.flags & DOG_ACTIVE)) &&
           (k != KAI - RIVAL_0 || (n != PROPIO && n != DECLARA) || gSeason != WINTER);
}

// Te espera, y tú sigues suelto hasta que le hablas.
static int es_visita(int k, int n) {
    return n == REGALO || n == SALIDA || (n == DECLARA && (k == HARRIS - RIVAL_0 || k == CLIFF - RIVAL_0 || k == KAI - RIVAL_0));
}

#include "fechas.h"

static void empezar_evento(u16 escena) {
    if (es_fecha(escena)) {
        empezar_fecha(escena);
        return;
    }
    gCutsceneIndex = escena;
    loadCutscene(FALSE);
    if (gBaseMapIndex == FARM && es_visita((escena - EVENTO_0) / 10, (escena - EVENTO_0) % 10)) { // la granja sigue con lo suyo
        return;
    }
    // Sin los demás, que él también saldría dos veces. En la granja siguen los animales,
    // salvo si en la escena sale tu perro.
    gCutsceneFlags |= CUTSCENE_SUPPRESS_NPC_SETUP;
    if (gBaseMapIndex != FARM || escena == EVENTO(GRAY - RIVAL_0, PROPIO)) {
        gCutsceneFlags |= CUTSCENE_SUPPRESS_FARM_ANIMALS;
    }
}

// Si ya vas con él, que no salga antes la que el juego tenga para ese sitio (los fuegos de
// Ann en el rancho, los de Karen en la playa...): con una puesta no pone otra.
RECOMP_HOOK("setLevelCutscene")
void pret_evento_antes_de_llegar(void) {
    bloqueada = eventoPendiente != 0 && !(gCutsceneFlags & CUTSCENE_ACTIVE);
    if (bloqueada) {
        gCutsceneFlags = (gCutsceneFlags & ~CUTSCENE_SUPPRESS_NPC_SETUP) | CUTSCENE_ACTIVE;
    }
}

RECOMP_HOOK_RETURN("setLevelCutscene")
void pret_evento_al_llegar(void) {
    int elegido = -1;
    int numero = 0;
    int amistad;
    int k;

    if (bloqueada) {
        bloqueada = 0;
        gCutsceneFlags &= ~CUTSCENE_ACTIVE;
    }
    if (gCutsceneFlags & CUTSCENE_ACTIVE) {
        eventoPendiente = 0;
        return;
    }
    if (eventoPendiente != 0) {
        u16 escena = eventoPendiente;
        eventoPendiente = 0;
        empezar_evento(escena);
        return;
    }
    if (se_ha_ido()) {
        vas_a_buscarlo();
        return;
    }
    if (se_despierta_mal()) {
        clearDailyEventBit(EAT_BREAKFAST); // hoy no desayuna
        empezar_fecha(FECHA(gWife - RIVAL_0, MANANA));
        return;
    }
    if (!con_corazon() || checkDailyEventBit(YA_HOY)) {
        return;
    }
    numero = fecha_de_hoy(&amistad);
    if (numero >= 0) {
        elegido = el_que_mas(amistad);
        if (elegido >= 0) {
            setDailyEventBit(YA_HOY);
            empezar_fecha(FECHA(elegido, numero));
            return;
        }
    }
    if (checkDailyEventBit(FESTIVAL) || checkDailyEventBit(FESTIVAL_DAY_CUTSCENE_GUARD)) {
        return;
    }
    for (k = 0; k < 5; k++) {
        int n = 0;
        while (n <= DECLARA && checkLifeEventBit(VISTO_0 + 8 * k + n)) {
            n++;
        }
        // Si les toca a dos, al que más te aprecia.
        if (n <= DECLARA && esta_libre(k) && le_toca(k, n) &&
            (elegido < 0 || npcAffection[RIVAL_0 + k] > npcAffection[RIVAL_0 + elegido])) {
            elegido = k;
            numero = n;
        }
    }
    if (elegido >= 0) {
        setDailyEventBit(YA_HOY);
        empezar_evento(EVENTO(elegido, numero));
        return;
    }
    numero = apuro_de_hoy();
    if (numero != 0) {
        setDailyEventBit(YA_HOY);
        empezar_fecha(numero);
    }
}

RECOMP_HOOK("handleCutsceneCompletion")
void pret_evento_acaba_antes(void) {
    eventoAcabado = 0;
    if ((gCutsceneFlags & CUTSCENE_ACTIVE) && (gCutsceneCompletionFlags & CUTSCENE_COMPLETION_EXIT) &&
        (es_evento(gCutsceneIndex) || es_fecha(gCutsceneIndex) || (suenaCon != 0 && gCutsceneIndex == CUTSCENE_HOUSE_MARIA_DREAM))) {
        eventoAcabado = gCutsceneIndex;
        diceQueSi = (gCutsceneCompletionFlags & CUTSCENE_COMPLETION_CONDITIONAL_OUTCOME) != 0;
    }
}

RECOMP_HOOK_RETURN("handleCutsceneCompletion")
void pret_evento_acaba(void) {
    int k = (eventoAcabado - EVENTO_0) / 10;
    int n = (eventoAcabado - EVENTO_0) % 10;

    if (eventoAcabado == 0) {
        return;
    }
    if (!es_evento(eventoAcabado)) {
        u16 escena = eventoAcabado;
        eventoAcabado = 0;
        if (es_fecha(escena)) {
            acaba_fecha(escena);
        } else {
            acaba_el_sueno();
        }
        return;
    }
    eventoAcabado = 0;
    if (n == SALIDA) {
        if (diceQueSi) {
            eventoPendiente = EVENTO(k, LLEGADA);
            gHour = 20;
            setSpawnPoint(sitioSalida[k]);
            setMainLoopCallbackFunctionIndex(MAP_LOAD);
        }
        return;
    }
    if (n == LLEGADA) { // «Today was a good day...», y a dormir, como en las citas con ellas
        setLifeEventBit(VISTO_0 + 8 * k + SALIDA);
        setMainLoopCallbackFunctionIndex(END_OF_FESTIVAL_DAY_1);
        return;
    }
    if (es_visita(k, n) && !diceQueSi) { // se ha ido sin que le hables
        return;
    }
    setLifeEventBit(VISTO_0 + 8 * k + n);
    // Fuera de la granja la escena acaba en negro (si no te esperaba él): se vuelve a
    // entrar, con todos en su sitio.
    if (gBaseMapIndex != FARM && !es_visita(k, n)) {
        if (k == HARRIS - RIVAL_0 && n == PROPIO && gHour < 17) {
            gHour = 17; // «Oh...is it this late already?»
        }
        setSpawnPoint(gSpawnPointIndex);
        setMainLoopCallbackFunctionIndex(MAP_LOAD);
    } else if (k == GRAY - RIVAL_0 && n == PROPIO) {
        initializeAnimalEntities();
    }
}

// --- Si caes enfermo ---------------------------------------------------------

static void visita_al_enfermo(void) {
    int amistad = AMISTAD_ENFERMO - 1;
    int k;

    visitaEnfermo = 0;
    switch (gCutsceneIndex) {
        case CUTSCENE_HOUSE_PLAYER_SICK_NO_VISITOR:
        case CUTSCENE_HOUSE_KENT_VISIT_PLAYER_SICK:
        case CUTSCENE_HOUSE_MARIA_VISIT_PLAYER_SICK:
        case CUTSCENE_HOUSE_POPURI_VISIT_PLAYER_SICK:
        case CUTSCENE_HOUSE_ELLI_VISIT_PLAYER_SICK:
        case CUTSCENE_HOUSE_ANN_VISIT_PLAYER_SICK:
        case CUTSCENE_HOUSE_KAREN_VISIT_PLAYER_SICK:
            break;
        default:
            return;
    }
    if (casado_con_rival() && !se_ha_ido() && npcAffection[gWife] >= AMISTAD_ENFERMO) {
        visitaEnfermo = 1 + gWife - RIVAL_0;
        gCutsceneIndex = CUTSCENE_HOUSE_MARIA_VISIT_PLAYER_SICK;
        return;
    }
    if (!con_corazon()) {
        return;
    }
    for (k = MARIA; k <= KAREN; k++) { // una chica ya casada con su rival no viene
        if (!checkLifeEventBit(MARIA_HARRIS_MARRIED + k) && npcAffection[k] > amistad) {
            amistad = npcAffection[k];
        }
    }
    for (k = 0; k < 5; k++) {
        if (esta_libre(k) && npcAffection[RIVAL_0 + k] > amistad) {
            amistad = npcAffection[RIVAL_0 + k];
            visitaEnfermo = 1 + k;
        }
    }
    if (visitaEnfermo != 0) {
        gCutsceneIndex = CUTSCENE_HOUSE_MARIA_VISIT_PLAYER_SICK;
    }
}

// Cambia lo que ha cargado el juego por lo suyo. Devuelve si era una de estas.
static int preparar_corazon(void) {
    u16* p = (u16*)CUTSCENE_BYTECODE_BUFFER_2;

    if (fechaPorCargar != 0) {
        gCutsceneIndex = fechaPorCargar;
        fechaPorCargar = 0;
        copiar((u8*)CUTSCENE_BYTECODE_BUFFER_2, banco_fechas, BANCO_FECHAS_TAM);
        return 1;
    }
    if (es_evento(gCutsceneIndex)) {
        copiar((u8*)CUTSCENE_BYTECODE_BUFFER_2, banco_corazon, BANCO_CORAZON_TAM);
        return 1;
    }
    if (visitaEnfermo != 0 && gCutsceneIndex == CUTSCENE_HOUSE_MARIA_VISIT_PLAYER_SICK) {
        for (; (u32)p < FONT_TEXTURE_BUFFER - 8; p++) { // SETUP_ENTITY 22, ENTITY_ASSET_MARIA, 1
            if (p[0] == 47 && p[1] == 22 && p[2] == ENTITY_ASSET_MARIA && p[3] == 1) {
                p[2] = ENTITY_ASSET_HARRIS + visitaEnfermo - 1;
            }
            // «Si gWife es Maria», al darte de comer y al irse: de casados tiene otras frases.
            if (p[0] == 20 && p[1] == MARIA && *(u32*)(p + 2) == (u32)&gWife && checkLifeEventBit(MARRIED)) {
                p[1] = gWife << 8 | gWife;
            }
        }
        return 1;
    }
    return 0;
}

static const TextoPret* texto_de_corazon(u16 banco, u16 mensaje) {
    int k = (gCutsceneIndex - EVENTO_0) / 10;
    int n = (gCutsceneIndex - EVENTO_0) % 10;

    if (!(gCutsceneFlags & CUTSCENE_ACTIVE)) {
        return NULL;
    }
    if (visitaEnfermo != 0 && gCutsceneIndex == CUTSCENE_HOUSE_MARIA_VISIT_PLAYER_SICK && banco == HOUSE_CUTSCENES_TEXT_INDEX) {
        if (checkLifeEventBit(MARRIED)) {
            return mensaje == 1 ? &txt_cuida[visitaEnfermo - 1] : mensaje == 2 ? &txt_cuida_adios[visitaEnfermo - 1] : NULL;
        }
        return mensaje == 158 ? &txt_corazon_enfermo[visitaEnfermo - 1] : mensaje == 160 ? &txt_corazon_enfermo_adios[visitaEnfermo - 1] : NULL;
    }
    if (!es_evento(gCutsceneIndex)) {
        return texto_de_fechas(banco, mensaje);
    }
    if (banco == bancoTextoRival[k] && mensaje < cuantas_corazon[k]) {
        return &txt_corazon[k][mensaje];
    }
    if (banco == FARM_VISITS_TEXT_INDEX && mensaje == PREGUNTA_VISITA) {
        return n == SALIDA ? &txt_corazon_salida[k] : n == DECLARA ? &txt_corazon_declara[k] : &txt_corazon_confianza[k];
    }
    if (banco == FARM_VISITS_TEXT_INDEX && mensaje == MENU_VISITA && n != SALIDA) {
        return n == DECLARA ? &txt_corazon_declara_menu[k] : &txt_corazon_menu[k];
    }
    return NULL;
}
