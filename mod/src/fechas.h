// Las fechas señaladas y lo que en el juego solo pasa con las chicas (va dentro de corazon.h).
//
// Igual que ellas: tu cumpleaños, los fuegos (1 de verano), Acción de Gracias (10 de
// invierno), la Noche de las Estrellas (24) y el primer amanecer (se propone el 30), cada
// año, con la amistad que pide el juego. Viene uno, el que más te aprecia, y si alguna
// chica tenía que venir a esa hora, va ella primero. Una vez con cada uno: se tuerce el
// tobillo, trabaja resfriado y sueñas con él. Y una de casados: se ha ido de casa y vas a
// buscarlo a su sitio de siempre. Y si esperáis un bebé y quien juega es ella, la mañana en
// que se entera: se despierta mal y van los dos a ver a la partera.
//
// Las escenas (herramientas/eventos_fechas.py) van en otro banco, banco_fechas, y se
// numeran 3000 + 20 * chico + la que sea: se carga el banco de siempre con un número del
// juego y se cambia por este (preparar_corazon).

#define FECHA_0 3000
#define FECHA(k, n) (FECHA_0 + 20 * (k) + (n))

enum { CUMPLE, GRACIAS, PIDE_FUEGOS, FUEGOS, PIDE_ESTRELLAS, ESTRELLAS, PIDE_ALBA, ALBA, TOBILLO, MALO, VUELVE, MANANA, NOTICIA, FECHAS };

// lifeEventBits, detrás de los cinco sucesos de cada uno.
#define VISTO_SUENO 5
#define VISTO_TOBILLO 6
#define VISTO_MALO 7
#define AMISTAD_SUENO 160
#define AMISTAD_TOBILLO 180
#define AMISTAD_MALO 120

typedef struct {
    u8 mapa;
    u8 desde;
    u8 hasta;
    u8 dias;
    u8 entrada;
} Apuro;

static const Apuro tobillos[5] = {
    { ROAD, 12, 17, L_A_S }, { RANCH, 12, 17, DIAS_TODOS & ~DIA(THURSDAY), RANCH_SPAWN_POINT_1 }, { MOUNTAIN_1, 8, 16, DIA(MONDAY) },
    { MOUNTAIN_2, 9, 16, DIA(SUNDAY) | DIA(THURSDAY) }, { VINEYARD, 9, 16, DIAS_TODOS },
};
// Con mal tiempo, donde los pone el juego esos días; Harris reparte igual.
static const Apuro resfriados[5] = {
    { VILLAGE_1, 9, 11, L_A_S, VILLAGE_1_SPAWN_POINT_1 }, { RANCH_BARN, 8, 17, DIAS_TODOS & ~DIA(THURSDAY) }, { BAKERY, 9, 16, DIAS_TODOS & ~DIA(MONDAY) },
    { CAVE, 9, 16, DIAS_TODOS }, { VINEYARD_CELLAR, 9, 16, DIAS_TODOS },
};

// Adonde se va si no le haces caso.
static const Apuro suSitio[5] = {
    { ROAD, 6, 17, DIAS_TODOS }, { RANCH_BARN, 6, 17, DIAS_TODOS }, { BAKERY, 6, 17, DIAS_TODOS }, { CAVE, 6, 17, DIAS_TODOS }, { VINEYARD_CELLAR, 6, 17, DIAS_TODOS },
};
#define AMISTAD_VUELVE 120 // la que les queda a ellas

// Dónde se pasa la noche: los fuegos, las estrellas y el amanecer.
static const u8 sitioNoche[3][5] = {
    { BEACH_SPAWN_POINT_1, RANCH_SPAWN_POINT_3, VILLAGE_1_SPAWN_POINT_4, MOUNTAIN_1_SPAWN_POINT_1, VINEYARD_SPAWN_POINT_1 },
    { ROAD_SPAWN_POINT_1, POND_SPAWN_POINT_1, BAKERY_SPAWN_POINT_1, CHURCH_SPAWN_POINT_1, BEACH_SPAWN_POINT_1 },
    { MOON_MOUNTAIN_SPAWN_POINT_2, MOON_MOUNTAIN_SPAWN_POINT_2, MOON_MOUNTAIN_SPAWN_POINT_2, MOON_MOUNTAIN_SPAWN_POINT_2, MOON_MOUNTAIN_SPAWN_POINT_2 },
};

static u16 fechaPorCargar;
static u8 suenaCon;       // 1 + con quién sueñas esta noche
static u8 suenoDeMaria;   // si ya lo habías tenido
static u8 bodasDeEllas;   // y las que se han casado con su chico: con una, el juego ya no sueña

static int es_fecha(u16 escena) {
    return escena >= FECHA_0 && escena < FECHA(5, 0) && (escena - FECHA_0) % 20 < FECHAS;
}

static int fecha_de(u16 escena) { return (escena - FECHA_0) % 20; }

// El que más te aprecia de los que llegan a esa amistad.
static int el_que_mas(int amistad) {
    int elegido = -1;
    int k;

    for (k = 0; k < 5; k++) {
        if (esta_libre(k) && npcAffection[RIVAL_0 + k] >= amistad &&
            (elegido < 0 || npcAffection[RIVAL_0 + k] > npcAffection[RIVAL_0 + elegido])) {
            elegido = k;
        }
    }
    return elegido;
}

// Qué toca hoy en la granja y a qué amistad; -1 si nada.
static int fecha_de_hoy(int* amistad) {
    int hasta = 17;
    int n = -1;

    if (gSeason == SUMMER && gDayOfMonth == 1) {
        n = PIDE_FUEGOS;
        *amistad = 50;
    } else if (gSeason == WINTER && gDayOfMonth == 10) {
        n = GRACIAS;
        *amistad = 140;
    } else if (gSeason == WINTER && gDayOfMonth == 24) {
        n = PIDE_ESTRELLAS;
        *amistad = 100;
    } else if (gSeason == WINTER && gDayOfMonth == 30) {
        n = PIDE_ALBA;
        *amistad = 100;
        hasta = 19;
    } else if (gSeason == gPlayerBirthdaySeason && gDayOfMonth == 25 && gWeather != TYPHOON) {
        n = CUMPLE;
        *amistad = 120;
    }
    return gBaseMapIndex == FARM && gSpawnPointIndex != FARM_SPAWN_POINT_11 && gHour >= (n == PIDE_ALBA ? 12 : 6) && gHour <= hasta ? n : -1;
}

static int en_apuros(const Apuro* a) {
    return gBaseMapIndex == a->mapa && gHour >= a->desde && gHour <= a->hasta && (a->dias >> gDayOfWeek & 1) &&
           (a->entrada == 0 || gSpawnPointIndex == a->entrada);
}

// Lo que solo pasa una vez: 0 si hoy no toca nada.
static u16 apuro_de_hoy(void) {
    int amistad = 0;
    u16 escena = 0;
    int k;

    for (k = 0; k < 5; k++) {
        int aprecia = npcAffection[RIVAL_0 + k];
        int visto = VISTO_0 + 8 * k;

        if (!esta_libre(k) || aprecia <= amistad) {
            continue;
        }
        if (gWeather == SUNNY && aprecia >= AMISTAD_TOBILLO && checkLifeEventBit(visto + CONFIANZA) && !checkLifeEventBit(visto + VISTO_TOBILLO) &&
            en_apuros(&tobillos[k]) && (k != KAI - RIVAL_0 || gSeason != WINTER)) {
            escena = FECHA(k, TOBILLO);
            amistad = aprecia;
        } else if ((gWeather == RAIN || gWeather == SNOW) && aprecia >= AMISTAD_MALO && !checkLifeEventBit(visto + VISTO_MALO) && en_apuros(&resfriados[k])) {
            escena = FECHA(k, MALO);
            amistad = aprecia;
        }
    }
    return escena;
}

static void empezar_fecha(u16 escena) {
    fechaPorCargar = escena;
    gCutsceneIndex = EVENTO_0;
    loadCutscene(FALSE);
    if (gBaseMapIndex != FARM) {
        gCutsceneFlags |= CUTSCENE_SUPPRESS_NPC_SETUP | CUTSCENE_SUPPRESS_FARM_ANIMALS;
    }
}

// Desde el noveno día, como a las esposas (setVillage2Cutscenes), al levantarse con buen
// tiempo. Hasta entonces no lo sabe nadie; si ese día no puede ser, a la mañana siguiente.
static int se_despierta_mal(void) {
    return embarazada() && checkLifeEventBit(WIFE_PREGNANT) && !checkLifeEventBit(HAVE_BABY) && !checkSpecialDialogueBit(AVISADO) &&
           gWifePregnancyCounter >= 9 && gWifePregnancyCounter < ESPERA_BEBE && gBaseMapIndex == HOUSE && checkDailyEventBit(DEFAULT_MORNING) &&
           gWeather == SUNNY && !checkDailyEventBit(FESTIVAL) && !checkDailyEventBit(FESTIVAL_DAY_CUTSCENE_GUARD);
}

// Al entrar donde está. Si le dices que no, se queda allí hasta que te vayas.
static void vas_a_buscarlo(void) {
    const Apuro* a = &suSitio[gWife - RIVAL_0];

    if (gBaseMapIndex != a->mapa) {
        leDijisteQueNo = 0;
    } else if (!leDijisteQueNo && en_apuros(a) && !checkDailyEventBit(FESTIVAL)) {
        empezar_fecha(FECHA(gWife - RIVAL_0, VUELVE));
    }
}

static void acaba_fecha(u16 escena) {
    int k = (escena - FECHA_0) / 20;
    int n = fecha_de(escena);

    switch (n) {
        case PIDE_FUEGOS:
        case PIDE_ESTRELLAS:
        case PIDE_ALBA:
            if (diceQueSi) {
                eventoPendiente = escena + 1;
                gHour = 20;
                setSpawnPoint(sitioNoche[(n - PIDE_FUEGOS) / 2][k]);
                setMainLoopCallbackFunctionIndex(MAP_LOAD);
            }
            break;
        case FUEGOS:
        case ESTRELLAS:
        case ALBA:
            setMainLoopCallbackFunctionIndex(END_OF_FESTIVAL_DAY_1);
            break;
        case MANANA:
            eventoPendiente = escena + 1;
            gHour = 8;
            setSpawnPoint(VILLAGE_2_SPAWN_POINT_1);
            setMainLoopCallbackFunctionIndex(MAP_LOAD);
            break;
        case NOTICIA: // y de vuelta en casa, con el día por delante
            setSpecialDialogueBit(AVISADO);
            gHour = 9;
            setSpawnPoint(HOUSE_SPAWN_POINT_1);
            setMainLoopCallbackFunctionIndex(MAP_LOAD);
            break;
        case TOBILLO:
        case MALO: // se ha hecho tarde
            setLifeEventBit(VISTO_0 + 8 * k + (n == TOBILLO ? VISTO_TOBILLO : VISTO_MALO));
            gHour += n == TOBILLO ? 2 : 1;
            setSpawnPoint(gSpawnPointIndex);
            setMainLoopCallbackFunctionIndex(MAP_LOAD);
            break;
        case VUELVE: // como en CUTSCENE_RANCH_ANN_REPAIR_MARRIAGE_ROOM
            if (diceQueSi) {
                npcAffection[gWife] = AMISTAD_VUELVE;
                clearLifeEventBit(WIFE_LEFT);
                setMainLoopCallbackFunctionIndex(END_OF_DAY_1);
            } else {
                leDijisteQueNo = 1;
                setSpawnPoint(gSpawnPointIndex);
                setMainLoopCallbackFunctionIndex(MAP_LOAD);
            }
            break;
    }
}

// --- El sueño ----------------------------------------------------------------
//
// Al acostarte, si con alguna chica no toca: se hace como que es el de Maria, que es
// solo texto, y se cambia lo que cuenta.

static void suenas_con_el(void) {
    int k;

    suenaCon = 0;
    if (!con_corazon()) {
        return;
    }
    bodasDeEllas = 0;
    for (k = 0; k < 5; k++) {
        bodasDeEllas |= checkLifeEventBit(MARIA_HARRIS_MARRIED + k) ? 1 << k : 0;
    }
    for (k = MARIA; k <= KAREN && bodasDeEllas == 0; k++) {
        if (npcAffection[k] >= 160 && !checkLifeEventBit(MARIA_DREAM_CUTSCENE + k)) {
            return;
        }
    }
    for (k = 0; k < 5; k++) {
        if (esta_libre(k) && npcAffection[RIVAL_0 + k] >= AMISTAD_SUENO && !checkLifeEventBit(VISTO_0 + 8 * k + VISTO_SUENO) &&
            (suenaCon == 0 || npcAffection[RIVAL_0 + k] > npcAffection[RIVAL_0 + suenaCon - 1])) {
            suenaCon = 1 + k;
        }
    }
    if (suenaCon == 0) {
        return;
    }
    suenoDeMaria = checkLifeEventBit(MARIA_DREAM_CUTSCENE) != 0;
    amistadMaria = npcAffection[MARIA];
    npcAffection[MARIA] = 255;
    clearLifeEventBit(MARIA_DREAM_CUTSCENE);
    for (k = 0; k < 5; k++) {
        clearLifeEventBit(MARIA_HARRIS_MARRIED + k);
    }
}

static void ya_suenas(void) {
    int k;

    if (suenaCon == 0) {
        return;
    }
    npcAffection[MARIA] = amistadMaria;
    for (k = 0; k < 5; k++) {
        if (bodasDeEllas >> k & 1) {
            setLifeEventBit(MARIA_HARRIS_MARRIED + k);
        }
    }
    if (gCutsceneIndex != CUTSCENE_HOUSE_MARIA_DREAM) { // otro sueño del juego iba antes
        if (suenoDeMaria) {
            setLifeEventBit(MARIA_DREAM_CUTSCENE);
        }
        suenaCon = 0;
    }
}

static void acaba_el_sueno(void) {
    setLifeEventBit(VISTO_0 + 8 * (suenaCon - 1) + VISTO_SUENO);
    if (!suenoDeMaria) {
        clearLifeEventBit(MARIA_DREAM_CUTSCENE);
    }
    suenaCon = 0;
}

static const TextoPret* texto_de_fechas(u16 banco, u16 mensaje) {
    int k = (gCutsceneIndex - FECHA_0) / 20;

    if (suenaCon != 0 && gCutsceneIndex == CUTSCENE_HOUSE_MARIA_DREAM && banco == HOUSE_CUTSCENES_TEXT_INDEX && mensaje == 144) {
        return &txt_sueno[suenaCon - 1];
    }
    if (!es_fecha(gCutsceneIndex)) {
        return NULL;
    }
    if (banco == bancoTextoRival[k] && mensaje < cuantas_fechas[k]) {
        return &txt_fechas[k][mensaje];
    }
    if (banco == FARM_VISITS_TEXT_INDEX && mensaje == PREGUNTA_VISITA) {
        switch (fecha_de(gCutsceneIndex)) {
            case PIDE_FUEGOS: return &txt_pide_fuegos[k];
            case PIDE_ESTRELLAS: return &txt_pide_estrellas[k];
            case PIDE_ALBA: return &txt_pide_alba[k];
            case TOBILLO: return &txt_pide_tobillo[k];
            case MALO: return &txt_pide_malo[k];
            case VUELVE: return &txt_pide_vuelve[k];
        }
    }
    if (banco == FARM_VISITS_TEXT_INDEX && mensaje == MENU_VISITA) {
        switch (fecha_de(gCutsceneIndex)) {
            case TOBILLO: return txt_menu_tobillo;
            case MALO: return txt_menu_malo;
            case VUELVE: return txt_menu_vuelve;
        }
    }
    return NULL;
}
