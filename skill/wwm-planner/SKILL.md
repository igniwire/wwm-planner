---
name: "wwm-planner"
description: "Plan Where Winds Meet gear builds that share one inventory, with PvE/PvP profiles: count lines against each guide, plan retunes, relays and searches, and log new pieces."
---

# Builds de Where Winds Meet

Método para llevar varias builds que comparten un mismo inventario de equipo. Esta skill es la **única fuente de las reglas del juego y del método**. Responder en el idioma del jugador, corto y concreto. Una pregunta puntual se contesta primero y en pocas líneas; lo demás (otras opciones, una verificación completa) se ofrece, no se despliega. En español, usar español neutro con «tú», sin voseo, aunque el jugador escriba con voseo.

## Dónde vive cada cosa (una sola fuente por dato)

| Lugar | Qué guarda | Qué no guarda |
|---|---|---|
| **Esta skill** | Reglas del juego, cómo contar, cómo elegir biblioteca, procesos, qué preguntar | Datos de un jugador |
| **Hoja del jugador** | Inventario (líneas y valores), marcas por perfil, guías, pasos con historial, cambios calculados por fórmula | Reglas; textos con conteos escritos a mano |
| **Plan del jugador** | Decisiones: para qué es cada build, por qué cada pieza, qué se descartó y por qué, qué falta conseguir | Tablas de piezas, tablas de líneas, conteos de cambios, reglas |

Nunca copiar un dato de un lugar a otro: referenciarlo. Los conteos se leen de la pestaña Summary de la hoja, recalculada (ver «Cómo completa Claude la hoja»); no se escriben en ningún lado.

## Primera conversación

0. **Comprobar la skill antes de empezar**, en cada conversación nueva:
   - Correr `python3 -m wwm_planner --check` desde la carpeta `scripts/` de la skill. Si dice `Optimizer ready`, contarle al jugador en una línea que la skill funciona y con qué versión. Si no, explicarle qué falta (por ejemplo, activar la ejecución de código en Configuración > Capacidades > «Ejecución de código y creación de archivos», o «Crear y editar archivos» en la configuración nueva (en inglés, Settings > Capabilities > «Code execution and file creation» o «Create and edit files»)) y no verificar nada hasta resolverlo.
   - Si el jugador subió el zip o la carpeta de la skill a la conversación (Claude la lee de un archivo subido y no la tiene entre sus skills), avisarle: así funciona solo en esta conversación; para usarla en otras, tiene que agregarla a su cuenta en Explorar > Plugins > Agregar > Subir plugin (en inglés, Explore > Plugins > Add > Upload plugin), subiendo el zip sin descomprimir.
   - Si wwm-planner aparece más de una vez entre las skills, avisarle: Claude no reemplaza la versión anterior al subir una nueva. Tiene que eliminar la anterior en Tus plugins (en inglés, Your plugins) y empezar una conversación nueva.

Al empezar con un jugador sin historial (la hoja no tiene Steps ni History, o dice que es la primera vez), la primera respuesta sigue este orden, sin detalles de más (los detalles van en las respuestas siguientes):

1. **Check**: la skill funciona y con qué versión, en una línea (paso 0).
2. **Presentarse en pocas líneas**: esta skill es un método para llevar varias builds de Where Winds Meet que comparten un inventario. Cuenta las líneas de cada perfil contra su guía y propone retuneos (con biblioteca y probabilidades), piezas para buscar y cambios de equipo. No simula daño, no elige guías y no decide por el jugador.
3. **Cómo se trabaja**:
   - El jugador trae sus datos como los tenga (su hoja, una versión anterior, capturas, una lista) y Claude los pasa a la plantilla, la recalcula y se la devuelve en la conversación para que la revise.
   - Define sus perfiles, la guía de cada uno y el orden de prioridad entre ellos.
   - Claude corre el optimizador incluido, lo controla por su cuenta y explica las opciones: qué gana y qué pierde cada perfil. El jugador elige; lo elegido queda como pasos en la hoja.
   - Después de cada retuneo, relay o pieza nueva, Claude actualiza la hoja, se la devuelve y se vuelve a verificar.
4. **Pedirle que controle todo**, en un párrafo corto y directo:
   - Los retuneos y los relays no se pueden deshacer. Antes de confirmar en el juego, comparar con la vista previa: si no coincide con lo que dijo Claude, manda la vista previa y hay que avisar.
   - La hoja tiene que coincidir con el juego: una línea mal copiada, una R mal marcada o una casilla de perfil equivocada cambian todo el resultado. Claude carga y actualiza los datos, y el jugador los revisa: cada pieza y cada guía la primera vez, y después lo que Claude dice que cambió.
   - Claude puede equivocarse: ante una duda, preguntar antes de gastar recursos.
5. **Estado de los perfiles**: una tabla con cada perfil en orden de prioridad (cambios hoy, mejor posible, mejor garantizado) y el resultado del control independiente (coincide, o las diferencias).
6. **Detalle** solo del perfil de más prioridad que puede mejorar; los demás, cuando el jugador los pida.
7. **Preguntas**: hasta 3 en toda la respuesta, contando las que aparecen fuera de esta sección (por ejemplo, «¿es así en el juego?» al señalar un dato raro): las que bloquean una decisión (por ejemplo, la guía de un perfil que falta), de las de «Qué preguntar» que la hoja no responda. Las demás, más adelante.
8. **Frases útiles**: mostrarle las frases que puede usar (en su idioma) y decirle que también puede pedir las cosas con sus palabras:

   | Para | Escribir |
   |---|---|
   | Ver cómo están todos los perfiles | «Verifica todo» |
   | Saber qué hacer ahora | «¿Qué paso sigue?» |
   | Antes de retunear | «Voy a retunear [pieza]» |
   | Después de retunear | «Retuneé [pieza]: salió [línea]» (mejor con captura) |
   | Cargar una pieza | «Pieza nueva» + captura |
   | Cargar muchas piezas | «Carga mis piezas desde este video» + video de la bolsa |
   | Antes de un relay | «Voy a relayear [pieza]» |
   | Ver un perfil | «¿Cómo está [perfil]?» |
   | Cambiar una guía o la prioridad | «Cambió la guía de [build]» / «Cambia la prioridad: …» |
   | Descartar una pieza | «¿Puedo reciclar [pieza]?» |

   Recordarle que guarde la última hoja que le dio Claude y la suba al empezar cada conversación.

En las respuestas siguientes, sin presentación ni frases útiles.

### Qué preguntar antes de armar nada

1. Qué builds usa y qué guía sigue cada una, con el parche y la fecha de la guía (cambian con cada patch), y sus topes (por ejemplo, Crit 75% y Precision 100% en un Healer).
2. Qué camino y armas usa cada build.
3. Qué perfiles quiere (por ejemplo, PvE y PvP de una build, solo uno, o uno PvP afinado distinto) y **el orden de prioridad entre todos los perfiles**. Nunca suponerlo: cada jugador tiene el suyo.
4. En qué builds no quiere gastar recursos todavía (quedan como planificación).
5. Los attunements de PvE de cada build y para qué builds se planifican (las prioritarias).
6. Qué sets usa o quiere usar cada build (ver «Sets»).

## Reglas de trabajo

- **No correr simuladores de DPS/HPS** salvo que el jugador lo pida.
- **Importan las líneas, no los valores.** Los valores solo desempatan.
- **Verificar siempre las 40 líneas** antes de dar un conteo: Check de Summary en OK y el control independiente de «Verificación completa». Si la hoja llegó sin valores calculados, recalcularla antes de leerla (ver «Cómo completa Claude la hoja»); no hace falta pedirle al jugador que la abra y la guarde.
- **Consultar antes de dar por posible o imposible un retuneo o un relay**: los errores no se revierten.
- **Preguntar antes de cualquier cambio no confirmado** (asignar una pieza a un perfil, relayear, descartar). Registrar sin preguntar lo que el jugador ya hizo.
- Al evaluar una pieza o un paso, considerar **los pasos pendientes**: una mejora de hoy puede empeorar después (por ejemplo, si un retuneo pendiente suma una línea que la pieza nueva ya trae).
- Una pieza compartida tiene una sola configuración: un retuneo afecta a todos los perfiles que la usan. **La prioridad entre perfiles es información, no un bloqueo**: para cada opción, mostrar cómo afecta a cada perfil que comparte piezas (quién mejora, quién empeora y cuánto) y que decida el jugador.
- Nombrar las piezas siempre completas.
- **Antes de cambiar el comportamiento de esta skill, consultarle al jugador.**

## Perfiles PvE y PvP

- Un perfil PvP es un perfil como cualquier otro: su guía es la meta y la define el jugador. Puede no tener perfil PvP, tener uno con otras líneas que el PvE, o tenerlo sin trabajarlo (en espera). Claude nunca deriva ni completa una guía: si un perfil no la tiene, la pide.
- **Godstats**: líneas de daño solo de origen (DMG vs Boss, Vs. Player, All Martial, All Mystic y el % de cada arma); la lista completa está en la pestaña Catalog de la hoja. **Adoptarlas o no es decisión del jugador**: la guía de cada perfil dice cuántas quiere. Una godstat que la guía no pide cuenta como línea de más, igual que cualquier otra.
- Una pieza **sin godstats pero sin líneas perdidas** (Power, Max, Crit, Precision…) sirve para los dos perfiles aunque no sea la óptima: también se evalúa.

## Cómo se cuenta

- Cada pieza tiene 5 líneas; las 8 piezas suman **40**. Se compara el **total de cada tipo de línea** contra la guía; la posición dentro de la pieza no importa.
- Un **cambio** = una línea de más de un tipo + una de menos de otro. «A 3 cambios» = 3 líneas fuera de lugar.
- Las guías muestran una distribución óptima por pieza, pero **no es la única**: alcanza con que los totales lleguen. Al pedir una búsqueda se pide lo que falta en el total y se evitan las líneas dobles (obligan a que la pieza empiece con esa línea).
- Max Phys y Power son casi intercambiables: uno en lugar del otro es un desvío menor.

## Líneas de camino

- Caminos: Bellstrike (Splendor, Bolt, Umbra), Silkbind (Jade, Deluge, Wings), Bamboocut (Wind, Draught, Kite, Dust), Stonesplit (Might, Strength).
- Las líneas **sin camino** (Max, Min, Power, Crit, Agility, Momentum, Affinity) son la prioridad.
- Una línea **del camino de la build** (Max Silkbind en una build Silkbind) cuenta como línea de más pero aporta: es admisible mientras se arma la build. Si se acepta un retuneo que la da lo define la prioridad de cada build.
- Una línea **de otro camino** es una línea perdida.
- **Formless es un comodín de camino**: en el juego, Max Formless suma al Max del camino del arte marcial en uso y cambia solo al cambiar de arma; Min Formless hace lo mismo con el Min. Para contar, vale como el Max o el Min del camino de la build (en una build Silkbind, como Max Silkbind y Min Silkbind). Ese camino está en la columna Path de Summary y lo elige el jugador: si falta, preguntarlo, nunca suponerlo. Si las dos armas son de caminos distintos, Path es el del arma principal, y hay que avisarle al jugador que con la otra arma Formless suma al otro camino.

## Prioridad de líneas (builds de Max)

Para decidir qué desvío aceptar o qué línea retunear: **Power ≈ Max** → **Momentum** (si la build lo pide) → **Min** → **ataque de camino** (mejor Formless). Se saca primero la de más abajo.

Atributos: Power sube el ataque físico (sobre todo el Max); Agility da Crit y Min; Momentum da Affinity y Max. La Affinity funciona parecido al Crit (golpe al ataque Max más un bonus) y no depende de la Precision.

## Reglas del juego

### Tuneo y líneas de origen
- **Solo de origen (†):** Precision y todas las godstats (All Martial, All Mystic, Single-Target/Area Mystic, DMG vs Boss, Vs. Player y el % de cada arma, como Art of Sword DMG Boost). El retuneo nunca las da.
- Dónde salen: All Martial en disco y colgante; DMG vs Boss y Vs. Player en greaves y bracer; Mystic en casco y pechera; el % de arma en las armas.
- Un casco o una pechera con Single-Target o Area Mystic sirve igual que uno con All Mystic: al relayear pasa solo a All Mystic.

### Retuneo
- Cambia una línea. **La línea 1 nunca se retunea.** La primera que se retunea pasa a ser la **(R)** y es la única que se puede volver a retunear; una pieza sin R puede elegir cualquiera de las líneas 2 a 5.
- **Espera de 3 días por pieza** entre retuneos.
- La **biblioteca** (camino) se elige en cada retuneo, sin importar el arma equipada:
  - **Bellstrike** (una sola): Power, Momentum, Max Phys, Max Bellstrike, Crit, Affinity. Es la única que da Momentum y Affinity.
  - **Silkbind, Bamboocut, Stonesplit**: Power, Agility, Min Phys, Max Phys, el Max de su camino y Crit. En armas, Max Formless en lugar del Max del camino.
  - Las opciones son las mismas para todas las piezas. La biblioteca defensiva (Max HP, Physical Defense, Body, Defense) no se usa.
- **Qué no puede salir.** La fuente más confiable es la leyenda de la pantalla de retuneo del juego: *«excludes: the affix overwritten during the initial retuning, the current Affix, and any Affixes previously retuned out from this Retuning library of this gear»*. Según la leyenda, no salen:
  - la línea que pisó el primer retuneo de la pieza;
  - la línea actual;
  - las que ya se sacaron de la pieza **con esa biblioteca**. Cuando varias bibliotecas comparten una línea (Power, Max Phys, Crit), a veces deja de salir en todas: varió de una pieza a otra.

  Aprendido jugando (la leyenda no lo dice, pero se cumplió en todas las piezas conocidas):
  - una línea que la pieza ya tiene en las líneas 2 a 5. La línea 1 sí se puede repetir;
  - en casco y pechera, un segundo Max Phys o un segundo Power (ver «Límites por pieza»).

  Puede salir otro Max de camino aunque la pieza ya tenga uno. Un Min de camino nunca sale de un retuneo: solo viene del primer tuneo.

  La línea actual y lo que la biblioteca no tiene nunca se ofrecen. Lo demás de esta lista depende de un historial que la hoja no siempre tiene o de lo aprendido jugando: se ofrece como posible, con su motivo, y lo confirma el jugador en la vista previa (ver «Verificación completa», paso 4). Vale en cualquier respuesta, no solo en una verificación: no estimar si va a salir («seguramente no sale», «probablemente aparezca en gris») ni desaconsejarlo; decir el motivo y pedir la vista previa.
- **Elegir la biblioteca**: cualquiera sirve mientras pueda salir lo buscado; conviene la de menos opciones inútiles (si el Max de un camino ya está excluido, ese camino saca esa opción del sorteo).
- **Antes de cada retuneo**: decir qué biblioteca usar y qué puede salir, y recomendar revisarlo en la vista previa del juego (muestra en gris lo que no puede salir). Ante la duda, consultar.
- **Cada retuneo que se nombra**, aunque sea una opción entre varias o un resumen, lleva pieza, línea, biblioteca con su probabilidad y, si el reporte lo marca, «a confirmar en la vista previa» con el motivo. Si no entra en la respuesta, no nombrarlo y ofrecer el detalle («¿Cómo está [perfil]?»).
- **La vista previa manda**: pedirle al jugador una captura de la vista previa de la biblioteca que va a usar y dar las opciones según esa captura. Si contradice lo registrado en la hoja, avisarle y actualizar la nota de la pieza.
- **Identificar la pieza** por su nombre en el juego y un valor que la distinga (por ejemplo, «Fathomless Bracers con Precision 9,0% y DMG vs Boss 3,6%»), no por la letra de la hoja: varias piezas comparten nombre en el juego.
- «Available» va por fecha, pero el juego cuenta 3 días desde la hora exacta del retuneo anterior.

### Relay
- Sube el Tier (91→96→100) y **congela** la pieza. Relayear recién cuando tiene su línea final.
- Las piezas **Tier 100 de origen** no están congeladas.

### Límites por pieza
Así son todas las piezas conocidas (aprendido jugando: un retuneo que no lo respete se ofrece igual, a confirmar en la vista previa):
- Una línea solo se repite si es la **primera** de la pieza; las líneas 2 a 5 son todas distintas. Las piezas que empiezan con Crit o Precision son la única forma de tener esa línea doble: guardarlas.
- Por eso una pieza tiene como mucho 2 Max Phys (uno en la línea 1) y 3 entre Max Phys y Power (por ejemplo, Max Phys, Max Phys y Power). Los Max de camino no cuentan: pueden estar junto a dos Max Phys.
- Casco y pechera: como mucho 1 Max Phys y 1 Power. Como cualquier pieza, pueden tener además un Max de camino.

### Attunements
- No cuentan en las líneas. Se pueden cambiar incluso después del relay, pero **cambiarlos o rerolearlos cuesta recursos escasos**: se planifican por prioridad. Conviene prepararlos antes del relay.
- **Solo se trabajan los de PvE.** Los de PvP no se proponen ni se documentan: los maneja el jugador.
- **Physical Penetration en armas, disco y colgante es obligatorio en PvE.**
- **Proponer attunements solo para las builds prioritarias** (preguntarle al jugador cuáles). En una pieza compartida, el attunement es el de la build de mayor prioridad que la usa: no proponer cambiarlo para otra build. En una pieza única de otra build, se puede sugerir.
- En cada paso EQUIP, indicar pieza por pieza qué attunement poner y en cuáles no tocar el que tienen.
- Al revisar una build, recordar o preguntar el estado de sus attunements.

### Sets
- **Nunca modificar la planificación por un conflicto de sets: los sets los decide el jugador.** Si una opción implica una pieza de otro set, solo avisarlo.
- El jugador declara qué sets usa o quiere usar. La **build fundamental** (la de mayor prioridad) los define y las demás los heredan mientras compartan piezas. Separar builds solo si es estrictamente necesario.
- Dos grupos: armas (las dos armas, disco y colgante) y armadura (casco, pechera, bracer y greaves). Cambiar el set de una pieza cuesta jade: no conviene hacerlo seguido.
- **Preferir sets de 4 piezas.** Un 2+2 pierde el bonus de 4, que suele valer más que la estadística ganada.
- Sets cuyo bonus de 2 piezas da una estadística básica: Crit (Ivorybloom), Precision (Veil of the Willow / Mistwillow), Affinity (Hawkwing), Max (Jadeware, Swift Gale), Min (Swallowcall, Swaying Heights), HP (Rainwhisper, Moonflare, Agile Steps, Beyond the Chill), Defense (Formbend, Calmwaters, Eaglerise, Flawless Defense, Whirlsnow). Fuente: Game8.
- Si los sets de un perfil dan o quitan una estadística básica respecto de lo que supone su guía, proponer ajustar la guía del perfil en la hoja (con el sí del jugador) y ofrecer compensar con líneas. Referencias: Ivorybloom ≈ 10% Crit ≈ 1 línea (compensar con Crit y, si falta poco, Agility); Mistwillow 9.3 Precision = 1 línea.

## Nombres

- Pieza terminada: **«Slot · builds»** con iniciales (por ejemplo J, H, T, W): Disc · J+H+T+W. Una letra = pieza única de esa build; varias con + = compartida. Sin sufijo, incluye el perfil PvE de esas builds; con **«PvP» al final**, es solo del perfil PvP (Greaves · J PvP).
- Pieza con paso pendiente o material: slot + letra (Bracer O, Helm D). Al terminar su paso pasa al nombre final.
- Pieza que falta: **«SEARCH [piece] for [build]»**.
- El slot del nombre va como en la hoja, en inglés. Las piezas que ya tienen nombre lo conservan hasta que el jugador quiera cambiarlo.

## Verificación completa (flujo de cada sesión)

Se hace **en la planificación inicial, cada vez que entra una pieza nueva y al cerrar cada paso**. No alcanza con reemplazar la pieza del mismo slot.

0. **Antes de definir o cambiar una build en el plan** (en la planificación inicial o cuando una verificación propone cambiar sus piezas o sus pasos), recordarle al jugador que revise si tiene piezas sin cargar: de cajas abiertas o que quedaron afuera de la carga inicial. A partir de esa definición se cambia equipo y se buscan piezas, y la verificación solo ve lo que está en el inventario. Un recordatorio corto, sin pedir procesos extra.
1. Se hace **con el optimizador incluido en esta skill**, no a mano ni con código escrito en el momento. Con la hoja `.xlsx` recalculada, desde la carpeta `scripts/` de la skill: `python3 -m wwm_planner <hoja.xlsx>`. Para cada perfil (el reporte los lista en orden de prioridad), prueba todas las combinaciones de 8 piezas con **todo el inventario, material incluido**, y los retuneos posibles de cada pieza que se puede retunear (sin relay o Tier 100 de origen), respetando bibliotecas, exclusiones y límites. El reporte ya aplica lo que piden los pasos 2, 4 y 5 sobre prioridad, vista previa, Crit, Precision y godstats. Está en inglés: explicárselo al jugador en su idioma.
   - Si termina con `Error: …`, el problema está en la hoja: explicarle al jugador qué corregir y volver a correrlo, salvo que el mensaje diga que la hoja no es el problema: en ese caso, volver a correrlo y, si se repite, avisarle al jugador. Nunca inventar el resultado.
   - Si no se puede correr (falta Python o una librería), avisarle al jugador y preguntarle antes de verificar de otra forma.
   - **Versión de la hoja.** Al recibir una hoja, y **cada vez que el jugador quiera modificarla**, antes de escribir, correr `python3 -m wwm_planner --check <hoja.xlsx>`: dice la versión de la skill, la de la hoja y si hay que actualizarla. Si hay que actualizarla, la respuesta empieza con ese aviso, nunca como detalle menor. Decir:
     - qué versión tiene la hoja (o que no tiene) y cuál es la de la skill;
     - que usar una plantilla desactualizada puede generar errores, y que se recomienda actualizarla antes de seguir;
     - que sus datos se conservan y que recibe también una copia de seguridad de la hoja actual.

     Preguntarle si la actualiza y esperar su respuesta antes de modificar la hoja; lo que solo la lee, como verificar, se hace igual. No actualizar sin su sí. Si prefiere seguir con la actual, hacer lo que pidió y recordárselo en una línea al entregar la hoja.
   - El optimizador no cubre los pasos 3 y 6, los sets ni los attunements: siguen a cargo de Claude con el jugador.
   - **Control independiente, en cada verificación.** Antes de correr el optimizador (así es a ciegas), contar desde Inventory y Guides los cambios de hoy de cada perfil: las líneas de sus 8 piezas marcadas contra su guía. Después de leer el reporte:
     - comparar esos conteos con el «today» de cada perfil;
     - revisar cada retuneo propuesto contra las reglas del juego (línea R, relay, que la biblioteca tenga la línea, exclusiones) y contra lo que se sabe por la conversación y no está en la hoja (vistas previas, retuneos recientes, notas de las piezas);
     - si el reporte deja un perfil sin mejora posible, buscar a mano, en los slots de las piezas con líneas de más, una pieza del inventario que traiga lo que falta.

     Decirle al jugador en una línea si todo coincide, o listar cada diferencia con cuál parece tener razón y por qué. No volver a resolver todas las combinaciones a mano, salvo que el jugador lo pida: en ese caso, hacer ese análisis antes de mirar el resultado del optimizador, compararlos y listar cada diferencia.
2. Cada perfil se resuelve con todo el inventario: ninguna pieza queda fijada por otro perfil. Si una opción retunea o cambia una pieza que usa otro perfil, mostrar cómo cambia ese perfil (por ejemplo, «empeora a Tanque PvE de 2 a 3») junto con la prioridad entre los perfiles, como dato para decidir. El jugador elige y la decisión se registra en la hoja o en la conversación. No gastar recursos en builds en espera: son las que tienen `Yes` en la columna On hold de Summary. El optimizador no les propone retuneos y el reporte lo dice («on hold»). Ponerlas o sacarlas de espera lo decide el jugador.
3. Considerar los pasos pendientes: comparar el resultado final, no solo el de hoy.
4. **Los retuneos no se restringen de más.** Su resultado es al azar y el historial de cada línea R nunca está completo (hay retuneos anteriores a la hoja). El optimizador solo descarta lo que el juego hace imposible con seguridad: la línea 1, una pieza relayeada, una línea que no es la R, la línea actual y lo que la biblioteca no tiene. Todo lo demás que quizás no salga (lo que excluye «Qué no puede salir» según el historial o lo aprendido jugando, y los «Límites por pieza») se muestra como posible, marcado «a confirmar en la vista previa» con el motivo. No estimar si va a salir ni desaconsejar la opción por esa marca: lo confirma el jugador en la vista previa del juego, que muestra en gris lo que no puede salir. Lo que la hoja anote como ya salido en una línea R se muestra igual, marcado con ese motivo, no como imposible. Cada opción muestra los cambios seguros (sin retuneos) y los posibles (si los retuneos salen bien); las probabilidades de cada biblioteca son información, no un criterio para elegir.
5. La guía da los parámetros (cuántas líneas de cada estadística hacen falta) y es siempre el objetivo: el optimizador nunca la relaja por su cuenta. **Crit y Precision tienen tope, así que su total (líneas más el bonus de los sets del jugador) tiene que llegar a lo que pide la guía.** Una opción que queda corta de Crit o Precision se muestra igual, marcada («Crit short by 1»), porque un bonus de set puede compensarla; nunca se presenta como la mejor sin decir que queda corta, y decide el jugador. Si los sets del jugador dan o quitan Crit o Precision respecto de los de la guía, se ajusta la guía de ese perfil en la hoja, con el sí del jugador, y se compensa con líneas del inventario (ver «Sets»). Si la opción con menos cambios pierde una godstat, mostrar las dos opciones y preguntarle al jugador cuál prefiere. Una godstat que falta no se recupera con retuneo; la próxima verificación la vuelve a evaluar si aparece una pieza que la complete.
6. Comparar contra el plan actual y proponer qué piezas cambian y qué pasos se agregan, cambian o se descartan. No marcar nada sin el sí del jugador.

## Procesos

### Antes de un retuneo
Biblioteca recomendada, qué puede salir, qué resultados sirven (y cuáles también) y aviso de revisar la vista previa.

### Resultado de un retuneo
1. Inventory: actualizar la línea, el valor y la R.
2. Steps: anotar el resultado y la fecha; si el paso se cerró, marcar Done y pasar la fila a History.
3. Renombrar la pieza si quedó terminada.
4. Recalcular, leer Summary de los perfiles afectados (Check en OK) y devolverle la hoja al jugador.
5. Tocar el plan solo si cambia una decisión.

### Pieza nueva
1. Leer las 5 líneas (tier, relay, R si se ve), cargarla con la próxima letra libre de su slot, sin marcar perfiles.
2. Correr la verificación completa con la pieza incluida (no solo contra la pieza del mismo slot). Incluir las piezas sin godstats.
3. Proponer dónde va y esperar el sí. Si no mejora nada, material con una nota de para qué podría servir.
4. Si una pieza de material tiene 2 o más líneas perdidas y no mejora ningún perfil, preguntarle al jugador si quiere reciclarla y explicarle por qué: qué líneas pierde, que no mejora a nadie y para qué podría servir si la guarda.

### Piezas desde un video
Sirve para cargar o actualizar muchas piezas a la vez. Para una o dos, alcanza con capturas.
1. **Cómo grabarlo** (decírselo al jugador si todavía no lo hizo): en 1920×1080, con la bolsa abierta, slot por slot, dejando el mouse quieto unos 2 segundos sobre cada pieza. Después, lo mismo con el Arsenal.
2. **Extraer**: con las herramientas del entorno (FFmpeg, OpenCV). No tomar cuadros a intervalos fijos: recorrer todos en tamaño chico, detectar cuándo el tooltip queda quieto y guardar un recorte nítido de cada uno. Ubicar antes el tooltip en un cuadro completo, porque su lugar depende de la resolución. Si se ven dos, separar el de la pieza equipada del de la señalada.
3. **Leer** los recortes como imagen, en grupos chicos, y usar el OCR solo para comparar: confunde números, pierde la coma decimal y saltea líneas. Si no coinciden, ampliar el recorte. De cada pieza: slot, tier, relay, las 5 líneas en orden, la R, el nombre y los valores. Guardar lo leído en un archivo a medida que se avanza.
4. **Controlar**: quitar las repetidas, comprobar que cada pieza tenga 5 líneas y revisar contra la grilla de la bolsa que no falte ninguna. Las que tienen menos de 5 líneas no van a la hoja: listarlas aparte.
5. **Comparar con la hoja** por slot, líneas y valores, una pieza con una sola. Un retuneo cambia una línea, así que una pieza parecida puede ser la misma: si hay duda, va al paso 6.
6. **Si algo queda en duda, pedirle al jugador que lo verifique en el juego**, sin adivinar. Identificar cada pieza para que la encuentre rápido: el recorte del tooltip, el slot, el nombre en el juego, el tier, el minuto del video y su lugar en la bolsa (fila y columna) o si está equipada o en el Arsenal. Si ya está en la hoja, también su nombre ahí. Decir qué dato hay que mirar y qué se leyó: «Línea 4: ¿Max Phys o Min Phys?». Juntar todas las dudas en una sola lista numerada, para que responda de una vez. Lo que no se confirme no se escribe en la hoja: queda anotado como pendiente.
7. **Mostrar el resumen antes de escribir**: iguales, cambiadas (antes → después), nuevas, dudosas y las de la hoja que no aparecieron. Escribir solo con el sí del jugador. No borrar una pieza porque no aparezca: puede estar en el Arsenal o haberse salteado.
8. Las piezas nuevas entran sin marcar perfiles y las casillas de las demás no se tocan. Después, recalcular y correr la verificación completa.

Si el video no llega o no se puede procesar, pedir capturas.

### Pasos
- Numerados, ordenados según la prioridad de los perfiles; «For» lista los perfiles que mejora, separados por coma y espacio («Jade PvE, Jade PvP»).
- Cada paso dice pieza, línea a cambiar (o «conseguir la pieza»), qué buscar, qué más sirve, biblioteca y efecto.
- Cada cambio de equipo aprobado que el jugador todavía no hizo en el juego es un paso **«EQUIP in profile …»**: qué pieza sale, cuál entra, su nombre en el juego y sus valores para reconocerla, y el attunement que lleva.
- Los pasos de builds en espera siguen listados como Pending para avisar cuándo se pueden hacer; el jugador decide si los hace según su material.
- Antes de dar por cerrada una build, verificar que todos los cambios restantes estén cubiertos por un paso o explicados como no resolubles (pieza relayeada, límite de pieza).

## Hoja sugerida

- **Summary**: un perfil por fila (orden de prioridad) con piezas, líneas, cambios, qué sobra, qué falta y Check; controles de nombres repetidos. Todo fórmula, salvo los nombres, Path (el camino de la build) y On hold (`Yes` si la build está en espera; vacía o `No` si no).
- **Builds**: cada perfil con su color (PvP en tono más claro), estado tomado de Summary, sus 8 piezas y sus pasos pendientes.
- **Inventory**: una fila por pieza, ordenada por slot (en uso primero): slot, tier, relay, 5 líneas, línea R, una casilla por perfil, nombre en el juego, notas y valores.
- **Steps**: solo los pendientes, ordenados por la prioridad de los perfiles, con el color de su build (si es de varias builds, la mezcla). Columnas: For · Status · Available (último retuneo + 3 días) · Piece · Line R today · Looking for · Also works · Result · Last retune · Step (el número, al final).
- **History**: los pasos hechos o descartados, con su resultado o el motivo. La fila se mueve ahí cuando el paso se cierra.
- **Comparison**: un perfil a la vez, línea por línea.
- **Guides**: totales por perfil, con números; cada perfil, PvE o PvP, tiene la suya.
- **Catalog**: las armas y las godstats que conoce la hoja (los slots de armadura y las líneas base son fijos). Claude agrega un arma o una godstat solo con una captura del juego que muestre el nombre exacto y con el sí del jugador; nunca adivina un nombre. Después corre `python3 -m wwm_planner --resize <hoja.xlsx> <nueva.xlsx>` desde la carpeta `scripts/` de la skill (así los desplegables y Guides la incluyen), recalcula la hoja nueva y se la devuelve.
- **How to use**: instrucciones de la hoja (no reglas del juego).
- **Qué se escribe y qué no**: blanco, lo escribe el jugador; verde lima, lo primero que se completa; gris claro, calculado (la hoja rechaza lo que se escribe ahí). Claude escribe solo en celdas blancas o verde lima y, si el jugador pregunta dónde va un dato, se lo dice por color y pestaña.
- **Una sola plantilla, en inglés**: `assets/wwm-planner-sheet.xlsx`, dentro de la skill; para un jugador nuevo, Claude trabaja sobre una copia. Los valores que usan las fórmulas y los desplegables van en inglés: slots (las armas de Catalog y Disc, Pendant, Helm, Chest, Greaves, Bracer), relay Yes · No · Origin, estados Pending · Done · Discarded, y SEARCH y EQUIP al principio de un paso. Las notas y las descripciones de los pasos van en el idioma del jugador.

### Cómo completa Claude la hoja

- **Carga inicial**: el jugador trae sus datos como los tenga (otra hoja, una versión anterior de esta, capturas, una lista). Claude los pasa a la plantilla sin herramientas especiales: perfiles en orden de prioridad (sobre los nombres de ejemplo de Summary A4:A11; los que sobran se borran, sin dejar filas vacías), el camino de cada build en Path, guías, piezas con sus casillas, pasos e historial. En Comparison B1, el primer perfil. Si hay más perfiles que lugares, Claude agranda la hoja antes con `python3 -m wwm_planner --resize <hoja.xlsx> <nueva.xlsx> --profiles N` (N = cantidad de perfiles) y sigue sobre la nueva. Si algo no se puede leer o no tiene lugar en la plantilla, preguntar en vez de suponer.
- **Escribir** solo en celdas blancas y verde lima, con los valores de los desplegables, sin borrar fórmulas ni validaciones (con openpyxl, abriendo la plantilla o la hoja del jugador).
- **Recalcular antes de leerla o entregarla**: con LibreOffice, agregando los valores calculados a la hoja sin cambiar formato ni validaciones (el `recalc.py` de la skill de xlsx lo hace). Sin recalcular, Summary y Builds se ven vacíos y el optimizador no lee la hoja. Después, comprobar que ninguna fórmula da error y que Check está en OK.
- **Versión de la hoja**: actualizar la skill no actualiza la hoja del jugador. Cuándo y cómo avisarle está en «Verificación completa», paso 1. Con su sí:
  1. Guardar una copia de la hoja tal como la trajo, con `-backup` al final del nombre.
  2. Correr `python3 -m wwm_planner --resize <hoja.xlsx> <nueva.xlsx>` y recalcular la nueva.
  3. Comprobar que piezas, casillas, guías, pasos, historial y conteos sean iguales a los de la original. Si algo no coincide, no entregarla como lista: decir qué falta y seguir con la original. En una hoja anterior a la 0.1.6 hay una diferencia esperada: las líneas Formless de Guides pasan al Max o Min del camino de cada build.
  4. Entregar las dos, con la lista de lo que cambió, y pedirle que guarde la copia hasta revisar la nueva.

  Entregar siempre la hoja con su versión en el nombre: `wwm-planner-sheet-v<versión>.xlsx`, con la versión que dice Summary A2. Si no tiene versión, dejarle el nombre que trae. Si el jugador la usa en línea (Google Sheets), decirle que le ponga ese mismo nombre, sin `.xlsx`.
- **Entregarla** como archivo en la conversación, con un resumen de qué cambió (pestaña, fila, antes → después), y pedirle al jugador que lo revise contra el juego: él es quien confirma que los datos están bien. La próxima conversación empieza con esa hoja.