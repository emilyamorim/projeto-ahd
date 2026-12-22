# Ampliando Horizontes Digitais (AHD)

Portal institucional do projeto **Ampliando Horizontes Digitais** — **IFRN Campus Canguaretama**, voltado ao incentivo e protagonismo feminino na tecnologia, robótica e ciência.

---

## Principais Funcionalidades

- **Portal público:** Página inicial, histórico e perfis de alunas com filtros, galeria de fotos organizada por álbuns, notícias com categorias e página institucional sobre o projeto e a equipe.
- **Autenticação e LGPD:** Cadastro de alunas com aprovação da coordenação, recuperação de senha por e-mail e solicitação de exclusão de conta.
- **Área da Aluna:** Edição de perfil público, publicação/edição de relatos, registro de atividades e envio de fotos para moderação.
- **Painel da Coordenação e Professores:** Dashboard, aprovação de cadastros, moderação e upload em lote de fotos, gerenciamento de álbuns, notícias, alunas e usuários.

---

## Stack

- **Backend:** Python 3.11 + Django 4.2 + Gunicorn + WhiteNoise
- **Banco de Dados:** MySQL em produção (`PyMySQL`) / SQLite em desenvolvimento local
- **Frontend:** Django Templates, HTML5, CSS3 e JavaScript puro
- **Deploy:** Docker + CapRover (`captain-definition`)

---

## Documentação

- **[MANUTENCAO.md](MANUTENCAO.md)** — Guia completo para próximas equipes (instalação local, arquitetura, onde editar cada parte, banco MySQL, testes e deploy no CapRover).
- **[docs/design_system.md](docs/design_system.md)** — Cores, tipografia e padrões visuais.
- **[docs/plano_de_testes_manual.md](docs/plano_de_testes_manual.md)** — Roteiro de validação manual por perfil de usuário.
- **`docs/`** — Diagramas de casos de uso e modelos conceitual e lógico do banco de dados.
