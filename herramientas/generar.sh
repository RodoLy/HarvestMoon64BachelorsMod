#!/bin/bash
# Regenera los .h que compila el mod. Desde la raíz del repositorio,
# con baserom.us.z64 en mod/hm64-decomp y el repositorio de Farm Girl ya generado al lado
# (o su ruta en FARM_GIRL):
#   bash herramientas/generar.sh
# Ninguno lee lo que escribe otro, así que van todos a la vez.
D=mod/hm64-decomp
FARM_GIRL=${FARM_GIRL:-../HarvestMoon64FarmGirlMod}
mkdir -p tmp
py() { python3 -B "herramientas/$1.py" "${@:2}"; }

boda() {
    py boda_marido "$D" datos/village1_marido.cutscene &&
    py banco_escenas ensamblar "$D" datos/village1_marido.cutscene \
        0x802F5000 datos/simbolos_village1.txt mod/src/banco_boda.h banco_boda
}
baile() {
    py baile_rivales "$D" datos/flowerFestival_baile.cutscene &&
    py banco_escenas anadir "$D" datos/flowerFestival_baile.cutscene \
        0x802F5000 datos/simbolos_flowerFestival.txt mod/src/banco_baile.h banco_baile 0x12FE90 0x134510 .baile_harris
}
cosecha() {
    py baile_cosecha "$D" datos/harvestFestival_baile.cutscene &&
    py banco_escenas anadir "$D" datos/harvestFestival_baile.cutscene \
        0x802F5000 datos/simbolos_harvestFestival.txt mod/src/banco_cosecha.h banco_cosecha 0x13AFC0 0x13D470 .cosecha_sin_karen
}
hijos() {
    py hijos_casa "$D" datos/houseCutscenes_hijos.cutscene &&
    py banco_escenas anadir "$D" datos/houseCutscenes_hijos.cutscene \
        0x802F5000 datos/simbolos_house.txt mod/src/banco_hijos.h banco_hijos 0x109920 0x10EA80 .hijo_pone_harris
}
corazon() {
    py eventos_corazon "$D" datos/corazon.cutscene datos/simbolos_corazon.txt &&
    py banco_escenas ensamblar "$D" datos/corazon.cutscene \
        0x802F5000 datos/simbolos_corazon.txt mod/src/banco_corazon.h banco_corazon
}
fechas() {
    py eventos_fechas "$D" datos/fechas.cutscene datos/simbolos_fechas.txt &&
    py banco_escenas ensamblar "$D" datos/fechas.cutscene \
        0x802F5000 datos/simbolos_fechas.txt mod/src/banco_fechas.h banco_fechas
}
claire() { py claire_acostada "$FARM_GIRL"/mod/src/granjera_data.h mod/src/claire_acostada.h; }
textos() { py textos_pretendientes "$D" "$D/baserom.us.z64"; }
charla() { py charla_rivales "$D/src/bytecode/dialogues" --c > mod/src/charla_rivales.h; }
dormir() { py dormir_rivales "$D" "$D/baserom.us.z64" tmp/dormir.png mod/src/dormir_rivales.h; }
festivales() { py festivales "$D" "$D/baserom.us.z64" mod/src/festivales.h; }

mal=0
for f in boda baile cosecha hijos corazon fechas claire textos charla dormir festivales; do
    $f &
done
for p in $(jobs -p); do
    wait "$p" || mal=1
done
exit $mal
