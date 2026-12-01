# wwm-planner

[English](README.md) · **Español**

Una skill para Claude y una hoja de cálculo para armar y mantener builds de equipo en **Where Winds Meet** cuando varias builds comparten el mismo inventario.

El trabajo que antes se hacía a mano (contar líneas contra la guía, decidir qué retunear, qué biblioteca usar, qué pieza buscar) lo hace Claude siguiendo un método fijo, y la hoja lleva el registro.

## Qué hace

- Cuenta las 40 líneas de cada build contra la guía que sigue y dice a cuántos cambios está.
- Maneja varias builds y perfiles (PvE y PvP) que comparten piezas: para cada retuneo muestra qué otras builds mejoran o empeoran, con tu **orden de prioridad** como dato, y decides tú.
- Planea retuneos: qué línea cambiar, qué biblioteca usar y qué puede salir.
- Evalúa cada pieza nueva contra **todo** el inventario, material incluido, y propone dónde va.
- Arma la lista de pasos pendientes (retuneos, búsquedas, cambios de equipo) y guarda el historial.

## Qué incluye

| Carpeta | Contenido |
|---|---|
| `skill/wwm-planner/` | La skill (`SKILL.md`): reglas del juego y método de trabajo |
| `plantilla/` | La hoja vacía (`.xlsx`) con inventario, builds, pasos, historial, comparación y guías |

## Cómo empezar

### 1. Instalar la skill

- **Claude (web, escritorio o app):** comprime la carpeta `skill/wwm-planner` en un `.zip` y súbela en la sección de Skills de la configuración de Claude.
- **Claude Code:** copia la carpeta `skill/wwm-planner` a `~/.claude/skills/`.

### 2. Preparar la hoja

Abre `plantilla/wwm-hoja-de-builds.xlsx` en **Google Sheets** o **Excel 365**. Usa funciones nuevas (`FILTER`, `HSTACK`, `CHOOSEROWS`) que no funcionan en versiones antiguas de Excel ni en todas las de LibreOffice.

1. En **Resumen**, cambia los nombres de los perfiles (celdas amarillas) por los tuyos, en orden de prioridad. El resto de la hoja los toma de ahí.
2. En **Guías**, carga cuántas líneas de cada tipo pide la guía de cada perfil (tienen que sumar 40).
3. En **Inventario**, carga tus piezas o pídele a Claude que las cargue desde capturas.

La pestaña **Cómo usar** explica cada parte.

### 3. Trabajar con Claude

Pídele, por ejemplo:

- «Revisa mis builds y dime a cuántos cambios está cada una.»
- «Me salió esta pieza, ¿sirve para algo?» (con una captura)
- «¿Qué retuneos puedo hacer hoy?»

Antes de armar nada, Claude te va a preguntar qué builds usas, qué guía sigue cada una y el orden de prioridad.

## Importante

- **Los retuneos y relays no se pueden deshacer.** Revisa siempre la vista previa del juego antes de confirmar: si no coincide con lo que dijo Claude, la vista previa manda.
- Las guías cambian con cada parche: anota de dónde sacaste cada una y su fecha.
- Las reglas del juego de la skill se armaron jugando y pueden quedar desactualizadas. Si encuentras algo que cambió, abre un *issue*.

## Aviso y responsabilidad

Proyecto hecho por fans, sin relación con los desarrolladores ni con los editores de Where Winds Meet. Los nombres del juego y sus elementos pertenecen a sus dueños.

Esta skill y la plantilla se ofrecen **tal como están, sin garantías de ningún tipo**. Las recomendaciones de Claude pueden tener errores, y las reglas del juego pueden cambiar con cada parche. **Cada jugador decide qué hacer en su cuenta y lo hace bajo su propia responsabilidad.** El autor no se hace responsable por recursos gastados, piezas perdidas, retuneos o relays no deseados, ni por ningún otro daño o pérdida que resulte de usar este proyecto.

## Licencia

[MIT](LICENSE) © 2026 intelliwire. El texto legal de la licencia está en inglés.
