(function () {
  'use strict';

  var SENHAS_COMUNS = [
    '12345678', '123456789', '1234567890', 'password',
    'senha123', 'senha1234', 'qwerty123', 'abc12345', '00000000', '11111111'
  ];

  function calcularIdade(isoDate) {
    if (!isoDate || !/^\d{4}-\d{2}-\d{2}$/.test(isoDate)) return null;
    var partes = isoDate.split('-').map(Number);
    var nasc = new Date(partes[0], partes[1] - 1, partes[2]);
    if (
      nasc.getFullYear() !== partes[0] ||
      nasc.getMonth() !== partes[1] - 1 ||
      nasc.getDate() !== partes[2]
    ) {
      return null;
    }
    var hoje = new Date();
    hoje.setHours(0, 0, 0, 0);
    if (nasc > hoje || partes[0] < 1900) return -1;
    var idade = hoje.getFullYear() - nasc.getFullYear();
    var m = hoje.getMonth() - nasc.getMonth();
    if (m < 0 || (m === 0 && hoje.getDate() < nasc.getDate())) {
      idade -= 1;
    }
    return idade;
  }

  function formatarDataBr(isoDate) {
    if (!isoDate || !/^\d{4}-\d{2}-\d{2}$/.test(isoDate)) return '—';
    var p = isoDate.split('-');
    return p[2] + '/' + p[1] + '/' + p[0];
  }

  document.addEventListener('DOMContentLoaded', function () {
    var form = document.getElementById('cadastroForm');
    if (!form) return;

    var totalSteps = 3;
    var passoInicial = parseInt(form.getAttribute('data-passo-inicial') || '1', 10);
    var currentStep = (passoInicial >= 1 && passoInicial <= 3) ? passoInicial : 1;
    var enviando = false;
    var formularioAlterado = false;

    var btnVoltar = document.getElementById('btnVoltar');
    var btnAvancar = document.getElementById('btnAvancar');
    var btnEnviar = document.getElementById('btnEnviar');
    var stepCounter = document.getElementById('stepCounter');
    var progressFill = document.getElementById('cadProgressFill');
    var erroBox = document.getElementById('wizardErro');
    var stepLive = document.getElementById('stepLiveStatus');

    var nomeInput = document.getElementById('cad_nome');
    var nascInput = document.getElementById('cad_nasc');
    var cidadeInput = document.getElementById('cad_cidade');
    var escolaInput = document.getElementById('cad_escola');
    var emailInput = document.getElementById('cad_email');
    var passInput = document.getElementById('cad_password');
    var aceiteLgpd = document.getElementById('aceiteLgpd');
    var blocoResponsavel = document.getElementById('blocoResponsavel');
    var aceiteResponsavel = document.getElementById('aceiteResponsavel');

    var eixosOrdemInput = document.getElementById('eixosOrdemInput');
    var eixosCounter = document.getElementById('eixosCounter');
    var selecaoBox = document.getElementById('suaSelecaoBox');
    var selecaoList = document.getElementById('suaSelecaoList');
    var btnInverter = document.getElementById('btnInverterEixos');
    var limitNote = document.getElementById('eixosLimitNote');

    var selecionados = [];

    function mostrarErro(msg) {
      if (!erroBox) return;
      if (!msg) {
        erroBox.hidden = true;
        erroBox.querySelector('span').textContent = '';
        return;
      }
      erroBox.querySelector('span').textContent = msg;
      erroBox.hidden = false;
    }

    function atualizarBlocoMenor() {
      if (!blocoResponsavel || !aceiteResponsavel || !nascInput) return;
      var idade = calcularIdade(nascInput.value);
      var ehMenor = idade !== null && idade >= 0 && idade < 18;
      blocoResponsavel.hidden = !ehMenor;
      aceiteResponsavel.required = ehMenor;
      if (!ehMenor) {
        aceiteResponsavel.checked = false;
      }
    }

    function obterNomeEixo(id) {
      var el = document.querySelector('.cad-eixo-card[data-eixo-id="' + id + '"]');
      return el ? el.getAttribute('data-eixo-name') : id;
    }

    function atualizarRevisao() {
      var revNome = document.getElementById('revNome');
      var revNasc = document.getElementById('revNasc');
      var revCidade = document.getElementById('revCidade');
      var revEscola = document.getElementById('revEscola');
      var revMod = document.getElementById('revModalidade');
      var revPrin = document.getElementById('revEixoPrincipal');
      var revSecWrap = document.getElementById('revEixoSecundarioWrap');
      var revSec = document.getElementById('revEixoSecundario');
      var revEmail = document.getElementById('revEmail');

      if (revNome) revNome.textContent = nomeInput.value.trim() || '—';
      if (revNasc) revNasc.textContent = formatarDataBr(nascInput.value);
      if (revCidade) revCidade.textContent = cidadeInput.value.trim() || '—';
      if (revEscola) revEscola.textContent = escolaInput.value.trim() || '—';

      var modChecked = form.querySelector('input[name="tipo_participacao"]:checked');
      if (revMod) {
        revMod.textContent = modChecked
          ? (modChecked.value === 'bolsista' ? 'Bolsista' : 'Cursista')
          : '—';
      }

      if (revPrin) {
        revPrin.textContent = selecionados[0] ? obterNomeEixo(selecionados[0]) : '—';
      }
      if (revSecWrap && revSec) {
        if (selecionados[1]) {
          revSec.textContent = obterNomeEixo(selecionados[1]);
          revSecWrap.hidden = false;
        } else {
          revSecWrap.hidden = true;
        }
      }
      if (revEmail) revEmail.textContent = emailInput.value.trim() || 'A preencher acima';
    }

    function updateWizard(rolar) {
      for (var i = 1; i <= totalSteps; i++) {
        var pane = document.getElementById('step-' + i);
        var btn = document.getElementById('step-ind-' + i);
        var check = document.getElementById('step-check-' + i);
        var num = document.getElementById('step-num-' + i);

        if (pane) {
          var ativo = i === currentStep;
          pane.classList.toggle('is-active', ativo);
          pane.hidden = !ativo;
        }
        if (btn) {
          btn.classList.remove('is-active', 'is-done');
          btn.removeAttribute('aria-current');
          if (i < currentStep) {
            btn.classList.add('is-done');
            btn.disabled = false;
            if (check) check.hidden = false;
            if (num) num.hidden = true;
          } else if (i === currentStep) {
            btn.classList.add('is-active');
            btn.setAttribute('aria-current', 'step');
            btn.disabled = false;
            if (check) check.hidden = true;
            if (num) num.hidden = false;
          } else {
            btn.disabled = true;
            if (check) check.hidden = true;
            if (num) num.hidden = false;
          }
        }
      }

      if (stepCounter) stepCounter.textContent = 'Etapa ' + currentStep + ' de ' + totalSteps;
      if (progressFill) progressFill.style.width = ((currentStep / totalSteps) * 100) + '%';
      if (btnVoltar) btnVoltar.hidden = currentStep === 1;
      if (btnAvancar) btnAvancar.hidden = currentStep === totalSteps;
      if (btnEnviar) btnEnviar.hidden = currentStep !== totalSteps;

      if (currentStep === 3) {
        atualizarBlocoMenor();
        atualizarRevisao();
      }

      if (stepLive) {
        var nomes = { 1: 'Dados pessoais', 2: 'Participação e eixos', 3: 'Acesso e revisão' };
        stepLive.textContent = 'Etapa ' + currentStep + ' de 3: ' + nomes[currentStep];
      }

      if (rolar) {
        var card = document.querySelector('.cad-main');
        if (card) card.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }

    function limparErrosCampos() {
      form.querySelectorAll('.cad-field.has-error').forEach(function (f) {
        f.classList.remove('has-error');
      });
    }

    function marcarCampoErro(inputEl) {
      limparErrosCampos();
      if (!inputEl) return;
      var campo = inputEl.closest('.cad-field');
      if (campo) campo.classList.add('has-error');
      inputEl.focus();
    }

    function validarPasso(passo) {
      limparErrosCampos();
      if (passo === 1) {
        if (!nomeInput.value.trim()) {
          mostrarErro('Informe seu nome completo.');
          marcarCampoErro(nomeInput);
          return false;
        }
        var idade = calcularIdade(nascInput.value);
        if (idade === null || idade < 0) {
          mostrarErro('Informe uma data de nascimento válida (não pode ser futura).');
          marcarCampoErro(nascInput);
          return false;
        }
        if (!cidadeInput.value.trim()) {
          mostrarErro('Informe a sua cidade.');
          marcarCampoErro(cidadeInput);
          return false;
        }
        if (!escolaInput.value.trim()) {
          mostrarErro('Informe o nome da escola ou instituição.');
          marcarCampoErro(escolaInput);
          return false;
        }
      }

      if (passo === 2) {
        if (!form.querySelector('input[name="tipo_participacao"]:checked')) {
          mostrarErro('Selecione sua modalidade de participação (Bolsista ou Cursista).');
          return false;
        }
        if (selecionados.length === 0) {
          mostrarErro('Selecione pelo menos um eixo principal de atuação.');
          return false;
        }
      }

      if (passo === 3) {
        var emailVal = emailInput.value.trim();
        if (!emailVal || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(emailVal)) {
          mostrarErro('Informe um endereço de e-mail válido.');
          marcarCampoErro(emailInput);
          return false;
        }
        var senha = passInput.value;
        if (senha.length < 8) {
          mostrarErro('Sua senha precisa ter pelo menos 8 caracteres.');
          marcarCampoErro(passInput);
          return false;
        }
        if (SENHAS_COMUNS.indexOf(senha.toLowerCase()) !== -1) {
          mostrarErro('Escolha uma senha mais segura, evitando combinações muito comuns.');
          marcarCampoErro(passInput);
          return false;
        }
        if (!aceiteLgpd.checked) {
          mostrarErro('Confirme a concordância com os Termos de Uso e a ciência da Política de Privacidade.');
          aceiteLgpd.focus();
          return false;
        }
        if (blocoResponsavel && !blocoResponsavel.hidden && !aceiteResponsavel.checked) {
          mostrarErro('Para menores de 18 anos, confirme a ciência e autorização do responsável legal.');
          aceiteResponsavel.focus();
          return false;
        }
      }

      mostrarErro('');
      return true;
    }

    // Navegação stepper (clicar em etapas já concluídas)
    for (var s = 1; s <= totalSteps; s++) {
      (function (stepNum) {
        var indBtn = document.getElementById('step-ind-' + stepNum);
        if (indBtn) {
          indBtn.addEventListener('click', function () {
            if (stepNum < currentStep) {
              mostrarErro('');
              currentStep = stepNum;
              updateWizard(true);
            }
          });
        }
      })(s);
    }

    // Botões Editar na revisão da Etapa 3
    document.querySelectorAll('[data-edit-step]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var alvo = parseInt(btn.getAttribute('data-edit-step'), 10);
        if (alvo >= 1 && alvo < currentStep) {
          mostrarErro('');
          currentStep = alvo;
          updateWizard(true);
        }
      });
    });

    if (btnAvancar) {
      btnAvancar.addEventListener('click', function () {
        if (currentStep < totalSteps && validarPasso(currentStep)) {
          currentStep += 1;
          updateWizard(true);
        }
      });
    }

    if (btnVoltar) {
      btnVoltar.addEventListener('click', function () {
        if (currentStep > 1) {
          mostrarErro('');
          currentStep -= 1;
          updateWizard(true);
        }
      });
    }

    // Modalidades (radio cards)
    var modRadios = form.querySelectorAll('input[name="tipo_participacao"]');
    function syncModalidades() {
      modRadios.forEach(function (radio) {
        var card = radio.closest('.cad-mod-card');
        if (card) card.classList.toggle('is-selected', radio.checked);
      });
    }
    modRadios.forEach(function (radio) {
      radio.addEventListener('change', function () {
        mostrarErro('');
        syncModalidades();
      });
    });
    syncModalidades();

    // Eixos temáticos (máx 2, prioridade explícita + inversão + remoção)
    var eixoCards = Array.prototype.slice.call(document.querySelectorAll('.cad-eixo-card'));

    function updateEixosUI() {
      var cheio = selecionados.length >= 2;

      eixoCards.forEach(function (card) {
        var id = card.getAttribute('data-eixo-id');
        var cb = card.querySelector('input[type="checkbox"]');
        var badge = card.querySelector('.cad-eixo-badge');
        var idx = selecionados.indexOf(id);

        card.classList.remove('is-primary', 'is-secondary', 'is-locked');
        if (cb) cb.checked = idx !== -1;

        if (badge) badge.remove();

        if (idx === 0) {
          card.classList.add('is-primary');
          card.querySelector('.cad-eixo-info').insertAdjacentHTML(
            'beforeend',
            '<span class="cad-eixo-badge cad-eixo-badge--primary"><i class="ti ti-check" aria-hidden="true"></i> Eixo principal</span>'
          );
        } else if (idx === 1) {
          card.classList.add('is-secondary');
          card.querySelector('.cad-eixo-info').insertAdjacentHTML(
            'beforeend',
            '<span class="cad-eixo-badge cad-eixo-badge--secondary"><i class="ti ti-check" aria-hidden="true"></i> Eixo secundário</span>'
          );
        } else if (cheio) {
          card.classList.add('is-locked');
        }
      });

      if (eixosOrdemInput) {
        eixosOrdemInput.value = selecionados.join(',');
      }

      if (eixosCounter) {
        eixosCounter.textContent = selecionados.length + ' de 2 eixos selecionados';
        eixosCounter.classList.toggle('is-full', cheio);
      }

      if (limitNote) {
        limitNote.hidden = !cheio;
      }

      if (selecaoBox && selecaoList) {
        if (selecionados.length === 0) {
          selecaoBox.hidden = true;
          selecaoList.innerHTML = '';
        } else {
          selecaoBox.hidden = false;
          if (btnInverter) btnInverter.hidden = selecionados.length < 2;
          selecaoList.innerHTML = '';

          selecionados.forEach(function (id, index) {
            var item = document.createElement('div');
            item.className = 'cad-selecao-item';
            var papel = index === 0 ? 'Eixo principal' : 'Eixo secundário';
            var pillClass = index === 0 ? 'cad-selecao-pill--p' : 'cad-selecao-pill--s';
            item.innerHTML =
              '<div class="cad-selecao-item-left">' +
                '<span class="cad-selecao-pill ' + pillClass + '">' + papel + '</span>' +
                '<strong>' + obterNomeEixo(id) + '</strong>' +
              '</div>' +
              '<button type="button" class="cad-remove-btn" data-remove-eixo="' + id + '" aria-label="Remover ' + obterNomeEixo(id) + '">' +
                '<i class="ti ti-x" aria-hidden="true"></i> Remover' +
              '</button>';
            selecaoList.appendChild(item);
          });

          selecaoList.querySelectorAll('[data-remove-eixo]').forEach(function (btnRem) {
            btnRem.addEventListener('click', function () {
              var idRem = btnRem.getAttribute('data-remove-eixo');
              selecionados = selecionados.filter(function (x) { return x !== idRem; });
              updateEixosUI();
            });
          });
        }
      }
    }

    function toggleEixo(id) {
      var idx = selecionados.indexOf(id);
      if (idx !== -1) {
        selecionados.splice(idx, 1);
        mostrarErro('');
        updateEixosUI();
      } else if (selecionados.length < 2) {
        selecionados.push(id);
        mostrarErro('');
        updateEixosUI();
      } else {
        mostrarErro('Você já escolheu 2 eixos. Remova um eixo na área "Sua seleção" para escolher outro.');
      }
    }

    eixoCards.forEach(function (card) {
      var id = card.getAttribute('data-eixo-id');
      var cb = card.querySelector('input[type="checkbox"]');

      card.addEventListener('click', function (e) {
        e.preventDefault();
        toggleEixo(id);
      });

      if (cb) {
        cb.addEventListener('keydown', function (e) {
          if (e.key === ' ' || e.key === 'Spacebar') {
            e.preventDefault();
            toggleEixo(id);
          }
        });
      }
    });

    if (btnInverter) {
      btnInverter.addEventListener('click', function () {
        if (selecionados.length === 2) {
          selecionados.reverse();
          updateEixosUI();
        }
      });
    }

    // Restaura eixos vindos do servidor em caso de erro de validação
    if (eixosOrdemInput && eixosOrdemInput.value) {
      eixosOrdemInput.value.split(',').forEach(function (id) {
        id = id.trim();
        if (id && selecionados.indexOf(id) === -1 && selecionados.length < 2) {
          selecionados.push(id);
        }
      });
    } else {
      eixoCards.forEach(function (card) {
        var cb = card.querySelector('input[type="checkbox"]');
        if (cb && cb.checked && selecionados.length < 2) {
          selecionados.push(card.getAttribute('data-eixo-id'));
        }
      });
    }
    updateEixosUI();

    // Qualidade local da senha
    var passBar = document.getElementById('passStrengthFill');
    var passStatus = document.getElementById('passStrengthText');
    if (passInput && passBar && passStatus) {
      passInput.addEventListener('input', function () {
        var val = passInput.value;
        passBar.className = 'cad-pass-bar-fill';
        passStatus.className = 'cad-pass-status';

        if (!val) {
          passStatus.textContent = 'Mínimo de 8 caracteres. Frases-senha são bem-vindas.';
          return;
        }
        if (val.length < 8 || SENHAS_COMUNS.indexOf(val.toLowerCase()) !== -1) {
          passBar.classList.add('is-weak');
          passStatus.classList.add('is-weak');
          passStatus.textContent = 'Insuficiente — use pelo menos 8 caracteres e evite senhas comuns.';
        } else if (val.length < 11 && !(/[A-Za-z]/.test(val) && /\d/.test(val))) {
          passBar.classList.add('is-medium');
          passStatus.classList.add('is-medium');
          passStatus.textContent = 'Pode melhorar — tente combinar letras e números ou usar uma frase maior.';
        } else {
          passBar.classList.add('is-ok');
          passStatus.classList.add('is-ok');
          passStatus.textContent = 'Adequada conforme os critérios.';
        }
      });
    }

    // Mostrar/ocultar senha acessível
    var togglePassBtn = document.getElementById('toggleCadPassBtn');
    var togglePassIcon = document.getElementById('toggleCadPassIcon');
    if (togglePassBtn && passInput && togglePassIcon) {
      togglePassBtn.addEventListener('click', function () {
        var mostrando = passInput.getAttribute('type') === 'text';
        passInput.setAttribute('type', mostrando ? 'password' : 'text');
        togglePassBtn.setAttribute('aria-pressed', mostrando ? 'false' : 'true');
        togglePassBtn.setAttribute('aria-label', mostrando ? 'Mostrar senha' : 'Ocultar senha');
        togglePassIcon.classList.toggle('ti-eye', mostrando);
        togglePassIcon.classList.toggle('ti-eye-off', !mostrando);
      });
    }

    // Atualiza e-mail na revisão ao digitar
    if (emailInput) {
      emailInput.addEventListener('input', atualizarRevisao);
    }
    if (nascInput) {
      nascInput.addEventListener('change', atualizarBlocoMenor);
    }

    // Detecta alterações para aviso de saída não salva e limpa erro visual do campo editado
    form.addEventListener('input', function (e) {
      formularioAlterado = true;
      var campo = e.target && e.target.closest ? e.target.closest('.cad-field') : null;
      if (campo) campo.classList.remove('has-error');
    });
    window.addEventListener('beforeunload', function (e) {
      if (formularioAlterado && !enviando) {
        e.preventDefault();
        e.returnValue = '';
      }
    });

    // Enter avança etapa em vez de submeter prematuramente
    form.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' && currentStep < totalSteps && e.target.tagName === 'INPUT') {
        e.preventDefault();
        if (btnAvancar) btnAvancar.click();
      }
    });

    // Submissão final validando todas as etapas + loading
    form.addEventListener('submit', function (e) {
      if (enviando) {
        e.preventDefault();
        return;
      }
      for (var p = 1; p <= totalSteps; p++) {
        if (!validarPasso(p)) {
          e.preventDefault();
          currentStep = p;
          updateWizard(true);
          return;
        }
      }
      enviando = true;
      if (btnEnviar) {
        btnEnviar.disabled = true;
        var lbl = btnEnviar.querySelector('.cad-btn-label');
        var ic = btnEnviar.querySelector('.cad-btn-icon');
        var sp = btnEnviar.querySelector('.cad-spinner');
        if (lbl) lbl.textContent = 'Enviando...';
        if (ic) ic.hidden = true;
        if (sp) sp.hidden = false;
      }
    });

    updateWizard(false);
  });
})();
