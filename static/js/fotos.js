/**
 * Galeria de Fotos e Álbuns:
 * - Busca com debounce (300ms) e AbortController
 * - Filtros por álbum, ano, ordenação e alternância Álbuns / Todas as fotografias
 * - Lightbox acessível com contador, teclado (Esc/←/→) e restauração de foco
 * - Copiar link do álbum com feedback visual
 */
document.addEventListener('DOMContentLoaded', function () {
  // 1. Lightbox acessível (funciona tanto em /fotos/ quanto em /fotos/album/<id>/ e após AJAX)
  const lightbox = document.getElementById('galeriaLightbox');
  const lbImg = document.getElementById('galeriaLbImg');
  const lbCaption = document.getElementById('galeriaLbCaption');
  const lbCounter = document.getElementById('galeriaLbCounter');
  const lbClose = document.getElementById('galeriaLbClose');
  const lbPrev = document.getElementById('galeriaLbPrev');
  const lbNext = document.getElementById('galeriaLbNext');

  let lbItems = [];
  let lbIndex = 0;
  let lastTrigger = null;

  function showLightboxSlide(idx) {
    if (!lbItems.length) return;
    lbIndex = (idx + lbItems.length) % lbItems.length;
    const el = lbItems[lbIndex];
    lbImg.src = el.dataset.src || '';
    lbImg.alt = el.dataset.caption || 'Fotografia do projeto';
    lbCaption.textContent = el.dataset.caption || '';
    if (lbCounter) lbCounter.textContent = `${lbIndex + 1} / ${lbItems.length}`;
    const multi = lbItems.length > 1;
    if (lbPrev) lbPrev.hidden = !multi;
    if (lbNext) lbNext.hidden = !multi;
  }

  function openLightbox(trigger) {
    if (!lightbox) return;
    lbItems = Array.from(document.querySelectorAll('[data-galeria-lightbox]'));
    const idx = lbItems.indexOf(trigger);
    if (idx < 0) return;
    lastTrigger = trigger;
    showLightboxSlide(idx);
    lightbox.hidden = false;
    document.body.style.overflow = 'hidden';
    if (lbClose) lbClose.focus();
  }

  function closeLightbox() {
    if (!lightbox || lightbox.hidden) return;
    lightbox.hidden = true;
    document.body.style.overflow = '';
    if (lastTrigger) lastTrigger.focus();
  }

  document.addEventListener('click', function (e) {
    const trigger = e.target.closest('[data-galeria-lightbox]');
    if (trigger) {
      e.preventDefault();
      openLightbox(trigger);
    }
  });

  if (lbClose) lbClose.addEventListener('click', closeLightbox);
  if (lbPrev) lbPrev.addEventListener('click', function () { showLightboxSlide(lbIndex - 1); });
  if (lbNext) lbNext.addEventListener('click', function () { showLightboxSlide(lbIndex + 1); });
  if (lightbox) {
    lightbox.addEventListener('click', function (e) {
      if (e.target === lightbox) closeLightbox();
    });
    let touchStartX = 0;
    lightbox.addEventListener('touchstart', function (e) {
      if (e.changedTouches && e.changedTouches[0]) touchStartX = e.changedTouches[0].screenX;
    }, { passive: true });
    lightbox.addEventListener('touchend', function (e) {
      if (!e.changedTouches || !e.changedTouches[0]) return;
      const dx = e.changedTouches[0].screenX - touchStartX;
      if (Math.abs(dx) > 45) {
        showLightboxSlide(dx < 0 ? lbIndex + 1 : lbIndex - 1);
      }
    }, { passive: true });
  }

  document.addEventListener('keydown', function (e) {
    if (!lightbox || lightbox.hidden) return;
    if (e.key === 'Escape') closeLightbox();
    else if (e.key === 'ArrowLeft') showLightboxSlide(lbIndex - 1);
    else if (e.key === 'ArrowRight') showLightboxSlide(lbIndex + 1);
  });

  // 2. Copiar link do álbum
  document.querySelectorAll('[data-copy-album]').forEach(function (btn) {
    btn.addEventListener('click', async function () {
      const url = btn.dataset.copyAlbum || window.location.href;
      const span = btn.querySelector('span');
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(url);
        }
        btn.classList.add('copied');
        if (span) span.textContent = 'Link copiado!';
        window.setTimeout(function () {
          btn.classList.remove('copied');
          if (span) span.textContent = 'Copiar link';
        }, 2200);
      } catch (_) {}
    });
  });

  // 3. Filtros dinâmicos na página principal /fotos/
  const app = document.getElementById('galeriaApp');
  const form = document.getElementById('galeriaFilterForm');
  if (!app || !form) return;

  const endpoint = app.dataset.endpoint || window.location.pathname;
  const searchInput = document.getElementById('galeriaSearchInput');
  const searchClear = document.getElementById('galeriaSearchClear');
  const albumSelect = document.getElementById('galeriaAlbumSelect');
  const anoSelect = document.getElementById('galeriaAnoSelect');
  const ordemSelect = document.getElementById('galeriaOrdemSelect');
  const modoInput = document.getElementById('galeriaModoInput');
  const modoBtns = Array.from(app.querySelectorAll('[data-galeria-modo]'));
  const countText = document.getElementById('galeriaCountText');
  const clearAllBtn = document.getElementById('galeriaClearAll');
  const emptyClearBtn = document.getElementById('galeriaEmptyClearBtn');
  const retryBtn = document.getElementById('galeriaRetryBtn');

  const skeleton = document.getElementById('galeriaSkeleton');
  const errorState = document.getElementById('galeriaErrorState');
  const container = document.getElementById('galeriaContainer');
  const emptySearch = document.getElementById('galeriaEmptySearch');

  const state = {
    q: (searchInput?.value || '').trim(),
    album: albumSelect?.value || '',
    ano: anoSelect?.value || '',
    ordem: ordemSelect?.value || 'recentes',
    modo: app.dataset.modo || 'albuns',
  };

  let abortCtrl = null;
  let debounceTimer = null;

  function buildUrl(includeJson) {
    const params = new URLSearchParams();
    if (state.q) params.set('q', state.q);
    if (state.album) params.set('album', state.album);
    if (state.ano) params.set('ano', state.ano);
    if (state.ordem && state.ordem !== 'recentes') params.set('ordem', state.ordem);
    if (state.modo && state.modo !== 'albuns') params.set('modo', state.modo);
    if (includeJson) params.set('formato', 'json');
    const qs = params.toString();
    return qs ? `${endpoint}?${qs}` : endpoint;
  }

  function syncUrl() {
    if (window.history && window.history.replaceState) {
      window.history.replaceState(null, '', buildUrl(false));
    }
  }

  function updateUI() {
    if (searchClear) searchClear.hidden = !state.q;
    const hasFilters = Boolean(state.q || state.album || state.ano || state.ordem !== 'recentes');
    if (clearAllBtn) clearAllBtn.hidden = !hasFilters;
    modoBtns.forEach(function (btn) {
      const active = btn.dataset.galeriaModo === state.modo;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
    if (modoInput) modoInput.value = state.modo;
  }

  async function fetchGaleria() {
    if (abortCtrl) abortCtrl.abort();
    abortCtrl = new AbortController();

    errorState.hidden = true;
    emptySearch.hidden = true;
    container.hidden = true;
    skeleton.hidden = false;

    try {
      const resp = await fetch(buildUrl(true), {
        headers: { 'X-Requested-With': 'XMLHttpRequest' },
        signal: abortCtrl.signal,
      });
      if (!resp.ok) throw new Error('HTTP ' + resp.status);
      const data = await resp.json();

      skeleton.hidden = true;
      updateUI();
      syncUrl();

      const totalFotos = data.total_fotos || 0;
      const totalAlbuns = data.total_albuns || 0;
      if (countText) {
        let txt = totalFotos === 1 ? '1 fotografia' : `${totalFotos} fotografias`;
        if (totalAlbuns > 0) {
          txt += totalAlbuns === 1 ? ' em 1 álbum' : ` em ${totalAlbuns} álbuns`;
        }
        countText.textContent = txt;
      }

      container.innerHTML = data.conteudo_html || '';
      container.hidden = totalFotos === 0;
      emptySearch.hidden = totalFotos > 0;
    } catch (err) {
      if (err && err.name === 'AbortError') return;
      skeleton.hidden = true;
      errorState.hidden = false;
    }
  }

  function resetAll() {
    state.q = '';
    state.album = '';
    state.ano = '';
    state.ordem = 'recentes';
    if (searchInput) searchInput.value = '';
    if (albumSelect) albumSelect.value = '';
    if (anoSelect) anoSelect.value = '';
    if (ordemSelect) ordemSelect.value = 'recentes';
    updateUI();
    fetchGaleria();
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    clearTimeout(debounceTimer);
    state.q = (searchInput?.value || '').trim();
    fetchGaleria();
  });

  if (searchInput) {
    searchInput.addEventListener('input', function () {
      state.q = searchInput.value.trim();
      updateUI();
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(fetchGaleria, 300);
    });
  }

  if (searchClear) {
    searchClear.addEventListener('click', function () {
      searchInput.value = '';
      state.q = '';
      updateUI();
      searchInput.focus();
      fetchGaleria();
    });
  }

  if (albumSelect) albumSelect.addEventListener('change', function () { state.album = albumSelect.value; fetchGaleria(); });
  if (anoSelect) anoSelect.addEventListener('change', function () { state.ano = anoSelect.value; fetchGaleria(); });
  if (ordemSelect) ordemSelect.addEventListener('change', function () { state.ordem = ordemSelect.value; fetchGaleria(); });

  modoBtns.forEach(function (btn) {
    btn.addEventListener('click', function () {
      const m = btn.dataset.galeriaModo || 'albuns';
      if (m === state.modo) return;
      state.modo = m;
      updateUI();
      fetchGaleria();
    });
  });

  if (clearAllBtn) clearAllBtn.addEventListener('click', resetAll);
  if (emptyClearBtn) emptyClearBtn.addEventListener('click', resetAll);
  if (retryBtn) retryBtn.addEventListener('click', fetchGaleria);
});
