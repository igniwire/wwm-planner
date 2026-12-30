/* <wwm-install lang="es"></wwm-install> · animación de instalación de wwm-planner.
   Sin dependencias. Usa las fuentes que ya cargue el sitio: Oxanium, IBM Plex Sans.
   Sin atributo lang, sigue el idioma de <html lang>. */
(() => {
const TEXT = {
es: {
  steps: ['<b>Activa la ejecución de código.</b> Configuración &gt; Capacidades &gt; «Ejecución de código y creación de archivos» (o «Crear y editar archivos»).', '<b>Abre Plugins</b> en la barra lateral, o entra a claude.ai/plugins.', '<b>Sube el zip.</b> Agregar &gt; Subir plugin.', '<b>Empieza.</b> Abre una conversación, adjunta tus piezas o tu hoja y escribe: «Usa wwm-planner: verifica todo».'], code: 'Ejecución de código y creación de archivos',
  label: 'Pasos para instalar wwm-planner en Claude', pause: 'Pausar', play: 'Reproducir',
  newChat: 'Nuevo chat', create: 'Crear', library: 'Tu biblioteca', explore: 'Explorar', settings: 'Configuración', language: 'Idioma', help: 'Ayuda', logout: 'Cerrar sesión', search: 'Buscar',
  nav: ['Cuenta', 'Facturación', 'Uso', 'Apariencia', 'Capacidades', 'Privacidad'], filter: 'Filtra tus plugins', all: 'Todo', connectors: 'Conectores', active: 'Activos', included: 'Incluidos', more: 'Buscar y agregar más plugins', artifacts: 'Artefactos', yours: 'Tus plugins', add: 'Agregar',
  upload: 'Subir plugin', custom: 'Agregar conector personalizado', make: 'Crear un plugin', makeWith: 'Crear con Claude', uploadTitle: 'Subir un plugin', uploadText: 'Agrega una Skill desde un archivo .skill, .zip o .md.', warn: 'Sube solo plugins de confianza, ya que Anthropic no controla lo que hacen.', file: 'Archivo de plugin', drop: 'Arrastra y suelta aquí archivos de plugins o de Skills',
  send: 'Subir', cancel: 'Cancelar', pick: 'Elige un archivo para continuar.', preview: 'Vista previa', downloads: 'Descargas', finished: 'Completado', isNew: 'Nuevo', added: 'Agregado', tryIt: 'Probar en chat', summary: 'Resumen', files: 'Archivos', toast: 'Wwm planner se agregó y está listo para usarse.'
},
en: {
  steps: ['<b>Turn on code execution.</b> Settings &gt; Capabilities &gt; “Code execution and file creation” (or “Create and edit files”).', '<b>Open Plugins</b> in the sidebar, or go to claude.ai/plugins.', '<b>Upload the zip.</b> Add &gt; Upload plugin.', '<b>Start.</b> Open a new chat, attach your pieces or your sheet and type: “Use wwm-planner: check everything”.'], code: 'Code execution and file creation',
  label: 'Steps to install wwm-planner in Claude', pause: 'Pause', play: 'Play',
  newChat: 'New chat', create: 'Create', library: 'Your library', explore: 'Explore', settings: 'Settings', language: 'Language', help: 'Help', logout: 'Log out', search: 'Search',
  nav: ['Account', 'Billing', 'Usage', 'Appearance', 'Capabilities', 'Privacy'], filter: 'Filter your plugins', all: 'All', connectors: 'Connectors', active: 'Active', included: 'Included', more: 'Browse and add more plugins', artifacts: 'Artifacts', yours: 'Your plugins', add: 'Add',
  upload: 'Upload plugin', custom: 'Add custom connector', make: 'Create a plugin', makeWith: 'Create with Claude', uploadTitle: 'Upload a plugin', uploadText: 'Add a Skill from a .skill, .zip or .md file.', warn: 'Only upload plugins you trust, as Anthropic does not control what they do.', file: 'Plugin file', drop: 'Drag and drop plugin or Skill files here',
  send: 'Upload', cancel: 'Cancel', pick: 'Choose a file to continue.', preview: 'Preview', downloads: 'Downloads', finished: 'Done', isNew: 'New', added: 'Added', tryIt: 'Try in chat', summary: 'Overview', files: 'Files', toast: 'Wwm planner was added and is ready to use.'
}};
const DESC = 'Plan Where Winds Meet gear builds that share one inventory, with PvE/PvP profiles: count lines against each guide, plan retunes, relays and searches, and log new pieces.';
const ICONS = {edit:'M12 20h9M16.5 3.5a2.1 2.1 0 013 3L7 19l-4 1 1-4z',plus:'M12 5v14M5 12h14',library:'M4 4h4v16H4zM8 4h4v16H8zM14 5l4-1 3 15-4 1z',explore:'M4 10h16v10H4zM8 6l1-3M15 6l2-3M12 6V4',gear:'M12 9a3 3 0 100 6 3 3 0 000-6zM12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2',globe:'M12 3a9 9 0 100 18 9 9 0 000-18zM3 12h18M12 3c5 5 5 13 0 18M12 3c-5 5-5 13 0 18',help:'M12 3a9 9 0 100 18 9 9 0 000-18zM9.5 9.5a2.5 2.5 0 114 2c-1 .7-1.5 1-1.5 2M12 17v.1',out:'M9 4H5v16h4M10 12h10M16 8l4 4-4 4',search:'M11 4a7 7 0 100 14 7 7 0 000-14zM16 16l4 4',user:'M12 4a4 4 0 100 8 4 4 0 000-8zM5 20c0-4 3-6 7-6s7 2 7 6',card:'M3 6h18v12H3zM3 10h18',clock:'M12 3a9 9 0 100 18 9 9 0 000-18zM12 7v5l3 2',eye:'M12 4a8 8 0 100 16 8 8 0 000-16zM12 4v16',bag:'M4 8h16v11H4zM9 8V5h6v3',shield:'M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6z',plug:'M9 3v5M15 3v5M6 8h12v3a6 6 0 01-12 0zM12 17v4',next:'M5 12h14M13 6l6 6-6 6',back:'M19 12H5M11 6l-6 6 6 6',down:'M6 9l6 6 6-6',up:'M12 16V4M7 9l5-5 5 5M4 20h16',chat:'M12 4c5 0 9 3 9 7.500S17 19 12 19c-1 0-2 0-3-.4L4 20l1.500-3.500C4 15 3 13.500 3 11.500 3 7 7 4 12 4z',info:'M12 3a9 9 0 100 18 9 9 0 000-18zM12 11v5M12 8v.1',zip:'M6 2h8l5 5v15H6zM14 2v5h5M10 4v1M10 7v1M10 10v1M8.500 13h3v4h-3z',close:'M6 6l12 12M18 6L6 18',check:'M5 12.500l5 5L20 7',link:'M10 14a4 4 0 006 0l3-3a4 4 0 00-6-6l-1 1M14 10a4 4 0 00-6 0l-3 3a4 4 0 006 6l1-1'};

/* ---------- tiempos, en segundos ---------- */
const STEP = [0, 10, 12.6, 23.8], END = 28;      // inicio de cada paso
const STILL = [9.2, 11.6, 19.7, 26];            // fotograma fijo si hay movimiento reducido
const CLICKS = [[1.9,'acct'],[3.7,'mset'],[5.8,'ncap'],[8.3,'tog'],[11.7,'ptab'],[13.7,'add'],[15.6,'mup'],[18,'dl'],[22.7,'sub']];
const SCREEN = [0, 3.85, 9.9, 15.75, 20.1, 23.6];
const CW = 1160, CH = 526, VH = 500;                                 // lienzo interno y alto visible

const CSS = `
:host{--bg:#23262B;--deep:#16181C;--ink:#EEF1F4;--chrome:#D3D8DF;--soft:#A3AAB4;--trace2:#7C838E;--trace:#5A606A;--acid:#C6FF00;
display:block;container-type:inline-size;color:var(--ink);font:500 15px/1.4 "IBM Plex Sans",system-ui,sans-serif;text-align:left}
*{box-sizing:border-box;margin:0;padding:0}
svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round;flex:none;display:block}
.wrap{display:grid;gap:22px}
.stage{position:relative;overflow:hidden;border:1px solid var(--trace);border-radius:4px;background:var(--deep);cursor:pointer;user-select:none;-webkit-user-select:none}
.fit,.cam,.a{position:absolute}.fit,.cam{left:0;top:0;transform-origin:0 0}.cam{width:${CW}px;height:${CH}px;will-change:transform}
.toggle{all:unset;box-sizing:border-box;display:block;width:max-content;min-height:44px;padding:11px 0;margin:4px 0 0 auto;cursor:pointer;color:var(--soft);text-decoration:underline;text-underline-offset:5px}
.toggle:hover{color:var(--ink)}.toggle:focus-visible{outline:2px solid var(--ink);outline-offset:2px;border-radius:4px}.big{left:50%;top:50%;width:64px;height:64px;margin:-32px 0 0 -32px;z-index:9;border-radius:50%;background:var(--ink);color:var(--deep);display:grid;place-items:center;box-shadow:0 6px 24px #000a}.big[hidden]{display:none}.big svg{width:28px;height:28px;fill:currentColor;margin-left:4px}
ol{list-style:none;display:grid;align-content:start}
li button{all:unset;box-sizing:border-box;width:100%;display:flex;align-items:center;gap:14px;min-height:44px;padding:7px 0;cursor:pointer;color:var(--soft);font-size:16px;line-height:1.35;transition:color .25s}
li b{font-weight:600}
li i{font:600 16px/1 Oxanium,"IBM Plex Sans",sans-serif;width:28px;height:28px;border:1px solid var(--trace);border-radius:4px;display:grid;place-items:center;flex:none;transition:background .25s,color .25s,border-color .25s}
li button b{color:var(--ink)}li button{align-items:flex-start;line-height:1.45}li button:hover{color:var(--ink)}li button:focus-visible{outline:2px solid var(--ink);outline-offset:2px;border-radius:4px}
li.past i{color:var(--chrome);border-color:var(--trace2)}
li.now button{color:var(--ink)}li.now i{background:var(--ink);border-color:var(--ink);color:var(--deep)}
@container (min-width:900px){.wrap{grid-template-columns:minmax(0,1.9fr) minmax(0,1fr);gap:40px;align-items:center}}
.scr{position:absolute;inset:0;background:#1a1c20}
.sk{background:#3a3f47;border-radius:3px;height:11px;display:block}
.side{left:0;top:0;bottom:0;width:236px;background:var(--bg);border-right:1px solid #343941;padding:14px 12px}
.it{display:flex;align-items:center;gap:12px;height:34px;padding:0 10px;border-radius:5px;white-space:nowrap}
.on{background:#3a3f47}.dim{color:var(--soft)}.b{font-weight:600}
.menu{background:#2c3036;border:1px solid var(--trace);border-radius:8px;padding:7px;box-shadow:0 12px 34px #000a}
.hr{height:1px;background:#434952;margin:7px 10px}
.seg{display:flex;background:#2c3036;border-radius:5px}.seg span{padding:5px 13px;border-radius:5px}
.search{display:flex;align-items:center;gap:10px;background:#2c3036;border-radius:5px;height:32px;padding:0 12px;color:var(--soft);flex:1;white-space:nowrap}
.btn{border-radius:5px;height:34px;padding:0 15px;display:inline-flex;align-items:center;gap:7px;background:#3a3f47;white-space:nowrap}
.lite{background:var(--ink);color:var(--deep)}
.row{display:flex;align-items:center;gap:14px;height:52px;border-bottom:1px solid #30353c}
.row u{width:26px;height:26px;border-radius:5px;background:#3a3f47;display:grid;place-items:center;color:var(--soft)}
.main{left:330px;top:24px;width:720px}
h4{font:600 24px/1.3 "IBM Plex Sans",system-ui,sans-serif}
.box{border:1px solid #434952;border-radius:6px;padding:11px 15px;display:flex;gap:11px;align-items:center}
.fill{background:var(--bg);border-color:var(--bg)}
.drop{height:104px;border:1.5px dashed var(--trace);border-radius:6px;background:#202328;display:flex;flex-direction:column;gap:9px;align-items:center;justify-content:center;color:var(--soft);margin-top:9px}
.drop.hot{background:#30353c;border-color:var(--chrome);color:var(--ink)}
.link{color:var(--chrome);text-decoration:underline;text-underline-offset:4px;display:inline-flex;gap:7px;align-items:center}
.ring{left:0;top:0;border:3px solid var(--acid);border-radius:8px;z-index:5;opacity:0}
.chip{left:0;top:0;z-index:6;opacity:0;background:var(--acid);color:var(--deep);font-weight:600;border-radius:4px;padding:7px 12px;display:flex;gap:8px;align-items:center;white-space:nowrap}
.cur{left:0;top:0;z-index:7;transform-origin:0 0}.cur svg{width:30px;height:30px;fill:var(--ink);stroke:var(--deep);stroke-width:1.4}
`;

const icon = n => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONS[n]}"/></svg>`;
const sk = (w, s = '') => `<span class="sk" style="width:${w}px;${s}"></span>`;
const item = (ic, t, id = '', c = '') => `<div class="it ${c}" ${id && `id="${id}"`}>${icon(ic)}${t}</div>`;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const ease = x => (x = clamp(x), x < .5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2);
const ramp = (t, start, dur) => ease((t - start) / dur);
const mix = (a, b, k) => a + (b - a) * k;
const between = (keys, t) => {
  let i = 0; while (i < keys.length - 1 && keys[i + 1][0] <= t) i++;
  const a = keys[i], b = keys[i + 1] || a, k = a === b ? 0 : ease((t - a[0]) / (b[0] - a[0]));
  return a.slice(1).map((v, n) => mix(v, b[n + 1], k));
};

function screens(T) {
  const side = (on, id = '') => `<div class="a side"><div style="font-size:21px;font-weight:600;padding:0 10px 12px">Claude</div>${item('edit', T.newChat, '', on ? '' : 'on')}${item('plus', T.create)}
    <div style="padding:20px 10px;display:grid;gap:19px">${[120,150,96,164,132].map(w => sk(w)).join('')}</div>
    <div class="a" style="left:12px;right:12px;bottom:10px">${item('library', T.library)}${item('explore', T.explore, '', on ? 'on' : '')}<div class="it" ${id && `id="${id}"`} style="height:42px;margin-top:4px"><span style="width:26px;height:26px;border-radius:50%;background:var(--trace2);display:grid;place-items:center;color:var(--deep)">${icon('user')}</span>${sk(92)}</div></div></div>`;
  const rows = [150,118,136].map(w => `<div class="row"><u></u><div style="display:grid;gap:8px">${sk(w)}${sk(w + 50, 'height:8px;opacity:.6')}</div></div>`).join('');
  const seg = (a = '', s = '') => `<div class="seg"><span class="on" ${a}>${T.all}</span><span>${T.connectors}</span><span ${s}>Skills</span></div>`;
  const head = `<div class="it" style="padding:0;gap:8px;height:24px">${icon('back')}Plugins</div><h4 style="margin:12px 0 4px">${T.uploadTitle}</h4><div class="dim">${T.uploadText}</div><div class="box" style="margin:16px 0 18px">${icon('info')}${T.warn}</div><div class="b">${T.file}</div>`;
  return `
  <div class="scr" id="s0">${side(0, 'acct')}<div class="a" style="left:400px;top:190px;width:600px"><div style="display:grid;place-items:center;margin-bottom:26px">${sk(290, 'height:20px')}</div><div style="height:104px;background:var(--bg);border:1px solid #434952;border-radius:8px;padding:16px;position:relative">${sk(150)}<span class="a" style="left:14px;bottom:12px">${icon('plus')}</span><span class="a sk" style="right:12px;bottom:12px;width:30px;height:30px"></span></div></div>
    <div class="a menu" id="m0" style="left:10px;bottom:62px;width:268px"><div style="padding:9px 10px">${sk(150, 'height:9px')}</div>${item('gear', T.settings, 'mset')}${item('globe', T.language)}${item('help', T.help)}<div class="hr"></div>${item('out', T.logout)}</div></div>
  <div class="scr" id="s1">${side(0)}<div class="a" style="inset:0;background:#000a"></div><div class="a" style="left:200px;top:20px;width:780px;height:486px;background:#1f2226;border:1px solid var(--trace);border-radius:8px;overflow:hidden"><div class="b" style="height:46px;border-bottom:1px solid #343941;display:flex;align-items:center;justify-content:space-between;padding:0 16px;font-size:16px">${T.settings}${icon('close')}</div>
    <div class="a" style="left:0;top:46px;bottom:0;width:206px;border-right:1px solid #343941;padding:12px"><div class="search" style="margin-bottom:9px">${icon('search')}${T.search}</div>${T.nav.map((n, i) => item(['user','card','clock','eye','bag','shield'][i], n, i ? i === 4 ? 'ncap' : '' : 'nacc')).join('')}<div class="hr"></div>${item('plug', 'Plugins', 'nplug')}</div>
    <div class="a" id="pacc" style="left:228px;top:70px;right:22px;display:grid;gap:26px">${[[90,60],[130,120],[170,120],[110,44],[190,150],[140,90]].map(p => `<div style="display:flex;justify-content:space-between">${sk(p[0])}${sk(p[1], 'height:18px')}</div>`).join('')}</div>
    <div class="a" id="pcap" style="left:228px;top:70px;right:22px;display:grid;gap:26px"><div class="b" style="font-size:18px">${T.nav[4]}</div><div style="display:flex;justify-content:space-between;align-items:center;gap:16px"><span>${T.code}</span><span id="tog" style="width:44px;height:24px;border-radius:12px;background:#3a3f47;padding:3px;flex:none;transition:background .2s"><span id="knob" style="display:block;width:18px;height:18px;border-radius:50%;background:var(--ink);transition:transform .2s"></span></span></div>${[[170,44],[130,44],[190,44]].map(p => `<div style="display:flex;justify-content:space-between">${sk(p[0])}${sk(p[1], 'height:18px')}</div>`).join('')}</div>
    <div class="a" id="pplug" style="left:228px;top:62px;right:22px"><div style="display:flex;gap:10px;margin-bottom:20px"><div class="search">${icon('search')}${T.filter}</div>${seg('id="tall"', 'id="tsk"')}</div><div class="b">${T.active}</div><div style="position:relative">${rows}<div class="a" id="skills" style="inset:0;background:#1f2226"><div class="dim" style="height:24px;padding-top:4px;font-size:13px">${T.included}</div>${[112,140,96].map(w => `<div class="row" style="height:44px"><u>${icon('plug')}</u>${sk(w)}</div>`).join('')}</div></div><div class="link" id="more" style="margin-top:20px">${T.more}${icon('next')}</div></div></div></div>
  <div class="scr" id="s2">${side(1)}<div class="a main"><div style="display:flex;align-items:baseline;gap:22px;margin-bottom:20px"><h4>${T.explore}</h4><span class="dim">${T.artifacts}</span><span id="ptab" style="border-bottom:2px solid;padding-bottom:4px">Plugins</span></div>
    <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:26px">${[80,100,70,90].map(w => `<div style="background:var(--bg);border-radius:6px;height:78px;padding:16px;display:grid;gap:9px;align-content:end">${sk(w)}${sk(w + 30, 'height:8px;opacity:.6')}</div>`).join('')}</div>
    <div style="display:flex;gap:10px;margin-bottom:24px;align-items:center"><div class="search">${icon('search')}${T.search}</div>${seg()}<div class="btn lite" id="add">${T.add}${icon('down')}</div></div><div class="b">${T.yours}</div>${rows}</div>
    <div class="a menu" id="m2" style="right:110px;top:236px;width:296px">${item('up', T.upload, 'mup')}${item('link', T.custom)}<div class="hr"></div>${item('edit', T.make)}${item('chat', T.makeWith)}</div></div>
  <div class="scr" id="s3">${side(1)}<div class="a main">${head}<div class="drop" id="drop">${icon('up')}${T.drop}</div><div style="display:flex;gap:12px;align-items:center;margin-top:22px"><span class="btn" style="opacity:.45">${T.send}</span><span class="btn">${T.cancel}</span><span class="dim">${T.pick}</span></div></div>
    <div class="a menu" id="m3" style="right:76px;top:14px;width:262px;padding:12px"><div class="b" style="padding:0 6px">${T.downloads}</div><div class="it" id="dl" style="height:50px;margin-top:6px">${icon('zip')}<div style="line-height:1.25">wwm-planner.zip<div class="dim" style="font-size:12px">104 KB · ${T.finished}</div></div></div></div></div>
  <div class="scr" id="s4">${side(1)}<div class="a main">${head}<div class="box fill" style="margin-top:9px">${icon('zip')}wwm-planner.zip<span class="dim">106.5 kB</span><span style="margin-left:auto">${icon('close')}</span></div><div class="b" style="margin:18px 0 9px">${T.preview}</div><div class="box fill" style="display:block">wwm-planner<div class="dim" style="margin-top:4px">${DESC}</div></div><div style="display:flex;gap:12px;margin-top:20px"><span class="btn lite" id="sub">${T.send}</span><span class="btn">${T.cancel}</span></div></div></div>
  <div class="scr" id="s5">${side(1)}<div class="a main"><div class="it" style="padding:0;gap:8px;height:24px">${icon('back')}Plugins</div><div style="display:flex;align-items:center;gap:14px;margin-top:66px"><span style="width:46px;height:46px;border:1px solid var(--trace);border-radius:6px;display:grid;place-items:center;flex:none">${icon('plug')}</span><h4>Wwm planner</h4><span class="on" style="border-radius:4px;padding:2px 9px;font-size:13px">${T.isNew}</span><span style="margin-left:auto;display:flex;gap:7px">${icon('check')}${T.added}</span><span class="btn">${icon('chat')}${T.tryIt}</span></div>
    <div style="display:flex;gap:26px;border-bottom:1px solid #343941;margin:24px 0 20px"><span style="border-bottom:2px solid;padding-bottom:8px">${T.summary}</span><span class="dim">${T.files}</span></div><div style="width:560px">${DESC}</div><div class="b" style="margin:22px 0 10px">Skills</div><div class="box fill" style="width:560px">${icon('zip')}wwm-planner<span class="link" style="margin-left:auto">SKILL.md</span></div></div>
    <div class="a" style="left:330px;width:720px;top:16px;display:grid;place-items:center"><div class="menu" id="toast" style="padding:13px 18px;display:flex;gap:12px;align-items:center"><span style="background:var(--acid);border-radius:4px;width:24px;height:24px;display:grid;place-items:center;color:var(--deep);flex:none">${icon('check')}</span>${T.toast}</div></div></div>
  <div class="a ring"></div><div class="a chip">${icon('zip')}wwm-planner.zip</div><div class="a cur"><svg viewBox="0 0 24 24"><path d="M4 2l15 12.500-6.700.800 3.900 7.200-3.100 1.500-3.700-7.300L4 21z"/></svg></div>`;
}

class WwmInstall extends HTMLElement {
  static observedAttributes = ['lang'];
  constructor() { super(); this.attachShadow({mode: 'open'}); this.t = 0; }

  connectedCallback() {
    this.motion = matchMedia('(prefers-reduced-motion: reduce)');
    this.build();
    this.size = new ResizeObserver(() => this.measure()); this.size.observe(this);
    this.sight = new IntersectionObserver(e => { this.visible = e[e.length - 1].isIntersecting; this.run(); }, {threshold: .1}); this.sight.observe(this);
    this.pageLang = new MutationObserver(() => this.build()); this.pageLang.observe(document.documentElement, {attributeFilter: ['lang']});
    this.onMotion = () => { this.paused = this.motion.matches; if (this.paused) this.go(this.step()); this.run(); };
    this.motion.addEventListener('change', this.onMotion);
    this.onFonts = () => this.measure(); document.fonts.addEventListener('loadingdone', this.onFonts);
    /* Con movimiento reducido no arranca sola: espera a que la persona pulse Reproducir. */
    if (this.motion.matches) { this.paused = true; this.go(0); this.run(); }
  }
  disconnectedCallback() {
    cancelAnimationFrame(this.raf); this.raf = 0;
    this.size.disconnect(); this.sight.disconnect(); this.pageLang.disconnect();
    this.motion.removeEventListener('change', this.onMotion); document.fonts.removeEventListener('loadingdone', this.onFonts);
  }
  attributeChangedCallback() { if (this.isConnected && this.motion) this.build(); }

  build() {
    const lang = (this.getAttribute('lang') || document.documentElement.lang || 'en').slice(0, 2).toLowerCase();
    if (lang === this.built) return; this.built = lang;
    const T = TEXT[lang] || TEXT.en, root = this.shadowRoot;
    root.innerHTML = `<style>${CSS}</style><div class="wrap"><div><div class="stage" aria-hidden="true"><div class="fit"><div class="cam">${screens(T)}</div></div><div class="a big" hidden><svg viewBox="0 0 24 24"><path d="M6 4l14 8-14 8z"/></svg></div></div><button type="button" class="toggle"></button></div>
      <ol aria-label="${T.label}">${T.steps.map((s, i) => `<li><button type="button"><i>${i + 1}</i><span>${s}</span></button></li>`).join('')}</ol></div>`;
    this.el = {}; root.querySelectorAll('[id]').forEach(e => this.el[e.id] = e);
    for (const c of ['stage', 'fit', 'cam', 'ring', 'chip', 'cur', 'big']) this.el[c] = root.querySelector('.' + c);
    this.items = [...root.querySelectorAll('li')];
    this.items.forEach((li, i) => li.firstChild.addEventListener('click', () => { if (!this.motion.matches) this.paused = false; this.go(i); this.run(); }));
    this.toggle = root.querySelector('.toggle'); this.words = T;
    for (const e of [this.el.stage, this.toggle]) e.addEventListener('click', () => { this.paused = !this.paused; if (!this.paused && this.motion.matches) this.t = STEP[this.step()]; this.run(); });
    this.label();
    this.measure();
  }
  /* Pausa y reproducción accesibles con teclado. */
  label() { this.toggle.textContent = this.paused ? this.words.play : this.words.pause; this.el.big.hidden = !this.paused; }
  step() { let i = STEP.length - 1; while (STEP[i] > this.t) i--; return i; }
  go(i) { this.t = this.paused ? STILL[i] : STEP[i]; this.draw(this.t); }

  /* Las posiciones se miden del propio DOM: el cursor acierta con cualquier idioma, ancho o fuente. */
  measure() {
    const {el} = this, width = el.stage.clientWidth; if (!width) return;
    const narrow = width < 520, W = this.W = narrow ? 540 : 800, k = width / W;
    el.stage.style.height = VH * k + 2 + 'px'; el.fit.style.transform = `scale(${k})`;
    el.m0.style.transform = el.m2.style.transform = el.m3.style.transform = 'none';
    const cam = el.cam.getBoundingClientRect(), s = cam.width / CW;
    const box = this.box = {}; for (const id of ['acct','mset','ncap','tog','ptab','add','mup','dl','drop','sub']) { const r = el[id].getBoundingClientRect(); box[id] = {x: (r.x - cam.x) / s, y: (r.y - cam.y) / s, w: r.width / s, h: r.height / s}; }
    const at = (id, dx = 0, dy = 0) => [box[id].x + box[id].w / 2 + dx, box[id].y + box[id].h / 2 + dy];
    const hit = id => id === 'acct' || id === 'mset' || id === 'ncap' || id === 'mup' ? [box[id].x + 110, box[id].y + box[id].h / 2 + 4] : at(id, 4, 5);
    const land = at('drop', -60, 14);
    const p = CLICKS.map(([t, id]) => [t, ...hit(id)]);
    this.path = [[0, 520, 330], ...p.slice(0, 8).flatMap(([t, x, y]) => [[t - .3, x, y], [t + .3, x, y]]), [19.6, ...land], [20.3, ...land], [22.4, ...p[8].slice(1)], [23.4, ...p[8].slice(1)]];
    const z = .95, home = [narrow ? 300 : 420, 263, z], c = (id, dx, dy, zoom) => [...at(id, dx, dy), zoom];
    const modal = narrow ? c('ncap', 130, -60, 1) : [590, 263, z], tab = narrow ? c('tog', -150, 60, 1.05) : c('tog', -200, 80, 1.15), more = narrow ? c('ptab', 60, 120, 1) : [600, 230, 1];
    const add = c('add', narrow ? -90 : -170, 60, narrow ? 1.2 : 1.3), up = narrow ? c('dl', -90, 80, 1) : [700, 230, 1], drop = narrow ? c('drop', 0, 0, 1) : [700, 230, 1], send = c('sub', narrow ? 170 : 240, -90, narrow ? 1.1 : 1.15), done = [narrow ? 615 : 690, 190, narrow ? .95 : 1];
    const hold = (a, b, v) => [[a, ...v], [b, ...v]];
    this.shots = [[0, ...home], ...hold(1.4, 3.75, [180, 420, 1.3]), ...hold(4.5, 5.9, modal), ...hold(6.9, 8.6, tab), ...hold(9.95, 11.9, more), ...hold(12.6, 15.7, add), ...hold(16.6, 18.2, up), ...hold(19.6, 20.4, drop), ...hold(21.4, 23.5, send), ...hold(24.2, 27.4, done), [27.9, ...home]];
    this.draw(this.t);
  }

  draw(t) {
    const {el, W} = this; if (!this.shots) return;
    const fade = (e, o, y = 0) => { e.style.opacity = o; e.style.visibility = o > 0 ? 'visible' : 'hidden'; if (y) e.style.transform = `translateY(${(1 - o) * y}px)`; };
    const see = (e, on) => e.style.visibility = on ? 'inherit' : 'hidden';
    const back = 1 - ramp(t, 27.4, .45);
    SCREEN.forEach((s, i) => { if (i) { const o = ramp(t, s, .3), covered = i < 5 && t > SCREEN[i + 1] + .35; fade(el['s' + i], covered ? 0 : i === 5 ? o * back : o); } });
    const menu = (e, on, off, y) => { fade(e, t < off ? ramp(t, on, .22) : 0, y); };
    menu(el.m0, 1.95, 4.2, 10); menu(el.m2, 13.75, 16.1, -10); menu(el.m3, 16.5, 20.45, -12); 
    const plugins = t >= 5.85, skills = t >= 8.35, inModal = t > 3.8 && t < 10.25;
    see(el.pacc, inModal && !plugins); see(el.pplug, false); see(el.skills, false); see(el.pcap, inModal && plugins); el.tog.style.background = skills ? 'var(--chrome)' : ''; el.knob.style.transform = skills ? 'translateX(20px)' : ''; el.knob.style.background = skills ? 'var(--deep)' : 'var(--ink)';
    el.nacc.classList.toggle('on', !plugins); el.ncap.classList.toggle('on', plugins);
    el.tall.classList.toggle('on', !skills); el.tsk.classList.toggle('on', skills);
    el.drop.classList.toggle('hot', t > 19 && t < 20.45);
    fade(el.toast, t > 23.7 ? ramp(t, 23.9, .4) * back : 0, -26);
    el.sub.style.opacity = t > 22.95 ? .6 : 1;

    let [x, y, z] = between(this.shots, t);
    const cx = clamp(W / 2 - x * z, W - CW * z, 0), cy = clamp(VH / 2 - y * z, VH - CH * z, 0);
    el.cam.style.transform = `translate(${cx}px,${cy}px) scale(${z})`;

    let press = 0, ring = 0, target = null, pop = 0;
    for (const [c, id] of CLICKS) {
      press = Math.max(press, 1 - Math.abs(t - c) / .15);
      if (t > c - 1.25 && t < c + .3) { target = this.box[id]; ring = ramp(t, c - 1.25, .3) * (1 - ramp(t, c + .02, .26)); pop = clamp((t - c) / .28) * 9 + (1 - ramp(t, c - 1.25, .35)) * 12; }
    }
    if (target) { const g = 4 + pop; Object.assign(el.ring.style, {width: target.w + g * 2 + 'px', height: target.h + g * 2 + 'px', transform: `translate(${target.x - g}px,${target.y - g}px)`}); }
    el.ring.style.opacity = ring;
    const [px, py] = between(this.path, t);
    el.cur.style.transform = `translate(${px - 4}px,${py - 2}px) scale(${1.15 - .22 * press})`;
    el.cur.style.opacity = ramp(t, .1, .3) * (1 - ramp(t, 23.5, .3));
    el.chip.style.transform = `translate(${px + 16}px,${py + 16}px)`;
    el.chip.style.opacity = ramp(t, 18.25, .15) * (1 - ramp(t, 20.05, .15));

    const n = this.step(); if (n !== this.shown || !this.items[n].className) { this.shown = n; this.items.forEach((li, i) => { li.className = i === n ? 'now' : i < n ? 'past' : 'next'; li.firstChild.toggleAttribute('aria-current', i === n); if (i === n) li.firstChild.setAttribute('aria-current', 'step'); }); }
  }

  run() {
    this.label();
    const play = this.visible && !this.paused;
    if (!play) { cancelAnimationFrame(this.raf); this.raf = 0; return; }
    if (this.raf) return;
    let last = performance.now();
    const tick = now => { this.t = (this.t + Math.min(.1, Math.max(0, now - last) / 1000)) % END; last = now; this.draw(this.t); this.raf = requestAnimationFrame(tick); };
    this.raf = requestAnimationFrame(tick);
  }
}
if (!customElements.get('wwm-install')) customElements.define('wwm-install', WwmInstall);
})();
