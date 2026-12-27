"""Prueba en el PC de dónde están el marido y el bebé a cada hora.

Compila las funciones set<Rival>Location y setBabyLocation de la decomp
(src/game/npc.c) junto a en_casa() y colocar_bebe() del mod y recorre todas las
combinaciones de rival, día, hora, estación, tiempo, sitio al azar, festival y
cocina, sin bebé, con uno de 10, 60 y 130 días, con el bebé en tus brazos y el
día en que nace. Falla si alguna vez él no está en ningún mapa, si en casa lleva
la animación de otro sitio, si le queda apuntado que habla desde la taberna o si
el bebé no está donde estaría con una esposa: de noche en la cuna; de día en la
cuna si él está en casa, en sus brazos si no, y desde el mes, a su lado.

Uso (desde la raíz del repositorio): python3 herramientas/prueba_horarios.py <decomp>
"""
import re, subprocess, sys, tempfile, os
D = sys.argv[1]
npc = open(D + "/src/game/npc.c", encoding="utf-8").read()
mod = open("mod/src/pretendientes.c", encoding="utf-8").read()
def defs(f):
    return "\n".join(l for l in open(D + "/src/" + f, encoding="utf-8", errors="replace").read().split("\n")
                     if re.match(r"#define\s+\w+\s+(\(?-?[\w ()<|&+*-]+\)?|\(.*\))\s*(//.*|/\*.*)?$", l))
def funcion(txt, cab):
    i = txt.index(cab); return txt[i:txt.index("\n}", i) + 2]
fs = "\n".join(funcion(npc, f"void set{r}Location(void) {{") for r in ("Harris", "Gray", "Jeff", "Cliff", "Kai", "Baby"))
objetos = "\n".join(l for l in open(D + "/src/game/items.h").read().split("\n") if re.match(r"#define (BABY|LIBRARY_BOOK)_HELD_ITEM ", l))
cargar = "\n".join(l for l in mod.split("\n") if re.match(r"#define ANIM_CARGA(_ANDA)? ", l))
m0 = mod.index("#define CAMA_X"); m1 = mod.index('RECOMP_HOOK_RETURN("setHarrisLocation")')
extra = "\n".join(l for l in open(D + "/src/game/time.h").read().split("\n") if l.startswith("#define"))
c = f'''#include <stdio.h>
#include <string.h>
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32; typedef signed char s8; typedef short s16; typedef int s32; typedef float f32;
typedef struct {{ f32 x, y, z; }} Vec3f;
#define TRUE 1
#define FALSE 0
{defs("system/graphic.h")}
{defs("game/gameStatus.h")}
{defs("assetIndices/maps.h")}
{defs("game/npc.h")}
{defs("data/animation/entityAnimationScripts/animationLabels/cliff.h")}
{extra}
{defs("game/weather.h") if os.path.exists(D + "/src/game/weather.h") else ""}
{re.search(r"typedef struct {.*?}} npcInfo;".replace("}}", "}"), open(D + "/src/game/npc.h").read(), re.S).group(0)}
{objetos}
{cargar}
npcInfo npcs[60]; u8 gHour, gDayOfWeek, gSeason, gWeather, gDayOfMonth, gWife, gBabyAge;
struct {{ u8 heldItem; }} gPlayer;
static u8 vida[256], diario[256]; static u8 habla[600];
int checkLifeEventBit(int b) {{ return vida[b]; }}
int checkDailyEventBit(int b) {{ return diario[b]; }}
void setDailyEventBit(int b) {{ diario[b] = 1; }}
void clearDailyEventBit(int b) {{ diario[b] = 0; }}
void setSpecialDialogueBit(int b) {{ habla[b] = 1; }}
void clearSpecialDialogueBit(u16 b) {{ habla[b] = 0; }}
static int casado_con_rival(void) {{ return gWife >= HARRIS && gWife < HARRIS + 5 && vida[MARRIED]; }}
static int prometido_con_rival(void) {{ return gWife >= HARRIS && gWife < HARRIS + 5 && vida[ENGAGED]; }}
#define RIVAL_0 HARRIS
{funcion(npc, "inline u8 getBabyCarryingState(void) {").replace("inline", "static")}
{fs}
{mod[m0:m1]}
{funcion(mod, "static void colocar_bebe(void) {")}
enum {{ SIN_BEBE, DE_10, DE_60, DE_130, EN_TUS_BRAZOS, NACE_HOY, CASOS }};
// ¿Está el bebé donde estaría con una esposa?
static int bebe_mal(npcInfo* p, int caso, int h) {{
  npcInfo* b = &npcs[BABY];
  int esta = (b->flags & NPC_ACTIVE) != 0, brazos = (b->flags & NPC_ATTACHED) != 0;
  int lleva = p->idleAnimation == ANIM_CARGA && p->movingAnimation == ANIM_CARGA_ANDA && p->animationMode <= NPC_ANIMATION_WANDER && p->defaultAnimationMode == p->animationMode;
  int cuna = esta && !brazos && b->levelIndex == HOUSE && b->startingCoordinates.z == -64.0f && b->startingCoordinates.x <= -192.0f && diario[PICKED_UP_BABY] == (caso == DE_10);
  int dia = h > 5 && h < 20;
  if (p->idleAnimation == ANIM_CARGA && !brazos) return 1;
  if (caso == SIN_BEBE || caso == EN_TUS_BRAZOS || caso == NACE_HOY) return esta || brazos;
  if (!dia) return !cuna || b->animationMode != (caso == DE_10 ? NPC_ANIMATION_LOCATION_SPECIAL : NPC_ANIMATION_BABY_CRIB);
  if (caso == DE_10) return p->levelIndex == HOUSE ? !cuna || b->animationMode != NPC_ANIMATION_WANDER : !esta || !brazos || !lleva || b->levelIndex != p->levelIndex;
  return !esta || brazos || b->levelIndex != p->levelIndex || b->startingCoordinates.x != p->startingCoordinates.x || b->startingCoordinates.z != p->startingCoordinates.z || b->animationMode != (caso == DE_60 ? NPC_ANIMATION_CUSTOM : NPC_ANIMATION_BABY_HOUSE);
}}
int main(void) {{
  void (*pon[5])(void) = {{ setHarrisLocation, setGrayLocation, setJeffLocation, setCliffLocation, setKaiLocation }};
  const char* nom[5] = {{ "Harris", "Gray", "Jeff", "Cliff", "Kai" }};
  long n = 0, mal = 0, sin_mod[5] = {{0}}, casa[5] = {{0}}, trabajo[5] = {{0}}, enBrazos[5] = {{0}};
  for (int k = 0; k < 5; k++) for (int f = 0; f < 2; f++) for (int coc = 0; coc < 2; coc++)
  for (int e = 1; e <= 4; e++) for (int w = 1; w <= 4; w++) for (int d = 0; d < 7; d++)
  for (int h = 0; h < 24; h++) for (int l = 0; l < 4; l++) for (int previo = 0; previo < 5; previo++)
  for (int caso = 0; caso < CASOS; caso++) {{
    u8 r = HARRIS + k; npcInfo* p = &npcs[r];
    memset(npcs, 0, sizeof npcs); memset(vida, 0, sizeof vida); memset(diario, 0, sizeof diario); memset(habla, 0, sizeof habla);
    gHour = h; gDayOfWeek = d; gSeason = e; gWeather = w; gDayOfMonth = 12; gWife = r;
    vida[MARRIED] = 1; vida[CLIFF_ARRIVED] = 1; vida[HAVE_KITCHEN] = coc; diario[FESTIVAL] = f;
    p->location = l; p->defaultAnimationMode = previo;
    vida[HAVE_BABY] = caso == DE_10 || caso == DE_60 || caso == DE_130 || caso == EN_TUS_BRAZOS;
    gBabyAge = caso == DE_60 ? 60 : caso == DE_130 ? 130 : 10; gPlayer.heldItem = caso == EN_TUS_BRAZOS ? BABY_HELD_ITEM : 0;
    diario[BIRTH_EVENT_DAILY] = caso == NACE_HOY;
    setBabyLocation(); // el juego lo coloca antes que a él
    if (!f) {{ pon[k](); if (!(p->flags & NPC_ACTIVE)) sin_mod[k]++; }}
    en_casa(r); colocar_bebe(); n++;
    if (caso == NACE_HOY) {{ // lo pone la escena
      if (((p->flags & NPC_ACTIVE) || bebe_mal(p, caso, h)) && mal++ < 10) printf("MAL %s el día del bebé h%d\\n", nom[k], h);
      continue;
    }}
    int bebeMal = bebe_mal(p, caso, h);
    if (npcs[BABY].flags & NPC_ATTACHED) {{ enBrazos[k]++; p->idleAnimation = 0; p->movingAnimation = 8; }}
    int en = p->levelIndex == HOUSE || p->levelIndex == KITCHEN;
    en ? casa[k]++ : trabajo[k]++;
    int malo = bebeMal || !(p->flags & NPC_ACTIVE) || ((h < 9 || h > 17 || f) && !en) || (p->levelIndex == KITCHEN && !coc)
      || (en && (p->animationMode != p->defaultAnimationMode || ((h >= 22 || h < 6) ? p->animationMode != NPC_ANIMATION_SLEEPING || p->startingCoordinates.x != -192.0f || p->startingCoordinates.z != -160.0f : p->animationMode > NPC_ANIMATION_WANDER) || p->idleAnimation || p->movingAnimation != 8))
      || (en && (habla[HARRIS_AT_TAVERN_DIALOGUE] || habla[GRAY_AT_TAVERN_DIALOGUE] || habla[JEFF_AT_TAVERN_DIALOGUE] || habla[CLIFF_AT_TAVERN_DIALOGUE] || habla[KAI_AT_TAVERN_DIALOGUE]));
    if (malo && mal++ < 10) printf("MAL %s fest%d h%d dia%d est%d t%d l%d mapa%d modo%d caso%d bebe%d\\n", nom[k], f, h, d, e, w, l, p->levelIndex, p->animationMode, caso, bebeMal);
  }}
  for (int k = 0; k < 5; k++) printf("%-7s en casa %ld, trabajando %ld (el juego solo lo dejaba sin sitio en %ld), con el bebé en brazos %ld\\n", nom[k], casa[k], trabajo[k], sin_mod[k], enBrazos[k]);
  printf("%ld casos, %ld mal\\n", n, mal); return mal != 0;
}}
'''
t = tempfile.mkdtemp(); open(t + "/p.c", "w").write(c)
r = subprocess.run(["gcc", "-w", "-O2", "-fsigned-char", "-o", t + "/p", t + "/p.c"], capture_output=True, text=True)
if r.returncode: sys.exit(r.stderr[:3000])
sys.exit(subprocess.run([t + "/p"]).returncode)
