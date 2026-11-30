/**
 * Página inicial — Rotação suave das imagens principais + Lightbox acessível da galeria.
 */
document.addEventListener('DOMContentLoaded', function () {
  // 1. Rotação automática suave das fotos principais (Hero e Sobre o projeto)
  const reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const rotators = Array.from(document.querySelectorAll('[data-home-rotator]'));

  rotators.forEach(function (container) {
    const slides = Array.from(container.querySelectorAll('.home-rotator-slide'));
    if (slides.length <= 1) return;

    const dots = Array.from(container.querySelectorAll('[data-rotator-dot]'));
    const captionEl = container.querySelector('[data-rotator-caption]');
    const intervalMs = parseInt(container.dataset.interval || '5000', 10);
    const startIdx = parseInt(container.dataset.startIndex || '0', 10);
    let current = startIdx % slides.length;
    let timer = null;

    function goTo(index) {
      current = (index + slides.length) % slides.length;
      slides.forEach(function (img, idx) {
        img.classList.toggle('is-active', idx === current);
      });
      dots.forEach(function (dot, idx) {
        const active = idx === current;
        dot.classList.toggle('is-active', active);
        dot.setAttribute('aria-pressed', active ? 'true' : 'false');
      });
      if (captionEl && slides[current]) {
        captionEl.textContent = slides[current].dataset.caption || slides[current].alt || '';
      }
    }

    function stopAuto() {
      if (timer) {
        window.clearInterval(timer);
        timer = null;
      }
    }

    function startAuto() {
      if (reduceMotion) return;
      stopAuto();
      timer = window.setInterval(function () {
        goTo(current + 1);
      }, intervalMs);
    }

    dots.forEach(function (dot) {
      dot.addEventListener('click', function () {
        const idx = parseInt(dot.dataset.rotatorDot || '0', 10);
        goTo(idx);
        startAuto();
      });
    });

    container.addEventListener('mouseenter', stopAuto);
    container.addEventListener('mouseleave', startAuto);
    container.addEventListener('focusin', stopAuto);
    container.addEventListener('focusout', startAuto);

    goTo(current);
    startAuto();
  });

  // 2. Lightbox acessível da galeria editorial
  const lightbox = document.getElementById('homeLightbox');
  const triggers = Array.from(document.querySelectorAll('[data-home-lightbox]'));
  if (!lightbox || !triggers.length) return;

  const imgEl = document.getElementById('homeLightboxImg');
  const captionEl = document.getElementById('homeLightboxCaption');
  const closeBtn = document.getElementById('homeLightboxClose');
  const prevBtn = document.getElementById('homeLightboxPrev');
  const nextBtn = document.getElementById('homeLightboxNext');

  let currentIndex = 0;
  let lastTrigger = null;

  function showSlide(index) {
    currentIndex = (index + triggers.length) % triggers.length;
    const item = triggers[currentIndex];
    imgEl.src = item.dataset.src || '';
    imgEl.alt = item.dataset.caption || 'Registro do projeto';
    captionEl.textContent = item.dataset.caption || '';
    const multi = triggers.length > 1;
    if (prevBtn) prevBtn.hidden = !multi;
    if (nextBtn) nextBtn.hidden = !multi;
  }

  function openLightbox(index, trigger) {
    lastTrigger = trigger || null;
    showSlide(index);
    lightbox.hidden = false;
    document.body.style.overflow = 'hidden';
    if (closeBtn) closeBtn.focus();
  }

  function closeLightbox() {
    lightbox.hidden = true;
    document.body.style.overflow = '';
    if (lastTrigger) lastTrigger.focus();
  }

  triggers.forEach(function (btn, idx) {
    btn.addEventListener('click', function () {
      openLightbox(idx, btn);
    });
  });

  if (closeBtn) closeBtn.addEventListener('click', closeLightbox);
  if (prevBtn) prevBtn.addEventListener('click', function () { showSlide(currentIndex - 1); });
  if (nextBtn) nextBtn.addEventListener('click', function () { showSlide(currentIndex + 1); });

  lightbox.addEventListener('click', function (e) {
    if (e.target === lightbox) closeLightbox();
  });

  document.addEventListener('keydown', function (e) {
    if (lightbox.hidden) return;
    if (e.key === 'Escape') closeLightbox();
    else if (e.key === 'ArrowLeft') showSlide(currentIndex - 1);
    else if (e.key === 'ArrowRight') showSlide(currentIndex + 1);
  });
});
