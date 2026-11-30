(function () {
  'use strict';

  var SENHAS_COMUNS = [
    '12345678', '123456789', '1234567890', 'password',
    'senha123', 'senha1234', 'qwerty123', 'abc12345', '00000000', '11111111'
  ];

  document.addEventListener('DOMContentLoaded', function () {
    // Foco acessível no alerta de erro vindo do servidor
    var serverErr = document.getElementById('resetServerError');
    if (serverErr) serverErr.focus();

    // 1. Formulário de solicitação de recuperação (e-mail)
    var reqForm = document.getElementById('resetRequestForm');
    if (reqForm) {
      var emailInput = document.getElementById('id_email');
      var emailErr = document.getElementById('reset-email-error');
      var fieldWrap = document.getElementById('field-reset-email');
      var reqBtn = document.getElementById('resetSubmitBtn');
      var enviandoReq = false;

      if (emailInput) {
        emailInput.addEventListener('input', function () {
          if (fieldWrap) fieldWrap.classList.remove('has-error');
          if (emailErr) {
            emailErr.textContent = '';
            emailErr.hidden = true;
          }
        });
      }

      reqForm.addEventListener('submit', function (e) {
        if (enviandoReq) {
          e.preventDefault();
          return;
        }
        var valor = emailInput ? emailInput.value.trim() : '';
        if (!valor || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(valor)) {
          e.preventDefault();
          if (fieldWrap) fieldWrap.classList.add('has-error');
          if (emailErr) {
            emailErr.textContent = valor
              ? 'Informe um endereço de e-mail válido.'
              : 'Informe seu e-mail cadastrado.';
            emailErr.hidden = false;
          }
          if (emailInput) emailInput.focus();
          return;
        }
        emailInput.value = valor;
        enviandoReq = true;
        if (reqBtn) {
          reqBtn.disabled = true;
          var lbl = reqBtn.querySelector('.login-btn-label');
          var ic = reqBtn.querySelector('.login-btn-icon');
          var sp = reqBtn.querySelector('.login-btn-spinner');
          if (lbl) lbl.textContent = 'Enviando solicitação...';
          if (ic) ic.hidden = true;
          if (sp) sp.hidden = false;
        }
      });
    }

    // 2. Botão de reenvio na tela de confirmação
    var resendForm = document.getElementById('resendResetForm');
    if (resendForm) {
      var resendBtn = document.getElementById('resendResetBtn');
      var reenviando = false;
      resendForm.addEventListener('submit', function (e) {
        if (reenviando) {
          e.preventDefault();
          return;
        }
        reenviando = true;
        if (resendBtn) {
          resendBtn.disabled = true;
          var lbl = resendBtn.querySelector('.login-btn-label');
          var sp = resendBtn.querySelector('.login-btn-spinner');
          if (lbl) lbl.textContent = 'Solicitando novo link...';
          if (sp) sp.hidden = false;
        }
      });
    }

    // 3. Mostrar / ocultar senha (unificado para nova senha e confirmação)
    document.querySelectorAll('.login-toggle-password[data-target]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var input = document.getElementById(btn.getAttribute('data-target'));
        var icon = btn.querySelector('i');
        if (!input || !icon) return;
        var mostrando = input.getAttribute('type') === 'text';
        input.setAttribute('type', mostrando ? 'password' : 'text');
        btn.setAttribute('aria-pressed', mostrando ? 'false' : 'true');
        btn.setAttribute('aria-label', mostrando ? 'Mostrar senha' : 'Ocultar senha');
        icon.classList.toggle('ti-eye', mostrando);
        icon.classList.toggle('ti-eye-off', !mostrando);
      });
    });

    // 4. Formulário de definição da nova senha + indicador local de qualidade
    var confirmForm = document.getElementById('resetConfirmForm');
    if (confirmForm) {
      var p1 = document.getElementById('id_new_password1');
      var p2 = document.getElementById('id_new_password2');
      var p1Err = document.getElementById('newpass1-error');
      var p2Err = document.getElementById('newpass2-error');
      var bar = document.getElementById('resetPassFill');
      var statusTxt = document.getElementById('resetPassStatus');
      var saveBtn = document.getElementById('resetSaveBtn');
      var salvando = false;

      if (p1 && bar && statusTxt) {
        p1.addEventListener('input', function () {
          var val = p1.value;
          bar.className = 'login-pass-bar-fill';
          statusTxt.className = 'login-pass-status';
          if (p1Err) { p1Err.hidden = true; p1Err.textContent = ''; }
          var f1 = document.getElementById('field-newpass1');
          if (f1) f1.classList.remove('has-error');

          if (!val) {
            statusTxt.textContent = 'Mínimo de 8 caracteres. Frases-senha são bem-vindas.';
            return;
          }
          if (val.length < 8 || SENHAS_COMUNS.indexOf(val.toLowerCase()) !== -1) {
            bar.classList.add('is-weak');
            statusTxt.classList.add('is-weak');
            statusTxt.textContent = 'Insuficiente — use pelo menos 8 caracteres e evite senhas comuns.';
          } else if (val.length < 11 && !(/[A-Za-z]/.test(val) && /\d/.test(val))) {
            bar.classList.add('is-medium');
            statusTxt.classList.add('is-medium');
            statusTxt.textContent = 'Pode melhorar — tente combinar letras e números ou usar uma frase maior.';
          } else {
            bar.classList.add('is-ok');
            statusTxt.classList.add('is-ok');
            statusTxt.textContent = 'Adequada conforme os critérios.';
          }
        });
      }

      var matchTxt = document.getElementById('newpass2-match');
      function atualizarCorrespondencia() {
        if (!p1 || !p2 || !matchTxt) return;
        if (!p2.value) {
          matchTxt.hidden = true;
          matchTxt.textContent = '';
          matchTxt.className = 'login-pass-status';
          return;
        }
        matchTxt.hidden = false;
        if (p1.value === p2.value) {
          matchTxt.className = 'login-pass-status is-ok';
          matchTxt.textContent = 'As senhas coincidem.';
        } else {
          matchTxt.className = 'login-pass-status is-weak';
          matchTxt.textContent = 'As senhas ainda não coincidem.';
        }
      }

      if (p1) {
        p1.addEventListener('input', atualizarCorrespondencia);
      }

      if (p2) {
        p2.addEventListener('input', function () {
          if (p2Err) { p2Err.hidden = true; p2Err.textContent = ''; }
          var f2 = document.getElementById('field-newpass2');
          if (f2) f2.classList.remove('has-error');
          atualizarCorrespondencia();
        });
      }

      confirmForm.addEventListener('submit', function (e) {
        if (salvando) {
          e.preventDefault();
          return;
        }
        var ok = true;
        if (!p1 || p1.value.length < 8 || SENHAS_COMUNS.indexOf(p1.value.toLowerCase()) !== -1) {
          ok = false;
          var f1 = document.getElementById('field-newpass1');
          if (f1) f1.classList.add('has-error');
          if (p1Err) {
            p1Err.textContent = 'A senha precisa ter pelo menos 8 caracteres e não ser muito comum.';
            p1Err.hidden = false;
          }
          if (p1) p1.focus();
        } else if (!p2 || p1.value !== p2.value) {
          ok = false;
          var f2 = document.getElementById('field-newpass2');
          if (f2) f2.classList.add('has-error');
          if (p2Err) {
            p2Err.textContent = 'As senhas informadas não correspondem.';
            p2Err.hidden = false;
          }
          if (p2) p2.focus();
        }

        if (!ok) {
          e.preventDefault();
          return;
        }

        salvando = true;
        if (saveBtn) {
          saveBtn.disabled = true;
          var lbl = saveBtn.querySelector('.login-btn-label');
          var ic = saveBtn.querySelector('.login-btn-icon');
          var sp = saveBtn.querySelector('.login-btn-spinner');
          if (lbl) lbl.textContent = 'Redefinindo sua senha...';
          if (ic) ic.hidden = true;
          if (sp) sp.hidden = false;
        }
      });
    }
  });
})();
