/**
 * Página individual de notícia:
 * - Barra fina de progresso de leitura
 * - Botão "Copiar link" com feedback visual e Web Share API
 * - Lightbox acessível com navegação por teclado para a galeria de fotos
 */
document.addEventListener('DOMContentLoaded', function () {
  // 1. Progresso de leitura
  const progressBar = document.getElementById('readingProgressBar');
  const artigo = document.getElementById('artigoConteudo');
  if (progressBar && artigo) {
    let ticking = false;
    function updateProgress() {
      const rect = artigo.getBoundingClientRect();
      const total = Math.max(1, artigo.offsetHeight - window.innerHeight * 0.6);
      const lido = Math.min(Math.max(0, -rect.top + window.innerHeight * 0.2), total);
      progressBar.style.width = `${Math.round((lido / total) * 100)}%`;
      ticking = false;
    }
    window.addEventListener('scroll', function () {
      if (!ticking) {
        window.requestAnimationFrame(updateProgress);
        ticking = true;
      }
    }, { passive: true });
    updateProgress();
  }

  // 2. Copiar link com feedback visual
  document.querySelectorAll('.share-btn--copy').forEach(function (btn) {
    btn.addEventListener('click', async function () {
      const url = btn.dataset.copyUrl || window.location.href;
      const label = btn.querySelector('.share-copy-text');
      const original = label ? label.textContent : 'Copiar link';
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(url);
        } else {
          const tmp = document.createElement('input');
          tmp.value = url;
          document.body.appendChild(tmp);
          tmp.select();
          document.execCommand('copy');
          document.body.removeChild(tmp);
        }
        btn.classList.add('copied');
        if (label) label.textContent = 'Link copiado!';
        window.setTimeout(function () {
          btn.classList.remove('copied');
          if (label) label.textContent = original;
        }, 2200);
      } catch (_) {
        // Fallback silencioso
      }
    });
  });

  // 3. Web Share API (quando suportada pelo dispositivo)
  if (navigator.share) {
    document.querySelectorAll('.share-btn--native').forEach(function (btn) {
      btn.hidden = false;
      btn.addEventListener('click', function () {
        navigator.share({
          title: btn.dataset.nativeShareTitle || document.title,
          text: btn.dataset.nativeShareText || '',
          url: btn.dataset.nativeShareUrl || window.location.href,
        }).catch(function () {});
      });
    });
  }

  // 4. Lightbox da galeria com navegação por teclado
  const lightbox = document.getElementById('noticiaLightbox');
  const triggers = Array.from(document.querySelectorAll('[data-lightbox-index]'));
  if (!lightbox || !triggers.length) return;

  const imgEl = document.getElementById('lightboxImg');
  const captionEl = document.getElementById('lightboxCaption');
  const closeBtn = document.getElementById('lightboxClose');
  const prevBtn = document.getElementById('lightboxPrev');
  const nextBtn = document.getElementById('lightboxNext');

  let currentIndex = 0;
  let lastTrigger = null;

  function showSlide(index) {
    currentIndex = (index + triggers.length) % triggers.length;
    const item = triggers[currentIndex];
    imgEl.src = item.dataset.lightboxSrc || '';
    imgEl.alt = item.querySelector('img')?.alt || '';
    captionEl.textContent = item.dataset.lightboxCaption || '';
    const multi = triggers.length > 1;
    if (prevBtn) prevBtn.hidden = !multi;
    if (nextBtn) nextBtn.hidden = !multi;
  }

  function openLightbox(index, triggerEl) {
    lastTrigger = triggerEl || null;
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
