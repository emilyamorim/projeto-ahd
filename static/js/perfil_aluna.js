/**
 * Perfil Individual da Participante:
 * - Expansão de relatos longos ("Ler relato completo" / "Mostrar menos")
 * - Filtro discreto por tipo de atividade na trajetória
 * - Lightbox acessível para galeria de fotos da participante
 */
document.addEventListener('DOMContentLoaded', function () {
  // 1. Expandir / recolher relatos longos
  document.querySelectorAll('[data-expand-relato]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      const targetId = btn.getAttribute('aria-controls');
      const body = targetId ? document.getElementById(targetId) : null;
      if (!body) return;
      const expanded = btn.getAttribute('aria-expanded') === 'true';
      body.classList.toggle('is-clamped', expanded);
      btn.setAttribute('aria-expanded', expanded ? 'false' : 'true');
      btn.textContent = expanded ? 'Ler relato completo' : 'Mostrar menos';
    });
  });

  // 2. Filtro por tipo na linha do tempo
  const filterBtns = Array.from(document.querySelectorAll('[data-tl-filter]'));
  const tlItems = Array.from(document.querySelectorAll('[data-tl-tipo]'));
  if (filterBtns.length && tlItems.length) {
    filterBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        const tipo = btn.dataset.tlFilter || 'todos';
        filterBtns.forEach(function (b) {
          const active = b === btn;
          b.classList.toggle('active', active);
          b.setAttribute('aria-pressed', active ? 'true' : 'false');
        });
        tlItems.forEach(function (item) {
          item.hidden = tipo !== 'todos' && item.dataset.tlTipo !== tipo;
        });
      });
    });
  }

  // 3. Lightbox acessível da galeria individual
  const lightbox = document.getElementById('perfilLightbox');
  const triggers = Array.from(document.querySelectorAll('[data-perfil-lightbox]'));
  if (!lightbox || !triggers.length) return;

  const imgEl = document.getElementById('perfilLightboxImg');
  const captionEl = document.getElementById('perfilLightboxCaption');
  const closeBtn = document.getElementById('perfilLightboxClose');
  const prevBtn = document.getElementById('perfilLightboxPrev');
  const nextBtn = document.getElementById('perfilLightboxNext');

  let currentIndex = 0;
  let lastTrigger = null;

  function showSlide(index) {
    currentIndex = (index + triggers.length) % triggers.length;
    const item = triggers[currentIndex];
    imgEl.src = item.dataset.src || '';
    imgEl.alt = item.dataset.caption || 'Foto da participante';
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
