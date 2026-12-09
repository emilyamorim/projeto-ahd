# Plano de Testes Manual e Visual — Projeto AHD

**Sistema:** Ampliando Horizontes Digitais (AHD)  
**Perfis cobertos:** Visitante, Aluna Pendente, Aluna Aprovada (Bolsista/Cursista), Aluna Equipe de Divulgação (Eixo 07), Professor/Orientador e Coordenadora/Administradora (Prof.ª Tatiana).  
**Objetivo:** Validar visualmente, funcionalmente e logicamente todos os fluxos críticos do site antes da apresentação.

---

## 1. Preparação Antes de Começar

- **Ambiente:** Local (`http://127.0.0.1:8000`) ou Produção (`https://ampliaelas.onrender.com/` — acesse `/health/` 2 minutos antes para acordar o servidor).
- **Navegador (2 janelas simultâneas):**
  - **Janela Normal:** logada como **Prof.ª Tatiana (Coordenadora / Administradora)**.
  - **Janela Anônima:** usada para **Visitante**, **Aluna** e **Professor** (evita conflito de sessão).
- **Materiais prontos em uma pasta:**
  - `avatar_teste.jpg` (imagem leve, < 5 MB)
  - `foto_aprovar.jpg` e `foto_recusar.jpg` (duas imagens leves, < 5 MB)
  - `capa_noticia.jpg` (imagem horizontal, < 5 MB)
  - `arquivo_invalido.txt` (um arquivo `.txt` qualquer para testar bloqueio de upload inválido)
- **Atenção ao Rate Limit:** O sistema bloqueia temporariamente após **5 cadastros**, **5 recuperações de senha** ou **10 logins** em 15 minutos no mesmo IP. Evite repetir falhas propositais em sequência.

---

## 2. Perfil 1 — Visitante (Não Autenticado)

> **Onde testar:** Janela Anônima (deslogado).

| ID | Funcionalidade | Passo a Passo | Resultado Esperado (Lógica + Visual) | Status |
|---|---|---|---|---|
| **CT-01** | Página Inicial (`/`) | 1. Acesse `/`.<br>2. Role toda a página até o rodapé.<br>3. Clique nos controles do carrossel e em links de eixos, bolsistas e notícias. | Carrossel troca imagens sem quebrar; contadores exibem números reais; nenhuma imagem quebrada; textos alinhados e legíveis; links navegam corretamente. | [ ] OK<br>[ ] Falha |
| **CT-02** | Página Sobre e Termos (`/sobre/`) | 1. Acesse `/sobre/`.<br>2. Clique nas 4 abas: *Projeto*, *Eixos*, *Nosso Time* e *Identidade*.<br>3. Clique no perfil da Prof.ª Tatiana.<br>4. Acesse `/privacidade/` e `/termos/`. | Todas as 4 abas alternam suavemente; perfil docente abre sem expor e-mail pessoal; páginas de Privacidade e Termos carregam normalmente. | [ ] OK<br>[ ] Falha |
| **CT-03** | Histórico de Alunas (`/historico/`) | 1. Acesse `/historico/`.<br>2. Busque um nome **sem acento** (ex.: `Leticia`).<br>3. Filtre por *Bolsista*, depois por *Cursista* e por um *Eixo*.<br>4. Alterne entre modo *Cards* e *Lista*.<br>5. Clique em uma aluna para abrir `/aluna/<id>/`. | Busca funciona mesmo sem acento; filtros atualizam os resultados sem erro; alternância Cards/Lista mantém layout limpo; no perfil público **e-mail e data de nascimento NÃO aparecem**. | [ ] OK<br>[ ] Falha |
| **CT-04** | Galeria Pública (`/fotos/`) | 1. Acesse `/fotos/`.<br>2. Alterne entre modo *Álbuns* e *Fotos*.<br>3. Teste busca, filtro por álbum e por ano.<br>4. Clique em um álbum para ver `/fotos/album/<id>/`. | Exibe apenas fotos aprovadas; abertura das fotos/álbuns funciona sem distorção visual; filtros respondem corretamente. | [ ] OK<br>[ ] Falha |
| **CT-05** | Portal de Notícias (`/noticias/`) | 1. Acesse `/noticias/`.<br>2. Teste busca por palavra-chave, filtro por categoria e ordenação.<br>3. Clique em uma notícia para ler a matéria completa. | Notícia em destaque não aparece duplicada na grade; página interna mostra capa, texto formatado, tempo de leitura, galeria (se houver) e notícias relacionadas. | [ ] OK<br>[ ] Falha |
| **CT-06** | Proteção de Rotas Privadas | 1. Ainda deslogado, tente acessar diretamente:<br>`/minha-area/perfil/`<br>`/painel/`<br>`/painel/usuarios/` | Todas redirecionam imediatamente para `/login/?next=...` sem exibir nenhum dado interno. | [ ] OK<br>[ ] Falha |
| **CT-07** | Validação LGPD (Menor de 18) | 1. Acesse `/cadastro/`.<br>2. Preencha Etapa 1 com data de nascimento de **menor de 18 anos** (ex.: `10/05/2012`).<br>3. Escolha modalidade e 1 eixo na Etapa 2.<br>4. Na Etapa 3, informe e-mail/senha, marque apenas Termos/Privacidade e **NÃO** marque autorização do responsável.<br>5. Tente finalizar. | Sistema bloqueia o envio e exibe mensagem clara exigindo a ciência e autorização do responsável legal. | [ ] OK<br>[ ] Falha |
| **CT-08** | Cadastro Completo (3 Etapas) | 1. Em `/cadastro/`, preencha Etapa 1 com dados fictícios (ex.: *Marina Teste AHD*, nascimento `15/03/2005`).<br>2. Avance para Etapa 2, escolha *Bolsista* e *Robótica Educacional*.<br>3. Volte para a Etapa 1 e confira se os dados continuam lá.<br>4. Avance até a Etapa 3, use um e-mail de teste (ex.: `marina.teste@exemplo.com`), senha forte (8+ caracteres), marque o aceite LGPD e finalize. | Dados preservados ao voltar etapa; tela de confirmação (*cadastro enviado / aguardando aprovação*) exibida sem erro. | [ ] OK<br>[ ] Falha |

---

## 3. Perfil 2 — Aluna Pendente (Antes da Aprovação)

> **Onde testar:** Janela Anônima.

| ID | Funcionalidade | Passo a Passo | Resultado Esperado (Lógica + Visual) | Status |
|---|---|---|---|---|
| **CT-09** | Bloqueio de Login Pendente | 1. Acesse `/login/`.<br>2. Tente entrar com `marina.teste@exemplo.com` e a senha criada no CT-08. | Login é **bloqueado** e o sistema exibe aviso claro informando que o cadastro ainda está em análise pela coordenação. | [ ] OK<br>[ ] Falha |
| **CT-10** | Perfil Público Oculto | 1. Verifique em `/historico/` se *Marina Teste AHD* aparece na listagem pública. | Aluna pendente **NÃO** aparece no histórico nem nos contadores da Home. | [ ] OK<br>[ ] Falha |

---

## 4. Perfil 3 — Coordenadora e Administradora (Prof.ª Tatiana)

> **Onde testar:** Janela Normal.

| ID | Funcionalidade | Passo a Passo | Resultado Esperado (Lógica + Visual) | Status |
|---|---|---|---|---|
| **CT-11** | Login e Dashboard (`/painel/`) | 1. Acesse `/login/` e entre com a conta da Prof.ª Tatiana.<br>2. Observe o redirecionamento e os cards do painel. | Redireciona automaticamente para `/painel/`; contadores e bloco de pendências mostram o cadastro pendente da *Marina Teste AHD*. | [ ] OK<br>[ ] Falha |
| **CT-12** | Aprovar Cadastro (`/painel/cadastros/`) | 1. Acesse `/painel/cadastros/`.<br>2. Confira nome, escola, modalidade e eixo da *Marina Teste AHD*.<br>3. Clique em **Aprovar**.<br>4. Atualize a página (`F5`). | Mensagem de sucesso exibida; cadastro sai da fila de pendentes e permanece aprovado após atualizar a página. | [ ] OK<br>[ ] Falha |
| **CT-13** | Gerenciar Alunas (`/painel/alunas/`) | 1. Acesse `/painel/alunas/`.<br>2. Busque por `Marina` e teste os filtros de modalidade, eixo e status.<br>3. Abra a edição da Marina, altere a escola ou cidade e salve.<br>4. Registre uma atividade para ela pelo painel (ex.: *Oficina de Robótica*). | Busca e filtros funcionam; edição persiste; atividade registrada com mensagem de sucesso. | [ ] OK<br>[ ] Falha |
| **CT-14** | Desativar e Reativar Aluna | 1. Em `/painel/alunas/`, edite a Marina e **desmarque** conta ativa; salve.<br>2. Na Janela Anônima, atualize `/historico/` e verifique se ela sumiu.<br>3. Reative a conta da Marina em `/painel/alunas/`. | Enquanto inativa, desaparece imediatamente do portal público; ao reativar, volta a aparecer. | [ ] OK<br>[ ] Falha |
| **CT-15** | Criar Álbum (`/painel/fotos/`) | 1. Acesse `/painel/fotos/`.<br>2. Crie um álbum chamado `Álbum Teste Apresentação`.<br>3. Teste renomear para `Álbum Teste AHD`. | Álbum criado e renomeado corretamente com feedback visual claro. | [ ] OK<br>[ ] Falha |
| **CT-16** | Notícia: Rascunho, Preview e Publicação (`/painel/noticias/`) | 1. Acesse `/painel/noticias/`.<br>2. Crie uma notícia `Notícia Teste AHD` com `capa_noticia.jpg` e status **Rascunho**.<br>3. Abra a **pré-visualização** na janela da Tatiana e copie o link.<br>4. Cole o link na Janela Anônima (visitante).<br>5. Volte ao painel, mude status para **Publicada** e marque **Destaque**.<br>6. Confira na Home e em `/noticias/`. | Rascunho abre para Tatiana (preview), mas retorna **404** para o visitante; após publicar e destacar, aparece na Home e no topo de `/noticias/`. | [ ] OK<br>[ ] Falha |
| **CT-17** | Categorias de Notícia | 1. Em `/painel/noticias/`, crie uma categoria `Teste Cat`.<br>2. Renomeie para `Teste Cat Editada`.<br>3. Exclua a categoria. | Todas as 3 operações funcionam sem quebrar as notícias existentes. | [ ] OK<br>[ ] Falha |
| **CT-18** | Editar Perfil Docente (`/painel/meu-perfil/`) | 1. Acesse `/painel/meu-perfil/`.<br>2. Confira os campos (nome, cargo, instituição, bio, foto e links) e clique em salvar.<br>3. Clique para ver o perfil público em `/professor/<id>/`. | Alterações refletem corretamente no perfil público da Prof.ª Tatiana e na aba *Nosso Time* da página `/sobre/`. | [ ] OK<br>[ ] Falha |
| **CT-19** | Gerenciar Usuários (`/painel/usuarios/`) | 1. Acesse `/painel/usuarios/`.<br>2. Tente excluir a própria conta da Tatiana (se houver botão) → deve ser impedido.<br>3. Crie uma conta de **Professor** fictício (`prof.teste@exemplo.com`, senha forte).<br>4. Edite o cargo desse professor e salve. | Autoexclusão protegida; conta de professor criada com sucesso e listada na tela (mantenha-a para o Perfil 6). | [ ] OK<br>[ ] Falha |

---

## 5. Perfil 4 — Aluna Aprovada (Bolsista / Cursista Comum)

> **Onde testar:** Janela Anônima (logada como `marina.teste@exemplo.com`).

| ID | Funcionalidade | Passo a Passo | Resultado Esperado (Lógica + Visual) | Status |
|---|---|---|---|---|
| **CT-20** | Login e Meu Perfil (`/minha-area/perfil/`) | 1. Faça login com `marina.teste@exemplo.com`.<br>2. Observe a barra de progresso do perfil.<br>3. Envie `avatar_teste.jpg`, escreva uma biografia e adicione um link válido (`https://github.com/exemplo`).<br>4. Teste colocar um link inválido (`texto-invalido`) e salvar.<br>5. Salve com dados válidos e clique em ver seu perfil público. | Redireciona para `/minha-area/perfil/`; link inválido é rejeitado com mensagem amigável; avatar e bio aparecem no perfil público; **e-mail e nascimento continuam ocultos**. | [ ] OK<br>[ ] Falha |
| **CT-21** | Meus Relatos (`/minha-area/relatos/`) | 1. Acesse `/minha-area/relatos/`.<br>2. Publique um relato de teste.<br>3. Edite o texto do relato.<br>4. Confira se o relato aparece no seu perfil público e na Home.<br>5. Exclua o relato ao final e confirme que sumiu do perfil público. | Criação, edição e exclusão funcionam sem erro e refletem imediatamente nas páginas públicas. | [ ] OK<br>[ ] Falha |
| **CT-22** | Minhas Atividades (`/minha-area/atividades/`) | 1. Acesse `/minha-area/atividades/`.<br>2. Verifique se a atividade *Oficina de Robótica* (registrada pela Tatiana no CT-13) já aparece listada.<br>3. Cadastre uma nova atividade própria, edite e exclua a atividade própria. | Ambas as atividades aparecem corretamente; edição e exclusão funcionam e atualizam o perfil público. | [ ] OK<br>[ ] Falha |
| **CT-23** | Envio de Fotos e Validação (`/minha-area/fotos/`) | 1. Acesse `/minha-area/fotos/`.<br>2. Tente enviar `arquivo_invalido.txt` → deve rejeitar.<br>3. Envie `foto_aprovar.jpg` e `foto_recusar.jpg`.<br>4. Verifique o status exibido e abra `/fotos/` para checar se apareceram. | Arquivo inválido é recusado com aviso; as duas imagens entram como **Aguardando aprovação** e **NÃO** aparecem em `/fotos/`. | [ ] OK<br>[ ] Falha |
| **CT-24** | Moderação Cruzada (Tatiana → Aluna) | 1. Na **Janela da Tatiana** (`/painel/fotos/`):<br>   - **Aprove** `foto_aprovar.jpg` vinculando ao `Álbum Teste AHD`;<br>   - **Recuse** `foto_recusar.jpg` informando o motivo *"Imagem fora do tema"*.<br>2. Na **Janela da Aluna** (`/minha-area/fotos/`): atualize a página.<br>3. Abra `/fotos/` e o perfil público da Marina. | `foto_aprovar.jpg` aparece em `/fotos/` (no álbum certo) e no perfil público; `foto_recusar.jpg` mostra o status recusado com o motivo para a aluna e **NÃO** aparece na galeria pública. | [ ] OK<br>[ ] Falha |
| **CT-25** | Bloqueio de Acesso ao Painel | 1. Logada como Marina (Eixo 02), tente acessar `/painel/`, `/painel/noticias/`, `/painel/fotos/` e `/painel/usuarios/`. | Todas as tentativas são bloqueadas com mensagem de acesso restrito e redirecionamento para `/`. | [ ] OK<br>[ ] Falha |

---

## 6. Perfil 5 — Aluna da Equipe de Divulgação (Eixo 07)

> **Pré-requisito:** Na Janela da Tatiana (`/painel/alunas/`), edite a *Marina Teste AHD* e adicione o eixo **Divulgação das Atividades (Eixo 07)**. Salve.

| ID | Funcionalidade | Passo a Passo | Resultado Esperado (Lógica + Visual) | Status |
|---|---|---|---|---|
| **CT-26** | Acesso Liberado à Divulgação | 1. Na Janela da Aluna, atualize a página (`F5`).<br>2. Acesse `/painel/noticias/` e `/painel/fotos/`. | Ambas as páginas abrem normalmente (aluna do Eixo 07 tem permissão para gerenciar notícias, álbuns e moderar fotos). | [ ] OK<br>[ ] Falha |
| **CT-27** | Publicação Direta de Foto | 1. Em `/minha-area/fotos/`, envie 1 foto de teste.<br>2. Confira o status imediatamente. | A foto já entra **Aprovada/Publicada** automaticamente (sem ficar pendente). | [ ] OK<br>[ ] Falha |
| **CT-28** | Bloqueio de Rotas da Coordenação | 1. Ainda como Aluna Eixo 07, tente acessar:<br>`/painel/`<br>`/painel/alunas/`<br>`/painel/cadastros/`<br>`/painel/usuarios/` | Todas continuam **bloqueadas** (redirecionam para `/` com aviso de acesso restrito). | [ ] OK<br>[ ] Falha |

---

## 7. Perfil 6 — Professor / Orientador

> **Onde testar:** Janela Anônima (faça logout da Marina e faça login com `prof.teste@exemplo.com` criado no CT-19).

| ID | Funcionalidade | Passo a Passo | Resultado Esperado (Lógica + Visual) | Status |
|---|---|---|---|---|
| **CT-29** | Acesso ao Painel Docente | 1. Faça login com `prof.teste@exemplo.com`.<br>2. Navegue por `/painel/`, `/painel/alunas/`, `/painel/cadastros/`, `/painel/fotos/`, `/painel/noticias/` e `/painel/meu-perfil/`. | Redireciona para `/painel/`; todas as páginas de coordenação abrem normalmente e sem erros visuais. | [ ] OK<br>[ ] Falha |
| **CT-30** | Bloqueio de Gestão de Usuários e Área da Aluna | 1. Tente acessar `/painel/usuarios/` (exclusivo da Tatiana/Admin).<br>2. Tente acessar `/minha-area/perfil/` e `/minha-area/relatos/`. | Bloqueado em `/painel/usuarios/` e nas rotas exclusivas de aluna, redirecionando para `/`. | [ ] OK<br>[ ] Falha |

---

## 8. Testes Finais: Senha, Responsividade e Limpeza

| ID | Verificação | Passo a Passo | Resultado Esperado | Status |
|---|---|---|---|---|
| **CT-31** | Logout e Recuperação de Senha | 1. Clique em **Sair** na Janela Anônima.<br>2. Acesse `/redefinir-senha/` e informe `marina.teste@exemplo.com`.<br>3. *(Em produção, confira o e-mail; localmente, confira o terminal se o backend for console.)* | Logout encerra a sessão; tela de recuperação exibe mensagem genérica de envio sem revelar se o e-mail existe ou não. | [ ] OK<br>[ ] Falha |
| **CT-32** | Responsividade Mobile | 1. Pressione `F12` no navegador e ative o modo celular (375px).<br>2. Percorra: Home, Sobre, Histórico, Fotos, Notícias, Área da Aluna e Painel da Tatiana. | Menu hambúrguer abre e fecha corretamente; sem barra de rolagem horizontal indesejada; botões clicáveis e textos legíveis. | [ ] OK<br>[ ] Falha |
| **CT-33** | Limpeza Pós-Teste | Na janela da Tatiana:<br>1. Exclua a notícia `Notícia Teste AHD` (`/painel/noticias/`).<br>2. Exclua o álbum `Álbum Teste AHD` (`/painel/fotos/`).<br>3. Exclua a aluna `Marina Teste AHD` (`/painel/alunas/`).<br>4. Exclua o docente `prof.teste@exemplo.com` (`/painel/usuarios/`). | Banco limpo e pronto para a apresentação, sem nenhum registro fictício visível no site. | [ ] OK<br>[ ] Falha |
