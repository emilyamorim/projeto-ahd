# 🚀 Guia de Deploy no CapRover + MySQL — Projeto AHD

Este guia reúne tudo o que a equipe de infraestrutura precisa para hospedar o **Ampliando Horizontes Digitais (AHD)** no **CapRover** com **MySQL centralizado**.

---

## 1. Arquivos de Infraestrutura no Repositório

Já configurados na raiz do projeto:

- `captain-definition`: aponta (`schemaVersion: 2`) para `./Dockerfile`.
- `Dockerfile`: imagem `python:3.11-slim`, instala `requirements.txt` (incluindo `PyMySQL` + `cryptography`), executa `collectstatic` e expõe a porta **`80`** (padrão do CapRover).
- `entrypoint.sh`: garante `/app/media`, executa `python manage.py migrate --noinput`, cria o superusuário inicial se `DJANGO_SUPERUSER_EMAIL`/`DJANGO_SUPERUSER_PASSWORD` estiverem definidas e inicia o `gunicorn`.
- `.dockerignore`: evita enviar `venv/`, `.git/`, `db.sqlite3`, `.zip` e arquivos locais para o build.

---

## 2. Persistência das Fotos (Mídia)

Escolha **uma** das opções abaixo para que as fotos enviadas não sejam perdidas a cada novo deploy:

- **Opção A — Persistent Directory no CapRover (recomendado pela simplicidade):**
  - Em *App Configs → Persistent Directories*, adicionar:
    - **Path in App:** `/app/media`
    - **Label:** `ahd-media` (ou similar)
- **Opção B — Armazenamento S3 externo (Supabase Storage / Cloudflare R2 / AWS S3):**
  - Preencher as variáveis `AWS_*` listadas na seção 4.

---

## 3. Dados para Enviar à Equipe do CapRover

1. **Repositório Git:** `https://github.com/emilyamorim/projeto-ahd.git`
2. **Arquivo de definição:** `captain-definition` (na raiz do repositório)
3. **Domínio desejado:** *(definir com a coordenação — ex.: `ahd.cang.ifrn.edu.br`)*
4. **Branch de deploy:** `main` *(após merge de `develop` → `main`)* ou `develop`
5. **Credenciais Git:**
   - Usuário GitHub + **Fine-grained Personal Access Token** restrito apenas ao repositório `projeto-ahd` com permissão **`Contents: Read-only`**.
   - Após o primeiro build, cadastrar o **Webhook** fornecido pela equipe em *GitHub → Settings → Webhooks* do repositório.

---

## 4. Variáveis de Ambiente no CapRover

### Obrigatórias (Aplicação e Segurança)
| Variável | Exemplo / Valor | Observação |
|---|---|---|
| `SECRET_KEY` | *(chave aleatória longa, 50+ caracteres)* | Gerar com `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"` |
| `DEBUG` | `False` | Obrigatório em produção |
| `ALLOWED_HOSTS` | `seu-dominio.ifrn.edu.br` | Domínio final configurado no CapRover |
| `CSRF_TRUSTED_ORIGINS` | `https://seu-dominio.ifrn.edu.br` | Obrigatório com `https://` |

### Obrigatórias (Banco de Dados MySQL)
Use **uma** das duas formas:
- **Forma A (URL única):**
  - `DATABASE_URL=mysql://usuario:senha@host-mysql:3306/nome_do_banco`
- **Forma B (variáveis separadas):**
  - `DB_HOST`
  - `DB_PORT` (`3306`)
  - `DB_NAME`
  - `DB_USER`
  - `DB_PASSWORD`

> O projeto configura automaticamente `charset=utf8mb4` e `STRICT_TRANS_TABLES` no MySQL.

### Primeiro Acesso (Coordenação)
| Variável | Observação |
|---|---|
| `DJANGO_SUPERUSER_EMAIL` | E-mail inicial da coordenação |
| `DJANGO_SUPERUSER_PASSWORD` | Senha forte temporária — **remover** após o primeiro acesso e trocar a senha pelo site |

### E-mail (Recuperação de senha e notificações)
Use **Brevo (HTTPS)** ou **SMTP institucional**:
- **Brevo:** `BREVO_API_KEY`, `DEFAULT_FROM_EMAIL`
- **SMTP:** `EMAIL_HOST`, `EMAIL_PORT` (`587`), `EMAIL_USE_TLS` (`True`), `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`

### Opcionais (Performance / Mídia S3 / HSTS)
- `GUNICORN_WORKERS`: padrão `3`
- `SECURE_HSTS_SECONDS`: padrão `3600` (após confirmar HTTPS estável, aumentar para `31536000`)
- `AWS_STORAGE_BUCKET_NAME`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_S3_ENDPOINT_URL`, `AWS_S3_CUSTOM_DOMAIN` *(apenas se optar por S3 em vez de Persistent Directory em `/app/media`)*

---

## 5. Verificação Pós-Deploy

- Acessar `https://<seu-dominio>/health/` → deve retornar `ok`.
- Fazer login com o superusuário da coordenação, trocar a senha e remover `DJANGO_SUPERUSER_PASSWORD`.
- Testar cadastro de aluna, aprovação, envio de e-mail de recuperação de senha e upload de uma foto (e conferir se ela permanece após reiniciar/redeployar o app).
