// Lo que haría el chip gráfico: dibuja en una imagen las listas que prepara el
// juego (F3DEX2). Va dentro de ejecutor.c. Sirve para ver las escenas sin abrir
// el juego: qué tapa a qué, dónde queda cada uno y de qué color.
//
// Hace lo que usa HM64: triángulos con textura CI/RGBA/IA/I, el combinador
// entero, profundidad, transparencias, recorte y relleno. No hay luces, niebla
// ni suavizado de bordes. Lo que no conoce lo dice en fallo.

#define FX 4 // píxeles de la imagen por cada uno del juego (320x240)
#define FW (320 * FX)
#define FH (240 * FX)

typedef struct { float x, y, z, w, s, t, c[4]; } Vertice;
typedef struct { int fmt, siz, line, tmem, pal, cm[2], mask[2], shift[2]; float ul[2], lr[2]; u32 de; } Loseta;

static struct {
    float proy[4][4], vista[16][4][4];
    int nVista;
    Vertice v[80];
    u32 geo, modoH, modoL, comb[2], prim, env, fog, blend, relleno, seg[16];
    int primLod;
    Loseta t[8];
    struct { int fmt, siz, ancho; u32 dir; } img;
    u32 colorImg, zImg;
    float escala[2], vs[3], vt[3], corte[4];
    int texTile;
    u8 tmem[4096];
    u16 tlut[256];
} g;

static u8 imagen[FH][FW][3];
static float lejos[FH][FW];
static u32 duenno[FH][FW]; // de qué textura (dirección en la memoria del juego) es cada píxel

static u32 fisica(u32 a) {
    return a & 0x80000000u ? a & 0x1FFFFFFF : (g.seg[a >> 24 & 15] & 0x1FFFFFFF) + (a & 0xFFFFFF);
}

static u32 v32(u32 p) { return l32(0x80000000u | p); }
static s16 v16(u32 p) { return (s16)l16(0x80000000u | p); }
static u8 v8(u32 p) { return *mem(0x80000000u | p, 1); }

static void por(float r[4][4], float a[4][4], float b[4][4]) {
    float t[4][4];
    int i, j, k;
    for (i = 0; i < 4; i++) {
        for (j = 0; j < 4; j++) {
            for (t[i][j] = 0, k = 0; k < 4; k++) {
                t[i][j] += a[i][k] * b[k][j];
            }
        }
    }
    memcpy(r, t, sizeof(t));
}

static void matriz(u32 p, int que) {
    float m[4][4];
    int i;
    for (i = 0; i < 16; i++) {
        m[i / 4][i % 4] = v16(p + 2 * i) + (u16)v16(p + 32 + 2 * i) / 65536.0f;
    }
    if (que & 4) {
        if (que & 2) {
            memcpy(g.proy, m, sizeof(m));
        } else {
            por(g.proy, m, g.proy);
        }
        return;
    }
    if (que & 1 && g.nVista < 15) {
        memcpy(g.vista[g.nVista + 1], g.vista[g.nVista], sizeof(m));
        g.nVista++;
    }
    if (que & 2) {
        memcpy(g.vista[g.nVista], m, sizeof(m));
    } else {
        por(g.vista[g.nVista], m, g.vista[g.nVista]);
    }
}

static void vertices(u32 p, int n, int v0) {
    float m[4][4];
    int i, j;
    por(m, g.vista[g.nVista], g.proy);
    for (i = 0; i < n; i++, p += 16) {
        Vertice* v = &g.v[(v0 + i) % 80];
        float a[4] = { v16(p), v16(p + 2), v16(p + 4), 1 }, o[4];
        for (j = 0; j < 4; j++) {
            o[j] = a[0] * m[0][j] + a[1] * m[1][j] + a[2] * m[2][j] + m[3][j];
        }
        v->x = o[0]; v->y = o[1]; v->z = o[2]; v->w = o[3];
        v->s = v16(p + 8) * g.escala[0] / 32;
        v->t = v16(p + 10) * g.escala[1] / 32;
        for (j = 0; j < 4; j++) {
            v->c[j] = v8(p + 12 + j) / 255.0f;
        }
    }
}

static void de16(u16 c, float o[4]) {
    o[0] = (c >> 11 & 31) / 31.0f;
    o[1] = (c >> 6 & 31) / 31.0f;
    o[2] = (c >> 1 & 31) / 31.0f;
    o[3] = c & 1;
}

static void deU32(u32 c, float o[4]) {
    int i;
    for (i = 0; i < 4; i++) {
        o[i] = (c >> (24 - 8 * i) & 255) / 255.0f;
    }
}

static int eje(const Loseta* t, int k, int c) {
    int m = t->mask[k];
    if (t->cm[k] & 2 || !m) {
        int fin = (int)(t->lr[k] - t->ul[k]);
        c = c < 0 ? 0 : c > fin ? fin : c;
    }
    if (m) {
        if (t->cm[k] & 1 && c >> m & 1) {
            c = ~c;
        }
        c &= (1 << m) - 1;
    }
    return c;
}

static void texel(const Loseta* t, int s, int y, float o[4]) {
    u32 fila = t->tmem * 8 + (u32)eje(t, 1, y) * t->line * 8;
    int v;
    s = eje(t, 0, s);
#define TM(d) g.tmem[(d) & 4095]
    switch (t->siz) {
        case 0:
            v = TM(fila + s / 2) >> (s & 1 ? 0 : 4) & 15;
            if (t->fmt == 2) {
                de16(g.tlut[(t->pal * 16 + v) & 255], o);
            } else if (t->fmt == 3) {
                o[0] = o[1] = o[2] = (v >> 1) / 7.0f; o[3] = v & 1;
            } else {
                o[0] = o[1] = o[2] = o[3] = v / 15.0f;
            }
            return;
        case 1:
            v = TM(fila + s);
            if (t->fmt == 2) {
                de16(g.tlut[v], o);
            } else if (t->fmt == 3) {
                o[0] = o[1] = o[2] = (v >> 4) / 15.0f; o[3] = (v & 15) / 15.0f;
            } else {
                o[0] = o[1] = o[2] = o[3] = v / 255.0f;
            }
            return;
        case 2:
            v = TM(fila + 2 * s) << 8 | TM(fila + 2 * s + 1);
            if (t->fmt == 3) {
                o[0] = o[1] = o[2] = (v >> 8) / 255.0f; o[3] = (v & 255) / 255.0f;
            } else {
                de16(v, o);
            }
            return;
    }
    error("textura de 32 bits", t->de);
}

static void muestra(const Loseta* t, float s, float y, float o[4]) {
    float c[2] = { s, y };
    int k, i[2];
    for (k = 0; k < 2; k++) {
        int d = t->shift[k];
        c[k] = (d > 10 ? c[k] * (1 << (16 - d)) : c[k] / (1 << d)) - t->ul[k];
        i[k] = (int)floorf(c[k]);
    }
    if ((g.modoH >> 12 & 3) == 0) {
        texel(t, i[0], i[1], o);
    } else {
        // Como la consola: con tres puntos de los cuatro, según la mitad del cuadro en que cae.
        float a = c[0] - i[0], b = c[1] - i[1], p[3][4];
        int cruza = a + b >= 1;
        texel(t, i[0] + cruza, i[1] + cruza, p[0]);
        texel(t, i[0] + 1, i[1], p[1]);
        texel(t, i[0], i[1] + 1, p[2]);
        for (k = 0; k < 4; k++) {
            o[k] = cruza ? p[0][k] + (1 - a) * (p[2][k] - p[0][k]) + (1 - b) * (p[1][k] - p[0][k])
                         : p[0][k] + a * (p[1][k] - p[0][k]) + b * (p[2][k] - p[0][k]);
        }
    }
}

// (a - b) * c + d, con las fuentes de gDPSetCombineMode. Los dos ciclos.
static void combina(const float tex[2][4], const float sombra[4], float o[4]) {
    u32 x = g.comb[0], y = g.comb[1];
    float f[8][4] = { { 0 } };
    int ciclo, k, dos = (g.modoH >> 20 & 3) == 1;

    memcpy(f[1], tex[0], 16);
    memcpy(f[2], tex[1], 16);
    deU32(g.prim, f[3]);
    memcpy(f[4], sombra, 16);
    deU32(g.env, f[5]);
    for (k = 0; k < 4; k++) {
        f[6][k] = 1;
    }
    for (ciclo = dos ? 0 : 1; ciclo < 2; ciclo++) {
        int a = ciclo ? x >> 5 & 15 : x >> 20 & 15, b = ciclo ? y >> 24 & 15 : y >> 28 & 15;
        int c = ciclo ? x & 31 : x >> 15 & 31, d = ciclo ? y >> 6 & 7 : y >> 15 & 7;
        int e = ciclo ? y >> 21 & 7 : x >> 12 & 7, h = ciclo ? y >> 3 & 7 : y >> 12 & 7;
        int i = ciclo ? y >> 18 & 7 : x >> 9 & 7, j = ciclo ? y & 7 : y >> 9 & 7;
        float r[4];
        for (k = 0; k < 3; k++) {
            float C = c < 6 ? f[c][k] : c >= 7 && c <= 12 ? f[c - 7][3] : c == 14 ? g.primLod / 255.0f : 0;
            r[k] = ((a < 7 ? f[a][k] : 0) - (b < 6 ? f[b][k] : 0)) * C + (d < 7 ? f[d][k] : 0);
        }
        r[3] = ((e < 7 ? f[e][3] : 0) - (h < 7 ? f[h][3] : 0)) * (i == 0 || i == 7 ? 0 : i == 6 ? g.primLod / 255.0f : f[i][3]) + (j < 7 ? f[j][3] : 0);
        for (k = 0; k < 4; k++) {
            f[0][k] = r[k] < 0 ? 0 : r[k] > 1 ? 1 : r[k];
        }
    }
    memcpy(o, f[0], 16);
}

static void pixel(int x, int y, float z, const float cc[4], float alfaSombra, u32 de) {
    u32 m = g.modoL;
    int zmodo = m >> 10 & 3, k, n = (g.modoH >> 20 & 3) == 1;
    u8* p = imagen[y][x];
    float a = cc[3], o[4];

    if (m & 0x10) { // compara la profundidad
        float d = lejos[y][x] - z;
        if (zmodo == 3 ? fabsf(d) > 0.002f : d <= 0) {
            return;
        }
    }
    if (m & 0x1000 && a < 0.5f) { // la transparencia hace de recorte (bordes de los dibujos)
        return;
    }
    if ((m & 3) == 1 && a < (g.blend & 255) / 255.0f) {
        return;
    }
    if (m & 0x4000) { // mezcla con lo que hay
        int P = m >> (n ? 28 : 30) & 3, A = m >> (n ? 24 : 26) & 3, M = m >> (n ? 20 : 22) & 3, B = m >> (n ? 16 : 18) & 3;
        float f[4][4], pa, pb;
        memcpy(f[0], cc, 16);
        for (k = 0; k < 3; k++) {
            f[1][k] = p[k] / 255.0f;
        }
        deU32(g.blend, f[2]);
        deU32(g.fog, f[3]);
        pa = A == 0 ? a : A == 1 ? f[3][3] : A == 2 ? alfaSombra : 0;
        pb = B == 0 ? 1 - pa : B == 3 ? 0 : 1;
        for (k = 0; k < 3; k++) {
            o[k] = pa + pb > 0 ? (f[P][k] * pa + f[M][k] * pb) / (pa + pb) : 0;
        }
        if (P == 0 && M == 1 && pa <= 0) {
            return; // no se ve nada
        }
    } else {
        memcpy(o, cc, 16);
    }
    if (m & 0x20) {
        lejos[y][x] = z;
    }
    for (k = 0; k < 3; k++) {
        p[k] = (u8)(o[k] * 255 + 0.5f);
    }
    duenno[y][x] = de;
}

static void triangulo(int a, int b, int c) {
    Vertice* v[3] = { &g.v[a % 80], &g.v[b % 80], &g.v[c % 80] };
    float X[3], Y[3], Z[3], W[3], area;
    int i, k, x, y, x0, x1, y0, y1, usa;
    const Loseta* t = &g.t[g.texTile];

    for (i = 0; i < 3; i++) {
        if (v[i]->w <= 0) {
            return;
        }
        W[i] = 1 / v[i]->w;
        X[i] = (v[i]->x * W[i] * g.vs[0] + g.vt[0]) * FX;
        Y[i] = (g.vt[1] - v[i]->y * W[i] * g.vs[1]) * FX;
        Z[i] = (v[i]->z * W[i] * g.vs[2] + g.vt[2]) / 1023;
    }
    area = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0]);
    // Con la y hacia abajo, los que miran de frente (contra el reloj) dan negativo.
    if (area == 0 || (area < 0 && g.geo & 0x200) || (area > 0 && g.geo & 0x400)) {
        return;
    }
#define MIN3(p) fminf(p[0], fminf(p[1], p[2]))
#define MAX3(p) fmaxf(p[0], fmaxf(p[1], p[2]))
    x0 = (int)fmaxf(floorf(MIN3(X)), g.corte[0] * FX); x1 = (int)fminf(ceilf(MAX3(X)), g.corte[2] * FX - 1);
    y0 = (int)fmaxf(floorf(MIN3(Y)), g.corte[1] * FX); y1 = (int)fminf(ceilf(MAX3(Y)), g.corte[3] * FX - 1);
    usa = g.comb[0] || g.comb[1];
    for (y = y0; y <= y1; y++) {
        for (x = x0; x <= x1; x++) {
            float px = x + 0.5f, py = y + 0.5f, l[3], w, z = 0, tex[2][4] = { { 0 } }, s = 0, u = 0, sombra[4] = { 0 }, cc[4];
            int dentro = 1;
            for (i = 0; i < 3 && dentro; i++) {
                int p = (i + 1) % 3, q = (i + 2) % 3;
                float dx = X[q] - X[p], dy = Y[q] - Y[p], e = (dx * (py - Y[p]) - dy * (px - X[p]));
                if (area < 0) {
                    e = -e; dx = -dx; dy = -dy;
                }
                // Los píxeles justo en el borde, de un solo triángulo.
                dentro = e > 0 || (e == 0 && (dy < 0 || (dy == 0 && dx > 0)));
                l[i] = e / fabsf(area);
            }
            if (!dentro) {
                continue;
            }
            w = 1 / (l[0] * W[0] + l[1] * W[1] + l[2] * W[2]);
            for (i = 0; i < 3; i++) {
                float q = l[i] * W[i] * w;
                z += l[i] * Z[i];
                s += q * v[i]->s;
                u += q * v[i]->t;
                for (k = 0; k < 4; k++) {
                    sombra[k] += q * (g.geo & 0x200000 ? v[i]->c[k] : v[0]->c[k]);
                }
            }
            if (z < 0 || z > 1) {
                continue;
            }
            if (usa) {
                muestra(t, s, u, tex[0]);
                memcpy(tex[1], tex[0], 16);
            }
            combina(tex, sombra, cc);
            pixel(x, y, z, cc, sombra[3], t->de);
        }
    }
}

static void carga_loseta(int n, int s0, int t0, int s1, int t1) {
    Loseta* t = &g.t[n];
    int fila = (s1 - s0 + 1) * (4 << g.img.siz) / 8, y, x;
    for (y = t0; y <= t1; y++) {
        u32 de = g.img.dir + (y * g.img.ancho + s0) * (4 << g.img.siz) / 8;
        for (x = 0; x < fila; x++) {
            g.tmem[(t->tmem * 8 + (y - t0) * t->line * 8 + x) & 4095] = v8(de + x);
        }
    }
}

static void lista(u32 p, int nivel_) {
    int i;
    if (nivel_ > 16) {
        error("listas de dibujo sin fin", p);
        return;
    }
    while (!fallo[0]) {
        u32 a = v32(p), b = v32(p + 4);
        Loseta* t = &g.t[b >> 24 & 7];
        donde = 0x80000000u | p;
        p += 8;
        switch (a >> 24) {
            case 0x64: // las órdenes de RT64, que solo ajustan cómo lo ve el PC: se saltan enteras
                i = a & 0xFFFFFF;
                p += i == 2 || i == 8 ? 16 : (i >= 4 && i < 8) || i == 12 || i == 19 || i == 20 ? 8 : 0;
                break;
            case 0x00: case 0x03: case 0xE0: case 0xE6: case 0xE7: case 0xE8: case 0xE9: case 0xEA: case 0xEB: case 0xEC: case 0xEE: break;
            case 0x01: i = a >> 12 & 255; vertices(fisica(b), i, (int)(a >> 1 & 127) - i); break;
            case 0x02: {
                Vertice* v = &g.v[(a & 0xFFFF) / 2 % 80];
                if ((a >> 16 & 255) == 0x14) { // ya no le toca la escala de gSPTexture
                    v->s = (s16)(b >> 16) / 32.0f;
                    v->t = (s16)b / 32.0f;
                } else if ((a >> 16 & 255) == 0x10) {
                    deU32(b, v->c);
                } else {
                    error("cambio de vértice", a);
                }
                break;
            }
            case 0x05: triangulo((a >> 16 & 255) / 2, (a >> 8 & 255) / 2, (a & 255) / 2); break;
            case 0x06: case 0x07:
                triangulo((a >> 16 & 255) / 2, (a >> 8 & 255) / 2, (a & 255) / 2);
                triangulo((b >> 16 & 255) / 2, (b >> 8 & 255) / 2, (b & 255) / 2);
                break;
            case 0xD7:
                g.texTile = a >> 8 & 7;
                g.escala[0] = (b >> 16) / 65536.0f;
                g.escala[1] = (b & 0xFFFF) / 65536.0f;
                break;
            case 0xD8: g.nVista -= g.nVista ? 1 : 0; break;
            case 0xD9: g.geo = (g.geo & a & 0xFFFFFF) | b; break;
            case 0xDA: matriz(fisica(b), (a & 255) ^ 1); break;
            case 0xDB: if ((a >> 16 & 255) == 6) { g.seg[(a & 0xFFFF) / 4 & 15] = b; } break;
            case 0xDC:
                if ((a & 255) == 8) {
                    for (i = 0; i < 3; i++) {
                        g.vs[i] = v16(fisica(b) + 2 * i) / (i < 2 ? 4.0f : 1);
                        g.vt[i] = v16(fisica(b) + 8 + 2 * i) / (i < 2 ? 4.0f : 1);
                    }
                }
                break;
            case 0xDE:
                if (a >> 16 & 255) {
                    p = fisica(b);
                } else {
                    lista(fisica(b), nivel_ + 1);
                }
                break;
            case 0xDF: return;
            case 0xE2: case 0xE3: {
                int n = (a & 255) + 1, s = 32 - (a >> 8 & 255) - n;
                u32* m = a >> 24 == 0xE2 ? &g.modoL : &g.modoH;
                *m = (*m & ~((n == 32 ? ~0u : (1u << n) - 1) << s)) | b;
                break;
            }
            case 0xEF: g.modoH = a & 0xFFFFFF; g.modoL = b; break;
            case 0xED:
                g.corte[0] = fmaxf((a >> 12 & 4095) / 4.0f, 0); g.corte[1] = fmaxf((a & 4095) / 4.0f, 0);
                g.corte[2] = fminf((b >> 12 & 4095) / 4.0f, 320); g.corte[3] = fminf((b & 4095) / 4.0f, 240);
                break;
            case 0xF0:
                for (i = 0; i <= (int)(b >> 14 & 1023); i++) {
                    g.tlut[(t->tmem - 256 + i) & 255] = v16(g.img.dir + 2 * i);
                }
                break;
            case 0xF2:
                t->ul[0] = (a >> 12 & 4095) / 4.0f; t->ul[1] = (a & 4095) / 4.0f;
                t->lr[0] = (b >> 12 & 4095) / 4.0f; t->lr[1] = (b & 4095) / 4.0f;
                break;
            case 0xF3:
                for (i = 0; i < (int)((b >> 12 & 4095) + 1) * (4 << g.img.siz) / 8; i++) {
                    g.tmem[(t->tmem * 8 + i) & 4095] = v8(g.img.dir + i);
                }
                g.t[0].de = g.img.dir;
                break;
            case 0xF4:
                carga_loseta(b >> 24 & 7, (a >> 12 & 4095) / 4, (a & 4095) / 4, (b >> 12 & 4095) / 4, (b & 4095) / 4);
                g.t[0].de = g.img.dir;
                break;
            case 0xF5:
                t->fmt = a >> 21 & 7; t->siz = a >> 19 & 3; t->line = a >> 9 & 511; t->tmem = a & 511; t->pal = b >> 20 & 15;
                t->cm[1] = b >> 18 & 3; t->mask[1] = b >> 14 & 15; t->shift[1] = b >> 10 & 15;
                t->cm[0] = b >> 8 & 3; t->mask[0] = b >> 4 & 15; t->shift[0] = b & 15;
                break;
            case 0xF6: {
                int x, y, x0 = (int)(b >> 12 & 4095) / 4 * FX, y0 = (int)(b & 4095) / 4 * FX;
                int x1 = ((int)(a >> 12 & 4095) / 4 + 1) * FX, y1 = ((int)(a & 4095) / 4 + 1) * FX;
                float c[4];
                de16((u16)g.relleno, c);
                for (y = y0; y < y1 && y < FH; y++) {
                    for (x = x0; x < x1 && x < FW; x++) {
                        if (g.colorImg == g.zImg) {
                            lejos[y][x] = 1;
                        } else {
                            for (i = 0; i < 3; i++) {
                                imagen[y][x][i] = (u8)(c[i] * 255);
                            }
                            duenno[y][x] = 0;
                        }
                    }
                }
                break;
            }
            case 0xF7: g.relleno = b; break;
            case 0xF8: g.fog = b; break;
            case 0xF9: g.blend = b; break;
            case 0xFA: g.prim = b; g.primLod = a & 255; break;
            case 0xFB: g.env = b; break;
            case 0xFC: g.comb[0] = a & 0xFFFFFF; g.comb[1] = b; break;
            case 0xFD: g.img.fmt = a >> 21 & 7; g.img.siz = a >> 19 & 3; g.img.ancho = (a & 4095) + 1; g.img.dir = fisica(b); break;
            case 0xFE: g.zImg = fisica(b); break;
            case 0xFF: g.colorImg = fisica(b); break;
            default: error("orden de dibujo", a); return;
        }
    }
}

// Las listas de un fotograma, en orden. Devuelve la imagen, FW x FH, en RGB.
u8* pinta(const u32* listas, int n) {
    int i;
    for (i = 0; i < n; i++) {
        lista(listas[i] & 0x1FFFFFFF, 0);
    }
    return &imagen[0][0][0];
}

u32* duennos(void) { return &duenno[0][0]; }
