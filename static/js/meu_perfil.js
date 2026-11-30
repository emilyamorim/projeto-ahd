(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    var form = document.getElementById('form-editar-perfil-aluna');
    if (!form) return;

    var fotoInput = document.getElementById('foto_perfil');
    var removerInput = document.getElementById('remover_foto');
    var previewWrap = document.getElementById('avatar-preview');
    var btnRemover = document.getElementById('btn-remover-foto');
    var fotoErro = document.getElementById('foto-erro');
    var fotoErroTxt = document.getElementById('foto-erro-texto');
    var fotoInfo = document.getElementById('foto-info-dinamica');
    var fotoInfoTxt = document.getElementById('foto-info-texto');

    var bioInput = document.getElementById('bio');
    var bioCount = document.getElementById('bioCount');
    var bioToggle = document.getElementById('btnBioPreview');
    var bioPreviewBox = document.getElementById('bioPreviewBox');
    var bioPreviewText = document.getElementById('bioPreviewText');

    var saveBar = document.getElementById('alunaSaveBar');
    var saveStatus = document.getElementById('alunaSaveStatus');
    var btnSave = document.getElementById('btn-salvar-perfil');
    var btnDiscard = document.getElementById('btn-descartar-perfil');

    var tiposAceitos = ['image/jpeg', 'image/png', 'image/webp'];
    var inicial = {};
    var fotoAlterada = false;
    var enviando = false;
    var imgInicial = document.getElementById('avatar-img');
    var fotoOriginalSrc = (imgInicial && imgInicial.getAttribute('src')) ? imgInicial.getAttribute('src') : '';
    var socialErr = document.getElementById('socialUrlError');

    var campos = Array.prototype.slice.call(
      form.querySelectorAll('input[name], textarea[name]')
    ).filter(function (el) {
      return el.type !== 'hidden' && el.type !== 'file';
    });

    campos.forEach(function (el) {
      inicial[el.name] = el.value;
    });

    function verificarAlteracoes() {
      var sujo = fotoAlterada;
      if (!sujo) {
        for (var i = 0; i < campos.length; i++) {
          if (campos[i].value !== inicial[campos[i].name]) {
            sujo = true;
            break;
          }
        }
      }

      if (saveBar) saveBar.classList.toggle('is-dirty', sujo);
      if (btnSave) btnSave.disabled = !sujo;
      if (btnDiscard) btnDiscard.disabled = !sujo;
      if (saveStatus) {
        saveStatus.innerHTML = sujo
          ? '<i class="ti ti-edit" aria-hidden="true"></i> Você possui alterações não salvas.'
          : '<i class="ti ti-circle-check" aria-hidden="true"></i> Informações atualizadas.';
      }
      return sujo;
    }

    campos.forEach(function (el) {
      el.addEventListener('input', verificarAlteracoes);
      el.addEventListener('change', verificarAlteracoes);
    });

    // Contador e prévia local da biografia
    function atualizarBio() {
      if (!bioInput) return;
      var len = bioInput.value.length;
      if (bioCount) {
        bioCount.textContent = len + ' / 1.000 caracteres';
        bioCount.classList.toggle('is-limit', len > 1000);
      }
      if (bioPreviewText) {
        bioPreviewText.textContent = bioInput.value.trim()
          || 'Sua apresentação aparecerá aqui conforme você digitar.';
      }
    }

    if (bioInput) {
      bioInput.addEventListener('input', atualizarBio);
      atualizarBio();
    }

    if (bioToggle && bioPreviewBox) {
      bioToggle.addEventListener('click', function () {
        var abrindo = bioPreviewBox.hidden;
        bioPreviewBox.hidden = !abrindo;
        bioToggle.setAttribute('aria-expanded', abrindo ? 'true' : 'false');
        bioToggle.innerHTML = abrindo
          ? '<i class="ti ti-eye-off" aria-hidden="true"></i> Ocultar prévia'
          : '<i class="ti ti-eye" aria-hidden="true"></i> Ver prévia';
        atualizarBio();
      });
    }

    // Upload e remoção de foto com validação
    function formatarTamanho(bytes) {
      return bytes < 1024 * 1024
        ? Math.round(bytes / 1024) + ' KB'
        : (bytes / (1024 * 1024)).toFixed(1) + ' MB';
    }

    if (fotoInput) {
      fotoInput.addEventListener('change', function () {
        if (fotoErro) fotoErro.hidden = true;
        var file = fotoInput.files[0];
        if (!file) return;

        if (tiposAceitos.indexOf(file.type) === -1) {
          if (fotoErro && fotoErroTxt) {
            fotoErroTxt.textContent = 'Formato inválido. Utilize uma imagem JPG, PNG ou WEBP.';
            fotoErro.hidden = false;
          }
          fotoInput.value = '';
          return;
        }

        if (file.size > 5 * 1024 * 1024) {
          if (fotoErro && fotoErroTxt) {
            fotoErroTxt.textContent = 'A imagem selecionada excede o limite de 5 MB (' + formatarTamanho(file.size) + ').';
            fotoErro.hidden = false;
          }
          fotoInput.value = '';
          return;
        }

        if (removerInput) removerInput.value = '0';
        fotoAlterada = true;

        var img = document.getElementById('avatar-img');
        var iniciaisEl = document.getElementById('avatar-iniciais');
        if (iniciaisEl) iniciaisEl.hidden = true;
        if (!img && previewWrap) {
          img = document.createElement('img');
          img.id = 'avatar-img';
          img.className = 'aluna-avatar-circle';
          img.alt = 'Prévia da foto de perfil';
          previewWrap.prepend(img);
        }
        if (img) {
          img.hidden = false;
          img.src = URL.createObjectURL(file);
        }
        if (fotoInfo && fotoInfoTxt) {
          fotoInfoTxt.textContent = file.name + ' (' + formatarTamanho(file.size) + ')';
          fotoInfo.hidden = false;
        }
        if (btnRemover) btnRemover.hidden = false;
        verificarAlteracoes();
      });
    }

    if (btnRemover) {
      btnRemover.addEventListener('click', function () {
        if (!window.confirm('Deseja remover sua fotografia de perfil? Seu avatar passará a exibir suas iniciais.')) {
          return;
        }
        if (removerInput) removerInput.value = '1';
        if (fotoInput) fotoInput.value = '';
        if (fotoInfo) fotoInfo.hidden = true;
        var img = document.getElementById('avatar-img');
        var iniciaisEl = document.getElementById('avatar-iniciais');
        if (img) img.hidden = true;
        if (iniciaisEl) iniciaisEl.hidden = false;
        btnRemover.hidden = true;
        fotoAlterada = true;
        verificarAlteracoes();
      });
    }

    // Descartar alterações localmente sem recarregar (incluindo restauração visual da foto)
    if (btnDiscard) {
      btnDiscard.addEventListener('click', function () {
        campos.forEach(function (el) {
          el.value = inicial[el.name];
        });
        if (fotoInput) fotoInput.value = '';
        if (removerInput) removerInput.value = '0';
        if (fotoInfo) fotoInfo.hidden = true;
        if (fotoErro) fotoErro.hidden = true;
        if (socialErr) socialErr.hidden = true;

        var img = document.getElementById('avatar-img');
        var iniciaisEl = document.getElementById('avatar-iniciais');
        if (fotoOriginalSrc) {
          if (img) {
            img.src = fotoOriginalSrc;
            img.hidden = false;
          }
          if (iniciaisEl) iniciaisEl.hidden = true;
          if (btnRemover) btnRemover.hidden = false;
        } else {
          if (img) img.hidden = true;
          if (iniciaisEl) iniciaisEl.hidden = false;
          if (btnRemover) btnRemover.hidden = true;
        }

        fotoAlterada = false;
        atualizarBio();
        verificarAlteracoes();
      });
    }

    // Proteção contra perda de alterações não salvas
    window.addEventListener('beforeunload', function (e) {
      if (!enviando && verificarAlteracoes()) {
        e.preventDefault();
        e.returnValue = '';
      }
    });

    // Submissão com validação amigável de URLs + loading e prevenção de clique duplo
    form.addEventListener('submit', function (e) {
      if (enviando) {
        e.preventDefault();
        return;
      }
      if (socialErr) socialErr.hidden = true;
      var urlIds = ['link_github', 'link_lattes', 'link_instagram'];
      for (var u = 0; u < urlIds.length; u++) {
        var urlEl = document.getElementById(urlIds[u]);
        if (urlEl && urlEl.value.trim()) {
          var v = urlEl.value.trim();
          if (!/^https?:\/\/[^\s/$.?#].[^\s]*$/i.test(v)) {
            e.preventDefault();
            if (socialErr) {
              socialErr.textContent = 'Informe um endereço completo começando com https:// (ex.: https://github.com/seuperfil).';
              socialErr.hidden = false;
            }
            urlEl.focus();
            return;
          }
        }
      }
      if (bioInput && bioInput.value.length > 1000) {
        e.preventDefault();
        bioInput.focus();
        return;
      }
      enviando = true;
      if (btnSave) {
        btnSave.disabled = true;
        btnSave.innerHTML = '<i class="ti ti-loader-2" aria-hidden="true"></i> Salvando...';
      }
    });

    verificarAlteracoes();
  });
})();
