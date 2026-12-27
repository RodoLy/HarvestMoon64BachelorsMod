"""Ejecuta un banco de escenas del juego con sus propios bytes, siguiendo las
reglas de src/system/cutscene.c. Lo usan prueba_noches.py y prueba_baile.py.

Cada ejecutor corre hasta que espera; las esperas de textos, fundidos y
animaciones duran un número fijo de cuadros. Devuelve la historia: qué personajes
salen, dónde, qué dicen, qué poses hacen y qué amistades suben.
"""
import re, struct, sys, types


def carga(decomp):
    global OPS, R, SYM, NOMBRE
    sys.path.insert(0, decomp + "/tools"); sys.modules.setdefault("numpy", types.SimpleNamespace(ndarray=object))
    from libhm64.cutscenes.opcodes import COMMAND_SPECS as OPS
    R = open(decomp + "/baserom.us.z64", "rb").read()
    SYM = {m[1]: int(m[2], 16) for m in re.finditer(r"^(\w+)\s*=\s*(0x[0-9A-Fa-f]+);", open(decomp + "/config/us/symbol_addrs.txt", encoding="utf8").read(), re.M)}
    NOMBRE = {v: k for k, v in SYM.items()}
    return R, SYM


u16 = lambda d, o: d[o] << 8 | d[o + 1]
s16 = lambda d, o: (u16(d, o) ^ 0x8000) - 0x8000
u32 = lambda d, o: u16(d, o) << 16 | u16(d, o + 2)
s8 = lambda v: (v ^ 0x80) - 0x80


def ejecuta(d, entrada, mem, elige, habla, primero=0, tope=6000):
    """elige: respuesta a los menús (número o función del número de diálogo).
    habla(cuadro, ejecutor, mem): si en ese cuadro se habla con ese ejecutor."""
    E = {primero: dict(pc=entrada, ret=0, esp=0, cb=None, dlg=None)}; h = []; fin = SYM["gCutsceneCompletionFlags"]
    nuevo = lambda pc: dict(pc=pc, ret=0, esp=0, cb=None, dlg=None)
    for cuadro in range(tope):
        for e in range(48):
            x = E.get(e)
            if x is None: continue
            if x["cb"] is not None and habla(cuadro, e, mem):
                x.update(pc=x["cb"], cb=None, esp=0)
            if x["esp"]:
                x["esp"] -= 1
                if x["esp"]: continue
            for paso in range(400):
                if E.get(e) is not x or x["esp"]: break
                o = x["pc"]; op = u16(d, o)
                if op not in OPS: return h + [("ERROR", hex(o), op)]
                nom, tam, par = OPS[op]; nom = nom[4:]; sig = o + tam; x["pc"] = sig
                salta = None
                if nom == "EXECUTE_SUBROUTINE": x["ret"] = sig; x["pc"] = o + 2 + s16(d, o + 2)
                elif nom == "RETURN_FROM_SUBROUTINE": x["pc"] = x["ret"]
                elif nom == "DEACTIVATE_SELF": E.pop(e); h.append(("fin ejecutor", e))
                elif nom == "DEACTIVATE_EXECUTOR":
                    if E.pop(u16(d, o + 2), None): h.append(("quita", u16(d, o + 2)))
                elif nom == "SPAWN_EXECUTOR":
                    if u16(d, o + 2) in E: h.append(("AVISO ya hay ejecutor", u16(d, o + 2)))
                    else: E[u16(d, o + 2)] = nuevo(o + 4 + s16(d, o + 4))
                elif nom == "SET_OTHER_EXECUTOR_PTR":
                    y = E.get(u16(d, o + 2))
                    if y is None: h.append(("AVISO sin ejecutor", u16(d, o + 2)))
                    else: y.update(pc=o + 4 + s16(d, o + 4), esp=0)
                elif nom == "SET_CALLBACK_ROUTINE": x["cb"] = o + 6 + s16(d, o + 6)
                elif nom == "SET_WAIT_FRAMES": x["esp"] = u16(d, o + 2)
                elif nom == "SET_FRAME_DELTA": x["esp"] = d[o + 5]; h.append(("mueve", e, s8(d[o+2]), s8(d[o+3]), s8(d[o+4]), d[o + 5]))
                elif nom in ("ENTITY_WALK", "ENTITY_RUN"): x["esp"] = u16(d, o + 2) // max(d[o + 5], 1); h.append(("anda", e, u16(d, o + 2), d[o + 4]))
                elif nom in ("WAIT_MESSAGE_BOX_CLOSED", "WAIT_RGBA_FINISHED", "WAIT_FOR_DIALOGUE_INPUT"): x["esp"] = 5
                elif nom == "WAIT_ENTITY_ANIMATION": x["esp"] = 8
                elif nom == "BRANCH_U8_VAR_WITHIN_RANGE": salta = d[o+2] <= mem.get(u32(d, o + 4), 0) & 255 <= d[o+3], o + 8
                elif nom == "BRANCH_U16_VAR_WITHIN_RANGE": salta = u16(d, o+2) <= mem.get(u32(d, o + 8), 0) <= u16(d, o+4), o + 12
                elif nom == "BRANCH_U32_VAR_WITHIN_RANGE": salta = u32(d, o+4) <= mem.get(u32(d, o + 12), 0) <= u32(d, o+8), o + 16
                elif nom == "BRANCH_ON_SPECIAL_BIT": salta = mem.get(u32(d, o + 4), 0) >> u16(d, o + 2) & 1, o + 8
                elif nom == "BRANCH_ON_DIALOGUE": salta = u16(d, o + 4) == (elige(x["dlg"]) if callable(elige) else elige), o + 8
                elif nom.startswith("BRANCH"): h.append(("AVISO", nom))
                elif nom in ("SET_SPECIAL_BIT", "CLEAR_SPECIAL_BIT"):
                    a, b = u32(d, o + 4), 1 << u16(d, o + 2); mem[a] = mem.get(a, 0) | b if nom[0] == "S" else mem.get(a, 0) & ~b
                elif nom == "SET_U8_VALUE": mem[u32(d, o + 4)] = d[o + 3]
                elif nom == "SET_U16_VALUE": mem[u32(d, o + 4)] = u16(d, o + 2)
                elif nom == "SET_U32_VALUE": mem[u32(d, o + 4)] = u32(d, o + 8)
                elif nom == "UPDATE_U8_VALUE":
                    a = u32(d, o + 8); h.append(("sube", a, s16(d, o + 2)))
                elif nom == "UPDATE_U16_VALUE": a = u32(d, o + 8); mem[a] = min(mem.get(a, 0) + s16(d, o + 2), u16(d, o + 4))
                elif nom == "SET_ENTITY_ANIMATIONS": h.append(("poses", u16(d, o + 2), u16(d, o + 10), u16(d, o + 12)))
                elif nom == "SETUP_ENTITY": h.append(("pone", u16(d, o + 2), u16(d, o + 4), e, cuadro))
                elif nom.startswith("INIT_MESSAGE_BOX"): h.append(("texto", e, u16(d, o + 4), u16(d, o + 6)))
                elif nom == "INIT_DIALOGUE_SESSION": x["dlg"] = u16(d, o + 6); h.append(("texto", e, u16(d, o + 4), u16(d, o + 6)))
                elif nom in ("SET_ENTITY_ANIMATION", "SET_ENTITY_DIRECTIONAL_ANIMATION"): h.append(("pose", e, op, u16(d, o + 2)))
                elif nom == "SET_COORDINATES": h.append(("sitio", e, s16(d, o+2), s16(d, o+4), s16(d, o+6)))
                elif nom in ("PAUSE_ENTITY", "TOGGLE_PAUSE_ENTITY"): h.append((nom, u16(d, o + 2)))
                if salta and salta[0]: x["ret"] = sig; x["pc"] = salta[1] + s16(d, salta[1])
                if mem.get(fin, 0) & 1: return h + [("FIN", mem[fin], sorted(E), cuadro)]
            else: return h + [("BUCLE", e, hex(x["pc"]))]
    return h + [("SIN FIN", sorted(E))]
