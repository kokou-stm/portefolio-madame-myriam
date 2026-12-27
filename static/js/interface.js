(() => {
  'use strict';
  document.documentElement.classList.add('js');
  const find = (selector, scope = document) => scope.querySelector(selector);
  const mast = find('.mast');
  const toggle = find('.menu-switch');
  const about = find('.about');
  const mobile = matchMedia('(max-width: 1050px)');
  function setMenu(state) {
    toggle.setAttribute('aria-expanded', String(state));
    toggle.querySelector('span').textContent = state ? 'Fermer' : 'Menu';
    if (!state) about.open = false;
  }
  toggle.addEventListener('click', () => setMenu(toggle.getAttribute('aria-expanded') !== 'true'));
  mobile.addEventListener('change', () => setMenu(false));
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    if (about.open) {
      about.open = false;
      find('summary', about).focus();
    } else if (toggle.getAttribute('aria-expanded') === 'true') {
      setMenu(false);
      toggle.focus();
    }
  });
  for (const type of ['click','focusin']) {
    document.addEventListener(type, event => {
      if (!about.contains(event.target)) about.open = false;
      if (!mast.contains(event.target) || (type==='click' && event.target.closest('a'))) setMenu(false);
    });
  }
  window.addEventListener('pageshow', () => setMenu(false));

  // Un seul lecteur actif à la fois. Conserver les boutons et les vidéos locales.
  const videos = document.querySelectorAll('.video-card video');
  const boutons = new Map();

  function interrompreAutres(sauf) {
    for (const [slot, button] of boutons) {
      if (slot !== sauf && slot.querySelector('iframe')) slot.replaceChildren(button);
    }
    for (const video of videos) {
      if (video !== sauf) video.pause();
    }
  }

  videos.forEach(video => video.addEventListener('play', () => interrompreAutres(video)));
  document.querySelectorAll('[data-embed-url]').forEach(slot => {
    const button = find('button', slot);
    if (!button) return;
    boutons.set(slot, button);
    button.addEventListener('click', () => {
      const url = new URL(slot.dataset.embedUrl);
      if (url.origin !== 'https://www.youtube-nocookie.com' || !url.pathname.startsWith('/embed/')) return;
      interrompreAutres(slot);
      const iframe = document.createElement('iframe');
      iframe.title = slot.dataset.title;
      iframe.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
      iframe.referrerPolicy = 'strict-origin-when-cross-origin';
      iframe.allowFullscreen = true;
      iframe.src = url.href;
      slot.replaceChildren(iframe);
      iframe.focus();
    });
  });

  // Les intertitres du texte publié restent sous le contrôle de l’autrice.
  const article = find('article .prose');
  if (article) {
    const sections = article.querySelectorAll('h2, h3');
    if (sections.length >= 3) {
      const contents = document.createElement('details');
      contents.className = 'contents';
      const summary = document.createElement('summary');
      summary.textContent = 'Sommaire';
      summary.append(find('.about svg').cloneNode(true));
      const list = document.createElement('ol');
      sections.forEach((heading, index) => {
        if (!heading.id) heading.id = 'partie-' + (index + 1);
        const li = document.createElement('li');
        const a = document.createElement('a');
        a.textContent = heading.textContent;
        a.href = '#' + encodeURIComponent(heading.id);
        li.append(a);
        list.append(li);
      });
      contents.append(summary, list);
      find('.article__tete').after(contents);
    }
  }

  function afficherNotice() {
    const notice = find('#confidentialite');
    if (notice && location.hash === '#confidentialite') notice.open = true;
  }
  afficherNotice();
  window.addEventListener('hashchange', afficherNotice);

  // Copie de recette uniquement. Aucun accès réseau et aucune persistance des champs.
  const form = find('form[data-essai]');
  if (form) {
    const feedback = find('.feedback',form);
    const clear = () => {feedback.textContent='';};
    form.addEventListener('input', clear);
    form.addEventListener('reset', clear);
    form.addEventListener('submit', ev => {
      ev.preventDefault();
      if (!form.reportValidity()) return;
      feedback.textContent = 'La saisie est valide. Aucun message n’a été envoyé.';
      feedback.focus();
    });
    window.addEventListener('pagehide', () => form.reset());
  }
})();
