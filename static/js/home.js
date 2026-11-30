/**
 * Página inicial — Lightbox acessível da galeria editorial.
 */
document.addEventListener('DOMContentLoaded', function () {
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
