/**
 * Portal de Notícias — Busca em tempo real, filtros por categoria,
 * ordenação, estado na URL e paginação "Carregar mais" com AbortController.
 */
document.addEventListener('DOMContentLoaded', function () {
  const app = document.getElementById('noticiasApp');
  if (!app) return;

  const endpoint = app.dataset.endpoint || window.location.pathname;
  const form = document.getElementById('noticiasFilterForm');
  const searchInput = document.getElementById('noticiasSearchInput');
  const searchClear = document.getElementById('noticiasSearchClear');
  const sortSelect = document.getElementById('noticiasSortSelect');
  const chips = Array.from(app.querySelectorAll('.noticia-chip'));
  const resultsCount = document.getElementById('noticiasResultsCount');
  const clearAllBtn = document.getElementById('noticiasClearAll');
  const emptyClearBtn = document.getElementById('noticiasEmptyClearBtn');
  const retryBtn = document.getElementById('noticiasRetryBtn');

  const skeleton = document.getElementById('noticiasSkeleton');
  const errorState = document.getElementById('noticiasErrorState');
  const destaqueSection = document.getElementById('noticiasDestaqueSection');
  const destaqueContainer = document.getElementById('noticiasDestaqueContainer');
  const gridSection = document.getElementById('noticiasGridSection');
  const gridHeading = document.getElementById('noticiasGridHeading');
  const grid = document.getElementById('noticiasGrid');
  const loadMoreWrap = document.getElementById('noticiasLoadMoreWrap');
  const loadMoreBtn = document.getElementById('btnCarregarMais');
  const emptyState = document.getElementById('noticiasEmptyState');
  const emptyTitle = document.getElementById('noticiasEmptyTitle');
  const emptyText = document.getElementById('noticiasEmptyText');

  const state = {
    categoria: (app.querySelector('.noticia-chip.active')?.dataset.categoria) || '',
    busca: (searchInput?.value || '').trim(),
    ordem: sortSelect?.value || 'recentes',
    pagina: 1,
    carregandoMais: false,
  };

  let abortCtrl = null;
  let debounceTimer = null;

  function buildUrl(includeJson, pageNum) {
    const params = new URLSearchParams();
    if (state.categoria) params.set('categoria', state.categoria);
    if (state.busca) params.set('busca', state.busca);
    if (state.ordem && state.ordem !== 'recentes') params.set('ordem', state.ordem);
    if (pageNum && pageNum > 1) params.set('pagina', String(pageNum));
    if (includeJson) params.set('formato', 'json');
    const qs = params.toString();
    return qs ? `${endpoint}?${qs}` : endpoint;
  }

  function syncBrowserUrl() {
    const cleanUrl = buildUrl(false, 1);
    if (window.history && window.history.replaceState) {
      window.history.replaceState(null, '', cleanUrl);
    }
  }

  function updateClearButtons() {
    if (searchClear) searchClear.hidden = !state.busca;
    const hasFilters = Boolean(state.categoria || state.busca || state.ordem !== 'recentes');
    if (clearAllBtn) clearAllBtn.hidden = !hasFilters;
  }

  function setActiveChip(catSlug) {
    chips.forEach(function (chip) {
      const isMatch = (chip.dataset.categoria || '') === catSlug;
      chip.classList.toggle('active', isMatch);
      chip.setAttribute('aria-selected', isMatch ? 'true' : 'false');
    });
  }

  function formatCount(total) {
    return total === 1 ? '1 notícia encontrada' : `${total} notícias encontradas`;
  }

  async function fetchNoticias(options) {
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
      destaqueSection.hidden = true;
      gridSection.hidden = true;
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
      if (resultsCount) resultsCount.textContent = formatCount(data.total_resultados || 0);
      updateClearButtons();
      if (!append) syncBrowserUrl();

      skeleton.hidden = true;
      errorState.hidden = true;

      if (!append) {
        // Destaque
        if (data.tem_destaque && data.destaque_html) {
          destaqueContainer.innerHTML = data.destaque_html;
          destaqueSection.hidden = false;
        } else {
          destaqueContainer.innerHTML = '';
          destaqueSection.hidden = true;
        }

        // Grade
        grid.innerHTML = data.cards_html || '';
        if (gridHeading) {
          gridHeading.textContent = data.filtros_ativos ? 'Resultados encontrados' : 'Últimas notícias';
        }
      } else if (data.cards_html) {
        grid.insertAdjacentHTML('beforeend', data.cards_html);
      }

      const temCardsNaGrade = grid.children.length > 0;
      gridSection.hidden = !temCardsNaGrade;

      if (loadMoreWrap && loadMoreBtn) {
        if (data.tem_proxima && data.proxima_pagina) {
          loadMoreBtn.dataset.nextPage = String(data.proxima_pagina);
          loadMoreWrap.hidden = false;
        } else {
          loadMoreWrap.hidden = true;
        }
      }

      const semResultados = (data.total_resultados || 0) === 0;
      emptyState.hidden = !semResultados;
      if (semResultados) {
        const hasFilters = Boolean(state.categoria || state.busca);
        emptyTitle.textContent = hasFilters
          ? 'Nenhuma notícia encontrada para essa busca'
          : 'Nenhuma notícia publicada ainda';
        emptyText.textContent = hasFilters
          ? 'Tente usar outros termos ou limpar os filtros selecionados para ver todas as publicações.'
          : 'Em breve compartilharemos novidades, eventos e conquistas do projeto por aqui.';
        if (emptyClearBtn) emptyClearBtn.hidden = !hasFilters;
      }
    } catch (err) {
      if (err && err.name === 'AbortError') return;
      skeleton.hidden = true;
      if (!append) {
        errorState.hidden = false;
      }
    } finally {
      if (append) {
        state.carregandoMais = false;
        if (loadMoreBtn) {
          loadMoreBtn.disabled = false;
          loadMoreBtn.querySelector('span').textContent = 'Carregar mais notícias';
        }
      }
    }
  }

  function resetAllFilters() {
    state.categoria = '';
    state.busca = '';
    state.ordem = 'recentes';
    if (searchInput) searchInput.value = '';
    if (sortSelect) sortSelect.value = 'recentes';
    setActiveChip('');
    updateClearButtons();
    fetchNoticias({ append: false });
  }

  if (form) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      clearTimeout(debounceTimer);
      state.busca = (searchInput?.value || '').trim();
      fetchNoticias({ append: false });
    });
  }

  if (searchInput) {
    searchInput.addEventListener('input', function () {
      state.busca = searchInput.value.trim();
      updateClearButtons();
      clearTimeout(debounceTimer);
      debounceTimer = setTimeout(function () {
        fetchNoticias({ append: false });
      }, 300);
    });
  }

  if (searchClear) {
    searchClear.addEventListener('click', function () {
      searchInput.value = '';
      state.busca = '';
      updateClearButtons();
      searchInput.focus();
      fetchNoticias({ append: false });
    });
  }

  if (sortSelect) {
    sortSelect.addEventListener('change', function () {
      state.ordem = sortSelect.value || 'recentes';
      fetchNoticias({ append: false });
    });
  }

  chips.forEach(function (chip) {
    chip.addEventListener('click', function (e) {
      e.preventDefault();
      const cat = chip.dataset.categoria || '';
      if (cat === state.categoria) return;
      state.categoria = cat;
      setActiveChip(cat);
      fetchNoticias({ append: false });
    });
  });

  if (clearAllBtn) clearAllBtn.addEventListener('click', resetAllFilters);
  if (emptyClearBtn) emptyClearBtn.addEventListener('click', resetAllFilters);
  if (retryBtn) retryBtn.addEventListener('click', function () { fetchNoticias({ append: false }); });

  if (loadMoreBtn) {
    loadMoreBtn.addEventListener('click', function () {
      const next = parseInt(loadMoreBtn.dataset.nextPage || '0', 10);
      if (next > 0) {
        fetchNoticias({ append: true, page: next });
      }
    });
  }
});
