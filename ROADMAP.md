# 🗺️ Roadmap e Status do Projeto (AHD)

Este documento centraliza o estado atual do **Ampliando Horizontes Digitais (AHD)** e os passos finais para a publicação oficial da versão 1.0.

---

## 🚀 Status Atual: Pronto para Implantação (v1.0)
Todas as funcionalidades principais do portal público, autenticação, área da aluna, painel da coordenação, segurança e infraestrutura de deploy (CapRover + MySQL e Render + PostgreSQL) estão implementadas na branch `develop`.

---

## 📋 Quadro de Status

### ✅ Concluído
- [x] **Portal Público Dinâmico:** Home, Histórico/Alunas (filtros e busca), Galeria/Álbuns (paginação e lightbox), Notícias (lista, destaque, categorias e detalhe por slug), Sobre/Equipe, Privacidade, Termos e Perfis Públicos (alunas e docentes).
- [x] **Autenticação, LGPD e E-mails:** Cadastro em etapas com aprovação, bloqueio de pendentes, recuperação de senha por e-mail (Brevo HTTPS / SMTP), bloqueio de reuso de senha e solicitação de exclusão de conta com aprovação.
- [x] **Área da Aluna:** Edição de perfil público, relatos (criar, editar, excluir), atividades e envio/exclusão de fotos.
- [x] **Painel da Coordenação e Professores:** Dashboard com contadores, aprovação de cadastros, moderação e upload em lote de fotos, CRUD de álbuns, notícias/categorias, gerenciamento de alunas e usuários.
- [x] **Segurança, SEO e Qualidade:** Hardening HTTP/CSRF/HSTS, auditoria, `robots.txt`, `sitemap.xml`, `/health/`, páginas de erro personalizadas (`404`, `403`, `500`), CI no GitHub Actions e suíte automatizada de testes.
- [x] **Infraestrutura de Deploy:** `captain-definition`, `Dockerfile`, `entrypoint.sh`, suporte a MySQL (`PyMySQL` + `cryptography`, `utf8mb4` e migrações compatíveis), além de suporte a PostgreSQL e S3.

### 🔄 Próximos Passos para Lançamento Oficial (v1.0)
- [ ] **Merge `develop` → `main`:** Consolidar a branch de produção antes do primeiro build oficial.
- [ ] **Implantação no CapRover (IFRN):** Enviar credenciais/token read-only, domínio desejado e variáveis de ambiente conforme [docs/deploy_caprover.md](docs/deploy_caprover.md), configurar Persistent Directory (`/app/media`) e conectar o Webhook de deploy automático.
- [ ] **Validação Manual (QA):** Executar o roteiro de [docs/plano_de_testes_manual.md](docs/plano_de_testes_manual.md) no ambiente publicado.
- [ ] **Carga de Conteúdo Inicial:** Subir os álbuns de fotos oficiais, publicar as primeiras notícias e cadastrar/aprovar a equipe e alunas iniciais.
