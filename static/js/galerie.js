(() => {
  'use strict';

  const find = (selector, scope = document) => scope.querySelector(selector);
  const viewer = find('#lightbox');
  if (viewer && typeof viewer.showModal === 'function') {
    const pictures = Array.from(document.querySelectorAll('.galerie__item[data-src]'));
    const close = find('.lightbox__fermer', viewer);
    const img = find('img', viewer);
    let current = 0;
    let origin;
    function show(delta) {
      current = (current + delta + pictures.length) % pictures.length;
      const selected = pictures[current];
      img.src = selected.dataset.src;
      img.alt = find('img', selected).alt;
      find('figcaption', viewer).textContent = [
        (current+1) + ' / ' + pictures.length,
        selected.dataset.legende || img.alt,
        selected.dataset.credit
      ].filter(Boolean).join('  ·  ');
    }
    pictures.forEach((picture, index) => {
      picture.setAttribute('aria-haspopup', 'dialog');
      picture.addEventListener('click', ev => {
        if (ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.altKey) return;
        ev.preventDefault();
        origin = picture;
        current = index;
        show(0);
        viewer.showModal();
        document.documentElement.classList.add('viewing');
        close.focus();
      });
      picture.addEventListener('keydown', ev => {
        if (ev.key === ' ') {
          ev.preventDefault();
          picture.click();
        }
      });
    });
    close.addEventListener('click', () => viewer.close());
    find('.photo-prev',viewer).addEventListener('click', () => show(-1));
    find('.photo-next',viewer).addEventListener('click', () => show(1));
    viewer.addEventListener('click', ev => {if (ev.target===viewer) viewer.close();});
    viewer.addEventListener('keydown', ev => {
      if (ev.key==='ArrowRight') show(1);
      if (ev.key==='ArrowLeft') show(-1);
      if (ev.key==='Tab') {
        const last = find('.photo-next',viewer);
        if ((ev.shiftKey && document.activeElement===close) || (!ev.shiftKey && document.activeElement===last)) {
          ev.preventDefault();
          (ev.shiftKey ? last : close).focus();
        }
      }
    });
    viewer.addEventListener('close', () => {
      document.documentElement.classList.remove('viewing');
      img.removeAttribute('src');
      origin.focus({preventScroll:true});
    });
  }
})();
