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

function setMobileMenuState(open, restoreFocus) {
  const overlay = document.querySelector('.menu-overlay');
  const btn = document.querySelector('.mobile-menu-btn');
  const closeBtn = document.querySelector('.drawer-close-btn');
  document.body.classList.toggle('menu-open', open);
  if (overlay) overlay.classList.toggle('active', open);
  if (btn) btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  if (open && closeBtn) {
    window.setTimeout(function () { closeBtn.focus(); }, 60);
  } else if (!open && restoreFocus && btn) {
    btn.focus();
  }
}

function toggleMobileMenu() {
  const isOpen = document.body.classList.contains('menu-open');
  setMobileMenuState(!isOpen, isOpen);
}

// Fechar o menu mobile ao clicar fora dele
document.addEventListener('click', function (e) {
  const collapse = document.querySelector('.navbar-collapse');
  const btn = document.querySelector('.mobile-menu-btn');

  if (
    document.body.classList.contains('menu-open') &&
    collapse &&
    !collapse.contains(e.target) &&
    btn &&
    !btn.contains(e.target)
  ) {
    setMobileMenuState(false, false);
  }
});

// Fechar o menu mobile com Escape e ao clicar em links de navegação
document.addEventListener('keydown', function (e) {
  if (e.key === 'Escape' && document.body.classList.contains('menu-open')) {
    setMobileMenuState(false, true);
  }
});

document.addEventListener('DOMContentLoaded', function () {
  const collapse = document.querySelector('.navbar-collapse');
  if (collapse) {
    collapse.querySelectorAll('a[href]').forEach(function (link) {
      link.addEventListener('click', function () {
        if (document.body.classList.contains('menu-open')) {
          setMobileMenuState(false, false);
        }
      });
    });
  }
});
