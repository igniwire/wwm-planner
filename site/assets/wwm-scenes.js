/* What moves or answers on the project page, in both languages: the three illustrations, the sample
   chat, the requests to the Bookkeeper, and the copy and share buttons. No dependencies. Without this
   file, or with reduced motion, every illustration is already in its final state and the whole chat is
   on the page; without it, the requests are a list. */
(() => {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const chest = document.getElementById('chest');
  const advice = document.getElementById('advice');
  const noodles = document.getElementById('noodles');
  const messages = [...document.querySelectorAll('.msg')];
  const MESSAGE_EVERY = 1300, LABEL_BACK_AFTER = 1600, LETTER_EVERY = 18;   // milliseconds

  const play = scene => {
    scene.classList.remove('go');
    if (reduced.matches) return;
    scene.getBoundingClientRect();                       // restarts the CSS animations
    scene.classList.add('go');
  };

  let chatRun = 0;
  const playChat = () => {
    if (reduced.matches) return;
    play(advice);
    const run = ++chatRun;
    messages.forEach((message, i) => {
      message.classList.toggle('wait', i > 0);
      setTimeout(() => { if (run === chatRun) message.classList.remove('wait'); }, i * MESSAGE_EVERY);
    });
  };

  const onceInView = (target, action) => {
    const observer = new IntersectionObserver(entries => {
      if (!entries.some(entry => entry.isIntersecting)) return;
      observer.disconnect();
      action();
    }, {threshold: .6});
    observer.observe(target);
  };

  const scenes = {chest: () => play(chest), advice: playChat, noodles: () => play(noodles)};
  for (const [id, action] of Object.entries(scenes)) {
    document.getElementById(id).addEventListener('click', action);
    document.querySelector(`[data-replay="${id}"]`).addEventListener('click', action);
  }
  // The chest starts by itself in the page. A chat that is already in view stays as it is.
  if (messages[2].getBoundingClientRect().top >= innerHeight) onceInView(messages[1], playChat);
  onceInView(noodles, scenes.noodles);

  // Each situation becomes a button that writes its request in the box. Screen readers get the whole
  // request at once, apart from the letters; the copy button takes it whole too.
  const ask = document.querySelector('.ask');
  const box = ask.querySelector('.request');
  const [written, rest] = box.querySelectorAll('.typed span');
  let typing;
  const write = (request, letters) => {
    written.textContent = request.slice(0, letters);
    rest.textContent = request.slice(letters);           // invisible: the lines do not move
    if (letters < request.length) typing = setTimeout(write, LETTER_EVERY, request, letters + 1);
  };
  const situations = [...ask.querySelectorAll('li')].map(item => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'pickone';
    const name = item.querySelector('span');
    button.textContent = name.textContent;
    name.replaceWith(button);
    return {button, request: item.querySelector('q').textContent, attach: item.querySelector('i')?.textContent,
            isCommand: item.querySelector('code') !== null};
  });
  const choose = (chosen, animated) => {
    for (const situation of situations) situation.button.setAttribute('aria-pressed', situation === chosen);
    box.querySelector('.copy').dataset.copy = box.querySelector('.sr').textContent = chosen.request;
    box.querySelector('.with').textContent = chosen.attach ?? '';
    box.querySelector('.note').hidden = !chosen.attach;
    written.classList.toggle('command', chosen.isCommand);
    clearTimeout(typing);
    write(chosen.request, animated && !reduced.matches ? 0 : chosen.request.length);
  };
  for (const situation of situations) situation.button.addEventListener('click', () => choose(situation, true));
  choose(situations[0], false);
  ask.classList.add('live');
  box.hidden = false;

  const status = document.getElementById('status');      // read aloud by screen readers
  for (const button of document.querySelectorAll('[data-copy]')) {
    const label = button.textContent;
    let timer;
    button.addEventListener('click', async event => {
      event.preventDefault();
      let answer = button.dataset.done;
      try { await navigator.clipboard.writeText(button.dataset.copy); } catch { answer = status.dataset.failed; }
      button.textContent = status.textContent = answer;
      clearTimeout(timer);
      timer = setTimeout(() => { button.textContent = label; status.textContent = ''; }, LABEL_BACK_AFTER);
    });
  }
})();
