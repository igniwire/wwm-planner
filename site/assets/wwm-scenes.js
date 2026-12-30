/* What moves or answers on the project page, in both languages: the three illustrations, the sample
   chat, and the copy and share buttons. No dependencies. Without this file, or with reduced motion,
   every illustration is already in its final state and the whole chat is on the page. */
(() => {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const chest = document.getElementById('chest');
  const advice = document.getElementById('advice');
  const noodles = document.getElementById('noodles');
  const messages = [...document.querySelectorAll('.msg')];
  const MESSAGE_EVERY = 1300, LABEL_BACK_AFTER = 1600;   // milliseconds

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
