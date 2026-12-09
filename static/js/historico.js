/**
 * Página de Alunas e Trajetórias:
 * - Busca com debounce (300ms) e AbortController
 * - Filtros combinados (eixo, tipo, ordenação), modo Cards/Lista sem nova requisição
 * - Persistência na URL (history.replaceState) e paginação "Carregar mais"
 * - Expansão acessível de trajetórias (aria-expanded / aria-controls)
 */
document.addEventListener('DOMContentLoaded', function () {
  const app = document.getElementById('alunasApp');
  if (!app) return;

  const endpoint = app.dataset.endpoint || window.location.pathname;
  const form = document.getElementById('alunasFilterForm');
  const searchInput = document.getElementById('alunasSearchInput');
  const searchClear = document.getElementById('alunasSearchClear');
  const eixoSelect = document.getElementById('alunasEixoSelect');
  const ordemSelect = document.getElementById('alunasOrdemSelect');
  const tipoInput = document.getElementById('alunasTipoInput');
  const modoInput = document.getElementById('alunasModoInput');
  const segBtns = Array.from(app.querySelectorAll('.alunas-seg-btn'));
  const viewBtns = Array.from(app.querySelectorAll('[data-modo-btn]'));

  const countText = document.getElementById('alunasCountText');
  const clearAllBtn = document.getElementById('alunasClearAll');
  const emptyClearBtn = document.getElementById('alunasEmptyClearBtn');
  const retryBtn = document.getElementById('alunasRetryBtn');
  const eixoBanner = document.getElementById('alunasEixoBanner');
  const eixoBannerNome = document.getElementById('alunasEixoBannerNome');
  const eixoBannerClear = document.getElementById('alunasEixoBannerClear');

  const skeleton = document.getElementById('alunasSkeleton');
  const errorState = document.getElementById('alunasErrorState');
  const collection = document.getElementById('alunasCollection');
  const emptyState = document.getElementById('alunasEmptyState');
  const loadMoreWrap = document.getElementById('alunasLoadMoreWrap');
  const loadMoreBtn = document.getElementById('btnCarregarMaisAlunas');

  const state = {
    q: (searchInput?.value || '').trim(),
    eixo: eixoSelect?.value || '',
    tipo: tipoInput?.value || 'todas',
    ordem: ordemSelect?.value || 'nome',
    modo: app.dataset.modo || 'cards',
    pagina: 1,
    carregandoMais: false,
  };

  let abortCtrl = null;
  let debounceTimer = null;

  function buildUrl(includeJson, pageNum) {
    const params = new URLSearchParams();
    if (state.q) params.set('q', state.q);
    if (state.eixo) params.set('eixo', state.eixo);
    if (state.tipo && state.tipo !== 'todas') params.set('tipo', state.tipo);
    if (state.ordem && state.ordem !== 'nome') params.set('ordem', state.ordem);
    if (state.modo && state.modo !== 'cards') params.set('modo', state.modo);
    if (pageNum && pageNum > 1) params.set('pagina', String(pageNum));
    if (includeJson) params.set('formato', 'json');
    const qs = params.toString();
    return qs ? `${endpoint}?${qs}` : endpoint;
  }

  function syncUrl() {
    if (window.history && window.history.replaceState) {
      window.history.replaceState(null, '', buildUrl(false, 1));
    }
  }

  function updateCollectionClasses(total) {
    collection.classList.toggle('is-list', state.modo === 'lista');
    collection.classList.toggle('alunas-collection--few-1', state.modo !== 'lista' && total === 1);
    collection.classList.toggle('alunas-collection--few-2', state.modo !== 'lista' && total === 2);
  }

  function updateControlsUI() {
    if (searchClear) searchClear.hidden = !state.q;
    const hasFilters = Boolean(state.q || state.eixo || state.tipo !== 'todas' || state.ordem !== 'nome');
    if (clearAllBtn) clearAllBtn.hidden = !hasFilters;
    if (emptyClearBtn) emptyClearBtn.hidden = !hasFilters;

    if (eixoBanner && eixoSelect) {
      const opt = eixoSelect.options[eixoSelect.selectedIndex];
      const temEixo = Boolean(state.eixo && opt && opt.value);
      eixoBanner.hidden = !temEixo;
      if (temEixo && eixoBannerNome) {
        eixoBannerNome.textContent = opt.textContent.trim();
      }
    }

    segBtns.forEach(function (btn) {
      const active = btn.dataset.tipo === state.tipo;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
    if (tipoInput) tipoInput.value = state.tipo;

    viewBtns.forEach(function (btn) {
      const active = btn.dataset.modoBtn === state.modo;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
    if (modoInput) modoInput.value = state.modo;
  }

  function formatCount(total) {
    return total === 1 ? '1 aluna encontrada' : `${total} alunas encontradas`;
  }

  async function fetchAlunas(options) {
    const append = Boolean(options && options.append);
    const targetPage = append ? (options.page || state.pagina + 1) : 1;

    if (append) {
      if (state.carregandoMais) return;
      state.carregandoMais = true;
      if (loadMoreBtn) {
        loadMoreBtn.disabled = true;
        loadMoreBtn.querySelector('span').textContent = 'Carregando...';
      }
    } else {
      if (abortCtrl) abortCtrl.abort();
      abortCtrl = new AbortController();
      errorState.hidden = true;
      emptyState.hidden = true;
      collection.hidden = true;
      skeleton.hidden = false;
    }

    try {
      const resp = await fetch(buildUrl(true, targetPage), {
        headers: { 'X-Requested-With': 'XMLHttpRequest' },
        signal: append ? undefined : abortCtrl.signal,
      });
      if (!resp.ok) throw new Error('HTTP ' + resp.status);
      const data = await resp.json();

      state.pagina = data.pagina || targetPage;
      const total = data.total_resultados || 0;
      if (countText) countText.textContent = formatCount(total);
      updateControlsUI();
      if (!append) syncUrl();

      skeleton.hidden = true;
      errorState.hidden = true;

      if (!append) {
        collection.innerHTML = data.cards_html || '';
      } else if (data.cards_html) {
        collection.insertAdjacentHTML('beforeend', data.cards_html);
      }

      updateCollectionClasses(collection.children.length);
      collection.hidden = collection.children.length === 0;
      emptyState.hidden = total > 0;

      if (loadMoreWrap && loadMoreBtn) {
        if (data.tem_proxima && data.proxima_pagina) {
          loadMoreBtn.dataset.nextPage = String(data.proxima_pagina);
          loadMoreWrap.hidden = false;
        } else {
          loadMoreWrap.hidden = true;
        }
      }
    } catch (err) {
      if (err && err.name === 'AbortError') return;
      skeleton.hidden = true;
      if (!append) errorState.hidden = false;
    } finally {
      if (append) {
        state.carregandoMais = false;
        if (loadMoreBtn) {
          loadMoreBtn.disabled = false;
          loadMoreBtn.querySelector('span').textContent = 'Carregar mais alunas';
        }
      }
    }
  }

  function resetFilters() {
    state.q = '';
    state.eixo = '';
    state.tipo = 'todas';
    state.ordem = 'nome';
    if (searchInput) searchInput.value = '';
    if (eixoSelect) eixoSelect.value = '';
    if (ordemSelect) ordemSelect.value = 'nome';
    updateControlsUI();
    fetchAlunas({ append: false });
  }

  // Expansão acessível de trajetória (delegação de eventos funciona também após AJAX)
  collection.addEventListener('click', function (e) {
    const btn = e.target.closest('[data-toggle-trajetoria]');
    if (!btn) return;
    const panelId = btn.getAttribute('aria-controls');
    const panel = panelId ? document.getElementById(panelId) : null;
    if (!panel) return;

    const expanded = btn.getAttribute('aria-expanded') === 'true';
    const nextState = !expanded;
    btn.setAttribute('aria-expanded', nextState ? 'true' : 'false');
    panel.hidden = !nextState;

    const label = btn.querySelector('.btn-trajetoria-label');
    const icon = btn.querySelector('i');
    if (label) label.textContent = nextState ? 'Recolher trajetória' : 'Conhecer trajetória';
    if (icon) {
      icon.classList.toggle('ti-chevron-down', !nextState);
      icon.classList.toggle('ti-chevron-up', nextState);
    }
  });

  if (form) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      clearTimeout(debounceTimer);
      state.q = (searchInput?.value || '').trim();
      fetchAlunas({ append: false });
    });
  }

  if (searchInput) {
    searchInput.addEventListener('input', function () {
      state.q = searchInput.value.trim();
      updateControlsUI();
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(function () {
        fetchAlunas({ append: false });
      }, 300);
    });
  }

  if (searchClear) {
    searchClear.addEventListener('click', function () {
      searchInput.value = '';
      state.q = '';
      updateControlsUI();
      searchInput.focus();
      fetchAlunas({ append: false });
    });
  }

  if (eixoSelect) {
    eixoSelect.addEventListener('change', function () {
      state.eixo = eixoSelect.value;
      fetchAlunas({ append: false });
    });
  }

  if (ordemSelect) {
    ordemSelect.addEventListener('change', function () {
      state.ordem = ordemSelect.value;
      fetchAlunas({ append: false });
    });
  }

  segBtns.forEach(function (btn) {
    btn.addEventListener('click', function () {
      const novoTipo = btn.dataset.tipo || 'todas';
      if (novoTipo === state.tipo) return;
      state.tipo = novoTipo;
      updateControlsUI();
      fetchAlunas({ append: false });
    });
  });

  // Alternar Cards / Lista sem refazer requisição
  viewBtns.forEach(function (btn) {
    btn.addEventListener('click', function () {
      const novoModo = btn.dataset.modoBtn || 'cards';
      if (novoModo === state.modo) return;
      state.modo = novoModo;
      updateControlsUI();
      updateCollectionClasses(collection.children.length);
      syncUrl();
    });
  });

  if (clearAllBtn) clearAllBtn.addEventListener('click', resetFilters);
  if (emptyClearBtn) emptyClearBtn.addEventListener('click', resetFilters);
  if (eixoBannerClear) {
    eixoBannerClear.addEventListener('click', function () {
      state.eixo = '';
      if (eixoSelect) eixoSelect.value = '';
      updateControlsUI();
      fetchAlunas({ append: false });
    });
  }
  if (retryBtn) retryBtn.addEventListener('click', function () { fetchAlunas({ append: false }); });

  if (loadMoreBtn) {
    loadMoreBtn.addEventListener('click', function () {
      const next = parseInt(loadMoreBtn.dataset.nextPage || '0', 10);
      if (next > 0) fetchAlunas({ append: true, page: next });
    });
  }
});
