(function () {
  'use strict';

  function normalizarTexto(texto) {
    return (texto || '')
      .toLowerCase()
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .trim();
  }

  document.addEventListener('DOMContentLoaded', function () {
    // Carrossel suave das imagens principais no Hero de Sobre
    var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    document.querySelectorAll('[data-sobre-rotator]').forEach(function (container) {
      var slides = Array.prototype.slice.call(container.querySelectorAll('.sobre-rotator-slide'));
      if (slides.length <= 1) return;
      var dots = Array.prototype.slice.call(container.querySelectorAll('[data-rotator-dot]'));
      var captionEl = container.querySelector('[data-rotator-caption]');
      var intervalMs = parseInt(container.getAttribute('data-interval') || '5000', 10);
      var startIdx = parseInt(container.getAttribute('data-start-index') || '0', 10);
      var current = startIdx % slides.length;
      var timer = null;

      function goTo(index) {
        current = (index + slides.length) % slides.length;
        slides.forEach(function (img, idx) {
          img.classList.toggle('is-active', idx === current);
        });
        dots.forEach(function (dot, idx) {
          var active = idx === current;
          dot.classList.toggle('is-active', active);
          dot.setAttribute('aria-pressed', active ? 'true' : 'false');
        });
        if (captionEl && slides[current]) {
          captionEl.textContent = slides[current].getAttribute('data-caption') || slides[current].alt || '';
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
          goTo(parseInt(dot.getAttribute('data-rotator-dot') || '0', 10));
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

    var tabButtons = Array.prototype.slice.call(document.querySelectorAll('.sobre-tab-btn'));
    var tabPanels = Array.prototype.slice.call(document.querySelectorAll('.sobre-panel'));
    var validTabs = ['projeto', 'eixos', 'time', 'identidade'];

    function ativarAba(abaKey, opcoes) {
      var opts = opcoes || {};
      if (validTabs.indexOf(abaKey) === -1) {
        abaKey = 'projeto';
      }

      tabButtons.forEach(function (btn) {
        var ativo = btn.getAttribute('data-aba') === abaKey;
        btn.setAttribute('aria-selected', ativo ? 'true' : 'false');
        btn.setAttribute('tabindex', ativo ? '0' : '-1');
      });

      tabPanels.forEach(function (panel) {
        var ativo = panel.id === 'aba-' + abaKey;
        panel.hidden = !ativo;
        panel.classList.toggle('is-active', ativo);
      });

      if (opts.atualizarUrl !== false && window.history && window.history.replaceState) {
        try {
          var url = new URL(window.location.href);
          if (abaKey === 'projeto') {
            url.searchParams.delete('aba');
          } else {
            url.searchParams.set('aba', abaKey);
          }
          url.hash = '';
          window.history.replaceState(null, '', url.toString());
        } catch (err) {
          // Ignora se URL API não estiver disponível
        }
      }

      if (opts.rolarParaBarra) {
        var tabsBar = document.querySelector('.sobre-tabs-bar');
        if (tabsBar) {
          tabsBar.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      }
    }

    // Clique e navegação por teclado nas abas (WCAG Tabs Pattern)
    tabButtons.forEach(function (btn, index) {
      btn.addEventListener('click', function () {
        ativarAba(btn.getAttribute('data-aba'));
      });

      btn.addEventListener('keydown', function (e) {
        var novoIndice = null;
        if (e.key === 'ArrowRight') {
          novoIndice = (index + 1) % tabButtons.length;
        } else if (e.key === 'ArrowLeft') {
          novoIndice = (index - 1 + tabButtons.length) % tabButtons.length;
        } else if (e.key === 'Home') {
          novoIndice = 0;
        } else if (e.key === 'End') {
          novoIndice = tabButtons.length - 1;
        }
        if (novoIndice !== null) {
          e.preventDefault();
          var alvo = tabButtons[novoIndice];
          alvo.focus();
          ativarAba(alvo.getAttribute('data-aba'));
        }
      });
    });

    // Botões internos que trocam para outra aba (ex: "Conhecer os 7 eixos temáticos")
    document.querySelectorAll('[data-switch-tab]').forEach(function (trigger) {
      trigger.addEventListener('click', function () {
        var destino = trigger.getAttribute('data-switch-tab');
        ativarAba(destino, { rolarParaBarra: true });
      });
    });

    // Suporte a hash direto na URL (ex: /sobre/#eixos ou /sobre/#aba-time)
    if (window.location.hash) {
      var hashLimpo = window.location.hash.replace(/^#(aba-)?/, '').toLowerCase();
      if (validTabs.indexOf(hashLimpo) !== -1) {
        ativarAba(hashLimpo, { atualizarUrl: false });
      }
    }

    // Busca sem acentos na lista de bolsistas 2026
    var searchInput = document.getElementById('searchBolsistas');
    var gruposContainer = document.getElementById('bolsistasGrupos');
    var statusEl = document.getElementById('bolsistasSearchStatus');
    var emptyEl = document.getElementById('bolsistasEmptyState');

    if (searchInput && gruposContainer) {
      searchInput.addEventListener('input', function () {
        var termo = normalizarTexto(searchInput.value);
        var grupos = gruposContainer.querySelectorAll('.sobre-bolsistas-grupo');
        var totalEncontradas = 0;

        grupos.forEach(function (grupo) {
          var cards = grupo.querySelectorAll('[data-bolsista-nome]');
          var visiveisNoGrupo = 0;

          cards.forEach(function (card) {
            var nome = normalizarTexto(card.getAttribute('data-bolsista-nome'));
            var corresponde = !termo || nome.indexOf(termo) !== -1;
            card.hidden = !corresponde;
            if (corresponde) {
              visiveisNoGrupo += 1;
              totalEncontradas += 1;
            }
          });

          grupo.hidden = visiveisNoGrupo === 0;
        });

        if (statusEl) {
          if (termo) {
            statusEl.hidden = false;
            statusEl.textContent =
              totalEncontradas === 1
                ? '1 bolsista encontrada.'
                : totalEncontradas + ' bolsistas encontradas.';
          } else {
            statusEl.hidden = true;
            statusEl.textContent = '';
          }
        }

        if (emptyEl) {
          emptyEl.hidden = totalEncontradas > 0;
        }
      });
    }

    // Copiar código hexadecimal na aba Identidade Visual
    var copyLive = document.getElementById('copyColorFeedback');
    document.querySelectorAll('.sobre-cor-card[data-hex]').forEach(function (card) {
      card.addEventListener('click', function () {
        var hex = card.getAttribute('data-hex');
        if (!hex) return;

        var concluir = function () {
          card.classList.add('is-copied');
          if (copyLive) {
            copyLive.textContent = 'Código ' + hex + ' copiado para a área de transferência.';
          }
          window.setTimeout(function () {
            card.classList.remove('is-copied');
          }, 1600);
        };

        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(hex).then(concluir).catch(concluir);
        } else {
          var temp = document.createElement('textarea');
          temp.value = hex;
          temp.setAttribute('readonly', '');
          temp.style.position = 'absolute';
          temp.style.left = '-9999px';
          document.body.appendChild(temp);
          temp.select();
          try {
            document.execCommand('copy');
          } catch (e) {
            // Fallback silencioso
          }
          document.body.removeChild(temp);
          concluir();
        }
      });
    });

    // Animação suave opcional dos contadores de metas (respeitando prefers-reduced-motion)
    var prefersReduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var metasGrid = document.querySelector('.sobre-metas-strip');
    var counters = document.querySelectorAll('.sobre-meta-valor.counter');
    var countersAnimated = false;

    if (!prefersReduced && metasGrid && counters.length && 'IntersectionObserver' in window) {
      var observer = new IntersectionObserver(function (entries) {
        if (entries[0].isIntersecting && !countersAnimated) {
          countersAnimated = true;
          counters.forEach(function (counter) {
            var target = parseInt(counter.getAttribute('data-target'), 10);
            var suffix = counter.getAttribute('data-suffix') || '';
            if (isNaN(target)) return;
            var atual = 0;
            var passo = Math.max(1, Math.ceil(target / 36));
            var timer = window.setInterval(function () {
              atual += passo;
              if (atual >= target) {
                atual = target;
                window.clearInterval(timer);
              }
              var formatado = atual >= 1000
                ? atual.toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.')
                : String(atual);
              counter.textContent = formatado + suffix;
            }, 28);
          });
          observer.disconnect();
        }
      }, { threshold: 0.25 });

      observer.observe(metasGrid);
    }
  });
})();
