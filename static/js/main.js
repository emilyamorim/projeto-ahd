function toggleSidebar() {
  const sidebar = document.getElementById('sidebarSuap');
  const icon = document.getElementById('toggleIcon');
  if (sidebar) {
    sidebar.classList.toggle('collapsed');
    if (sidebar.classList.contains('collapsed')) {
      icon.classList.remove('ti-chevron-left');
      icon.classList.add('ti-chevron-right');
    } else {
      icon.classList.remove('ti-chevron-right');
      icon.classList.add('ti-chevron-left');
    }
  }
}

(function () {
  let savedScrollY = 0;

  function getFocusableInDrawer(drawer) {
    if (!drawer) return [];
    const selector = 'a[href], button:not([disabled]), input:not([disabled]), [tabindex]:not([tabindex="-1"])';
    return Array.from(drawer.querySelectorAll(selector)).filter(function (el) {
      return el.offsetParent !== null && !el.hasAttribute('hidden');
    });
  }

  function lockBodyScroll() {
    savedScrollY = window.scrollY || window.pageYOffset || 0;
    document.body.style.position = 'fixed';
    document.body.style.top = '-' + savedScrollY + 'px';
    document.body.style.left = '0';
    document.body.style.right = '0';
    document.body.style.width = '100%';
  }

  function unlockBodyScroll() {
    const scrollToRestore = savedScrollY;
    document.body.style.position = '';
    document.body.style.top = '';
    document.body.style.left = '';
    document.body.style.right = '';
    document.body.style.width = '';
    if (scrollToRestore > 0) {
      window.scrollTo(0, scrollToRestore);
    }
  }

  window.setMobileMenuState = function setMobileMenuState(open, restoreFocus) {
    const drawer = document.getElementById('navbarDrawer');
    const overlay = document.querySelector('.menu-overlay');
    const btn = document.querySelector('.mobile-menu-btn');
    const closeBtn = document.querySelector('.drawer-close-btn');
    const wasOpen = document.body.classList.contains('menu-open');

    if (open && !wasOpen) {
      lockBodyScroll();
      document.body.classList.add('menu-open');
      if (drawer) {
        drawer.setAttribute('role', 'dialog');
        drawer.setAttribute('aria-modal', 'true');
      }
      if (overlay) overlay.classList.add('active');
      if (btn) btn.setAttribute('aria-expanded', 'true');
      if (closeBtn) {
        window.setTimeout(function () { closeBtn.focus(); }, 60);
      }
    } else if (!open && wasOpen) {
      document.body.classList.remove('menu-open');
      if (drawer) {
        drawer.removeAttribute('role');
        drawer.removeAttribute('aria-modal');
      }
      if (overlay) overlay.classList.remove('active');
      if (btn) btn.setAttribute('aria-expanded', 'false');
      unlockBodyScroll();
      if (restoreFocus && btn) {
        btn.focus();
      }
    }
  };

  window.toggleMobileMenu = function toggleMobileMenu() {
    const isOpen = document.body.classList.contains('menu-open');
    window.setMobileMenuState(!isOpen, isOpen);
  };

  // Fechar ao clicar fora do drawer
  document.addEventListener('click', function (e) {
    const drawer = document.getElementById('navbarDrawer');
    const btn = document.querySelector('.mobile-menu-btn');
    if (
      document.body.classList.contains('menu-open') &&
      drawer &&
      !drawer.contains(e.target) &&
      btn &&
      !btn.contains(e.target)
    ) {
      window.setMobileMenuState(false, false);
    }
  });

  // Escape para fechar + Focus Trap (Tab / Shift+Tab) dentro do drawer modal
  document.addEventListener('keydown', function (e) {
    if (!document.body.classList.contains('menu-open')) return;

    if (e.key === 'Escape') {
      e.preventDefault();
      window.setMobileMenuState(false, true);
      return;
    }

    if (e.key === 'Tab') {
      const drawer = document.getElementById('navbarDrawer');
      const focusables = getFocusableInDrawer(drawer);
      if (!focusables.length) return;
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    }
  });

  // Fechar drawer e restaurar rolagem ao mudar para largura desktop (> 900px)
  window.addEventListener('resize', function () {
    if (window.innerWidth > 900 && document.body.classList.contains('menu-open')) {
      window.setMobileMenuState(false, false);
    }
  });

  // Fechar drawer ao clicar em links de navegação internos + inicializar selects customizados AHD
  document.addEventListener('DOMContentLoaded', function () {
    const drawer = document.getElementById('navbarDrawer');
    if (drawer) {
      drawer.querySelectorAll('a[href]').forEach(function (link) {
        link.addEventListener('click', function () {
          if (document.body.classList.contains('menu-open')) {
            window.setMobileMenuState(false, false);
          }
        });
      });
    }

    initAhdSelects();
    initHeaderInteractions();
  });

  // ============================================================
  // CABEÇALHO STICKY + DROPDOWN ACESSÍVEL DA CONTA (Desktop)
  // ============================================================
  function initHeaderInteractions() {
    const navbar = document.getElementById('siteNavbar');
    if (navbar) {
      function onScroll() {
        navbar.classList.toggle('is-scrolled', (window.scrollY || window.pageYOffset || 0) > 12);
      }
      window.addEventListener('scroll', onScroll, { passive: true });
      onScroll();
    }

    const wrap = document.getElementById('navbarUserWrap');
    const trigger = document.getElementById('navbarUserTrigger');
    const menu = document.getElementById('navbarAccountMenu');
    if (!wrap || !trigger || !menu) return;

    function setOpen(open, restoreFocus) {
      menu.hidden = !open;
      wrap.classList.toggle('is-open', open);
      trigger.setAttribute('aria-expanded', open ? 'true' : 'false');
      if (!open && restoreFocus) trigger.focus();
    }

    trigger.addEventListener('click', function (e) {
      e.stopPropagation();
      setOpen(menu.hidden, false);
    });

    document.addEventListener('click', function (e) {
      if (!menu.hidden && !wrap.contains(e.target)) {
        setOpen(false, false);
      }
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !menu.hidden) {
        e.preventDefault();
        setOpen(false, true);
      }
    });
  }

  // ============================================================
  // DROPDOWN PERSONALIZADO AHD (para filtros e ordenações)
  // Mantém o <select> nativo sincronizado para formulários e JS
  // ============================================================
  function initAhdSelects() {
    const selects = Array.from(
      document.querySelectorAll('.alunas-select, .noticias-sort-select, .galeria-select, .p-select, .painel-area select')
    );
    if (!selects.length) return;

    const instances = [];

    function closeAll(exceptWrap) {
      instances.forEach(function (inst) {
        if (inst.wrap !== exceptWrap) inst.close(false);
      });
    }

    selects.forEach(function (select) {
      if (select.dataset.ahdEnhanced === '1' || select.hasAttribute('data-native-select')) return;
      select.dataset.ahdEnhanced = '1';

      const wrap = document.createElement('div');
      wrap.className = 'ahd-select-wrap';
      select.parentNode.insertBefore(wrap, select);
      wrap.appendChild(select);
      select.classList.add('ahd-select-native');
      select.setAttribute('tabindex', '-1');
      select.setAttribute('aria-hidden', 'true');

      const trigger = document.createElement('button');
      trigger.type = 'button';
      trigger.className = 'ahd-select-trigger';
      trigger.setAttribute('aria-haspopup', 'listbox');
      trigger.setAttribute('aria-expanded', 'false');
      if (select.getAttribute('aria-label')) {
        trigger.setAttribute('aria-label', select.getAttribute('aria-label'));
      }

      const labelSpan = document.createElement('span');
      labelSpan.className = 'ahd-select-label';
      const chevron = document.createElement('i');
      chevron.className = 'ti ti-chevron-down ahd-select-chevron';
      chevron.setAttribute('aria-hidden', 'true');
      trigger.appendChild(labelSpan);
      trigger.appendChild(chevron);

      const menu = document.createElement('ul');
      menu.className = 'ahd-select-menu';
      menu.setAttribute('role', 'listbox');
      menu.hidden = true;

      wrap.appendChild(trigger);
      wrap.appendChild(menu);

      function renderOptions() {
        menu.innerHTML = '';
        const selectedOpt = select.options[select.selectedIndex] || select.options[0];
        labelSpan.textContent = selectedOpt ? selectedOpt.textContent.trim() : '';

        Array.from(select.options).forEach(function (opt, idx) {
          const li = document.createElement('li');
          li.setAttribute('role', 'none');

          const btn = document.createElement('button');
          btn.type = 'button';
          btn.className = 'ahd-select-option' + (idx === select.selectedIndex ? ' is-selected' : '');
          btn.setAttribute('role', 'option');
          btn.setAttribute('aria-selected', idx === select.selectedIndex ? 'true' : 'false');
          btn.dataset.value = opt.value;

          const txt = document.createElement('span');
          txt.textContent = opt.textContent.trim();
          const check = document.createElement('i');
          check.className = 'ti ti-check ahd-select-check';
          check.setAttribute('aria-hidden', 'true');

          btn.appendChild(txt);
          btn.appendChild(check);

          btn.addEventListener('click', function () {
            const changed = select.value !== opt.value;
            select.value = opt.value;
            syncSelection();
            close(true);
            if (changed) {
              select.dispatchEvent(new Event('change', { bubbles: true }));
            }
          });

          li.appendChild(btn);
          menu.appendChild(li);
        });
      }

      function syncSelection() {
        const selectedOpt = select.options[select.selectedIndex] || select.options[0];
        labelSpan.textContent = selectedOpt ? selectedOpt.textContent.trim() : '';
        const opts = menu.querySelectorAll('.ahd-select-option');
        opts.forEach(function (btn) {
          const isSel = btn.dataset.value === select.value;
          btn.classList.toggle('is-selected', isSel);
          btn.setAttribute('aria-selected', isSel ? 'true' : 'false');
        });
      }

      function open() {
        closeAll(wrap);
        syncSelection();
        menu.classList.remove('align-right');
        menu.hidden = false;
        wrap.classList.add('is-open');
        trigger.setAttribute('aria-expanded', 'true');

        // Alinha à direita se o menu ultrapassar a borda direita da tela
        const rect = menu.getBoundingClientRect();
        if (rect.right > window.innerWidth - 12) {
          menu.classList.add('align-right');
        }

        const activeBtn = menu.querySelector('.ahd-select-option.is-selected') || menu.querySelector('.ahd-select-option');
        if (activeBtn) {
          window.requestAnimationFrame(function () { activeBtn.focus(); });
        }
      }

      function close(returnFocus) {
        if (menu.hidden) return;
        menu.hidden = true;
        wrap.classList.remove('is-open');
        trigger.setAttribute('aria-expanded', 'false');
        if (returnFocus) trigger.focus();
      }

      trigger.addEventListener('click', function (e) {
        e.stopPropagation();
        if (menu.hidden) open();
        else close(false);
      });

      trigger.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowDown' || e.key === 'ArrowUp' || e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          open();
        }
      });

      menu.addEventListener('keydown', function (e) {
        const opts = Array.from(menu.querySelectorAll('.ahd-select-option'));
        const idx = opts.indexOf(document.activeElement);
        if (e.key === 'Escape') {
          e.preventDefault();
          close(true);
        } else if (e.key === 'ArrowDown') {
          e.preventDefault();
          if (opts.length) opts[(idx + 1) % opts.length].focus();
        } else if (e.key === 'ArrowUp') {
          e.preventDefault();
          if (opts.length) opts[(idx - 1 + opts.length) % opts.length].focus();
        } else if (e.key === 'Home' && opts.length) {
          e.preventDefault();
          opts[0].focus();
        } else if (e.key === 'End' && opts.length) {
          e.preventDefault();
          opts[opts.length - 1].focus();
        } else if (e.key === 'Tab') {
          close(false);
        }
      });

      // Mantém sincronizado quando outro script altera select.value (ex: "Limpar filtros")
      select.addEventListener('change', syncSelection);
      if (select.form) {
        select.form.addEventListener('reset', function () {
          window.setTimeout(syncSelection, 0);
        });
      }

      renderOptions();
      instances.push({ wrap: wrap, close: close, sync: syncSelection });
    });

    document.addEventListener('click', function (e) {
      if (!e.target.closest('.ahd-select-wrap')) {
        closeAll(null);
      }
    });

    // Sincroniza quando botões de "Limpar filtros" ou de abrir modal alteram select.value via JS
    document.addEventListener('click', function (e) {
      if (e.target.closest('#alunasResetBtn, #alunasEmptyReset, #noticiasLimparFiltros, #galeriaLimparFiltros, .btn-editar-foto, [data-edit-id], [data-editar-aluna], [data-atividade-aluna]')) {
        window.setTimeout(function () {
          instances.forEach(function (inst) { inst.sync(); });
        }, 25);
      }
    });
  }
})();
