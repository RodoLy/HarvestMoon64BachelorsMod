# Bachelors

[English](README.md) · **Español**

Un mod para **Harvest Moon 64: Recompiled** con el que puedes casarte con los rivales de las chicas: **Harris, Gray, Jeff, Cliff o Kai**. Puedes jugar con el chico, o con la granjera si tienes mi otro mod, [Farm Girl (Back to Nature)](https://github.com/RodoLy/HarvestMoon64FarmGirlMod). Cada uno funciona solo, y también juntos.

Versión 0.7.2 · por RodoLy

> [!NOTE]
> **Este mod se hizo con ayuda de IA.** Yo lo dirigí y supervisé cada paso: qué hacer, cómo debía hablar cada personaje, probarlo en mi propia PC y decidir qué se queda. Si no te gusta que se haya hecho con ayuda de IA, no pasa nada: simplemente no lo uses.

## Qué hace

- **Noviazgo:** habla con un rival para ver su corazón de amistad. Con 201 (el corazón rosa), Rick vende la pluma azul. Dásela y la boda es el domingo.
- **Sucesos de corazón:** cinco escenas con cada chico mientras no estás casado ni prometido, en orden según sube su amistad: un regalo en tu granja, su sitio favorito, algo que no cuenta a nadie, una salida de noche y lo que siente. A tu granja viene como las visitas del original: espera delante de tu casa hasta que le hablas. Cuando te dice que le gustas, puedes contestarle que sí o que no; cada uno lo hace en su sitio, como las chicas: Gray en el rancho, Jeff cuando sales de la panadería, Cliff en la montaña, Kai en el viñedo y Harris en tu granja, con una carta. Si caes enfermo y te aprecia más que ninguna chica, viene a cuidarte.
- **Fechas señaladas:** el que más te aprecia viene en tu cumpleaños y en Acción de Gracias, y te invita a los fuegos artificiales, a la Noche de las Estrellas y al primer amanecer del año. Si iba a venir una de las chicas, va ella primero.
- **Una vez con cada uno:** un sueño con un niño que conociste de pequeño, un tobillo torcido y el día que trabaja resfriado. Tú eliges cómo ayudarle.
- **Tiempo para pedírselo:** un rival solo se casa con su chica con 255 de amistad, el máximo. En el juego original es con 200, y puedes volver a eso en las opciones. Tu prometido o tu marido no se casa nunca con ella.
- **Vida de casados:** está en casa desde la tarde hasta la mañana, en sus días libres y en las fiestas, duerme en tu cama y dice cosas nuevas cada día. Hace la cena en tu cumpleaños, en el aniversario y en el cumpleaños del bebé, hace una tarta en Acción de Gracias y te cuida si caes en cama.
- **Háblale:** su amistad baja un poco cada día, como la de las esposas. Si baja demasiado, se va de casa y deja una nota; ve a buscarlo para hacer las paces.
- **Fiestas:** las noches de pareja son con él, y puedes pedirle bailar a cualquiera de los cinco en la Fiesta de las Flores y en la de la Cosecha. Si Claire es la Diosa de las Flores, también puede elegir a uno de ellos.
- **Hijos:** la granjera se queda embarazada si está casada con un rival. Nadie lo sabe hasta la mañana en que se levanta un poco mal y él la lleva a la partera. Si se casan dos chicos o dos chicas, la Diosa de la Cosecha les lleva un bebé en adopción, y cada pareja contesta a su manera.
- **Frases que encajan:** donde el juego ya tiene una frase que sirve, dice esa. Las nuevas siguen cómo habla él en Harvest Moon 64, con la cara que toca. Los textos están en inglés, como el juego.

## Instalación

Necesitas Harvest Moon 64: Recompiled 1.0.0 o posterior. El mismo archivo `.nrm` vale para todos los sistemas en los que funciona el juego.

1. Consigue `hm64_pretendientes.nrm` en [Releases](https://github.com/RodoLy/HarvestMoon64BachelorsMod/releases) o [compílalo](#compilar).
2. En el juego, abre **Mods**, pulsa **Install Mods** y elige el archivo.
3. Comprueba que **Bachelors** está activado y carga tu partida.

Si te casas con un rival, deja el mod activado para esa partida: el juego original no lo conoce como marido.

**Opciones, en el menú de mods:**

- *Rival wedding friendship*: 255 (por defecto) o 200, como en el juego original.
- *Having a baby*: Automatic (por defecto), Pregnancy (embarazo) o Harvest Goddess (la Diosa de la Cosecha).
- *Heart events*: On (por defecto) u Off. También vale para las fechas señaladas y las demás escenas de soltero.

## Compilar

En este repositorio no hay ninguna ROM, ningún dibujo ni ninguna escena de los juegos. Esos archivos los generas con tu propia copia de Harvest Moon 64 (USA).

Necesitas Linux o WSL con Python 3, `make`, LLVM/Clang 18 y `RecompModTool`, de [N64Recomp](https://github.com/N64Recomp/N64Recomp). También el repositorio de [Farm Girl](https://github.com/RodoLy/HarvestMoon64FarmGirlMod) al lado de este, con sus archivos ya generados (lo explica su README): de ahí sale un dibujo de Claire acostada.

```sh
git clone --recurse-submodules https://github.com/RodoLy/HarvestMoon64BachelorsMod
cd HarvestMoon64BachelorsMod
cp /ruta/de/tu/rom.z64 mod/hm64-decomp/baserom.us.z64
bash herramientas/generar.sh
cd mod
make
RecompModTool mod.toml build
```

Si LLVM 18 no está en `/usr/lib/llvm-18/bin`, pon su carpeta en `LLVM`.

| Carpeta | Qué tiene |
|---|---|
| `mod/src` | El mod |
| `herramientas` | Los programas que generan las escenas y los textos, y las pruebas (`prueba_*.py`), que juegan las escenas sin abrir el juego |
| `datos` | Nombres que usan las escenas |

## Créditos y licencia

- [HM64RecompModTemplate](https://github.com/HarvestMoon64Recomp/HM64RecompModTemplate) y [HarvestMoon64RecompSyms](https://github.com/HarvestMoon64Recomp/HarvestMoon64RecompSyms).
- [hm64-decomp](https://github.com/harvestwhisperer/hm64-decomp), la decompilación de Harvest Moon 64.

El código va con la [GPL 3.0](LICENSE), como la plantilla. La licencia cubre solo el código de este repositorio, no el juego ni nada sacado de él. Harvest Moon 64 pertenece a sus respectivos dueños. Este es un mod hecho por fans y no tiene relación con ellos.
