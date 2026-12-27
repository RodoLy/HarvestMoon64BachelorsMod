// Ejecuta el código del juego (MIPS, de la ROM) y el del mod sin abrir el juego.
//
// Es un intérprete del procesador de la N64 con lo justo: enteros, coma flotante
// y saltos con su hueco. Lo que toca al hardware (sonido, vídeo, mando, lectura de
// la ROM y del guardado) no se ejecuta: se imita en imita(). Los enganches del mod
// (RECOMP_HOOK, RECOMP_HOOK_RETURN y RECOMP_PATCH) van como en el juego: al entrar
// en la función, al volver de ella y en su lugar.
//
// Lo maneja herramientas/ejecutor.py. Se compila solo:
//   gcc -O3 -shared -fPIC -o ejecutor.so ejecutor.c -lm
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;

#define TAM_RAM 0x2000000u // 8 MB del juego y, en 0x81000000, el mod
#define TAM_SRAM 0x8000u
#define FIN 0xFFFFF000u    // vuelta de una llamada desde fuera (una por nivel)
#define VUELTA 0xFFFFE000u // vuelta de una función con enganche de salida

enum { NADA, CERO, LEE_ROM, LEE_SRAM, PON_SRAM, MANDO_INI, MANDO, OPCION, CANCION, EFECTO, SUENA, PARA, PARA_TODO, TIEMPO, FISICA, UNO, PRIMERO, ELIGE_CANCION };

typedef struct {
    int imita, traza;
    int entrada[4], nEntrada, salida[4], nSalida;
    u32 parche;
} Marca;

typedef struct {
    u64 r[32], hi, lo;
    u32 f[32], fcr, pc, npc;
} Cpu;

static u8 ram[TAM_RAM] __attribute__((aligned(65536)));
static u8* rom;
static u32 tamRom;
static u8 sram[TAM_SRAM];
static u16* marca; // por palabra de los primeros 8 MB
static Marca marcas[4096];
static int nMarcas = 1;
static Cpu c;
static struct { u32 ra; int marca; } pila[256];
static int nPila, nivel;
static char fallo[512];
static u64 restan;
static u32 donde; // instrucción en curso
static u16 botones;
static s8 palancaX, palancaY;
static u32 reloj;
static struct { char nombre[32]; u32 valor; } opciones[16];
static int nOpciones;
static int vida[0x4000], nVida = 1; // sonidos: -1 suena sin fin, si no, fotogramas que le quedan
static u32 trazas[65536][6];
static u32 nTrazas;

static u32 b32(u32 x) { return __builtin_bswap32(x); }

static void error(const char* que, u32 a) {
    if (!fallo[0]) {
        snprintf(fallo, sizeof(fallo), "%s %08X en %08X (ra %08X)", que, a, donde, (u32)c.r[31]);
    }
}

static __attribute__((noinline, cold)) u8* mala(u32 a) {
    static u8 basura[16];
    error("dirección", a);
    return basura;
}

// De la CPU (0x80000000, 0xA0000000), dentro de la memoria y alineada a n (1, 2, 4 u 8).
#define VALE(a, n) (((a) & (0x9FFFFFFFu & ~(TAM_RAM - 1) | ((n) - 1))) == 0x80000000u)

static inline u8* mem(u32 a, u32 n) {
    return __builtin_expect(VALE(a, n), 1) ? ram + (a & (TAM_RAM - 1)) : mala(a);
}

static u32 l32(u32 a) { return b32(*(u32*)mem(a, 4)); }
static u16 l16(u32 a) { return __builtin_bswap16(*(u16*)mem(a, 2)); }
static u64 l64(u32 a) { return (u64)l32(a) << 32 | l32(a + 4); }
static void p32(u32 a, u32 v) { *(u32*)mem(a, 4) = b32(v); }
static void p16(u32 a, u16 v) { *(u16*)mem(a, 2) = __builtin_bswap16(v); }
static void p64(u32 a, u64 v) { p32(a, v >> 32); p32(a + 4, (u32)v); }

static struct { u32 rom; int dura; } canciones[256];
static int nCanciones;
static u32 elegida[4]; // la canción de cada reproductor (dirección en la ROM)

static int suena(u32 h) { return h < 0x4000 ? vida[h] != 0 : 0; }

// Lo que le queda al sonido que más dura de los que acaban solos.
int queda_sonido(void) {
    int i;
    int n = 0;

    for (i = 1; i <= nVida; i++) {
        n = vida[i] > n ? vida[i] : n;
    }
    return n;
}

static u32 nuevo_sonido(int cuanto) {
    nVida = nVida % 0x3FFE + 1;
    vida[nVida] = cuanto;
    return nVida;
}

static void imita(int que) {
    u32 a = (u32)c.r[4], b = (u32)c.r[5], n = (u32)c.r[6], v = 0;
    int i;

    switch (que) {
        case LEE_ROM:
            if (a + n > tamRom || (b & 0x1FFFFFFF) + n > TAM_RAM) {
                error("lectura de la ROM", a);
            } else {
                memcpy(ram + (b & 0x1FFFFFFF), rom + a, n);
            }
            break;
        case LEE_SRAM:
        case PON_SRAM:
            a &= 0xFFFFFF;
            if (a + n > TAM_SRAM) {
                error("guardado", a);
            } else if (que == LEE_SRAM) {
                memcpy(mem(b, 1), sram + a, n);
            } else {
                memcpy(sram + a, mem(b, 1), n);
            }
            break;
        case MANDO_INI:
        case UNO:
            v = 1;
            break;
        case MANDO:
            for (i = 0; i < 4; i++) {
                p16(a + i * 8, i ? 0 : botones);
                *mem(a + i * 8 + 2, 1) = i ? 0 : palancaX;
                *mem(a + i * 8 + 3, 1) = i ? 0 : palancaY;
                *mem(a + i * 8 + 4, 1) = i ? 8 : 0;
            }
            break;
        case OPCION:
            for (i = 0; i < nOpciones; i++) {
                if (!strcmp(opciones[i].nombre, (char*)mem(a, 1))) {
                    v = opciones[i].valor;
                    break;
                }
            }
            if (i == nOpciones) {
                error("opción del mod sin valor", a);
            }
            break;
        case ELIGE_CANCION:
            elegida[a & 3] = b;
            break;
        case CANCION:
            for (i = 0; i < nCanciones && canciones[i].rom != elegida[a & 3]; i++) {}
            if (i == nCanciones) {
                error("canción desconocida", elegida[a & 3]);
            }
            v = nuevo_sonido(canciones[i].dura);
            break;
        case EFECTO:
            v = nuevo_sonido(20);
            break;
        case SUENA:
            v = suena(a);
            break;
        case PARA:
            if (suena(a)) {
                vida[a] = b + 1;
            }
            break;
        case PARA_TODO:
            for (i = 0; i < 0x4000; i++) {
                if (vida[i] && !(vida[i] > 0 && vida[i] < (int)n)) {
                    vida[i] = b + 1;
                }
            }
            break;
        case TIEMPO:
            reloj += 1000;
            v = reloj;
            break;
        case FISICA:
            v = a & 0x1FFFFFFF;
            break;
        case PRIMERO:
            v = a;
            break;
    }
    c.r[2] = (s64)(s32)v;
    c.r[3] = 0;
}

static int corre(u32 hasta);

// Una función del mod, con los registros de quien la llama y sin cambiárselos.
static void anidada(u32 func) {
    Cpu copia = c;
    u32 hasta = FIN + 8 * ++nivel;

    c.r[31] = (s64)(s32)hasta;
    c.pc = func;
    c.npc = func + 4;
    corre(hasta);
    nivel--;
    c = copia;
}

static double dd(int n) {
    u64 x = (u64)c.f[n | 1] << 32 | c.f[n & ~1];
    double d;
    memcpy(&d, &x, 8);
    return d;
}

static void pd(int n, double d) {
    u64 x;
    memcpy(&x, &d, 8);
    c.f[n | 1] = x >> 32;
    c.f[n & ~1] = (u32)x;
}

static float ff(int n) { float x; memcpy(&x, &c.f[n], 4); return x; }
static void pf(int n, float x) { memcpy(&c.f[n], &x, 4); }
static u64 ll(int n) { return (u64)c.f[n | 1] << 32 | c.f[n & ~1]; }
static void pl(int n, u64 x) { c.f[n | 1] = x >> 32; c.f[n & ~1] = (u32)x; }

static double redondea(double x, int modo) {
    switch (modo) {
        case 0: return nearbyint(x);
        case 1: return trunc(x);
        case 2: return ceil(x);
    }
    return floor(x);
}

static s32 a32(double x) {
    if (isnan(x) || x >= 2147483648.0 || x < -2147483648.0) {
        return 0x7FFFFFFF;
    }
    return (s32)x;
}

static void flotante(u32 i) {
    int fmt = i >> 21 & 31, ft = i >> 16 & 31, fs = i >> 11 & 31, fd = i >> 6 & 31, op = i & 63;
    int doble = fmt == 17;
    double x, y;

    if (fmt == 20 || fmt == 21) { // de entero a flotante
        double v = fmt == 20 ? (double)(s32)c.f[fs] : (double)(s64)ll(fs);
        if (op == 32) {
            pf(fd, fmt == 20 ? (float)(s32)c.f[fs] : (float)(s64)ll(fs));
        } else if (op == 33) {
            pd(fd, v);
        } else {
            error("flotante", i);
        }
        return;
    }
    if (fmt != 16 && fmt != 17) {
        error("flotante", i);
        return;
    }
    x = doble ? dd(fs) : ff(fs);
    if (op >= 48) {
        int menos, igual, raro;
        y = doble ? dd(ft) : ff(ft);
        raro = isnan(x) || isnan(y);
        menos = !raro && x < y;
        igual = !raro && x == y;
        if ((op & 4 && menos) || (op & 2 && igual) || (op & 1 && raro)) {
            c.fcr |= 1 << 23;
        } else {
            c.fcr &= ~(1 << 23);
        }
        return;
    }
#define RES(D, F) if (doble) pd(fd, D); else pf(fd, F); return
    switch (op) {
        case 0: RES(dd(fs) + dd(ft), ff(fs) + ff(ft));
        case 1: RES(dd(fs) - dd(ft), ff(fs) - ff(ft));
        case 2: RES(dd(fs) * dd(ft), ff(fs) * ff(ft));
        case 3: RES(dd(fs) / dd(ft), ff(fs) / ff(ft));
        case 4: RES(sqrt(dd(fs)), sqrtf(ff(fs)));
        case 5: RES(fabs(dd(fs)), fabsf(ff(fs)));
        case 6: RES(dd(fs), ff(fs));
        case 7: RES(-dd(fs), -ff(fs));
        case 8: case 9: case 10: case 11: pl(fd, (u64)(s64)redondea(x, op & 3)); return;
        case 12: case 13: case 14: case 15: c.f[fd] = a32(redondea(x, op & 3)); return;
        case 32: pf(fd, (float)x); return;
        case 33: pd(fd, x); return;
        case 36: c.f[fd] = a32(redondea(x, c.fcr & 3)); return;
        case 37: pl(fd, (u64)(s64)redondea(x, c.fcr & 3)); return;
    }
    error("flotante", i);
}

static int corre(u32 hasta) {
    u32 pc = c.pc, npc = c.npc;
    u32 sigue = ~pc; // la instrucción de detrás: si no toca esa, ha habido un salto
    u64* const r = c.r;

    for (;;) {
        u32 i, rs, rt, rd, a, aqui;
        s32 im;

        // Todo esto, solo tras un salto: a una función (y con ella sus enganches)
        // no se llega de otra manera, y sin saltos no hay bucles.
        if (pc != sigue) {
            u32 p = pc & 0x1FFFFFFF;

            if (pc == hasta) {
                break;
            }
            if (fallo[0]) {
                return 1;
            }
            donde = pc;
            if (!restan--) {
                restan = 0;
                error("bucle sin fin", pc);
                return 1;
            }
            if (pc == VUELTA) {
                Marca* m = &marcas[pila[--nPila].marca];
                int k;
                r[31] = (s64)(s32)pila[nPila].ra;
                for (k = 0; k < m->nSalida; k++) {
                    anidada(m->salida[k]);
                }
                pc = (u32)r[31];
                npc = pc + 4;
                sigue = ~pc;
                continue;
            }
            if (!VALE(pc, 4)) {
                error("salto a", pc);
                return 1;
            }
            if (p < 0x800000 && marca[p >> 2]) {
                Marca* m = &marcas[marca[p >> 2]];
                int k;
                if (m->traza) {
                    u32* t = trazas[nTrazas++ & 65535];
                    t[0] = pc; t[1] = r[4]; t[2] = r[5]; t[3] = r[6]; t[4] = r[7]; t[5] = r[31];
                }
                if (m->imita) {
                    imita(m->imita);
                    pc = (u32)r[31];
                    npc = pc + 4;
                    sigue = ~pc;
                    continue;
                }
                for (k = 0; k < m->nEntrada; k++) {
                    anidada(m->entrada[k]);
                }
                if (m->nSalida) {
                    if (nPila == 256) {
                        error("pila de enganches", pc);
                        return 1;
                    }
                    pila[nPila].ra = (u32)r[31];
                    pila[nPila++].marca = marca[p >> 2];
                    r[31] = (s64)(s32)VUELTA;
                }
                if (m->parche) {
                    pc = m->parche;
                    npc = pc + 4;
                    sigue = ~pc;
                    continue;
                }
            } else if (p >= 0x1000000 && l32(pc) == 0xFFFFFFFF) { // importación del mod: imita() con el número que sigue
                imita(l32(pc + 4));
                pc = (u32)r[31];
                npc = pc + 4;
                sigue = ~pc;
                continue;
            }
        }

        aqui = donde = pc;
        i = b32(*(u32*)(ram + (pc & (TAM_RAM - 1))));
        rs = i >> 21 & 31;
        rt = i >> 16 & 31;
        rd = i >> 11 & 31;
        im = (s16)i;
        sigue = pc + 4;
        pc = npc;
        npc += 4;
        a = (u32)r[rs] + im;
#define SALTA npc = aqui + 4 + (im << 2)
#define NO_HUECO pc = npc; npc += 4
#define S32(x) (s64)(s32)(x)
        switch (i >> 26) {
            case 0:
                switch (i & 63) {
                    case 0: r[rd] = S32((u32)r[rt] << (i >> 6 & 31)); break;
                    case 2: r[rd] = S32((u32)r[rt] >> (i >> 6 & 31)); break;
                    case 3: r[rd] = S32((s32)r[rt] >> (i >> 6 & 31)); break;
                    case 4: r[rd] = S32((u32)r[rt] << (r[rs] & 31)); break;
                    case 6: r[rd] = S32((u32)r[rt] >> (r[rs] & 31)); break;
                    case 7: r[rd] = S32((s32)r[rt] >> (r[rs] & 31)); break;
                    case 8: npc = (u32)r[rs]; break;
                    case 9: a = (u32)r[rs]; r[rd] = S32(aqui + 8); npc = a; break;
                    case 13: error("break", i); break;
                    case 15: break;
                    case 16: r[rd] = c.hi; break;
                    case 17: c.hi = r[rs]; break;
                    case 18: r[rd] = c.lo; break;
                    case 19: c.lo = r[rs]; break;
                    case 20: r[rd] = r[rt] << (r[rs] & 63); break;
                    case 22: r[rd] = r[rt] >> (r[rs] & 63); break;
                    case 23: r[rd] = (s64)r[rt] >> (r[rs] & 63); break;
                    case 24: { s64 v = (s64)(s32)r[rs] * (s32)r[rt]; c.lo = S32(v); c.hi = S32(v >> 32); break; }
                    case 25: { u64 v = (u64)(u32)r[rs] * (u32)r[rt]; c.lo = S32(v); c.hi = S32(v >> 32); break; }
                    case 26: {
                        s64 x = (s32)r[rs], y = (s32)r[rt];
                        c.lo = y ? S32(x / y) : (x < 0 ? 1 : -1);
                        c.hi = y ? S32(x % y) : x;
                        break;
                    }
                    case 27: {
                        u32 x = (u32)r[rs], y = (u32)r[rt];
                        c.lo = y ? S32(x / y) : (u64)-1;
                        c.hi = y ? S32(x % y) : S32(x);
                        break;
                    }
                    case 28: { __int128 v = (__int128)(s64)r[rs] * (s64)r[rt]; c.lo = (u64)v; c.hi = (u64)(v >> 64); break; }
                    case 29: { unsigned __int128 v = (unsigned __int128)r[rs] * r[rt]; c.lo = (u64)v; c.hi = (u64)(v >> 64); break; }
                    case 30:
                        if (r[rt]) { s64 x = r[rs], y = r[rt]; c.lo = y == -1 ? -(u64)x : (u64)(x / y); c.hi = y == -1 ? 0 : (u64)(x % y); }
                        break;
                    case 31: if (r[rt]) { u64 x = r[rs], y = r[rt]; c.lo = x / y; c.hi = x % y; } break;
                    case 32: case 33: r[rd] = S32((u32)r[rs] + (u32)r[rt]); break;
                    case 34: case 35: r[rd] = S32((u32)r[rs] - (u32)r[rt]); break;
                    case 36: r[rd] = r[rs] & r[rt]; break;
                    case 37: r[rd] = r[rs] | r[rt]; break;
                    case 38: r[rd] = r[rs] ^ r[rt]; break;
                    case 39: r[rd] = ~(r[rs] | r[rt]); break;
                    case 42: r[rd] = (s64)r[rs] < (s64)r[rt]; break;
                    case 43: r[rd] = r[rs] < r[rt]; break;
                    case 44: case 45: r[rd] = r[rs] + r[rt]; break;
                    case 46: case 47: r[rd] = r[rs] - r[rt]; break;
                    case 48: case 49: case 50: case 51: case 52: case 54: break; // trampas de comprobación
                    case 56: r[rd] = r[rt] << (i >> 6 & 31); break;
                    case 58: r[rd] = r[rt] >> (i >> 6 & 31); break;
                    case 59: r[rd] = (s64)r[rt] >> (i >> 6 & 31); break;
                    case 60: r[rd] = r[rt] << (32 + (i >> 6 & 31)); break;
                    case 62: r[rd] = r[rt] >> (32 + (i >> 6 & 31)); break;
                    case 63: r[rd] = (s64)r[rt] >> (32 + (i >> 6 & 31)); break;
                    default: error("instrucción", i);
                }
                break;
            case 1: {
                int si = rt & 1 ? (s64)r[rs] >= 0 : (s64)r[rs] < 0;
                if (rt & 16) {
                    r[31] = S32(aqui + 8);
                }
                if ((rt & ~19) != 0) {
                    error("instrucción", i);
                }
                if (si) { SALTA; } else if (rt & 2) { NO_HUECO; }
                break;
            }
            case 2: npc = (aqui & 0xF0000000) | (i & 0x3FFFFFF) << 2; break;
            case 3: r[31] = S32(aqui + 8); npc = (aqui & 0xF0000000) | (i & 0x3FFFFFF) << 2; break;
            case 4: if (r[rs] == r[rt]) { SALTA; } break;
            case 5: if (r[rs] != r[rt]) { SALTA; } break;
            case 6: if ((s64)r[rs] <= 0) { SALTA; } break;
            case 7: if ((s64)r[rs] > 0) { SALTA; } break;
            case 8: case 9: r[rt] = S32((u32)r[rs] + im); break;
            case 10: r[rt] = (s64)r[rs] < im; break;
            case 11: r[rt] = r[rs] < (u64)(s64)im; break;
            case 12: r[rt] = r[rs] & (u16)i; break;
            case 13: r[rt] = r[rs] | (u16)i; break;
            case 14: r[rt] = r[rs] ^ (u16)i; break;
            case 15: r[rt] = S32(i << 16); break;
            case 17:
                switch (rs) {
                    case 0: r[rt] = S32(c.f[rd]); break;
                    case 1: r[rt] = ll(rd); break;
                    case 2: r[rt] = rd == 31 ? S32(c.fcr) : 0; break;
                    case 4: c.f[rd] = (u32)r[rt]; break;
                    case 5: pl(rd, r[rt]); break;
                    case 6: if (rd == 31) c.fcr = (u32)r[rt]; break;
                    case 8: {
                        int si = (c.fcr >> 23 & 1) == (rt & 1);
                        if (si) { SALTA; } else if (rt & 2) { NO_HUECO; }
                        break;
                    }
                    default: flotante(i);
                }
                break;
            case 20: if (r[rs] == r[rt]) { SALTA; } else { NO_HUECO; } break;
            case 21: if (r[rs] != r[rt]) { SALTA; } else { NO_HUECO; } break;
            case 22: if ((s64)r[rs] <= 0) { SALTA; } else { NO_HUECO; } break;
            case 23: if ((s64)r[rs] > 0) { SALTA; } else { NO_HUECO; } break;
            case 24: case 25: r[rt] = r[rs] + (s64)im; break;
            case 26: { int k = a & 7; u64 v = l64(a & ~7u); r[rt] = k ? (v << 8 * k) | (r[rt] & ((1ull << 8 * k) - 1)) : v; break; }
            case 27: { int k = 7 - (a & 7); u64 v = l64(a & ~7u); r[rt] = k ? (v >> 8 * k) | (r[rt] & ~(~0ull >> 8 * k)) : v; break; }
            case 32: r[rt] = (s64)(s8)*mem(a, 1); break;
            case 33: r[rt] = (s64)(s16)l16(a); break;
            case 34: { int k = a & 3; u32 v = l32(a & ~3u); r[rt] = S32(k ? (v << 8 * k) | ((u32)r[rt] & ((1u << 8 * k) - 1)) : v); break; }
            case 35: r[rt] = S32(l32(a)); break;
            case 36: r[rt] = *mem(a, 1); break;
            case 37: r[rt] = l16(a); break;
            case 38: { int k = 3 - (a & 3); u32 v = l32(a & ~3u); r[rt] = S32(k ? (v >> 8 * k) | ((u32)r[rt] & ~(~0u >> 8 * k)) : v); break; }
            case 39: r[rt] = l32(a); break;
            case 40: *mem(a, 1) = (u8)r[rt]; break;
            case 41: p16(a, (u16)r[rt]); break;
            case 42: { int k = a & 3; u32 v = l32(a & ~3u); p32(a & ~3u, k ? ((u32)r[rt] >> 8 * k) | (v & ~(~0u >> 8 * k)) : (u32)r[rt]); break; }
            case 43: p32(a, (u32)r[rt]); break;
            case 44: { int k = a & 7; u64 v = l64(a & ~7u); p64(a & ~7u, k ? (r[rt] >> 8 * k) | (v & ~(~0ull >> 8 * k)) : r[rt]); break; }
            case 45: { int k = 7 - (a & 7); u64 v = l64(a & ~7u); p64(a & ~7u, k ? (r[rt] << 8 * k) | (v & ((1ull << 8 * k) - 1)) : r[rt]); break; }
            case 46: { int k = 3 - (a & 3); u32 v = l32(a & ~3u); p32(a & ~3u, k ? ((u32)r[rt] << 8 * k) | (v & ((1u << 8 * k) - 1)) : (u32)r[rt]); break; }
            case 47: break; // cache
            case 49: c.f[rt] = l32(a); break;
            case 53: pl(rt, l64(a)); break;
            case 55: r[rt] = l64(a); break;
            case 57: p32(a, c.f[rt]); break;
            case 61: p64(a, ll(rt)); break;
            case 63: p64(a, r[rt]); break;
            default: error("instrucción", i);
        }
        r[0] = 0;
    }
    return fallo[0] != 0;
}

// --- Desde Python -------------------------------------------------------------

u8* prepara(const u8* datosRom, u32 tam) {
    free(marca);
    free(rom);
    memset(marcas, 0, sizeof(marcas));
    memset(vida, 0, sizeof(vida));
    memset(&c, 0, sizeof(c));
    nMarcas = nVida = 1;
    nPila = nivel = nOpciones = nCanciones = 0;
    nTrazas = reloj = 0;
    fallo[0] = 0;
    memset(ram, 0, TAM_RAM);
    marca = calloc(0x800000 / 4, sizeof(u16));
    rom = malloc(tam);
    memcpy(rom, datosRom, tam);
    tamRom = tam;
    return ram;
}

u8* guardado(void) { return sram; }
const char* que_fallo(void) { return fallo; }
void borra_fallo(void) { fallo[0] = 0; nPila = nivel = 0; }
void mando(u32 b, int x, int y) { botones = b; palancaX = x; palancaY = y; }
u32 cuantas_trazas(void) { return nTrazas; }
u32* traza(u32 n) { return trazas[n & 65535]; }

static Marca* de(u32 a) {
    u32 p = (a & 0x1FFFFFFF) >> 2;
    if (!marca[p]) {
        marca[p] = nMarcas++;
    }
    return &marcas[marca[p]];
}

void pon_imita(u32 a, int que) { de(a)->imita = que; }
void pon_traza(u32 a) { de(a)->traza = 1; }
void pon_entrada(u32 a, u32 f) { Marca* m = de(a); m->entrada[m->nEntrada++] = f; }
void pon_salida(u32 a, u32 f) { Marca* m = de(a); m->salida[m->nSalida++] = f; }
void pon_parche(u32 a, u32 f) { de(a)->parche = f; }

// Fotogramas que dura (-1: vuelve a empezar siempre).
void cancion(u32 enRom, int dura) {
    canciones[nCanciones].rom = enRom;
    canciones[nCanciones++].dura = dura;
}

void opcion(const char* nombre, u32 v) {
    int i;
    for (i = 0; i < nOpciones && strcmp(opciones[i].nombre, nombre); i++) {}
    if (i == nOpciones) {
        nOpciones++;
        strncpy(opciones[i].nombre, nombre, 31);
    }
    opciones[i].valor = v;
}


u32 llama(u32 f, u32 a0, u32 a1, u32 a2, u32 a3, u64 maximo) {
    u32 hasta = FIN;
    c.r[4] = (s64)(s32)a0;
    c.r[5] = (s64)(s32)a1;
    c.r[6] = (s64)(s32)a2;
    c.r[7] = (s64)(s32)a3;
    c.r[29] = (s64)(s32)0x807FF000;
    c.r[31] = (s64)(s32)hasta;
    c.pc = f;
    c.npc = f + 4;
    restan = maximo;
    corre(hasta);
    return (u32)c.r[2];
}

// Un fotograma de mainLoop (src/mainLoop.c): el mando, lo que toque según la
// pantalla (tabla[indice]) y las funciones de siempre.
static u32 orden[32], tabla, indice, leeMando;
static int nOrden;

void pon_orden(u32 lee, u32 tablaDeCallbacks, u32 indiceActual, const u32* f, int n) {
    leeMando = lee;
    tabla = tablaDeCallbacks;
    indice = indiceActual;
    memcpy(orden, f, n * 4);
    nOrden = n;
}

// Devuelve la función que falló, o 0.
u32 fotograma(u64 maximo) {
    u32 f;
    int i;

    for (i = 1; i <= nVida && i < 0x4000; i++) {
        if (vida[i] > 0) {
            vida[i]--;
        }
    }
    for (i = -2; i < nOrden; i++) {
        f = i == -2 ? leeMando : i == -1 ? l32(tabla + 4 * l16(indice)) : orden[i];
        llama(f, 0, 0, 0, 0, maximo);
        if (fallo[0]) {
            return f;
        }
    }
    return 0;
}

#include "pintor.c"
