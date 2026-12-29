/* <wwm-inventory lang="es"></wwm-inventory> · animación: cargar el inventario con un video.
   Sin dependencias. Usa las fuentes que ya cargue el sitio: Oxanium, IBM Plex Sans.
   Sin atributo lang, sigue el idioma de <html lang>. */
(() => {
const TEXT = {
es: {
  label: 'Pasos para cargar tu inventario con un video', pause: 'Pausar', play: 'Reproducir',
  steps: ['Abre tu inventario y empieza a <b>grabar la pantalla</b>', 'Haz clic en una pieza y espera <b>un segundo</b>', 'Repite con <b>todas tus piezas</b>, slot por slot', '<b>Arrastra el video</b> a una conversación con Claude', 'Claude lee cada pausa y, <b>con tu sí</b>, anota las piezas en tu hoja', '<b>Revisa la hoja</b> contra el juego', 'Claude <b>propone mejoras</b> y tú decides'],
  also: 'También sirve',
  notes: [['phone', '<b>Fotos con el celular.</b> Sácale una a cada pieza en la pantalla, aunque juegues en PC.'], ['mic', '<b>Tu voz.</b> Dicta el nombre de la pieza y sus cinco líneas.'], ['clock', '<b>¿El video pesa mucho?</b> Graba uno por slot. Si puedes, espera dos segundos por pieza.']],
  record: 'Grabar', file: 'inventario.mp4', videos: 'Videos', chat: 'Chat nuevo', ask: 'Carga las piezas de este video en mi hoja', placeholder: 'Escribe un mensaje',
  reading: 'Leyendo el video', sheet: 'Inventory', piece: 'Pieza', loaded: 'Piezas cargadas', check: 'Compara cada fila con el juego',
  advice: 'Esta es la mejora que más acerca tu build a su guía:', retune: 'Retunear', library: 'Biblioteca', preview: 'El resultado es al azar. Antes de confirmar, mira la vista previa del juego.', profile: 'Jade PvE', away: 'líneas fuera de la guía, si sale Power', did: 'Ya lo retuneé', other: 'Ver otras opciones', example: 'Ejemplo', sec: ' s', dec: ','
},
en: {
  label: 'Steps to load your inventory from a video', pause: 'Pause', play: 'Play',
  steps: ['Open your inventory and start <b>recording your screen</b>', 'Click a piece and wait <b>one second</b>', 'Repeat with <b>all your pieces</b>, slot by slot', '<b>Drag the video</b> into a chat with Claude', 'Claude reads each pause and, <b>with your OK</b>, logs the pieces in your sheet', '<b>Check the sheet</b> against the game', 'Claude <b>suggests upgrades</b> and you decide'],
  also: 'This works too',
  notes: [['phone', '<b>Phone photos.</b> Take one of each piece on your screen, even if you play on PC.'], ['mic', '<b>Your voice.</b> Dictate the name of the piece and its five lines.'], ['clock', '<b>Is the video too big?</b> Record one per slot. If you can, wait two seconds on each piece.']],
  record: 'Record', file: 'inventory.mp4', videos: 'Videos', chat: 'New chat', ask: 'Load the pieces in this video into my sheet', placeholder: 'Write a message',
  reading: 'Reading the video', sheet: 'Inventory', piece: 'Piece', loaded: 'Pieces loaded', check: 'Compare each row with the game',
  advice: 'This upgrade brings your build closest to its guide:', retune: 'Retune', library: 'Library', preview: 'The result is random. Before you confirm, check the in-game preview.', profile: 'Jade PvE', away: 'lines off the guide, if you get Power', did: 'I retuned it', other: 'See other options', example: 'Example', sec: ' s', dec: '.'
}};
/* Los términos del juego van en inglés en los dos idiomas, igual que en la hoja. */
const PIECES = [
  {name: 'Mirage Reverie', slot: 0, icon: 'fan', cell: 0, info: 'Fan · Tier 100 · Relay', rec: 9, lines: [['Max Phys', '82.7'], ['Max Phys', '81.5'], ['Crit', '8.4%'], ['Power', '51.8'], ['Agility', '52.0', 1]]},
  {name: 'Dustless Cloudshade', slot: 0, icon: 'umbrella', cell: 6, info: 'Umbrella · Tier 100', rec: 52, lines: [['Min Phys', '90.5'], ['Agility', '46.2'], ['Max Phys', '79.6'], ['Max HP', '3335'], ['Formless', '38.3']]},
  {name: 'Dustless Ward', slot: 2, icon: 'pendant', cell: 1, info: 'Pendant · Tier 100', rec: 151, lines: [['Max Phys', '77.2'], ['Crit', '10.1%'], ['Power', '54.4'], ['Martial', '3.3%'], ['Max Phys', '90.6', 1]]},
  {name: 'Mistridge Greaves', slot: 5, icon: 'greaves', cell: 5, info: 'Greaves · Tier 100 · Relay', rec: 243, lines: [['Power', '54.0'], ['Max Phys', '77.8', 1], ['Boss', '3.3%'], ['Agility', '44.9'], ['Crit', '9.0%']]},
  {name: 'Fathomless Bracers', slot: 6, icon: 'bracer', cell: 0, info: 'Bracer · Tier 100', rec: 281, lines: [['Power', '41.8'], ['Max Phys', '86.7'], ['Precision', '9.0%'], ['Boss', '3.6%'], ['Agility', '57.4', 1]]}
];
const SLOTS = [['Weapon', 'fan'], ['Disc', 'disc'], ['Pendant', 'pendant'], ['Helm', 'helm'], ['Chest', 'chest'], ['Greaves', 'greaves'], ['Bracer', 'bracer']];
const ICONS = {fan:'M12 20L3 10a13 13 0 0118 0zM12 20L8 7.500M12 20l4-12.500M12 20V6.500',umbrella:'M12 3c5 0 9 4 9 9H3c0-5 4-9 9-9zM12 3v16a2 2 0 004 0M12 3c-3 3-3 6-3 9M12 3c3 3 3 6 3 9',disc:'M12 3a9 9 0 100 18 9 9 0 000-18zM12 9a3 3 0 100 6 3 3 0 000-6z',pendant:'M12 2v3M8 5h8v9H8zM12 14v3M10 17h4l1 5H9z',helm:'M5 20v-8a7 7 0 0114 0v8l-4-2v-5H9v5zM12 5V2',chest:'M8 4L3 7l2 5 2-1v9h10v-9l2 1 2-5-5-3a4 4 0 01-8 0z',greaves:'M4 4h6v11l-1 5H4zM14 4h6l0 16h-5l-1-5zM4 9h6M14 9h6',bracer:'M8 3h8l2 7-2 11H8L6 10zM6.500 9h11M7.500 15h9',phone:'M7 2h10v20H7zM11 19h2',mic:'M12 3a3 3 0 00-3 3v5a3 3 0 006 0V6a3 3 0 00-3-3zM5 11a7 7 0 0014 0M12 18v3',clock:'M12 3a9 9 0 100 18 9 9 0 000-18zM12 7v5l3 2',film:'M3 5h18v14H3zM7 5v14M17 5v14M3 12h4M17 12h4',plus:'M12 5v14M5 12h14',up:'M12 19V5M6 11l6-6 6 6',check:'M5 12.500l5 5L20 7',next:'M5 12h14M13 6l6 6-6 6'};

/* ---------- tiempos, en segundos ---------- */
const STEP = [0, 3.4, 8, 13.2, 18, 23.8, 28], END = 35;            // inicio de cada paso
const STILL = [1.8, 5.75, 11.9, 15.35, 21.4, 27.2, 32.5];          // fotograma fijo si hay movimiento reducido
const REC = 2;                                                       // clic en Grabar
const PAUSE = [[4.8, 1], [8.7, .65], [9.9, .6], [11, .55], [12.05, .5]];  // clic en cada pieza y duración del anillo
const GRAB = 14.3, DROP = 15.6, SEND = 17.2;
const READ = i => 18.6 + i * .95, TICK = i => 24.7 + i * .55;
const SCREEN = [0, 13.1, 17.75, 27.9];
const CW = 1160, CH = 526, VH = 500;                                 // lienzo interno y alto visible

const CSS = `
:host{--bg:#23262B;--deep:#16181C;--ink:#EEF1F4;--chrome:#D3D8DF;--soft:#A3AAB4;--trace2:#7C838E;--trace:#5A606A;--acid:#C6FF00;
display:block;container-type:inline-size;color:var(--ink);font:500 15px/1.4 "IBM Plex Sans",system-ui,sans-serif;text-align:left}
*{box-sizing:border-box;margin:0;padding:0}
svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round;flex:none;display:block}
.wrap{display:grid;gap:22px}
.stage{position:relative;overflow:hidden;border:1px solid var(--trace);border-radius:4px;background:var(--deep);cursor:pointer;user-select:none;-webkit-user-select:none}
.toggle{all:unset;box-sizing:border-box;display:block;width:max-content;min-height:44px;padding:11px 0;margin:4px 0 0 auto;cursor:pointer;color:var(--soft);text-decoration:underline;text-underline-offset:5px}
.toggle:hover{color:var(--ink)}.toggle:focus-visible{outline:2px solid var(--ink);outline-offset:2px;border-radius:4px}.big{left:50%;top:50%;width:64px;height:64px;margin:-32px 0 0 -32px;z-index:9;border-radius:50%;background:var(--ink);color:var(--deep);display:grid;place-items:center;box-shadow:0 6px 24px #000a}.big[hidden]{display:none}.big svg{width:28px;height:28px;fill:currentColor;margin-left:4px}
.fit,.cam,.a{position:absolute}.fit,.cam{left:0;top:0;transform-origin:0 0}.cam{width:${CW}px;height:${CH}px;will-change:transform}
ol,ul{list-style:none;display:grid;align-content:start}
li button{all:unset;box-sizing:border-box;width:100%;display:flex;align-items:center;gap:14px;min-height:44px;padding:7px 0;cursor:pointer;color:var(--soft);font-size:16px;line-height:1.35;transition:color .25s}
b{font-weight:600}
li i{font:600 16px/1 Oxanium,"IBM Plex Sans",sans-serif;width:28px;height:28px;border:1px solid var(--trace);border-radius:4px;display:grid;place-items:center;flex:none;transition:background .25s,color .25s,border-color .25s}
li button:hover{color:var(--ink)}li button:focus-visible{outline:2px solid var(--ink);outline-offset:2px;border-radius:4px}
li.past i{color:var(--chrome);border-color:var(--trace2)}
li.now button{color:var(--ink)}li.now i{background:var(--ink);border-color:var(--ink);color:var(--deep)}
.also{border-top:1px solid var(--trace);padding-top:18px}
.also p{font:600 18px/1.3 Oxanium,"IBM Plex Sans",sans-serif;margin-bottom:12px}
.also ul{gap:12px}.also li{display:flex;gap:14px;color:var(--soft);font-size:16px;line-height:1.45}.also li b{color:var(--ink)}
.also svg{width:22px;height:22px;margin:1px 3px 0;color:var(--chrome)}
@container (min-width:900px){.wrap{grid-template-columns:minmax(0,1.9fr) minmax(0,1fr);gap:28px 40px;align-items:center}.also{grid-column:1/-1}.also ul{grid-template-columns:repeat(3,minmax(0,1fr));gap:28px}}
.scr{position:absolute;inset:0;background:#1a1c20}
.dim{color:var(--soft)}.pan{background:var(--bg);border:1px solid #434952;border-radius:6px}
.slots{display:flex;justify-content:space-between;border-bottom:1px solid #434952;padding-bottom:9px;margin-bottom:12px;color:var(--trace2)}
.slots span{padding:5px;border-radius:4px}.slots .on{background:#434952;color:var(--ink)}.slots svg{width:22px;height:22px}
.grid{display:grid;grid-template-columns:repeat(5,56px);gap:8px}
.cell{height:56px;border-radius:4px;background:#30353c;display:grid;place-items:center;color:var(--trace2)}.cell svg{width:30px;height:30px;stroke-width:1.3}
.cell.sel{background:#4a515b;color:var(--ink)}
.card{left:440px;top:26px;width:330px;height:372px;padding:18px 20px}
.card h5{font:600 21px/1.25 "IBM Plex Sans",system-ui,sans-serif}
.card>svg{position:absolute;right:16px;top:18px;width:48px;height:48px;stroke-width:1.1;color:var(--chrome)}
.ln{display:flex;justify-content:space-between;font-size:17px;padding:8px 0;border-top:1px solid #343941}
.strip{display:flex;gap:8px}
.fr{flex:1;height:52px;border-radius:4px;background:#2c3036;border:1px solid var(--trace);display:grid;place-items:center;color:var(--chrome)}.fr svg{width:28px;height:28px;stroke-width:1.3}
.rec{height:36px;padding:0 13px;border-radius:4px;background:#343941;display:inline-flex;align-items:center;gap:9px;white-space:nowrap;font-variant-numeric:tabular-nums}
.dot{width:11px;height:11px;border-radius:50%;background:var(--ink)}
.tr{display:grid;grid-template-columns:154px repeat(5,1fr) 22px;align-items:center;height:42px;border-top:1px solid #343941;font-size:13px;white-space:nowrap;padding:0 10px;border-radius:3px}
.tr small{display:block;font-size:12px;color:var(--soft);line-height:1.2}.tr>span{line-height:1.25}
.tr.hl{background:#343941}
.btn{border-radius:5px;height:36px;padding:0 15px;display:inline-flex;align-items:center;background:#3a3f47;white-space:nowrap}
.badge{background:var(--acid);color:var(--deep);border-radius:4px;width:26px;height:26px;display:grid;place-items:center}
.ring{left:0;top:0;z-index:5;opacity:0;overflow:visible;stroke-width:4}.ring rect{fill:none;x:0;y:0;width:100%;height:100%;rx:7px}
.ring .t{stroke:var(--trace)}.ring .f{stroke:var(--acid)}
.lab{left:0;top:0;z-index:6;opacity:0;background:var(--deep);border:1px solid var(--trace);border-radius:4px;padding:3px 0;width:56px;text-align:center;font-weight:600;font-variant-numeric:tabular-nums}
.chip{left:0;top:0;z-index:6;opacity:0;background:var(--acid);color:var(--deep);font-weight:600;border-radius:4px;padding:7px 12px;display:flex;gap:8px;align-items:center;white-space:nowrap}
.cur{left:0;top:0;z-index:7;transform-origin:0 0}.cur svg{width:30px;height:30px;fill:var(--ink);stroke:var(--deep);stroke-width:1.4}
`;

const icon = n => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONS[n]}"/></svg>`;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const ease = x => (x = clamp(x), x < .5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2);
const ramp = (t, start, dur) => ease((t - start) / dur);
const mix = (a, b, k) => a + (b - a) * k;
const between = (keys, t) => {
  let i = 0; while (i < keys.length - 1 && keys[i + 1][0] <= t) i++;
  const a = keys[i], b = keys[i + 1] || a, k = a === b ? 0 : ease((t - a[0]) / (b[0] - a[0]));
  return a.slice(1).map((v, n) => mix(v, b[n + 1], k));
};
const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
const turned = l => l[2] ? ' <span class="dim">(R)</span>' : '';

function screens(T) {
  const row = (p, i) => `<div class="tr" id="row${i}"><span>${p.name}</span>${p.lines.map(l => `<span>${l[0]}<small>${l[1]}${l[2] ? ' (R)' : ''}</small></span>`).join('')}<span id="ok${i}">${icon('check')}</span></div>`;
  return `
  <div class="scr" id="s0">
    <div class="a pan" style="left:800px;top:26px;width:340px;height:474px;padding:12px 13px"><div class="slots">${SLOTS.map((s, i) => `<span id="slot${i}">${icon(s[1])}</span>`).join('')}</div><div id="slotName" style="font-size:16px;margin-bottom:10px"></div><div class="grid">${Array.from({length: 25}, (_, i) => `<div class="cell" id="cell${i}"></div>`).join('')}</div></div>
    <div class="a pan card" id="card"></div>
    <div class="a" style="left:440px;top:414px;width:330px;display:grid;gap:0"><div class="a" style="left:0;top:0"><span class="rec" id="rec"><span class="dot" id="dot"></span><span id="time"></span></span></div><div class="strip" style="padding-top:46px">${PIECES.map((p, i) => `<div class="fr" id="th${i}" style="height:40px">${icon(p.icon)}</div>`).join('')}</div></div>
  </div>
  <div class="scr" id="s1">
    <div class="a pan" id="files" style="left:560px;top:52px;width:280px;padding:14px"><div class="b" style="margin-bottom:9px">${T.videos}</div><div id="file" style="display:flex;gap:12px;align-items:center;background:#343941;border-radius:4px;padding:9px 11px">${icon('film')}<div style="line-height:1.3">${T.file}<div class="dim" style="font-size:13px" id="len">${clock(300)}</div></div></div></div>
    <div class="a" style="left:320px;top:196px;font-size:24px;font-weight:600">${T.chat}</div>
    <div class="a pan" id="drop" style="left:320px;top:244px;width:520px;height:176px;padding:16px;border-radius:10px"><div id="att" style="display:inline-flex;gap:9px;align-items:center;background:#343941;border-radius:4px;padding:8px 12px">${icon('film')}${T.file}</div><div class="a" id="msg" style="left:18px;top:72px;font-size:17px;white-space:nowrap"></div><div class="a" style="left:16px;bottom:16px">${icon('plus')}</div><div class="a" id="send" style="right:14px;bottom:14px;width:36px;height:36px;border-radius:6px;background:var(--ink);color:var(--deep);display:grid;place-items:center">${icon('up')}</div></div>
  </div>
  <div class="scr" id="s2">
    <div class="a" id="reading" style="left:320px;top:58px;width:520px"><div style="font-size:17px;font-weight:600;margin-bottom:12px">${T.reading}</div><div class="strip">${PIECES.map((p, i) => `<div class="fr" id="fr${i}">${icon(p.icon)}</div>`).join('')}</div></div>
    <div class="a" id="review" style="left:320px;top:66px;width:520px;display:flex;gap:14px;align-items:center"><span class="badge" style="width:40px;height:40px">${icon('check')}</span><div style="font-size:18px;font-weight:600">${T.loaded}<div class="dim" style="font-size:16px;font-weight:500">${T.check}</div></div></div>
    <div class="a pan" style="left:320px;top:172px;width:520px;padding:0 0 6px;overflow:hidden"><div class="tr dim" style="border:0;height:36px"><span>${T.piece}</span><span>L1</span><span>L2</span><span>L3</span><span>L4</span><span>L5</span><span></span></div>${PIECES.map(row).join('')}</div>
  </div>
  <div class="scr" id="s3">
    <div class="a" id="reply" style="left:320px;top:50px;width:520px"><div style="font-size:17px;margin-bottom:14px">${T.advice}</div>
    <div class="pan" style="padding:16px 18px"><div style="display:flex;justify-content:space-between;align-items:baseline"><span style="font-size:20px;font-weight:600">${T.retune} Dustless Cloudshade</span><span class="dim" style="font-size:13px">${T.example}</span></div>
      <div style="display:flex;align-items:center;gap:12px;margin:14px 0;font-size:18px"><span class="dim">L4</span><span id="old" style="text-decoration-color:var(--soft)">Max HP</span>${icon('next')}<span id="new" style="background:var(--acid);color:var(--deep);border-radius:4px;padding:4px 12px;font-weight:600">Power</span><span class="dim" style="margin-left:auto;font-size:15px">${T.library} <span style="color:var(--ink)">Silkbind</span></span></div>
      <div class="dim" style="border-top:1px solid #434952;padding-top:12px">${T.preview}</div></div>
    <div class="pan" id="gain" style="margin-top:12px;padding:14px 18px;display:flex;align-items:center;gap:14px"><span style="font-weight:600">${T.profile}</span><span class="dim">${T.away}</span><span style="margin-left:auto;display:flex;align-items:center;gap:12px;font:600 26px/1 Oxanium,'IBM Plex Sans',sans-serif"><span class="dim">3</span>${icon('next')}<span>2</span></span></div>
    <div id="choice" style="display:flex;gap:10px;margin-top:14px"><span class="btn">${T.did}</span><span class="btn">${T.other}</span></div></div>
  </div>
  <svg class="a ring"><rect class="t"/><rect class="f" pathLength="1"/></svg><div class="a lab"></div>
  <div class="a chip">${icon('film')}${T.file}</div><div class="a cur"><svg viewBox="0 0 24 24"><path d="M4 2l15 12.500-6.700.800 3.900 7.200-3.100 1.500-3.700-7.300L4 21z"/></svg></div>`;
}

class WwmInventory extends HTMLElement {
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
    const T = this.T = TEXT[lang] || TEXT.en, root = this.shadowRoot;
    root.innerHTML = `<style>${CSS}</style><div class="wrap"><div><div class="stage" aria-hidden="true"><div class="fit"><div class="cam">${screens(T)}</div></div><div class="a big" hidden><svg viewBox="0 0 24 24"><path d="M6 4l14 8-14 8z"/></svg></div></div><button type="button" class="toggle"></button></div>
      <ol aria-label="${T.label}">${T.steps.map((s, i) => `<li><button type="button"><i>${i + 1}</i><span>${s}</span></button></li>`).join('')}</ol>
      <div class="also"><p>${T.also}</p><ul>${T.notes.map(n => `<li>${icon(n[0])}<span>${n[1]}</span></li>`).join('')}</ul></div></div>`;
    this.el = {}; root.querySelectorAll('[id]').forEach(e => this.el[e.id] = e);
    for (const c of ['stage', 'fit', 'cam', 'ring', 'lab', 'chip', 'cur', 'big']) this.el[c] = root.querySelector('.' + c);
    this.fill = root.querySelector('.ring .f');
    this.items = [...root.querySelectorAll('ol li')]; this.slot = this.piece = this.shown = null;
    this.items.forEach((li, i) => li.firstChild.addEventListener('click', () => { if (!this.motion.matches) this.paused = false; this.go(i); this.run(); }));
    /* Pausa y reproducción accesibles con teclado. */
    this.toggle = root.querySelector('.toggle');
    for (const e of [this.el.stage, this.toggle]) e.addEventListener('click', () => { this.paused = !this.paused; if (!this.paused && this.motion.matches) this.t = STEP[this.step()]; this.run(); });
    this.label(); this.measure();
  }
  step() { let i = STEP.length - 1; while (STEP[i] > this.t) i--; return i; }
  label() { this.toggle.textContent = this.paused ? this.T.play : this.T.pause; this.el.big.hidden = !this.paused; }
  go(i) { this.t = this.paused ? STILL[i] : STEP[i]; this.draw(this.t); }

  /* Las posiciones se miden del propio DOM: el cursor acierta con cualquier idioma, ancho o fuente. */
  measure() {
    const {el} = this, width = el.stage.clientWidth; if (!width) return;
    const narrow = width < 520, W = this.W = narrow ? 540 : 800, k = width / W;
    el.stage.style.height = VH * k + 2 + 'px'; el.fit.style.transform = `scale(${k})`;
    if (this.slot === null) this.setSlot(0);
    el.time.textContent = this.T.record;
    const cam = el.cam.getBoundingClientRect(), s = cam.width / CW, box = this.box = {};
    for (const id of ['rec', 'file', 'drop', 'send', ...PIECES.flatMap((p, i) => ['cell' + p.cell, 'fr' + i])]) { const r = el[id].getBoundingClientRect(); box[id] = {x: (r.x - cam.x) / s, y: (r.y - cam.y) / s, w: r.width / s, h: r.height / s}; }
    const at = (id, dx = 0, dy = 0) => [box[id].x + box[id].w / 2 + dx, box[id].y + box[id].h / 2 + dy];
    const land = at('drop', -90, -20), hold = (a, b, v) => [[a, ...v], [b, ...v]];
    this.path = [[0, 640, 330], ...hold(REC - .3, REC + .3, at('rec', 4, 5)), ...PAUSE.flatMap(([c, d], i) => hold(c - .25, c + d + .1, at('cell' + PIECES[i].cell, 6, 8))), [13.1, 700, 380], ...hold(GRAB - .3, GRAB + .15, at('file', -20, 8)), ...hold(DROP - .1, DROP + .3, land), ...hold(SEND - .3, SEND + .4, at('send', 3, 5))];
    const game = narrow ? [708, 263, .95] : [760, 263, .98], close = narrow ? [712, 200, 1.02] : [735, 210, 1.18], mid = narrow ? [580, 240, 1] : [580, 240, 1.18], sheet = narrow ? [580, 240, 1] : [580, 235, 1.2];
    this.shots = [...hold(0, 3.9, game), ...hold(4.7, 6.3, close), ...hold(7.1, 13, game), ...hold(13.15, 17.7, mid), ...hold(17.8, 34.55, sheet), [34.6, ...game]];
    this.draw(this.t);
  }

  setSlot(n) {
    if (n === this.slot) return; this.slot = n; const {el} = this;
    SLOTS.forEach((s, i) => el['slot' + i].classList.toggle('on', i === n));
    el.slotName.textContent = SLOTS[n][0];
    const own = {}; PIECES.forEach(p => { if (p.slot === n) own[p.cell] = p.icon; });
    const count = [25, 15, 18, 13, 12, 20, 21][n];
    for (let i = 0; i < 25; i++) el['cell' + i].innerHTML = i < count ? icon(own[i] || (n ? SLOTS[n][1] : i < 5 ? 'fan' : 'umbrella')) : '';
  }
  setPiece(n) {
    if (n === this.piece) return; this.piece = n;
    if (n < 0) return;
    const p = PIECES[n];
    this.el.card.innerHTML = `${icon(p.icon)}<h5>${p.name}</h5><div class="dim" style="margin:3px 0 22px">${p.info}</div>${p.lines.map(l => `<div class="ln"><span>${l[0]}${turned(l)}</span><span>${l[1]}</span></div>`).join('')}`;
  }

  draw(t) {
    const {el, W, T, box} = this; if (!this.shots) return;
    const fade = (e, o, y = 0) => { e.style.opacity = o; e.style.visibility = o > 0 ? 'visible' : 'hidden'; if (y) e.style.transform = `translateY(${(1 - o) * y}px)`; };
    const back = 1 - ramp(t, 34.55, .4);
    SCREEN.forEach((s, i) => { if (i) { const o = ramp(t, s, .3), covered = i < 3 && t > SCREEN[i + 1] + .35; fade(el['s' + i], covered ? 0 : i === 3 ? o * back : o); } });

    /* juego */
    const loop = t > 34; let now = -1; if (!loop) PAUSE.forEach(([c], i) => { if (t >= c) now = i; });
    const next = PAUSE.findIndex(([c]) => t < c && t > c - .4), slot = loop || now < 0 ? 0 : next > 0 ? PIECES[next].slot : PIECES[now].slot;
    this.setSlot(slot); this.setPiece(now);
    const same = now >= 0 && PIECES[now].slot === slot;
    for (let i = 0; i < 25; i++) el['cell' + i].classList.toggle('sel', same && PIECES[now].cell === i);
    fade(el.card, now < 0 ? 0 : ramp(t, PAUSE[now][0] + .03, .15), 0);
    const times = [[REC, 0], ...PAUSE.map(([c, d], i) => [c + d, PIECES[i].rec]), [13, 300]], on = t > REC && !loop;
    let sec = 0; for (let i = 1; i < times.length; i++) if (t >= times[i - 1][0]) sec = mix(times[i - 1][1], times[i][1], clamp((t - times[i - 1][0]) / (times[i][0] - times[i - 1][0])));
    el.time.textContent = on ? clock(sec) : T.record; el.dot.style.opacity = on && (t % 1) > .6 ? .25 : 1;
    PIECES.forEach((p, i) => { const o = loop ? 0 : ramp(t, PAUSE[i][0] + PAUSE[i][1], .3); el['th' + i].style.opacity = o; el['th' + i].style.transform = `translateY(${(1 - o) * -22}px)`; });

    /* chat */
    const dropped = t > DROP + .05; el.att.style.visibility = dropped && t < 18.2 ? 'inherit' : 'hidden';
    el.drop.style.borderColor = t > GRAB + .6 && !dropped ? 'var(--chrome)' : ''; el.file.style.opacity = t > GRAB && !loop ? .5 : 1;
    el.msg.textContent = dropped ? T.ask.slice(0, Math.round(T.ask.length * clamp((t - DROP - .1) / .5))) : T.placeholder; el.msg.className = dropped ? 'a' : 'a dim';

    /* lectura y hoja */
    const seen = t - 23.75; fade(el.reading, 1 - ramp(t, 23.6, .25)); el.reading.style.visibility = seen < .2 && t > 17.7 ? 'inherit' : 'hidden';
    el.review.style.opacity = ramp(t, 23.85, .3); el.review.style.visibility = seen > 0 && t < 28.3 ? 'inherit' : 'hidden';
    PIECES.forEach((p, i) => {
      const o = ramp(t, READ(i) + .4, .35), r = el['row' + i]; r.style.opacity = o; r.style.transform = `translateY(${(1 - o) * -14}px)`;
      r.classList.toggle('hl', t > TICK(i) - .35 && t < TICK(i) + .2); el['ok' + i].style.opacity = ramp(t, TICK(i), .2);
      el['fr' + i].style.opacity = t < READ(i) ? .55 : 1;
    });

    /* mejora */
    const swap = t > 29.8; el.old.style.textDecorationLine = swap ? 'line-through' : 'none'; el.old.style.color = swap ? 'var(--soft)' : '';
    const late = (e, s) => { const o = ramp(t, s, .35); e.style.opacity = o; e.style.transform = `translateY(${(1 - o) * 10}px)`; };
    late(el.reply, 28.1); late(el.new, 29.8); late(el.gain, 30.7); late(el.choice, 31.6);

    let [x, y, z] = between(this.shots, t);
    const cx = clamp(W / 2 - x * z, W - CW * z, 0), cy = clamp(VH / 2 - y * z, VH - CH * z, 0);
    el.cam.style.transform = `translate(${cx}px,${cy}px) scale(${z})`;

    /* un solo elemento ácido por vez: anillo, archivo arrastrado, insignia o línea nueva */
    let ring = 0, target = null, full = 1, count = null, pop = 0, press = 0;
    const click = (c, id) => { press = Math.max(press, 1 - Math.abs(t - c) / .15); if (t > c - 1.1 && t < c + .3) { target = box[id]; full = 1; ring = ramp(t, c - 1.1, .3) * (1 - ramp(t, c + .02, .26)); pop = clamp((t - c) / .28) * 9; } };
    click(REC, 'rec'); click(GRAB, 'file'); click(SEND, 'send');
    PAUSE.forEach(([c, d], i) => { press = Math.max(press, 1 - Math.abs(t - c) / .12); if (t >= c && t < c + d + .32) { target = box['cell' + PIECES[i].cell]; full = clamp((t - c) / d); ring = 1 - ramp(t, c + d + .1, .22); pop = clamp((t - c - d - .1) / .22) * 8; if (!i) count = full; } });
    PIECES.forEach((p, i) => { if (t >= READ(i) && t < READ(i) + .95) { target = box['fr' + i]; full = 1; ring = ramp(t, READ(i), .12) * (1 - ramp(t, READ(i) + .8, .15)); } });
    if (target) {
      const g = 4 + pop; Object.assign(el.ring.style, {width: target.w + g * 2 + 'px', height: target.h + g * 2 + 'px', transform: `translate(${target.x - g}px,${target.y - g}px)`});
      this.fill.style.strokeDasharray = full >= 1 ? 'none' : `${full} 2`; this.fill.style.visibility = full > .01 ? 'visible' : 'hidden';
    }
    el.ring.style.opacity = ring;
    el.lab.style.opacity = count === null ? 0 : ring;
    if (count !== null) { el.lab.textContent = count.toFixed(1).replace('.', T.dec) + T.sec; el.lab.style.transform = `translate(${target.x + target.w / 2 - 28}px,${target.y + target.h + 14}px)`; }

    const [px, py] = between(this.path, t);
    el.cur.style.transform = `translate(${px - 4}px,${py - 2}px) scale(${1.15 - .22 * press})`;
    el.cur.style.opacity = ramp(t, .1, .3) * (1 - ramp(t, 17.7, .25));
    el.chip.style.transform = `translate(${px + 16}px,${py + 16}px)`;
    el.chip.style.opacity = ramp(t, GRAB + .25, .15) * (1 - ramp(t, DROP, .12));

    const n = this.step(); if (n !== this.shown) { this.shown = n; this.items.forEach((li, i) => { li.className = i === n ? 'now' : i < n ? 'past' : 'next'; if (i === n) li.firstChild.setAttribute('aria-current', 'step'); else li.firstChild.removeAttribute('aria-current'); }); }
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
if (!customElements.get('wwm-inventory')) customElements.define('wwm-inventory', WwmInventory);
})();
