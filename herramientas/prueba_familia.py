"""Prueba en el PC de la vida de casados día a día: la espera, la llegada del
bebé, su nombre, la fiebre y lo que te dice tu marido.

Compila updateFamilyStates, setHouseCutscenes y setDreamCutscenes de la decomp
con los enganches del mod (pretendientes.c) y, para saber quién juega, el código
de la granjera (HarvestMoon64FarmGirlMod/mod/src/granjera.c). Pasa los días con cada marido,
con el chico y con ella, con las tres opciones del menú, con varias maneras de
volver a casa y con fiesta o sin ella el día del parto. Falla si el bebé llega sin
su escena o dos veces, si la escena no es la que toca, si se pierde la cuenta de
los días, si ese día él no se ocupa de la granja, si la fiebre no lo pone a él o si
alguna de sus frases no sale nunca hablándole una vez al día. Después, lo mismo con
las cinco chicas: con ella (si no se pide embarazo) la Diosa trae al bebé y nadie habla
de embarazo; con el chico, el juego original sin tocar.

Uso (desde la raíz del repositorio): python3 herramientas/prueba_familia.py <decomp> <granjera/mod/src>
"""
import re, subprocess, sys, tempfile
D, G = sys.argv[1], sys.argv[2]
lee = lambda f: open(f, encoding="utf-8", errors="replace").read()
juego, escenas, grafico = lee(D + "/src/game/game.c"), lee(D + "/src/game/cutscenes.c"), lee(D + "/src/system/graphic.c")
mod, gr, gd = lee("mod/src/pretendientes.c"), lee(G + "/granjera.c"), lee(G + "/granjera_data.h")
rom = open(D + "/baserom.us.z64", "rb").read()[0x109920:0x10EA80]


def defs(f):
    return "\n".join(l for l in lee(D + "/src/" + f).split("\n") if re.match(r"#define\s+\w+\s+(\(?-?[\w ()<|&+*-]+\)?|\(.*\))\s*(//.*|/\*.*)?$", l))


def funcion(txt, cab):
    i = txt.index(cab); return txt[i:txt.index("\n}", i) + 2]


def trozo(txt, a, z):
    i = txt.index(a); return txt[i:txt.index(z, i)]


familia = funcion(juego, "void updateFamilyStates(void) {")
familia = familia[:familia.index("not_married:")] + "not_married: ;\n}"  # lo demás son los hijos de las otras parejas
tablas = "\n".join(re.search(rf"^static \w+ {n}\[.*?^\}};", gd, re.S | re.M).group(0) for n in
                   ("granjera_recolor_offset", "granjera_recolor_size", "granjera_recolor_probe", "granjera_recolor_from", "granjera_recolor_to"))
de_ella = "\n".join([re.search(r"#define GRANJERA_RECOLORS .*", gd).group(0), tablas, funcion(gr, "static void granjera_copy("),
                     funcion(gr, "static void granjera_recolor(u8* pal) {"),
                     funcion(gr, "RECOMP_PATCH u8* getPalettePtrType2(").replace("RECOMP_PATCH u8* getPalettePtrType2(", "static u8* con_granjera(")])
c = f'''#include <stdio.h>
#include <string.h>
#include <stdlib.h>
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32; typedef signed char s8; typedef short s16; typedef int s32; typedef float f32;
#define TRUE 1
#define FALSE 0
#undef NULL
#define NULL 0
#define RECOMP_HOOK(x)
#define RECOMP_HOOK_RETURN(x)
{defs("game/gameStatus.h")}
{defs("game/npc.h")}
{defs("game/weather.h")}
{defs("game/time.h")}
{defs("game/cutscenes.h")}
{defs("assetIndices/cutscenes.h")}
{defs("assetIndices/entities.h")}
{defs("assetIndices/texts.h")}
{chr(10).join(l for l in lee(D + "/src/game/items.h").split(chr(10)) if re.match(r"#define (BABY|LIBRARY_BOOK)_HELD_ITEM ", l))}
static u8 BANCO[0x8000];
#define CUTSCENE_BYTECODE_BUFFER_2 BANCO
static const u8 casa[] = {{ {",".join(map(str, rom))} }};
u8 gHour, gSeason, gWeather, gDayOfMonth, gWife, gBabyAge, gWifeConceptionCounter, gWifePregnancyCounter, babyBirthdaySeason, babyBirthdayDate, npcAffection[60];
u16 gCutsceneIndex; u32 gCutsceneFlags; struct {{ u8 heldItem; }} gPlayer;
static u8 vida[256], diario[256], habla[600];
int checkLifeEventBit(int b) {{ return vida[b]; }}
void setLifeEventBit(int b) {{ vida[b] = 1; }}
void clearLifeEventBit(int b) {{ vida[b] = 0; }}
int checkDailyEventBit(int b) {{ return diario[b]; }}
void setDailyEventBit(int b) {{ diario[b] = 1; }}
int checkSpecialDialogueBit(int b) {{ return habla[b]; }}
void setSpecialDialogueBit(int b) {{ habla[b] = 1; }}
void clearSpecialDialogueBit(int b) {{ habla[b] = 0; }}
int adjustValue(int v, int d, int m) {{ return v + d > m ? m - v : v + d < 0 ? -v : d; }}
static int comen, riegan; // las veces que él da de comer y riega
void feedAllAnimals(void) {{ comen++; }}
void updateCropsIfRain(void) {{ riegan += gWeather == RAIN; }}
static u32 semilla = 1;
int getRandomNumberInRange(int a, int b) {{ semilla = semilla * 1103515245 + 12345; return a + (semilla >> 16) % (b - a + 1); }}
// Quién juega: 0 el chico sin el mod de la granjera, 1 el chico con él, 2 ella, 3 ella con una paleta suya por dar.
static int quien, opcion;
static const u8 partidaDelMod = 1;
u32 recomp_get_config_u32(const char* n) {{ if (strcmp(n, "hijos")) abort(); return opcion; }}
#define GRANJERA_PALETTE_SLOT 0
static int granjera_palette_sprite = -1, granjera_es_chica, gGraphicsBufferIndex;
static u8 suya[64]; static struct {{ u8* texturePtr[2]; }} globalSprites[1] = {{ {{ {{ suya, suya }} }} }};
{de_ella}
{funcion(grafico, "u8* getPalettePtrType2(").replace("getPalettePtrType2(", "sin_granjera(")}
u8* getPalettePtrType2(u16 i, u32* p, u8* s) {{ return quien == 0 ? sin_granjera(i, p, s) : con_granjera(i, p, s); }}
#include "banco_hijos.h"
#include "textos_pretendientes.h"
#include "charla_rivales.h"
#include "festivales.h"
// Lo de otras partes del mod, que tiene sus propias pruebas.
static void suenas_con_el(void) {{}}
static void ya_suenas(void) {{}}
static void visita_al_enfermo(void) {{}}
static int se_ha_ido(void) {{ return 0; }}
static u8 gPlayerBirthdaySeason, anniversarySeason, anniversaryDate, gItemBeingHeld;
#define CUANTOS(t) ((int)(sizeof(t) / sizeof((t)[0])))
#define RIVAL_0 HARRIS
#define ANIM_CARGA 56
#define ANIM_CARGA_ANDA 64
#define ANIM_BESO_CLIFF 26
{funcion(mod, "static void copiar(")}
{funcion(mod, "static int es_rival(")}
{funcion(mod, "static int casado_con_rival(")}
{funcion(mod, "static void pon16(")}
{funcion(mod, "static void cambiar_escena(")}
{chr(10).join(l for l in mod.split(chr(10)) if l.startswith("#define CAMA_CHICO_"))}
{trozo(mod, "#define ESPERA_BEBE", "// Acostada con su bebé, la granjera")}
{next(l for l in mod.split(chr(10)) if l.startswith("static const u16 bancoTextoRival"))}
{trozo(mod, "// Las palabras de la adopción", "// --- Noches de pareja: cuándo")}
{trozo(mod, "static u8 charlasCasado;", '#include "corazon.h"')}
static int cargadas, ultima; static u32 falla;
#define EXIGE(x) do {{ if (!(x)) {{ if (falla++ < 12) printf("MAL línea %d: %s | marido %d quien %d opcion %d casa %d fiesta %d dia %d h%d cuenta %d\\n", __LINE__, #x, gWife, quien, opcion, plan, fiesta, dia, gHour, gWifePregnancyCounter); }} }} while (0)
#define DICE(n) (texto_de_adopcion(HOUSE_CUTSCENES_TEXT_INDEX, n) ? texto_de_adopcion(HOUSE_CUTSCENES_TEXT_INDEX, n) : texto_de_hijos(HOUSE_CUTSCENES_TEXT_INDEX, n))
static int plan, dia, fiesta; // fiesta: el día en que toca nacer es fiesta
void loadCutscene(int visita) {{ // el del juego, con los dos enganches del mod
  pret_escena_antes();
  cargadas++; ultima = gCutsceneIndex; gCutsceneFlags = CUTSCENE_ACTIVE;
  memcpy(BANCO, casa, sizeof casa); memset(BANCO + sizeof casa, 0xEE, sizeof BANCO - sizeof casa);
  preparar_hijos();
}}
{familia}
{funcion(escenas, "u16 setHouseCutscenes(void) {")}
{funcion(escenas, "u16 setDreamCutscenes(void) {")}
static int salta(int sitio) {{ return (u16)(sitio + (BANCO[sitio] << 8 | BANCO[sitio + 1])); }}
static int trozo_puesto(int ella) {{ // el nuevo, entero; con los dibujos del chico en la cama solo cambia su sitio
  int cama = (u16)(banco_hijos_entradas[4].sitio + banco_hijos_entradas[4].valor), chico = ella && quien < 2;
  const short sitio[] = {{ 2, chico ? -197 : -191, chico ? 11 : 15, chico ? -165 : -173 }};
  for (int i = 0; i < 4; i++) if ((short)(BANCO[cama + 2 * i] << 8 | BANCO[cama + 2 * i + 1]) != sitio[i]) return 0;
  for (int i = 0; i < BANCO_HIJOS_TAM; i++) {{ int d = BANCO_HIJOS_SITIO + i; if (BANCO[d] != banco_hijos[i] && (d < cama + 2 || d > cama + 7)) return 0; }}
  return 1;
}}
static int entra(int h) {{ // en casa a esa hora: la escena que sale, o 0
  int n = cargadas; gHour = h; gCutsceneFlags = 0; gCutsceneIndex = 7777;
  pret_casa_antes(); setHouseCutscenes(); pret_casa_despues();
  return cargadas == n ? 0 : ultima;
}}
// Cómo se vuelve a casa cada día: las horas a las que se entra. A ella le toca al
// despertar; a él, solo si alguna es de las 15 a las 6.
static const struct {{ int h[6]; int tarde; }} planes[] = {{
  {{ {{ 6, -1 }}, 0 }}, {{ {{ 6, 10, 14, -1 }}, 0 }}, {{ {{ 6, 14, 15, -1 }}, 1 }}, {{ {{ 6, 19, -1 }}, 1 }}, {{ {{ 6, 23, -1 }}, 1 }}, {{ {{ 6, 12, 0, -1 }}, 1 }}, {{ {{ 6, 5, -1 }}, 1 }}, {{ {{ 6, 9, -1 }}, 0 }} }};
static int visto(const TextoPret* t, const TextoPret** l, int* n) {{ for (int i = 0; i < *n; i++) if (l[i] == t) return 1; l[(*n)++] = t; return 0; }}

int main(void) {{
  long casos = 0; int nacen = 0, fiebres = 0;
  for (int k = 0; k < 5; k++) for (quien = 0; quien < 4; quien++) for (opcion = 0; opcion < 3; opcion++) for (plan = 0; plan < CUANTOS(planes); plan++) for (fiesta = 0; fiesta < 2; fiesta++) for (int cuna = 0; cuna < 2; cuna++) {{
    int ella = opcion == 0 ? quien >= 2 : opcion == 1, nace = -1, espera = -1, fiebre = 0, conBebe = -1, avisos = 0, iguales = 0, delJuego = 0;
    const TextoPret* vistas[80]; int nv = 0; const TextoPret* antes = NULL;
    casos++; memset(vida, 0, sizeof vida); memset(habla, 0, sizeof habla); memset(npcAffection, 255, sizeof npcAffection);
    gWife = HARRIS + k; vida[MARRIED] = 1; vida[CLIFF_HOUSE_VISIT_CUTSCENE] = 1; vida[KENT_HOUSE_VISIT_CUTSCENE] = 1; vida[HAVE_BABY_BED] = cuna;
    gBabyAge = gWifeConceptionCounter = gWifePregnancyCounter = 0; gSeason = SPRING; gDayOfMonth = 1; gWeather = SUNNY; empezado = 0; nacido = adoptando = partoDelJuego = 0;
    granjera_es_chica = quien >= 2; comen = riegan = 0;
    for (dia = 1; dia <= 330; dia++) {{
      memset(diario, 0, sizeof diario); diario[FESTIVAL_DAY_CUTSCENE_GUARD] = fiesta && dia == 90; gHour = 6; gDayOfMonth = dia % 30 + 1; int habia = vida[HAVE_BABY];
      pret_familia_antes(); updateFamilyStates(); pret_familia_despues();
      EXIGE(gWife == HARRIS + k); EXIGE(nacido == 0); EXIGE(vida[HAVE_BABY_BED] == (cuna || nace > 0));
      if (vida[WIFE_PREGNANT] && espera < 0) espera = dia;
      if (vida[HAVE_BABY] && !habia) {{ EXIGE(nace == dia - 1); conBebe = dia; nacen++; }}
      EXIGE(!vida[WIFE_PREGNANT] || gWifePregnancyCounter == (dia - espera < 60 ? dia - espera : 60));
      if (quien == 3) granjera_palette_sprite = 0;
      EXIGE(embarazada() == ella && adoptan() == !ella);
      // Le hablas una vez, por la mañana; una de cada tres su frase del juego vale también de casado.
      gHour = 10; {{
        int esperaba = vida[WIFE_PREGNANT];
        if (esperaba && ella && gWifePregnancyCounter == 9) {{ EXIGE(!habla[AVISADO]); avisos++; habla[AVISADO] = 1; }} // la partera, esa mañana (prueba_casados.py)
        int avisado = habla[AVISADO]; u16 mensaje = dia % 3 ? vale_casado[k][0] : 999;
        const TextoPret* t = frase_de_casado(k, mensaje);
        EXIGE(t != NULL || dia % 3);
        for (int i = 0; i < cuantas_hijos_espera[k]; i++) EXIGE(t != &txt_hijos_espera[k][i] || (esperaba && avisado && ella)); // antes no lo sabe
        delJuego += t == NULL;
        if (t != NULL) {{ visto(t, vistas, &nv); iguales = t == antes ? iguales + 1 : 0; EXIGE(iguales < 2); antes = t; }}
      }}
      // Las veces que entras en casa.
      for (int i = 0; planes[plan].h[i] >= 0 && nace != dia; i++) {{
        int h = planes[plan].h[i], toca = vida[WIFE_PREGNANT] && gWifePregnancyCounter == 60, tarde = h < 6 || h > 14, e = entra(h);
        EXIGE(gWife == HARRIS + k); EXIGE(!eligiendoCasa && !esperaGuardada);
        if (!toca) {{ EXIGE(e == 0 && !diario[BIRTH_EVENT_DAILY]); continue; }}
        EXIGE(gWifePregnancyCounter == 60);
        // Para el chico, de día, un día normal; para ella, si es fiesta.
        if (ella ? fiesta && dia == 90 : !tarde) {{ EXIGE(e == 0 && !diario[BIRTH_EVENT_DAILY]); continue; }}
        EXIGE(comen == ella && riegan == ella && gWeather == SUNNY);
        EXIGE(e == CUTSCENE_HOUSE_POPURI_BIRTH && diario[BIRTH_EVENT_DAILY] && gCutsceneFlags & CUTSCENE_SUPPRESS_NPC_SETUP);
        EXIGE(trozo_puesto(ella));
        {{ int a = ella ? 2 : 0; EXIGE(salta(banco_hijos_entradas[2].sitio) == banco_hijos_entradas[a].sitio + banco_hijos_entradas[a].valor); }}
        EXIGE(DICE(178) == &txt_hijo_nombre[k]); EXIGE(DICE(312) == NULL);
        if (ella) {{ EXIGE(DICE(251) == &txt_hijo_dia[k]); EXIGE(DICE(164) == txt_hijo_partera); }}
        else {{ EXIGE(DICE(567) == &txt_hijo_diosa[0] && DICE(177) == &txt_hijo_diosa[1] && DICE(254) == &txt_hijo_diosa[2]); EXIGE(DICE(164) == &txt_hijo_adopta[k]); vida[HAVE_BABY_BED] = 1; }}
        // Llega el bebé: la escena acaba, sale la pantalla del nombre y de ella se vuelve con loadCutscene.
        gHour = h < 6 ? 23 : tarde ? h : 15;
        gCutsceneFlags = 0; loadCutscene(FALSE); nace = dia;
        EXIGE(ultima == CUTSCENE_HOUSE_POPURI_AFTER_BABY_NAMING && nacido == 1); EXIGE(trozo_puesto(ella));
        {{ int a = ella ? 3 : 1; EXIGE(salta(banco_hijos_entradas[3].sitio) == banco_hijos_entradas[a].sitio + banco_hijos_entradas[a].valor); }}
        EXIGE(texto_de_hijos(HOUSE_CUTSCENES_TEXT_INDEX, 312) == &txt_hijo_noche[k]); EXIGE(texto_de_hijos(HOUSE_CUTSCENES_TEXT_INDEX, 251) == NULL);
      }}
      gCutsceneFlags = 0; EXIGE(texto_de_hijos(HOUSE_CUTSCENES_TEXT_INDEX, 312) == NULL);
      if (vida[HAVE_BABY]) {{ gHour = 21; EXIGE(frase_de_hijos(k) == &txt_hijo_duerme[k]); }}
      for (int i = 0; i < 24; i++) {{ // el niño llama «Pa pa» a su marido; a quien juega, lo que diga el juego
        const TextoPret* t = texto_de_hijos(BABY_TEXT_INDEX, i);
        EXIGE(i == 15 || i == 17 ? t && t->largo == 0 && t->banco == BABY_TEXT_INDEX && t->mensaje == 14 : t == NULL);
      }}
      // Por la noche, los sueños.
      int n = cargadas; pret_suenos_antes(); int pone = setDreamCutscenes(); pret_suenos_despues();
      EXIGE(gWife == HARRIS + k && maridoFiebre == 0 && pone == (cargadas != n));
      if (pone) {{
        fiebre++; fiebres++; EXIGE(ultima == CUTSCENE_HOUSE_ELLI_BABY_FEVER && gBabyAge > 29 && gBabyAge < 120);
        EXIGE((BANCO[cambios_casa[0].sitio] << 8 | BANCO[cambios_casa[0].sitio + 1]) == ENTITY_ASSET_HARRIS + k);
        gCutsceneIndex = ultima; EXIGE(texto_de_hijos(HOUSE_CUTSCENES_TEXT_INDEX, 351) == &txt_hijo_fiebre[k]);
      }}
    }}
    // Nace el primer día que se puede, o nunca si no se vuelve a casa a tiempo.
    int puede = ella ? cuna : planes[plan].tarde, cuando = 90 + (ella && fiesta);
    EXIGE(espera == (ella && !cuna ? -1 : 30)); EXIGE(habla[ADOPTADO] == (puede && !ella)); EXIGE(nace == (puede ? cuando : -1)); EXIGE(conBebe == (puede ? cuando + 1 : -1)); EXIGE(fiebre <= 1); EXIGE(avisos == (ella && cuna));
    EXIGE(comen == (ella && cuna) && riegan == (ella && cuna)); // ese día, y ninguno más
    EXIGE(delJuego > 80 && delJuego < 160); // las que valen, una vez sí y otra no
    // Hablándole una vez al día salen todas.
    for (int i = 0; i < cuantas_casado[k]; i++) EXIGE(visto(&txt_casado[k][i], vistas, &nv));
    for (int i = 0; i < cuantas_hijos_espera[k]; i++) EXIGE(visto(&txt_hijos_espera[k][i], vistas, &nv) == (ella && cuna));
    if (puede) {{
      for (int i = 0; i < cuantas_hijos_chico[k]; i++) EXIGE(visto(&txt_hijos_chico[k][i], vistas, &nv));
      for (int i = 0; i < cuantas_hijos_gatea[k]; i++) EXIGE(visto(&txt_hijos_gatea[k][i], vistas, &nv));
      for (int i = 0; i < cuantas_hijos_anda[k]; i++) EXIGE(visto(&txt_hijos_anda[k][i], vistas, &nv));
    }}
  }}
  // Las cinco chicas.
  for (int k = 0; k < 5; k++) for (quien = 0; quien < 4; quien++) for (opcion = 0; opcion < 3; opcion++) for (plan = 0; plan < CUANTOS(planes); plan++) for (int cuna = 0; cuna < 2; cuna++) {{
    int adopta = quien >= 2 && opcion != 1, nace = -1, espera = -1, conBebe = -1, nac = CUTSCENE_HOUSE_MARIA_BIRTH + 7 * k; fiesta = 0;
    casos++; memset(vida, 0, sizeof vida); memset(habla, 0, sizeof habla); memset(npcAffection, 255, sizeof npcAffection);
    gWife = k; vida[MARRIED] = 1; vida[CLIFF_HOUSE_VISIT_CUTSCENE] = 1; vida[KENT_HOUSE_VISIT_CUTSCENE] = 1; vida[HAVE_BABY_BED] = cuna;
    gBabyAge = gWifeConceptionCounter = gWifePregnancyCounter = 0; gSeason = SPRING; gDayOfMonth = 1; gWeather = SUNNY; empezado = 0; nacido = adoptando = partoDelJuego = 0;
    granjera_es_chica = quien >= 2; comen = riegan = 0;
    for (dia = 1; dia <= 200; dia++) {{
      memset(diario, 0, sizeof diario); gHour = 6; gDayOfMonth = dia % 30 + 1; int habia = vida[HAVE_BABY];
      if (quien == 3) granjera_palette_sprite = 0;
      pret_familia_antes(); updateFamilyStates(); pret_familia_despues();
      EXIGE(gWife == k && !nacido && !adoptando && !partoDelJuego); EXIGE(vida[HAVE_BABY_BED] == (cuna || nace > 0));
      if (vida[WIFE_PREGNANT] && espera < 0) espera = dia;
      if (vida[HAVE_BABY] && !habia) {{ conBebe = dia; nacen++; }}
      EXIGE(!vida[WIFE_PREGNANT] || gWifePregnancyCounter == (dia - espera < 60 ? dia - espera : 60));
      EXIGE(adoptan() == adopta && !embarazada());
      if (vida[WIFE_PREGNANT]) EXIGE(habla[WIFE_PREGNANT_MARIA_DIALOGUE + k] == !adopta); // de esto depende todo lo que se dice del embarazo
      {{ int c = gWifePregnancyCounter; pret_pueblo_antes(); EXIGE((gWifePregnancyCounter == 9) == (c == 9 && !adopta)); pret_pueblo_despues(); EXIGE(gWifePregnancyCounter == c); }}
      for (int i = 0; planes[plan].h[i] >= 0 && nace != dia; i++) {{
        int h = planes[plan].h[i], toca = vida[WIFE_PREGNANT] && gWifePregnancyCounter == 60, tarde = h < 6 || h > 14, e = entra(h);
        EXIGE(gWife == k && !eligiendoCasa && !esperaGuardada && comen == 0 && riegan == 0);
        if (!toca || (adopta && !tarde)) {{ EXIGE(e == 0 && !diario[BIRTH_EVENT_DAILY]); continue; }}
        EXIGE(gWifePregnancyCounter == 60 && diario[BIRTH_EVENT_DAILY] && gCutsceneFlags & CUTSCENE_SUPPRESS_NPC_SETUP);
        nace = dia;
        if (adopta) {{
          EXIGE(e == CUTSCENE_HOUSE_POPURI_BIRTH && trozo_puesto(0)); EXIGE(salta(banco_hijos_entradas[2].sitio) == banco_hijos_entradas[0].sitio + banco_hijos_entradas[0].valor);
          EXIGE(DICE(567) == &txt_hijo_diosa[0] && DICE(177) == &txt_hijo_diosa[1] && DICE(254) == &txt_hijo_diosa[2]); EXIGE(DICE(164) == &txt_hijo_adopta[5 + k] && DICE(178) == &txt_hijo_ellas_nombre[k]);
          vida[HAVE_BABY_BED] = 1;
        }} else {{ EXIGE(e == nac); EXIGE(!memcmp(BANCO, casa, sizeof casa) && BANCO[sizeof casa] == 0xEE); for (int n = 0; n < 600; n++) EXIGE(!texto_de_adopcion(HOUSE_CUTSCENES_TEXT_INDEX, n)); }}
        gHour = h < 6 ? 23 : h; gCutsceneFlags = 0; gCutsceneIndex = nac + 1; loadCutscene(FALSE); // la pantalla del nombre
        if (adopta) {{ EXIGE(ultima == CUTSCENE_HOUSE_POPURI_AFTER_BABY_NAMING && nacido && trozo_puesto(0)); EXIGE(salta(banco_hijos_entradas[3].sitio) == banco_hijos_entradas[1].sitio + banco_hijos_entradas[1].valor); EXIGE(DICE(312) == &txt_hijo_ellas_noche[k]); }}
        else {{ EXIGE(ultima == nac + 1 && !nacido && !memcmp(BANCO, casa, sizeof casa)); EXIGE(!texto_de_adopcion(HOUSE_CUTSCENES_TEXT_INDEX, 312)); }}
      }}
      gCutsceneFlags = 0;
      for (int i = 0; i < CUANTOS(cual_hijo_adoptado); i++) EXIGE(texto_de_adopcion(cual_hijo_adoptado[i][0], cual_hijo_adoptado[i][1]) == (habla[ADOPTADO] ? &txt_hijo_adoptado[i] : NULL));
    }}
    int puede = adopta ? planes[plan].tarde : cuna;
    EXIGE(espera == (adopta || cuna ? 30 : -1)); EXIGE(nace == (puede ? 90 : -1)); EXIGE(conBebe == (puede ? 91 : -1)); EXIGE(habla[ADOPTADO] == (adopta && puede));
  }}
  gSeason = WINTER; gWeather = SNOW; comen = riegan = 0; cuidar_la_granja(); EXIGE(comen == 1 && riegan == 0 && gWeather == SNOW); // en invierno no se riega
  printf("%ld partidas de 330 días: %d nacimientos, %d noches de fiebre, %u mal\\n", casos, nacen, fiebres, falla);
  return falla != 0;
}}
'''
t = tempfile.mkdtemp(); open(t + "/p.c", "w").write(c)
r = subprocess.run(["gcc", "-w", "-std=gnu23", "-O1", "-fsigned-char", "-I", "mod/src", "-o", t + "/p", t + "/p.c"], capture_output=True, text=True)
if r.returncode: sys.exit(r.stderr[:4000])
sys.exit(subprocess.run([t + "/p"]).returncode)
