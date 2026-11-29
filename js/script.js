/* Static HTML owns the content and navigation. JS only enhances interactions. */
(() => {
  'use strict';
  const byId = (id) => document.getElementById(id);
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

  function mobileMenu(nav) {
    const toggle = byId('navToggle'), links = byId('navLinks');
    function setOpen(open) {
      toggle.setAttribute('aria-expanded', String(open));
      toggle.classList.toggle('active', open);
      links.classList.toggle('open', open);
    }
    toggle.addEventListener('click', () => setOpen(toggle.getAttribute('aria-expanded') !== 'true'));
    links.addEventListener('click', (event) => { if (event.target.closest('a')) setOpen(false); });
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') {
        setOpen(false); toggle.focus();
      }
    });
    window.matchMedia('(max-width: 768px)').addEventListener('change', () => setOpen(false));
    nav.dataset.menuReady = ''; // Without JS the links stay visible, including on phones.
  }

  function scrollState(nav) {
    const progress = byId('scrollProgress');
    const sections = [...document.querySelectorAll('section[id]')].map((element) => ({
      element, link: nav.querySelector(`a[href="#${element.id}"]`), top: 0,
    }));
    let distance = 0, active = null, pending = false, dirty = true;
    function paint() {
      pending = false;
      const y = window.scrollY;
      if (dirty) {
        distance = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
        for (const section of sections) section.top = section.element.getBoundingClientRect().top + y;
        dirty = false;
      }
      progress.style.transform = `scaleX(${Math.max(0, Math.min(1, y / distance))})`;
      if (!sections.length) return;
      nav.classList.toggle('scrolled', y > 50);
      let next = null;
      for (const section of sections) if (section.top <= y + 200) next = section.link;
      if (next !== active) {
        active?.classList.remove('active'); active?.removeAttribute('aria-current');
        next?.classList.add('active'); next?.setAttribute('aria-current', 'location');
        active = next;
      }
    }
    function queue() { if (!pending) { pending = true; requestAnimationFrame(paint); } }
    function layoutChanged() { dirty = true; queue(); }
    window.addEventListener('scroll', queue, { passive: true });
    window.addEventListener('resize', layoutChanged, { passive: true });
    if ('ResizeObserver' in window) new ResizeObserver(layoutChanged).observe(document.body);
    paint();
  }

  function reveals() {
    if (reduceMotion.matches || !('IntersectionObserver' in window)) return;
    const observer = new IntersectionObserver((entries) => {
      for (const entry of entries) if (entry.isIntersecting) {
        entry.target.classList.remove('reveal-pending'); observer.unobserve(entry.target);
      }
    });
    // Contents start visible. Only defer decoration on elements currently below the fold.
    const below = [...document.querySelectorAll('.reveal')].filter(el => el.getBoundingClientRect().top >= innerHeight);
    for (const el of below) { observer.observe(el); el.classList.add('reveal-pending'); }
  }

  function cursorGlow() {
    if (!window.matchMedia('(hover: hover) and (pointer: fine)').matches || reduceMotion.matches) return;
    const glow = byId('cursorGlow');
    let x = 0, y = 0, pending = false;
    document.addEventListener('pointermove', (event) => {
      x = event.clientX; y = event.clientY;
      glow.classList.add('active');
      if (pending) return;
      pending = true;
      requestAnimationFrame(() => {
        glow.style.transform = `translate3d(${x}px,${y}px,0) translate(-50%,-50%)`;
        pending = false;
      });
    }, { passive: true });
    document.documentElement.addEventListener('pointerleave', () => glow.classList.remove('active'));
  }

  function imageViewer() {
    const dialog = byId('lightbox');
    if (!dialog || typeof dialog.showModal !== 'function') return;
    const preview = byId('lightboxImg');
    for (const img of document.querySelectorAll('.portfolio-detail-body img')) {
      const trigger = document.createElement('button');
      trigger.type = 'button'; trigger.className = 'image-zoom';
      trigger.setAttribute('aria-label', `Enlarge: ${img.alt}`);
      img.replaceWith(trigger); trigger.append(img);
      trigger.addEventListener('click', () => {
        preview.src = img.currentSrc || img.src; preview.alt = img.alt;
        dialog.showModal();
      });
    }
    byId('lightboxClose').addEventListener('click', () => dialog.close());
    dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
    dialog.addEventListener('close', () => { preview.removeAttribute('src'); preview.alt = ''; });
  }

  const nav = byId('nav');
  mobileMenu(nav); scrollState(nav); reveals(); cursorGlow(); imageViewer();
})();
