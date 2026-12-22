# Guia de Manutenção — Projeto AHD

Este documento reúne tudo o que as próximas equipes precisam saber para **rodar, alterar, testar e manter no ar** o site do **Ampliando Horizontes Digitais (AHD)** — IFRN Campus Canguaretama.

---

## 1. Visão Geral da Arquitetura

O projeto é feito em **Django 4.2 (Python 3.11)** com templates HTML/CSS/JS server-rendered (sem frameworks frontend externos).

| Pasta / Arquivo | Para que serve |
|---|---|
| `config/` | Configurações globais (`settings.py`), rotas raiz (`urls.py`), middleware de segurança (`middleware.py`), auditoria (`auditoria.py`) e backend de e-mail Brevo (`email_backend.py`). |
| `apps/usuarios/` | Contas (`Usuario`), perfis de alunas (`AlunaPerfil`), eixos (`Eixo`), login, cadastro em etapas, recuperação de senha, exclusão de conta (LGPD), páginas públicas (`home`, `historico`, `sobre`, perfis) e painel administrativo. |
| `apps/conteudo/` | Notícias (`Noticia`, `CategoriaNoticia`, `NoticiaImagem`), relatos (`Relato`), atividades (`AtividadeAluna`), `robots.txt` e `sitemap.xml`. |
| `apps/galeria/` | Álbuns (`Album`), fotos (`Foto`), upload da aluna, upload em lote da coordenação e moderação de fotos. |
| `templates/` | HTMLs organizados por área: `publico/`, `auth/`, `aluna/`, `painel/`, `includes/`, além de `base.html`, `404.html`, `403.html` e `500.html`. |
| `static/` | CSS (`static/css/`), JavaScript (`static/js/`), imagens oficiais e favicons (`static/img/`). |
| `docs/` | Diagramas do banco e casos de uso, guia visual (`design_system.md`) e roteiro de testes manuais (`plano_de_testes_manual.md`). |
| `captain-definition`, `Dockerfile`, `entrypoint.sh` | Infraestrutura de deploy automático no **CapRover**. |

---

## 2. Como Rodar Localmente

```bash
# 1. Clonar o repositório
git clone https://github.com/emilyamorim/projeto-ahd.git
cd projeto-ahd

# 2. Criar e ativar ambiente virtual
python3 -m venv venv
source venv/bin/activate

# 3. Instalar dependências
pip install -r requirements.txt

# 4. Configurar variáveis locais
cp .env.example .env
# Edite o .env e gere uma SECRET_KEY com:
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

# 5. Criar banco SQLite local e rodar migrações
python manage.py migrate

# 6. Criar conta de coordenação local (se necessário)
python manage.py createsuperuser

# 7. Subir o servidor de desenvolvimento
python manage.py runserver
```

Acesse `http://127.0.0.1:8000/`. Sem `DATABASE_URL`/`DB_HOST`, o projeto usa SQLite local (`db.sqlite3`); sem `BREVO_API_KEY`/`EMAIL_HOST`, os e-mails de teste aparecem no terminal.

---

## 3. Onde Mexer para Cada Tipo de Manutenção

| O que você quer alterar | Onde mexer |
|---|---|
| Textos ou layout da Home | `templates/publico/home.html` e `templates/publico/home_partials/` |
| Página Sobre / Equipe / Eixos | `templates/publico/sobre.html`, `templates/publico/sobre_partials/` e `apps/usuarios/views.py` |
| Notícias (público e painel) | `apps/conteudo/views.py`, `templates/publico/noticias.html`, `templates/publico/noticia_detalhe.html`, `templates/painel/publicar_noticia.html` |
| Galeria, álbuns e moderação | `apps/galeria/views.py`, `templates/publico/fotos.html`, `templates/painel/gerenciar_fotos.html`, `templates/aluna/minhas_fotos.html` |
| Cadastro, login e perfis | `apps/usuarios/views.py`, `apps/usuarios/forms.py`, `templates/auth/`, `templates/aluna/` |
| Cores, fontes e estilo global | `static/css/style.css` (consulte `docs/design_system.md` antes de criar classes novas) |
| Cabeçalho, rodapé e SEO | `templates/base.html` e `templates/base_skeleton.html` |
| Páginas de erro (404/403/500) | `templates/404.html`, `templates/403.html` e `templates/500.html` |

> **Dica de cache de CSS/JS:** sempre que alterar `static/css/style.css` ou `static/js/main.js`, incremente o número da query string em `templates/base_skeleton.html` (ex.: `?v=44` → `?v=45`) para os navegadores carregarem a versão nova imediatamente.

---

## 4. Banco de Dados e Migrações (MySQL em Produção)

Em produção o site usa **MySQL centralizado** via `PyMySQL` + `cryptography` (configurados em `config/__init__.py` e `config/settings.py`).

Sempre que alterar qualquer `models.py`:

```bash
python manage.py makemigrations
python manage.py migrate
```

**Cuidados para manter compatibilidade com MySQL:**
- Evite SQL manual em migrações; prefira sempre operações padrão do Django ORM.
- Não defina `default` literal em `TextField` via SQL manual (o MySQL não permite `TEXT DEFAULT ''`).
- Sempre commite o arquivo de migração gerado junto com a alteração do model.

---

## 5. Checklist Obrigatório Antes de Enviar Código

Rode estes comandos antes de abrir Pull Request ou fazer merge:

```bash
python manage.py makemigrations --check --dry-run
python manage.py check
python manage.py test
```

Para alterações visuais ou de fluxo, confira também o roteiro em `docs/plano_de_testes_manual.md`.

**Regras de segurança:**
- **Nunca** envie `.env`, senhas, tokens ou arquivos `.zip`/fotos pesadas para o GitHub.
- Mantenha `DEBUG=False` em produção.
- Toda ação que altera ou exclui dados deve usar `POST` com `{% csrf_token %}` e validação de permissão na view.

---

## 6. Fluxo de Git e Deploy Automático (CapRover)

### Branches
- `main`: branch de produção (o que está no ar).
- `develop`: integração das melhorias antes de publicar.
- `feature/nome-da-tarefa` ou `fix/nome-do-bug`: branches de trabalho.

Padrão de commits: `feat:`, `fix:`, `style:`, `docs:`, `chore:`.

### Como o deploy funciona no CapRover
O CapRover lê `captain-definition` → constrói o `Dockerfile` → executa `entrypoint.sh` (que aplica `migrate --noinput` e inicia o `gunicorn` na porta `80`).
Com o **Webhook** configurado em *GitHub → Settings → Webhooks*, cada `push` na branch de produção atualiza o site automaticamente.

### Persistência das fotos (Mídia)
No CapRover, é obrigatório configurar **uma** destas opções para não perder fotos entre deploys:
1. **Persistent Directory (recomendado):** em *App Configs → Persistent Directories*, mapear `/app/media`.
2. **S3 externo (Supabase Storage / R2 / AWS S3):** preencher as variáveis `AWS_*`.

### Variáveis de Ambiente em Produção

| Categoria | Variáveis | Observação |
|---|---|---|
| **Django / Segurança** | `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | `CSRF_TRUSTED_ORIGINS` deve incluir `https://` |
| **Banco MySQL** | `DATABASE_URL=mysql://user:pass@host:3306/db` **ou** `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` | `utf8mb4` e `STRICT_TRANS_TABLES` são ativados automaticamente |
| **1º Acesso (Coordenação)** | `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD` | Remover `DJANGO_SUPERUSER_PASSWORD` após trocar a senha no primeiro login |
| **E-mail** | `BREVO_API_KEY` + `DEFAULT_FROM_EMAIL` **ou** `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_USE_TLS`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | Necessário para recuperação de senha e avisos |
| **Opcionais** | `GUNICORN_WORKERS` (padrão `3`), `SECURE_HSTS_SECONDS` (padrão `3600`, aumentar para `31536000` após validar HTTPS), variáveis `AWS_*` (se usar S3) | — |

---

## 7. Resolução de Problemas Comuns

- **Erro 403 (CSRF verification failed) em produção:** verifique se `CSRF_TRUSTED_ORIGINS` contém o domínio exato com `https://` (sem barra no final).
- **Site fora do ar ou erro 500:** consulte os logs do container no painel do CapRover (*App Logs*) e teste `https://<dominio>/health/` (deve responder `ok`).
- **E-mails não chegam:** confira `BREVO_API_KEY` (ou credenciais `EMAIL_HOST_*`) e `DEFAULT_FROM_EMAIL`.
- **Fotos somem após redeploy:** confirme se o Persistent Directory `/app/media` (ou o bucket S3 via `AWS_*`) está ativo no CapRover.
