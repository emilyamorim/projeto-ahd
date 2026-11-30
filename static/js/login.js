(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    var form = document.getElementById('loginForm');
    var emailInput = document.getElementById('id_username');
    var passwordInput = document.getElementById('id_password');
    var toggleBtn = document.getElementById('togglePasswordBtn');
    var toggleIcon = document.getElementById('toggleIcon');
    var submitBtn = document.getElementById('loginSubmitBtn');
    var errorBanner = document.getElementById('loginErrorBanner');

    // Foco acessível no alerta de erro vindo do servidor
    if (errorBanner) {
      errorBanner.focus();
    }

    // Mostrar / ocultar senha com atualização de aria-pressed e aria-label
    if (toggleBtn && passwordInput && toggleIcon) {
      toggleBtn.addEventListener('click', function () {
        var mostrando = passwordInput.getAttribute('type') === 'text';
        var novoTipo = mostrando ? 'password' : 'text';
        passwordInput.setAttribute('type', novoTipo);
        toggleBtn.setAttribute('aria-pressed', mostrando ? 'false' : 'true');
        toggleBtn.setAttribute('aria-label', mostrando ? 'Mostrar senha' : 'Ocultar senha');

        if (mostrando) {
          toggleIcon.classList.remove('ti-eye-off');
          toggleIcon.classList.add('ti-eye');
        } else {
          toggleIcon.classList.remove('ti-eye');
          toggleIcon.classList.add('ti-eye-off');
        }
      });
    }

    function setFieldError(fieldId, errorId, mensagem) {
      var field = document.getElementById(fieldId);
      var errorEl = document.getElementById(errorId);
      if (!field || !errorEl) return;

      if (mensagem) {
        field.classList.add('has-error');
        errorEl.textContent = mensagem;
        errorEl.hidden = false;
      } else {
        field.classList.remove('has-error');
        errorEl.textContent = '';
        errorEl.hidden = true;
      }
    }

    function validarEmail() {
      if (!emailInput) return true;
      var valor = emailInput.value.trim();
      if (!valor) {
        setFieldError('field-username', 'username-error', 'Informe seu e-mail cadastrado.');
        return false;
      }
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(valor)) {
        setFieldError('field-username', 'username-error', 'Informe um endereço de e-mail válido.');
        return false;
      }
      setFieldError('field-username', 'username-error', '');
      return true;
    }

    function validarSenha() {
      if (!passwordInput) return true;
      if (!passwordInput.value) {
        setFieldError('field-password', 'password-error', 'Informe sua senha para continuar.');
        return false;
      }
      setFieldError('field-password', 'password-error', '');
      return true;
    }

    if (emailInput) {
      emailInput.addEventListener('input', function () {
        if (document.getElementById('field-username').classList.contains('has-error')) {
          validarEmail();
        }
      });
    }

    if (passwordInput) {
      passwordInput.addEventListener('input', function () {
        if (document.getElementById('field-password').classList.contains('has-error')) {
          validarSenha();
        }
      });
    }

    // Validação amigável + estado de loading + proteção contra envio duplicado
    if (form) {
      var enviando = false;

      form.addEventListener('submit', function (e) {
        if (enviando) {
          e.preventDefault();
          return;
        }

        var emailOk = validarEmail();
        var senhaOk = validarSenha();

        if (!emailOk || !senhaOk) {
          e.preventDefault();
          if (!emailOk && emailInput) {
            emailInput.focus();
          } else if (!senhaOk && passwordInput) {
            passwordInput.focus();
          }
          return;
        }

        enviando = true;
        if (submitBtn) {
          submitBtn.disabled = true;
          var label = submitBtn.querySelector('.login-btn-label');
          var icon = submitBtn.querySelector('.login-btn-icon');
          var spinner = submitBtn.querySelector('.login-btn-spinner');
          if (label) label.textContent = 'Entrando...';
          if (icon) icon.hidden = true;
          if (spinner) spinner.hidden = false;
        }
      });
    }
  });
})();
