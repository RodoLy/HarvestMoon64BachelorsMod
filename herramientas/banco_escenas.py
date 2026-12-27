"""Ensambla un banco de escenas (DSL .cutscene de la decomp) a los bytes que el
juego carga en RAM, sin necesitar binutils de MIPS: usa cpp, el transpilador de
la decomp y el ensamblador de clang (llvm).

Los únicos valores absolutos del banco son símbolos de fuera (variables del
juego en RAM y direcciones de ROM de segmentos) y punteros a etiquetas del propio
banco. Los primeros se deducen del banco original de la ROM: se ensambla el
original, se mira qué hay en la ROM en cada reubicación y se guarda en un
archivo de símbolos. Así el banco original sale idéntico byte a byte, y eso se
comprueba.

Uso:
  python3 banco_escenas.py simbolos <decomp> <banco.cutscene> <rom_ini> <rom_fin> <vram> <simbolos.txt>
  python3 banco_escenas.py ensamblar <decomp> <banco.cutscene> <vram> <simbolos.txt> <salida.h> <nombre_c> [<rom_ini> <rom_fin>]
  python3 banco_escenas.py anadir <decomp> <banco.cutscene> <vram> <simbolos.txt> <salida.h> <nombre_c> <rom_ini> <rom_fin> <etiqueta>

Con rom_ini y rom_fin en «ensamblar» dice además en qué se diferencia de la ROM.
«anadir» es para un banco original con cosas nuevas detrás, a partir de una
etiqueta: escribe solo lo nuevo, dónde va y los números de 16 bits que cambian
en la parte original, en orden. El juego lleva la suya; el mod no la repite.
"""
import os
import re
import struct
import subprocess
import sys
import tempfile

LLVM = os.environ.get("LLVM", "/usr/lib/llvm-18/bin")


def transpilar(decomp, dsl, carpeta):
    nombre = os.path.splitext(os.path.basename(dsl))[0]
    inc = []
    for d in ("src/buffers", "src/game", "src/assetIndices", "src/data/animation/entityAnimationScripts", "include", "src"):
        inc += ["-I", os.path.join(decomp, d)]
    pre = subprocess.run(["cpp", "-P", "-x", "c"] + inc + [dsl], check=True, capture_output=True, text=True).stdout
    s = os.path.join(carpeta, nombre + ".s")
    env = dict(os.environ, PYTHONPATH=os.path.join(decomp, "tools"))
    subprocess.run([sys.executable, "-B", "-m", "libhm64.cutscenes.transpiler", "-", "-n", nombre, "-o", s],
                   input=pre, check=True, text=True, env=env, cwd=carpeta)
    return s


def ensamblar_obj(s, carpeta, marca=None):
    texto = open(s).read()
    if marca:  # las etiquetas del transpilador son privadas y no salen en el objeto
        texto = re.sub(rf"^\.L_{marca.strip('.')}:", rf"\g<0>\nMARCA:", texto, flags=re.M)
    texto = re.sub(r"^(\s*)\.half\b", r"\1.2byte", texto, flags=re.M)
    open(s, "w").write(texto)
    o = os.path.join(carpeta, "banco.o")
    subprocess.run([f"{LLVM}/clang", "--target=mips-linux-gnu", "-march=mips3", "-mno-abicalls", "-fno-pic",
                    "-c", "-x", "assembler", s, "-o", o], check=True)
    b = os.path.join(carpeta, "banco.bin")
    subprocess.run([f"{LLVM}/llvm-objcopy", "-O", "binary", "--only-section=.data", o, b], check=True)
    datos = bytearray(open(b, "rb").read())
    salida = subprocess.run([f"{LLVM}/llvm-readelf", "-r", "-W", o], check=True, capture_output=True, text=True).stdout
    relocs = []
    seccion = None
    for linea in salida.splitlines():
        m = re.match(r"Relocation section '(\S+)'", linea)
        if m:
            seccion = m.group(1)
            continue
        m = re.match(r"\s*([0-9a-f]+)\s+[0-9a-f]+\s+(R_MIPS_\w+)\s+([0-9a-f]+)\s+(\S+)", linea)
        if m and seccion == ".rel.data":
            relocs.append((int(m.group(1), 16), m.group(2), m.group(4)))
        elif m:
            sys.exit(f"reubicación en {seccion}: {linea}")
    if marca:
        salida = subprocess.run([f"{LLVM}/llvm-readelf", "-s", "-W", o], check=True, capture_output=True, text=True).stdout
        return datos, relocs, next(int(l.split()[1], 16) for l in salida.splitlines() if l.endswith(" MARCA"))
    return datos, relocs


def leer_simbolos(ruta):
    sim = {}
    for linea in open(ruta):
        linea = linea.split("#")[0].strip()
        if linea:
            n, v = linea.split("=")
            sim[n.strip()] = int(v, 16)
    return sim


def rom(decomp, ini, fin):
    with open(os.path.join(decomp, "baserom.us.z64"), "rb") as f:
        f.seek(ini)
        return f.read(fin - ini)


def aplicar(datos, relocs, vram, sim):
    for off, tipo, nombre in relocs:
        if tipo != "R_MIPS_32":
            sys.exit(f"tipo de reubicación no esperado: {tipo} en {off:#x}")
        if nombre == ".data":
            valor = vram
        elif nombre in sim:
            valor = sim[nombre]
        else:
            sys.exit(f"falta el símbolo {nombre}")
        addend = struct.unpack_from(">I", datos, off)[0]
        struct.pack_into(">I", datos, off, (addend + valor) & 0xFFFFFFFF)


def escribe_c(f, nombre_c, datos):
    f.write(f"#define {nombre_c.upper()}_TAM {len(datos):#x}\n")
    f.write(f"static const u8 {nombre_c}[{len(datos):#x}] __attribute__((aligned(8))) = {{\n")
    for i in range(0, len(datos), 16):
        f.write("    " + ", ".join(f"0x{x:02X}" for x in datos[i:i + 16]) + ",\n")
    f.write("};\n")


def main():
    modo = sys.argv[1]
    decomp = os.path.abspath(sys.argv[2])
    dsl = os.path.abspath(sys.argv[3])
    with tempfile.TemporaryDirectory() as carpeta:
        s = transpilar(decomp, dsl, carpeta)
        if modo == "anadir":
            datos, relocs, sitio = ensamblar_obj(s, carpeta, sys.argv[10])
        else:
            datos, relocs = ensamblar_obj(s, carpeta)
    if modo == "simbolos":
        ini, fin, vram = (int(x, 16) for x in sys.argv[4:7])
        original = rom(decomp, ini, fin)
        sim = {}
        for off, tipo, nombre in relocs:
            if nombre == ".data":
                continue
            valor = (struct.unpack_from(">I", original, off)[0] - struct.unpack_from(">I", datos, off)[0]) & 0xFFFFFFFF
            if sim.setdefault(nombre, valor) != valor:
                sys.exit(f"{nombre}: valores distintos {sim[nombre]:#x} y {valor:#x}")
        aplicar(datos, relocs, vram, sim)
        if len(datos) > len(original):
            sys.exit(f"el banco ensamblado ocupa {len(datos):#x} y el de la ROM {len(original):#x}")
        iguales = datos == original[:len(datos)] and not any(original[len(datos):])
        with open(sys.argv[7], "w") as f:
            f.write(f"# Símbolos deducidos de la ROM US, {os.path.basename(dsl)}\n")
            for n in sorted(sim):
                f.write(f"{n} = {sim[n]:#010x}\n")
        print(f"{len(sim)} símbolos, {len(relocs)} reubicaciones, {len(datos):#x} bytes; "
              f"idéntico a la ROM: {'sí' if iguales else 'NO'}")
        if not iguales:
            for i in range(min(len(datos), len(original))):
                if datos[i] != original[i]:
                    sys.exit(f"primera diferencia en {i:#x}")
    elif modo == "anadir":
        vram, sim, nombre_c = int(sys.argv[4], 16), leer_simbolos(sys.argv[5]), sys.argv[7]
        aplicar(datos, relocs, vram, sim)
        original = rom(decomp, int(sys.argv[8], 16), int(sys.argv[9], 16))
        if sitio % 4 or sitio > len(original) or any(original[sitio:]):
            sys.exit(f"lo nuevo empieza en {sitio:#x} y pisa el banco original ({len(original):#x})")
        cambios = [i for i in range(0, sitio, 2) if datos[i:i + 2] != original[i:i + 2]]
        nuevo = datos[sitio:]
        while len(nuevo) % 4:
            nuevo.append(0)
        with open(sys.argv[6], "w") as f:
            f.write(f"/* Generado por herramientas/banco_escenas.py desde {os.path.basename(dsl)}. No editar. */\n")
            f.write(f"#define {nombre_c.upper()}_SITIO {sitio:#x}\n")
            escribe_c(f, nombre_c, nuevo)
            f.write(f"static const struct {{ u16 sitio; u16 valor; }} {nombre_c}_entradas[{len(cambios)}] = {{ "
                    + ", ".join(f"{{ {i:#x}, {datos[i] << 8 | datos[i + 1]:#x} }}" for i in cambios) + " };\n")
        print(f"{len(nuevo):#x} bytes nuevos en {sitio:#x}; {len(cambios)} cambios en el original")
    else:
        vram = int(sys.argv[4], 16)
        sim = leer_simbolos(sys.argv[5])
        aplicar(datos, relocs, vram, sim)
        while len(datos) % 8:
            datos.append(0)
        nombre_c = sys.argv[7]
        with open(sys.argv[6], "w") as f:
            f.write(f"/* Generado por herramientas/banco_escenas.py desde {os.path.basename(dsl)}. No editar. */\n")
            escribe_c(f, nombre_c, datos)
        print(f"{len(datos):#x} bytes")
        if len(sys.argv) > 9:
            ini, fin = int(sys.argv[8], 16), int(sys.argv[9], 16)
            original = rom(decomp, ini, fin)
            n = min(len(datos), len(original))
            difs = sum(1 for i in range(n) if datos[i] != original[i])
            print(f"bytes distintos de la ROM en los primeros {n:#x}: {difs}")


main()
