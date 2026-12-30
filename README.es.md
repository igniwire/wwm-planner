# wwm-planner

[English](README.md) · **Español** · [Página del proyecto](https://igniwire.github.io/wwm-planner/es/)

Muchas builds, un inventario: wwm-planner te ayuda a hacer que encajen en **Where Winds Meet**. Es una skill para Claude y una hoja de cálculo, gratis y de código abierto.

El trabajo que antes se hacía a mano (contar líneas contra la guía, decidir qué retunear, qué biblioteca usar, qué pieza buscar) lo hace Claude siguiendo un método fijo, y la hoja lleva el registro.

## Qué hace

- Cuenta las 40 líneas de cada build contra la guía que sigue y dice a cuántos cambios está.
- Maneja varias builds y perfiles (PvE y PvP) que comparten piezas: para cada retuneo muestra qué otras builds mejoran o empeoran, con tu **orden de prioridad** como dato, y decides tú.
- Planea retuneos: qué línea cambiar, qué biblioteca usar, qué puede salir y las probabilidades de cada biblioteca.
- Corre un optimizador incluido que prueba todas las combinaciones del inventario y muestra hasta 5 opciones por build, lado a lado: cambios seguros y posibles, piezas que se mueven y todo lo que queda corto respecto de la guía (Crit, Precision, godstats), marcado. Nunca decide por ti.
- Evalúa cada pieza nueva contra **todo** el inventario, material incluido, y propone dónde va.
- Arma la lista de pasos pendientes (retuneos, búsquedas, cambios de equipo) y guarda el historial.
- Crece contigo y con el juego: la pestaña `Catalog` de la hoja lista las armas y las godstats, y Claude rearma la hoja cuando necesitas más perfiles o sale un arma nueva, sin perder nada de lo que escribiste.

## Qué incluye

| Carpeta | Contenido |
|---|---|
| `skill/wwm-planner/` | La skill (`SKILL.md`): reglas del juego y método de trabajo |
| `template/` | La hoja vacía (`.xlsx`, en inglés) con inventario, builds, pasos, historial, comparación y guías |
| `src/wwm_planner/` | El optimizador que corre la skill (Python), con su documentación en `docs/` (en inglés) |
| `tools/build_skill.py` | Arma el zip de la skill: `SKILL.md` más una copia del optimizador |

## Cómo empezar

### 1. Instalar la skill

Descarga [`wwm-planner.zip`](https://github.com/igniwire/wwm-planner/releases/latest/download/wwm-planner.zip) de la última versión. No lo descomprimas.

- **Claude (web o escritorio):**
  1. En Configuración > Capacidades, activa «Ejecución de código y creación de archivos» (o «Crear y editar archivos»): el optimizador es Python.
  2. En Explorar > Plugins, toca Agregar, elige «Subir plugin» y sube `wwm-planner.zip` tal cual. ¿No ves Plugins? Entra a Personalizar > Skills > + > Crear skill > Subir una skill.
  3. Comprueba que «Wwm planner» aparezca en Tus plugins.
  4. En una conversación nueva, escribe «Usa wwm-planner: verifica todo». Claude comprueba primero que la skill funcione y te dice su versión.

  **¿Ya la tenías instalada?** Claude no reemplaza la versión anterior: quedan las dos. Elimina la anterior en Tus plugins antes de subir la nueva. Tu hoja no se pierde.

  En Team y Enterprise, un administrador tiene que habilitar las skills y la ejecución de código. Los nombres de los menús de Claude pueden cambiar.
- **Claude Code:** las skills que subes en claude.ai se sincronizan si usas la misma cuenta (Claude Code 2.1.273 o posterior; `/skills` las muestra). También puedes descomprimir `wwm-planner.zip` en `~/.claude/skills/`.

El optimizador necesita `numpy`, `scipy` y `openpyxl` donde lo corre Claude; si faltan, Claude te avisa y te pregunta antes de verificar a mano.

Para armar el zip desde el código, con Python 3.10 o posterior, corre `python tools/build_skill.py` desde la carpeta del repositorio: genera `dist/wwm-planner.zip`. No comprimas la carpeta a mano: la skill incluye el optimizador.

### 2. Traer tus datos

No hace falta completar la hoja a mano. Trae tus datos como los tengas (tu propia hoja, un video de tu inventario, capturas de cada pieza, una lista) y Claude completa la plantilla `template/wwm-planner-sheet.xlsx` y te la devuelve en la conversación. **Revísala contra el juego**: cada pieza, cada casilla de perfil y cada guía. Claude puede equivocarse al copiar datos, y eres tú quien confirma que están bien. Después, Claude actualiza la hoja con cada cambio y te dice qué cambió.

Para completarla tú, abre la plantilla (está en inglés) en **Google Sheets**, **Excel** (2010 o posterior) o **LibreOffice**:

1. En **Summary**, escribe los nombres de tus perfiles sobre los de ejemplo (celdas verde lima, hasta 8), en orden de prioridad, y borra los de ejemplo que no uses, sin dejar filas vacías entre perfiles. El resto de la hoja los toma de ahí; un lugar sin usar queda en blanco. En la columna **Path**, elige el camino de cada build.
2. En **Guides**, carga cuántas líneas de cada tipo pide la guía de cada perfil (tienen que sumar 40).
3. En **Inventory**, carga tus piezas.

Las celdas blancas son tuyas, las verde lima van primero y las gris claro se calculan. La pestaña **How to use** explica cada parte.

### 3. Trabajar con Claude

En la primera conversación, Claude se presenta, explica cómo se trabaja y te pregunta lo que la hoja no dice (qué builds usas, qué guía sigue cada una, el orden de prioridad). Sube la última hoja que te dio Claude al empezar cada conversación.

Frases útiles (también puedes pedir las cosas con tus palabras):

| Para | Escribe |
|---|---|
| Ver cómo están todos los perfiles | «Verifica todo» |
| Saber qué hacer ahora | «¿Qué paso sigue?» |
| Antes de retunear | «Voy a retunear [pieza]» |
| Después de retunear | «Retuneé [pieza]: salió [línea]» (mejor con captura) |
| Cargar una pieza | «Pieza nueva» + captura |
| Cargar muchas piezas | «Carga las piezas de este video» + un video de tu inventario |
| Antes de un relay | «Voy a relayear [pieza]» |
| Ver un perfil | «¿Cómo está [perfil]?» |
| Cambiar una guía o la prioridad | «Cambió la guía de [build]» / «Cambia la prioridad: …» |
| Descartar una pieza | «¿Puedo reciclar [pieza]?» |

## Importante

- **Los retuneos y relays no se pueden deshacer.** Revisa siempre la vista previa del juego antes de confirmar: si no coincide con lo que dijo Claude, la vista previa manda.
- Las guías cambian con cada parche: anota de dónde sacaste cada una y su fecha.
- Las reglas del juego de la skill se armaron jugando y pueden quedar desactualizadas. Si encuentras algo que cambió, abre un *issue*.

## Aviso y responsabilidad

Proyecto hecho por fans, sin relación con los desarrolladores ni con los editores de Where Winds Meet. Los nombres del juego y sus elementos pertenecen a sus dueños.

Esta skill y la plantilla se ofrecen **tal como están, sin garantías de ningún tipo**. Las recomendaciones de Claude pueden tener errores, y las reglas del juego pueden cambiar con cada parche. **Cada jugador decide qué hacer en su cuenta y lo hace bajo su propia responsabilidad.** El autor no se hace responsable por recursos gastados, piezas perdidas, retuneos o relays no deseados, ni por ningún otro daño o pérdida que resulte de usar este proyecto.

## Licencia

[MIT](LICENSE) © 2026 igniwire. El texto legal de la licencia está en inglés.
