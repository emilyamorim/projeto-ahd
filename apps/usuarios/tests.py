from datetime import date

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from apps.conteudo.models import CategoriaNoticia, Noticia, Relato
from apps.usuarios.models import AlunaPerfil, Eixo

Usuario = get_user_model()


class HomePageTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(HTTP_HOST='localhost')
        self.eixo, _ = Eixo.objects.get_or_create(nome='Robótica Educacional')
        self.cat_eventos, _ = CategoriaNoticia.objects.get_or_create(slug='eventos', defaults={'nome': 'Eventos'})

    def _criar_aluna(self, username, nome, sobrenome, email, aprovada=True, tipo='bolsista'):
        u = Usuario.objects.create_user(
            username=username,
            email=email,
            password='SenhaSegura123!',
            first_name=nome,
            last_name=sobrenome,
            tipo='aluna',
        )
        perfil, _ = AlunaPerfil.objects.get_or_create(usuario=u)
        perfil.is_aprovada = aprovada
        perfil.tipo_participacao = tipo
        perfil.data_nascimento = date(2009, 5, 14)
        perfil.save()
        perfil.eixos.add(self.eixo)
        return u, perfil

    def test_home_sem_dados_dinamicos_nao_quebra_e_oculta_secoes_vazias(self):
        resp = self.client.get(reverse('home'))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        # Apenas 1 H1 principal
        self.assertEqual(html.count('<h1 '), 1)
        # Seções institucionais e SEO presentes
        self.assertIn('Meninas que', html)
        self.assertIn('Desde 2025', html)
        self.assertIn('Os 7 eixos do projeto', html)
        self.assertIn('"@type": "EducationalOrganization"', html)
        # Seções dinâmicas vazias ocultas
        self.assertNotIn('Histórias de transformação', html)
        self.assertNotIn('Conheça nossas bolsistas', html)
        self.assertNotIn('Últimas novidades', html)

    def test_home_privacidade_e_visibilidade_apenas_conteudo_publico(self):
        aluna_ok, _ = self._criar_aluna('ana_ok', 'Ana', 'Beatriz', 'ana.privado@teste.com', aprovada=True)
        aluna_pendente, _ = self._criar_aluna('bia_pend', 'Bia', 'Pendente', 'bia.privado@teste.com', aprovada=False)

        Relato.objects.create(autor=aluna_ok, conteudo='Participar do projeto ampliou meus horizontes na robótica.')
        Relato.objects.create(autor=aluna_pendente, conteudo='Relato de cadastro ainda pendente.')

        Noticia.objects.create(
            titulo='Notícia pública na Home',
            data=timezone.localdate(),
            categoria_obj=self.cat_eventos,
            conteudo='Conteúdo público aprovado.',
            status='publicada',
        )
        Noticia.objects.create(
            titulo='Rascunho secreto não deve aparecer',
            data=timezone.localdate(),
            categoria_obj=self.cat_eventos,
            conteudo='Texto interno.',
            status='rascunho',
        )

        cache.clear()
        resp = self.client.get(reverse('home'))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')

        # Dados públicos visíveis
        self.assertIn('Ana Beatriz', html)
        self.assertIn('Participar do projeto ampliou meus horizontes', html)
        self.assertIn('Notícia pública na Home', html)
        self.assertIn('Histórias de transformação', html)
        self.assertIn('Conheça nossas bolsistas', html)
        self.assertIn('Últimas novidades', html)

        # Dados privados ou não aprovados NUNCA expostos
        self.assertNotIn('ana.privado@teste.com', html)
        self.assertNotIn('bia.privado@teste.com', html)
        self.assertNotIn('2009', html)
        self.assertNotIn('Bia Pendente', html)
        self.assertNotIn('Relato de cadastro ainda pendente', html)
        self.assertNotIn('Rascunho secreto não deve aparecer', html)

    def test_home_layout_com_duas_bolsistas_e_cta_autenticado(self):
        aluna1, _ = self._criar_aluna('aluna1', 'Clara', 'Nunes', 'clara@teste.com', aprovada=True)
        self._criar_aluna('aluna2', 'Livia', 'Costa', 'livia@teste.com', aprovada=True)

        cache.clear()
        resp_anon = self.client.get(reverse('home'))
        html_anon = resp_anon.content.decode('utf-8')
        self.assertIn('home-bolsistas-grid--few', html_anon)
        self.assertIn('Cadastro de alunas', html_anon)

        self.client.force_login(aluna1)
        resp_auth = self.client.get(reverse('home'))
        html_auth = resp_auth.content.decode('utf-8')
        self.assertIn('Ir para minha área', html_auth)



class AlunasTrajetoriasTests(TestCase):
    def setUp(self):
        self.client = Client(HTTP_HOST='localhost')
        self.eixo_rob, _ = Eixo.objects.get_or_create(nome='Robótica Educacional')
        self.eixo_let, _ = Eixo.objects.get_or_create(nome='Letramento Digital')

        self.prof = Usuario.objects.create_user(
            username='coord_alunas',
            email='coord@ifrn.edu.br',
            password='SenhaSegura123!',
            first_name='Tatiana',
            last_name='Sorrentino',
            tipo='professor',
        )

        self.aluna_a = Usuario.objects.create_user(
            username='aluna_a',
            email='ana.secreto@teste.com',
            password='SenhaSegura123!',
            first_name='Ana',
            last_name='Clara',
            tipo='aluna',
        )
        self.perfil_a, _ = AlunaPerfil.objects.get_or_create(usuario=self.aluna_a)
        self.perfil_a.is_aprovada = True
        self.perfil_a.tipo_participacao = 'bolsista'
        self.perfil_a.ano_ingresso = 2025
        self.perfil_a.cidade = 'Canguaretama'
        self.perfil_a.escola = 'IFRN Campus Canguaretama'
        self.perfil_a.data_nascimento = date(2009, 3, 10)
        self.perfil_a.save()
        self.perfil_a.eixos.add(self.eixo_rob, self.eixo_let)

        self.aluna_b = Usuario.objects.create_user(
            username='aluna_b',
            email='beatriz.secreto@teste.com',
            password='SenhaSegura123!',
            first_name='Beatriz',
            last_name='Lima',
            tipo='aluna',
        )
        self.perfil_b, _ = AlunaPerfil.objects.get_or_create(usuario=self.aluna_b)
        self.perfil_b.is_aprovada = True
        self.perfil_b.tipo_participacao = 'cursista'
        self.perfil_b.ano_ingresso = 2026
        self.perfil_b.cidade = 'Goianinha'
        self.perfil_b.save()
        self.perfil_b.eixos.add(self.eixo_let)

        self.aluna_pendente = Usuario.objects.create_user(
            username='aluna_pend',
            email='pend.secreto@teste.com',
            password='SenhaSegura123!',
            first_name='Carla',
            last_name='Pendente',
            tipo='aluna',
        )
        self.perfil_pend, _ = AlunaPerfil.objects.get_or_create(usuario=self.aluna_pendente)
        self.perfil_pend.is_aprovada = False
        self.perfil_pend.save()

    def test_listagem_alunas_busca_sem_acento_filtros_ordenacao_e_privacidade(self):
        # Listagem padrão não expõe aluna pendente nem dados privados
        resp = self.client.get(reverse('historico'))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertIn('Ana Clara', html)
        self.assertIn('Beatriz Lima', html)
        self.assertNotIn('Carla Pendente', html)
        self.assertNotIn('ana.secreto@teste.com', html)
        self.assertNotIn('2009', html)

        # Busca sem acento ("robotica" encontra Ana Clara) via API JSON
        resp_q = self.client.get(reverse('historico'), {'q': 'robotica', 'formato': 'json'})
        self.assertEqual(resp_q.status_code, 200)
        data_q = resp_q.json()
        self.assertEqual(data_q['total_resultados'], 1)
        self.assertIn('Ana Clara', data_q['cards_html'])
        self.assertNotIn('Beatriz Lima', data_q['cards_html'])

        # Filtro por eixo com aluna em múltiplos eixos não duplica resultado
        resp_eixo = self.client.get(reverse('historico'), {'eixo': str(self.eixo_let.id), 'formato': 'json'})
        self.assertEqual(resp_eixo.json()['total_resultados'], 2)

        # Filtro por tipo (cursista)
        resp_tipo = self.client.get(reverse('historico'), {'tipo': 'cursista', 'formato': 'json'})
        self.assertEqual(resp_tipo.json()['total_resultados'], 1)
        self.assertIn('Beatriz Lima', resp_tipo.json()['cards_html'])

        # Ordenação ingresso mais recente (Beatriz 2026 antes de Ana 2025)
        resp_ord = self.client.get(reverse('historico'), {'ordem': 'ingresso_recente', 'formato': 'json'})
        cards = resp_ord.json()['cards_html']
        self.assertTrue(0 <= cards.find('Beatriz Lima') < cards.find('Ana Clara'))

    def test_perfil_aluna_privacidade_noindex_e_retorno_com_filtros(self):
        # Visitante anônimo recebe 404 para perfil pendente
        self.assertEqual(
            self.client.get(reverse('perfil_aluna', kwargs={'pk': self.aluna_pendente.pk})).status_code,
            404,
        )

        # Coordenação consegue visualizar perfil pendente
        self.client.force_login(self.prof)
        self.assertEqual(
            self.client.get(reverse('perfil_aluna', kwargs={'pk': self.aluna_pendente.pk})).status_code,
            200,
        )
        self.client.logout()

        # Perfil público traz noindex e preserva filtros no botão voltar
        resp = self.client.get(
            reverse('perfil_aluna', kwargs={'pk': self.aluna_a.pk}),
            {'q': 'ana', 'tipo': 'bolsista'},
        )
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertIn('noindex, nofollow', html)
        self.assertIn('q=ana', html)
        self.assertIn('tipo=bolsista', html)


    def test_perfil_individual_ocultacao_vazios_privacidade_e_visao_dona(self):
        # Visitante público não vê data de nascimento, nem botão editar, nem caixas vazias de fotos/relatos
        resp_pub = self.client.get(reverse('perfil_aluna', kwargs={'pk': self.aluna_a.pk}))
        self.assertEqual(resp_pub.status_code, 200)
        html_pub = resp_pub.content.decode('utf-8')
        self.assertIn('Resumo institucional gerado a partir dos registros do projeto', html_pub)
        self.assertNotIn('Editar meu perfil', html_pub)
        self.assertNotIn('10/03/2009', html_pub)
        self.assertNotIn('ana.secreto@teste.com', html_pub)
        self.assertNotIn('id="titulo-registros"', html_pub)
        self.assertNotIn('id="titulo-experiencias"', html_pub)

        # A própria aluna vê botão de edição, data privada e convite para publicar relatos/fotos
        self.client.force_login(self.aluna_a)
        resp_dona = self.client.get(reverse('perfil_aluna', kwargs={'pk': self.aluna_a.pk}))
        self.assertEqual(resp_dona.status_code, 200)
        html_dona = resp_dona.content.decode('utf-8')
        self.assertIn('Editar meu perfil', html_dona)
        self.assertIn('10/03/2009', html_dona)
        self.assertIn('id="titulo-experiencias"', html_dona)
        self.assertIn('id="titulo-registros"', html_dona)


class SobrePageTests(TestCase):
    def setUp(self):
        self.client = Client(HTTP_HOST='localhost')

    def test_sobre_estrutura_editorial_abas_e_sem_duplicacoes(self):
        resp = self.client.get(reverse('sobre'))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')

        # SEO e hierarquia semântica
        self.assertIn('Sobre o projeto | Ampliando Horizontes Digitais', html)
        self.assertEqual(html.count('<h1 '), 1)
        self.assertIn('role="tablist"', html)
        self.assertIn('id="aba-projeto"', html)
        self.assertIn('id="aba-eixos"', html)
        self.assertIn('id="aba-time"', html)
        self.assertIn('id="aba-identidade"', html)

        # Sem duplicação entre Objetivo geral e Duração e abrangência
        self.assertEqual(html.count('Apoiar meninas na conclusão do Ensino Fundamental II'), 1)
        self.assertIn('Duração e abrangência', html)
        self.assertIn('Ciclo institucional de <strong>3 anos</strong>', html)

        # Metas previstas explicitamente identificadas
        self.assertIn('Meta prevista', html)
        self.assertIn('1.500', html)
        self.assertIn('40+', html)
        self.assertIn('6+', html)

        # Os 7 eixos oficiais com descrições próprias (sem texto repetido)
        self.assertEqual(html.count('Capacitação das alunas no uso consciente'), 1)
        self.assertIn('Introdução prática à montagem, eletrônica básica e programação de robôs', html)
        self.assertIn('Realização de palestras, rodas de conversa, visitas técnicas', html)
        self.assertIn('Continuidade do vínculo com as participantes após o encerramento', html)

        # Identidade visual com ortografia corrigida e logos reais
        self.assertIn('Paleta de cores oficial', html)
        self.assertNotIn('Paleta de cores ofical', html)
        self.assertIn('logo_vertical.webp', html)
        self.assertIn('logo_vertical_branco.webp', html)
        self.assertIn('logo_simbolo.png', html)

    def test_sobre_parametro_aba_equipe_e_bolsistas_sem_duplicidade(self):
        # Parâmetro ?aba=time seleciona aba de equipe no servidor
        resp = self.client.get(reverse('sobre'), {'aba': 'time'})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context['aba_ativa'], 'time')
        html = resp.content.decode('utf-8')

        self.assertIn('Tatiana Amaral Sorrentino', html)
        # Sem duplicação das bolsistas do Eixo 04 (antes apareciam 2 vezes)
        self.assertEqual(html.count('Emilly Thayna da Silva Galdino'), 1)
        self.assertEqual(resp.context['total_bolsistas_lista'], 44)

        # Parâmetro inválido faz fallback seguro para 'projeto'
        resp_inv = self.client.get(reverse('sobre'), {'aba': 'invalida'})
        self.assertEqual(resp_inv.status_code, 200)
        self.assertEqual(resp_inv.context['aba_ativa'], 'projeto')


class LoginPageTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(HTTP_HOST='localhost')

        self.aluna_aprovada = Usuario.objects.create_user(
            username='aluna.ok@teste.com',
            email='aluna.ok@teste.com',
            password='SenhaSegura123!',
            first_name='Clara',
            last_name='Silva',
            tipo='aluna',
        )
        perfil_ok, _ = AlunaPerfil.objects.get_or_create(usuario=self.aluna_aprovada)
        perfil_ok.is_aprovada = True
        perfil_ok.save()

        self.aluna_pendente = Usuario.objects.create_user(
            username='aluna.pendente@teste.com',
            email='aluna.pendente@teste.com',
            password='SenhaSegura123!',
            first_name='Nina',
            last_name='Pendente',
            tipo='aluna',
        )
        perfil_pend, _ = AlunaPerfil.objects.get_or_create(usuario=self.aluna_pendente)
        perfil_pend.is_aprovada = False
        perfil_pend.save()

        self.professor = Usuario.objects.create_user(
            username='prof.ok@ifrn.edu.br',
            email='prof.ok@ifrn.edu.br',
            password='SenhaSegura123!',
            first_name='Helber',
            last_name='Silva',
            tipo='professor',
        )

    def test_login_renderizacao_acessibilidade_seo_e_next(self):
        resp = self.client.get(reverse('login'), {'next': '/minha-area/perfil/'})
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')

        self.assertIn('Entrar | Ampliando Horizontes Digitais', html)
        self.assertEqual(html.count('<h1 '), 1)
        self.assertIn('autocomplete="email"', html)
        self.assertIn('autocomplete="current-password"', html)
        self.assertIn('aria-pressed="false"', html)
        self.assertIn('name="next" value="/minha-area/perfil/"', html)
        self.assertIn('Faça login para continuar acessando a página solicitada.', html)
        self.assertIn(reverse('redefinir_senha'), html)
        self.assertIn(reverse('cadastro'), html)

    def test_login_erro_preserva_email_e_bloqueia_cadastro_pendente(self):
        # Credenciais inválidas preservam o e-mail digitado e mostram alerta acessível
        resp_err = self.client.post(
            reverse('login'),
            {'username': 'aluna.ok@teste.com', 'password': 'errada'},
        )
        self.assertEqual(resp_err.status_code, 200)
        html_err = resp_err.content.decode('utf-8')
        self.assertIn('role="alert"', html_err)
        self.assertIn('E-mail ou senha incorretos.', html_err)
        self.assertIn('value="aluna.ok@teste.com"', html_err)

        # Cadastro aguardando aprovação exibe mensagem específica e não autentica
        resp_pend = self.client.post(
            reverse('login'),
            {'username': 'aluna.pendente@teste.com', 'password': 'SenhaSegura123!'},
        )
        self.assertEqual(resp_pend.status_code, 200)
        html_pend = resp_pend.content.decode('utf-8')
        self.assertIn('Seu cadastro ainda está em análise pela coordenação', html_pend)
        self.assertFalse(resp_pend.wsgi_request.user.is_authenticated)

    def test_login_redirecionamento_por_perfil_e_preservacao_de_next(self):
        # Aluna aprovada -> meu_perfil
        resp_aluna = self.client.post(
            reverse('login'),
            {'username': 'aluna.ok@teste.com', 'password': 'SenhaSegura123!'},
        )
        self.assertRedirects(resp_aluna, reverse('meu_perfil'))
        self.client.logout()

        # Professor -> painel
        resp_prof = self.client.post(
            reverse('login'),
            {'username': 'prof.ok@ifrn.edu.br', 'password': 'SenhaSegura123!'},
        )
        self.assertRedirects(resp_prof, reverse('painel'))
        self.client.logout()

        # Preservação de ?next= protegido
        resp_next = self.client.post(
            reverse('login'),
            {
                'username': 'aluna.ok@teste.com',
                'password': 'SenhaSegura123!',
                'next': '/sobre/',
            },
        )
        self.assertRedirects(resp_next, '/sobre/')

    def test_redefinir_senha_nao_quebra_apos_correcao_get_success_url(self):
        resp = self.client.post(
            reverse('redefinir_senha'),
            {'email': 'aluna.ok@teste.com'},
        )
        self.assertRedirects(resp, reverse('redefinir_senha_enviado'))


class CadastroPageTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(HTTP_HOST='localhost')

    def _payload_base(self, **overrides):
        dados = {
            'nome': 'Mariana Souza Lima',
            'data_nascimento': '2004-06-15',
            'cidade': 'Canguaretama',
            'escola': 'IFRN Campus Canguaretama',
            'tipo_participacao': 'cursista',
            'eixos': ['02', '05'],
            'eixos_ordem': '05,02',
            'email': 'mariana.nova@teste.com',
            'password': 'MinhaFraseSegura2026!',
            'aceite_lgpd': '1',
        }
        dados.update(overrides)
        return dados

    def test_cadastro_renderizacao_etapas_eixos_e_revisao(self):
        resp = self.client.get(reverse('cadastro'))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')

        self.assertIn('Criar cadastro | Ampliando Horizontes Digitais', html)
        self.assertEqual(html.count('<h1 '), 1)
        self.assertIn('Dados pessoais', html)
        self.assertIn('Participação', html)
        self.assertIn('Inverter prioridade', html)
        self.assertIn('Revise suas informações', html)
        self.assertIn(reverse('termos'), html)
        self.assertIn(reverse('privacidade'), html)
        self.assertIn(reverse('login'), html)

    def test_cadastro_sucesso_sem_escalacao_de_privilegio_e_sem_aprovacao_automatica(self):
        payload = self._payload_base(
            tipo='admin',
            is_superuser='1',
            is_aprovada='1',
            eixos=['01', '02', '05', '99'],
            eixos_ordem='05,02,01,99',
        )
        resp = self.client.post(reverse('cadastro'), payload)
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertIn('Cadastro enviado com sucesso, Mariana!', html)
        self.assertIn('Aguardando análise', html)

        user = Usuario.objects.get(email='mariana.nova@teste.com')
        self.assertEqual(user.tipo, 'aluna')
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.perfil_aluna.is_aprovada)
        # Máximo de 2 eixos válidos (ignora 01 excedente e 99 inválido)
        self.assertEqual(user.perfil_aluna.eixos.count(), 2)
        self.assertTrue(user.esta_aguardando_aprovacao())

    def test_cadastro_validacoes_menor_data_futura_senha_e_duplicado(self):
        # Data futura rejeitada
        resp_fut = self.client.post(
            reverse('cadastro'),
            self._payload_base(data_nascimento='2099-01-01', email='fut@teste.com'),
        )
        self.assertEqual(resp_fut.status_code, 200)
        self.assertFalse(Usuario.objects.filter(email='fut@teste.com').exists())

        # Menor de 18 anos sem aceite do responsável é rejeitado
        resp_menor = self.client.post(
            reverse('cadastro'),
            self._payload_base(data_nascimento='2012-05-10', email='menor@teste.com'),
        )
        self.assertEqual(resp_menor.status_code, 200)
        self.assertFalse(Usuario.objects.filter(email='menor@teste.com').exists())

        # Menor de 18 anos COM aceite do responsável é aceito (pendente de aprovação)
        cache.clear()
        resp_menor_ok = self.client.post(
            reverse('cadastro'),
            self._payload_base(
                data_nascimento='2012-05-10',
                email='menor@teste.com',
                aceite_responsavel='1',
            ),
        )
        self.assertEqual(resp_menor_ok.status_code, 200)
        self.assertTrue(Usuario.objects.filter(email='menor@teste.com').exists())
        self.assertFalse(Usuario.objects.get(email='menor@teste.com').perfil_aluna.is_aprovada)

        # Senha fraca/curta rejeitada
        cache.clear()
        resp_fraca = self.client.post(
            reverse('cadastro'),
            self._payload_base(password='12345678', email='fraca@teste.com'),
        )
        self.assertEqual(resp_fraca.status_code, 200)
        self.assertFalse(Usuario.objects.filter(email='fraca@teste.com').exists())

        # E-mail duplicado rejeitado
        resp_dup = self.client.post(
            reverse('cadastro'),
            self._payload_base(
                data_nascimento='2012-05-10',
                email='menor@teste.com',
                aceite_responsavel='1',
            ),
        )
        self.assertEqual(resp_dup.status_code, 200)
        self.assertEqual(Usuario.objects.filter(email='menor@teste.com').count(), 1)


class RecuperarSenhaTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(HTTP_HOST='localhost')
        self.aluna_pendente = Usuario.objects.create_user(
            username='pendente.reset@teste.com',
            email='pendente.reset@teste.com',
            password='SenhaAntiga2026!',
            first_name='Julia',
            last_name='Mendes',
            tipo='aluna',
        )
        perfil, _ = AlunaPerfil.objects.get_or_create(usuario=self.aluna_pendente)
        perfil.is_aprovada = False
        perfil.save()

    def test_solicitacao_anti_enumeracao_reenvio_e_edicao_sem_email_na_url(self):
        resp_get = self.client.get(reverse('redefinir_senha'))
        self.assertEqual(resp_get.status_code, 200)
        html_get = resp_get.content.decode('utf-8')
        self.assertIn('Recuperar senha | Ampliando Horizontes Digitais', html_get)
        self.assertIn('noindex, nofollow', html_get)
        self.assertEqual(html_get.count('<h1 '), 1)
        self.assertIn('Esqueceu sua senha?', html_get)

        # E-mail inexistente -> mesma resposta genérica de confirmação
        resp_inex = self.client.post(reverse('redefinir_senha'), {'email': 'naoexiste@teste.com'})
        self.assertRedirects(resp_inex, reverse('redefinir_senha_enviado'))
        html_inex = self.client.get(reverse('redefinir_senha_enviado')).content.decode('utf-8')
        self.assertIn('Confira seu e-mail.', html_inex)
        self.assertIn('Se houver uma conta elegível', html_inex)

        # Editar e-mail informado usa sessão (não expõe na URL)
        resp_edit = self.client.get(reverse('redefinir_senha'), {'editar': '1'})
        self.assertIn('value="naoexiste@teste.com"', resp_edit.content.decode('utf-8'))

        # Reenvio via POST usa e-mail da sessão
        resp_reenvio = self.client.post(reverse('redefinir_senha'), {'reenviar': '1'})
        self.assertRedirects(resp_reenvio, reverse('redefinir_senha_enviado'))

    def test_redefinicao_completa_uso_unico_cabecalhos_e_nao_aprova_pendente(self):
        from django.contrib.auth.tokens import default_token_generator
        from django.core import mail
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        uid = urlsafe_base64_encode(force_bytes(self.aluna_pendente.pk))
        token = default_token_generator.make_token(self.aluna_pendente)
        url_confirm = reverse('redefinir_senha_confirmar', kwargs={'uidb64': uid, 'token': token})

        # Acesso inicial redireciona para set-password com cabeçalhos de proteção
        resp_open = self.client.get(url_confirm, follow=True)
        self.assertEqual(resp_open.status_code, 200)
        self.assertEqual(resp_open.headers.get('Referrer-Policy'), 'same-origin')
        self.assertIn('no-store', resp_open.headers.get('Cache-Control', ''))
        self.assertIn('Crie sua nova senha', resp_open.content.decode('utf-8'))

        # Submissão da nova senha válida
        url_set = resp_open.redirect_chain[-1][0]
        resp_post = self.client.post(
            url_set,
            {
                'new_password1': 'NovaSenhaForte2026!',
                'new_password2': 'NovaSenhaForte2026!',
            },
        )
        self.assertRedirects(resp_post, reverse('redefinir_senha_concluido'))

        # Senha foi alterada, mas conta pendente continua pendente (nunca auto-aprovada!)
        self.aluna_pendente.refresh_from_db()
        self.assertTrue(self.aluna_pendente.check_password('NovaSenhaForte2026!'))
        self.assertFalse(self.aluna_pendente.check_password('SenhaAntiga2026!'))
        self.assertTrue(self.aluna_pendente.esta_aguardando_aprovacao())

        # Notificação de segurança enviada
        self.assertTrue(any('Sua senha foi alterada' in m.subject for m in mail.outbox))

        # Reutilização do mesmo link agora exibe tela amigável de link indisponível
        resp_reuse = self.client.get(url_confirm, follow=True)
        self.assertIn('Este link não está mais disponível.', resp_reuse.content.decode('utf-8'))

        # Link malformado também exibe tela amigável
        url_bad = reverse('redefinir_senha_confirmar', kwargs={'uidb64': 'invalido', 'token': 'token-errado'})
        resp_bad = self.client.get(url_bad)
        self.assertEqual(resp_bad.status_code, 200)
        self.assertIn('Este link não está mais disponível.', resp_bad.content.decode('utf-8'))

    def test_redefinicao_rejeita_senha_igual_a_atual(self):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        uid = urlsafe_base64_encode(force_bytes(self.aluna_pendente.pk))
        token = default_token_generator.make_token(self.aluna_pendente)
        url_confirm = reverse('redefinir_senha_confirmar', kwargs={'uidb64': uid, 'token': token})
        resp_open = self.client.get(url_confirm, follow=True)
        url_set = resp_open.redirect_chain[-1][0]

        resp = self.client.post(
            url_set,
            {'new_password1': 'SenhaAntiga2026!', 'new_password2': 'SenhaAntiga2026!'},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn('não pode ser igual à senha atual', resp.content.decode('utf-8'))
        self.aluna_pendente.refresh_from_db()
        self.assertTrue(self.aluna_pendente.check_password('SenhaAntiga2026!'))

        # O link continua válido: uma senha diferente é aceita em seguida
        resp_ok = self.client.post(
            url_set,
            {'new_password1': 'NovaSenhaForte2026!', 'new_password2': 'NovaSenhaForte2026!'},
        )
        self.assertRedirects(resp_ok, reverse('redefinir_senha_concluido'))


class AreaAlunaPerfilTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(HTTP_HOST='localhost')
        self.eixo1, _ = Eixo.objects.get_or_create(nome='Robótica Educacional')
        self.eixo2, _ = Eixo.objects.get_or_create(nome='Pesquisa Científica')

        self.aluna = Usuario.objects.create_user(
            username='area.aluna@teste.com',
            email='area.aluna@teste.com',
            password='SenhaSegura2026!',
            first_name='Sofia',
            last_name='Oliveira',
            tipo='aluna',
            cidade='Canguaretama',
        )
        self.perfil, _ = AlunaPerfil.objects.get_or_create(usuario=self.aluna)
        self.perfil.is_aprovada = True
        self.perfil.tipo_participacao = 'bolsista'
        self.perfil.escola = 'IFRN Campus Canguaretama'
        self.perfil.save()
        self.perfil.eixos.add(self.eixo1, self.eixo2)

    def test_area_aluna_acesso_headers_semantica_e_sidebar(self):
        # Visitante anônimo redireciona para login
        resp_anon = self.client.get(reverse('meu_perfil'))
        self.assertEqual(resp_anon.status_code, 302)

        # Aluna aprovada acessa com cabeçalhos privados e apenas 1 <main> e 1 <h1>
        self.client.force_login(self.aluna)
        resp = self.client.get(reverse('meu_perfil'))
        self.assertEqual(resp.status_code, 200)
        self.assertIn('no-store', resp.headers.get('Cache-Control', ''))
        html = resp.content.decode('utf-8')

        self.assertIn('noindex, nofollow', html)
        self.assertEqual(html.count('<h1 '), 1)
        self.assertEqual(html.count('<main '), 1)
        self.assertIn('Eixo principal', html)
        self.assertIn('Eixo secundário', html)
        self.assertIn('Ver perfil público', html)
        self.assertIn('Minha apresentação', html)
        self.assertIn('Ver prévia', html)
        self.assertIn('Informações da conta', html)

    def test_area_aluna_edicao_valida_e_bloqueio_de_inputs_inseguros(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        self.client.force_login(self.aluna)

        # Rejeita URL com esquema javascript:
        self.client.post(
            reverse('meu_perfil'),
            {
                'first_name': 'Sofia',
                'last_name': 'Oliveira',
                'link_github': 'javascript:alert(1)',
            },
        )
        self.aluna.refresh_from_db()
        self.assertEqual(self.aluna.link_github, '')

        # Rejeita data de nascimento futura
        self.client.post(
            reverse('meu_perfil'),
            {
                'first_name': 'Sofia',
                'data_nascimento': '2099-05-01',
            },
        )
        self.perfil.refresh_from_db()
        self.assertIsNone(self.perfil.data_nascimento)

        # Rejeita arquivo falso como foto de perfil
        falso = SimpleUploadedFile('evil.jpg', b'nao eh imagem real', content_type='image/jpeg')
        self.client.post(
            reverse('meu_perfil'),
            {
                'first_name': 'Sofia',
                'foto_perfil': falso,
            },
        )
        self.aluna.refresh_from_db()
        self.assertFalse(bool(self.aluna.foto_perfil))

        # Atualização válida funciona e ignora tentativas de alterar tipo/email/is_aprovada
        resp_ok = self.client.post(
            reverse('meu_perfil'),
            {
                'first_name': 'Sofia',
                'last_name': 'Costa',
                'cidade': 'Goianinha',
                'escola': 'IFRN Campus Canguaretama',
                'data_nascimento': '2008-04-12',
                'bio': 'Apaixonada por robótica educacional e pesquisa científica.',
                'link_github': 'https://github.com/sofiacosta',
                'tipo': 'admin',
                'email': 'hack@teste.com',
            },
        )
        self.assertRedirects(resp_ok, reverse('meu_perfil'))
        self.aluna.refresh_from_db()
        self.perfil.refresh_from_db()
        self.assertEqual(self.aluna.last_name, 'Costa')
        self.assertEqual(self.aluna.cidade, 'Goianinha')
        self.assertEqual(self.aluna.link_github, 'https://github.com/sofiacosta')
        self.assertEqual(self.aluna.tipo, 'aluna')
        self.assertEqual(self.aluna.email, 'area.aluna@teste.com')
        self.assertEqual(self.perfil.data_nascimento.isoformat(), '2008-04-12')


class PainelCoordenacaoTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(HTTP_HOST='localhost')
        self.eixo, _ = Eixo.objects.get_or_create(nome='Robótica Educacional')

        self.admin = Usuario.objects.create_user(
            username='admin.painel@ifrn.edu.br',
            email='admin.painel@ifrn.edu.br',
            password='AdminSeguro2026!',
            first_name='Tatiana',
            last_name='Sorrentino',
            tipo='admin',
            is_staff=True,
        )
        self.prof = Usuario.objects.create_user(
            username='prof.painel@ifrn.edu.br',
            email='prof.painel@ifrn.edu.br',
            password='ProfSeguro2026!',
            first_name='Helber',
            last_name='Silva',
            tipo='professor',
        )
        self.aluna = Usuario.objects.create_user(
            username='aluna.painel@teste.com',
            email='aluna.painel@teste.com',
            password='AlunaSegura2026!',
            first_name='Ágatha',
            last_name='Nunes',
            tipo='aluna',
        )
        self.perfil_aluna, _ = AlunaPerfil.objects.get_or_create(usuario=self.aluna)
        self.perfil_aluna.is_aprovada = True
        self.perfil_aluna.tipo_participacao = 'bolsista'
        self.perfil_aluna.escola = 'IFRN Campus Canguaretama'
        self.perfil_aluna.save()
        self.perfil_aluna.eixos.add(self.eixo)

    def test_painel_todas_rotas_seguranca_semantica_e_autorizacao(self):
        rotas = [
            'painel',
            'editar_perfil_professor',
            'gerenciar_alunas',
            'gerenciar_fotos',
            'publicar_noticia',
            'aprovar_cadastros',
            'gerenciar_usuarios',
        ]
        # Aluna comum não acessa o painel administrativo
        self.client.force_login(self.aluna)
        for rota in rotas:
            resp = self.client.get(reverse(rota))
            self.assertEqual(resp.status_code, 302, f'Aluna não deveria acessar {rota}')
        self.client.logout()

        # Admin acessa todas as 7 páginas com noindex, 1 H1 e 1 <main>
        self.client.force_login(self.admin)
        for rota in rotas:
            resp = self.client.get(reverse(rota))
            self.assertEqual(resp.status_code, 200, f'Admin deveria acessar {rota}')
            html = resp.content.decode('utf-8')
            self.assertIn('noindex, nofollow', html)
            self.assertEqual(html.count('<h1 '), 1, f'{rota} deve ter exatamente 1 H1')
            self.assertEqual(html.count('<main '), 1, f'{rota} não deve aninhar <main>')

    def test_gerenciar_alunas_filtros_sem_acento_e_contagens_consistentes(self):
        self.client.force_login(self.admin)
        resp = self.client.get(reverse('gerenciar_alunas'), {'q': 'agatha', 'tipo': 'bolsista'})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context['total_geral'], 1)
        self.assertEqual(resp.context['total_filtradas'], 1)
        self.assertIn('Ágatha Nunes', resp.content.decode('utf-8'))

        # Filtro que não encontra nada mostra 0 filtradas mas preserva total_geral = 1
        resp_zero = self.client.get(reverse('gerenciar_alunas'), {'tipo': 'cursista'})
        self.assertEqual(resp_zero.context['total_geral'], 1)
        self.assertEqual(resp_zero.context['total_filtradas'], 0)

    def test_gerenciar_usuarios_protege_ultimo_admin_e_politica_de_senha(self):
        self.client.force_login(self.admin)

        # Não permite criar usuário com senha < 8 caracteres
        self.client.post(
            reverse('gerenciar_usuarios'),
            {
                'acao': 'criar',
                'nome': 'Docente Curto',
                'email': 'curto@ifrn.edu.br',
                'tipo': 'professor',
                'senha': '123456',
            },
        )
        self.assertFalse(Usuario.objects.filter(email='curto@ifrn.edu.br').exists())

        # Não permite excluir a si próprio
        self.client.post(
            reverse('gerenciar_usuarios'),
            {'acao': 'excluir', 'usuario_id': str(self.admin.id)},
        )
        self.assertTrue(Usuario.objects.filter(id=self.admin.id).exists())

        # Não permite rebaixar o último administrador ativo
        self.client.post(
            reverse('gerenciar_usuarios'),
            {
                'acao': 'editar',
                'usuario_id': str(self.admin.id),
                'nome': 'Tatiana Sorrentino',
                'email': 'admin.painel@ifrn.edu.br',
                'tipo': 'professor',
            },
        )
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.tipo, 'admin')


class PerfilPublicoDocenteTests(TestCase):
    """Testes funcionais e de privacidade do Perfil Público Docente."""

    def setUp(self):
        self.prof = Usuario.objects.create_user(
            username='docente.privado@ifrn.edu.br',
            email='docente.privado@ifrn.edu.br',
            password='SenhaForte!2026',
            first_name='Tatiana',
            last_name='Amaral',
            tipo='professor',
            cargo='Professora pesquisadora',
            instituicao='IFRN Campus Canguaretama',
            cidade='Canguaretama',
            bio='Atuação em informática aplicada à educação e robótica.',
            link_lattes='http://lattes.cnpq.br/1234567890',
            link_github='https://github.com/tatiana-ahd',
        )
        self.colega = Usuario.objects.create_user(
            username='colega.equipe@ifrn.edu.br',
            email='colega.equipe@ifrn.edu.br',
            password='SenhaForte!2026',
            first_name='Bruna',
            last_name='Mendes',
            tipo='professor',
            cargo='Docente colaboradora',
        )
        self.inativo = Usuario.objects.create_user(
            username='inativo@ifrn.edu.br',
            email='inativo@ifrn.edu.br',
            password='SenhaForte!2026',
            first_name='Inativo',
            last_name='Teste',
            tipo='professor',
            is_active=False,
        )

    def test_perfil_visitante_privacidade_sem_email_e_sem_dados_ficticios(self):
        resp = self.client.get(reverse('perfil_professor', args=[self.prof.pk]))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')

        # Identidade e dados reais visíveis
        self.assertIn('Tatiana Amaral', html)
        self.assertIn('Professora pesquisadora', html)
        self.assertIn('IFRN Campus Canguaretama', html)
        self.assertIn('Atuação em informática aplicada à educação e robótica.', html)
        self.assertIn('Currículo Lattes', html)
        self.assertIn('GitHub', html)
        self.assertIn('Voltar para Nosso time', html)
        self.assertIn('?aba=time', html)

        # Privacidade: e-mail de autenticação NUNCA exposto publicamente
        self.assertNotIn('docente.privado@ifrn.edu.br', html)
        self.assertNotIn('Editar perfil', html)

        # Sem atividades fictícias fixadas no código
        self.assertNotIn('Idealização e aprovação do projeto', html)
        self.assertNotIn('Formação de Bolsistas e Cursistas', html)

        # Colega ativo aparece e o próprio perfil NÃO aparece em outros integrantes
        self.assertIn('Bruna Mendes', html)
        self.assertNotIn('Inativo Teste', html)
        outros = resp.context['outros_professores']
        self.assertTrue(all(o['pk'] != self.prof.pk for o in outros))

    def test_perfil_proprietario_exibe_edicao_e_estados_vazios_orientados(self):
        self.prof.bio = ''
        self.prof.link_lattes = ''
        self.prof.link_github = ''
        self.prof.save()

        self.client.force_login(self.prof)
        resp = self.client.get(reverse('perfil_professor', args=[self.prof.pk]))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertIn('Editar perfil', html)
        self.assertIn('Adicionar minha biografia', html)
        self.assertIn('Adicionar links', html)

    def test_perfil_inativo_retorna_404(self):
        resp = self.client.get(reverse('perfil_professor', args=[self.inativo.pk]))
        self.assertEqual(resp.status_code, 404)


class SegurancaELgpdTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_configuracoes_hardening_seguranca_ativas(self):
        from django.conf import settings

        self.assertTrue(settings.SESSION_COOKIE_HTTPONLY)
        self.assertEqual(settings.SESSION_COOKIE_SAMESITE, 'Lax')
        self.assertEqual(settings.CSRF_COOKIE_SAMESITE, 'Lax')
        self.assertEqual(settings.X_FRAME_OPTIONS, 'DENY')
        self.assertEqual(settings.SECURE_REFERRER_POLICY, 'same-origin')
        self.assertTrue(settings.SECURE_CONTENT_TYPE_NOSNIFF)

    def test_cadastro_maior_registra_timestamp_aceite_lgpd(self):
        resp = self.client.post(
            reverse('cadastro'),
            {
                'nome': 'Marina Silva',
                'data_nascimento': '2000-05-10',
                'cidade': 'Canguaretama',
                'escola': 'IFRN Campus Canguaretama',
                'tipo_participacao': 'bolsista',
                'eixos': ['01'],
                'email': 'marina.lgpd@exemplo.com',
                'password': 'SenhaForte!2026',
                'aceite_lgpd': '1',
            },
        )
        self.assertEqual(resp.status_code, 200)
        perfil = AlunaPerfil.objects.get(usuario__email='marina.lgpd@exemplo.com')
        self.assertIsNotNone(perfil.aceite_lgpd_em)
        self.assertIsNone(perfil.aceite_responsavel_em)

    def test_cadastro_menor_registra_timestamps_lgpd_e_responsavel(self):
        resp = self.client.post(
            reverse('cadastro'),
            {
                'nome': 'Sofia Costa',
                'data_nascimento': '2012-03-15',
                'cidade': 'Goianinha',
                'escola': 'IFRN Campus Canguaretama',
                'tipo_participacao': 'cursista',
                'eixos': ['01'],
                'email': 'sofia.menor@exemplo.com',
                'password': 'SenhaForte!2026',
                'aceite_lgpd': '1',
                'aceite_responsavel': '1',
            },
        )
        self.assertEqual(resp.status_code, 200)
        perfil = AlunaPerfil.objects.get(usuario__email='sofia.menor@exemplo.com')
        self.assertIsNotNone(perfil.aceite_lgpd_em)
        self.assertIsNotNone(perfil.aceite_responsavel_em)

    def test_rate_limit_resiste_a_spoofing_x_forwarded_for(self):
        from django.test import RequestFactory
        from config.ratelimit import excedeu_limite, obter_ip_cliente

        rf = RequestFactory()
        req1 = rf.post('/login/', HTTP_X_FORWARDED_FOR='1.1.1.1, 203.0.113.10')
        req2 = rf.post('/login/', HTTP_X_FORWARDED_FOR='2.2.2.2, 203.0.113.10')
        self.assertEqual(obter_ip_cliente(req1), '203.0.113.10')
        self.assertEqual(obter_ip_cliente(req2), '203.0.113.10')
        self.assertFalse(excedeu_limite(req1, 'teste_rl', limite=1, janela_segundos=60))
        self.assertTrue(excedeu_limite(req2, 'teste_rl', limite=1, janela_segundos=60))

    def test_admin_comum_nao_pode_alterar_ou_excluir_superuser(self):
        admin_comum = Usuario.objects.create_user(
            username='admin.comum@ifrn.edu.br',
            email='admin.comum@ifrn.edu.br',
            password='SenhaForte!Admin1',
            first_name='Admin',
            tipo='admin',
            is_staff=True,
        )
        super_u = Usuario.objects.create_superuser(
            username='super@ifrn.edu.br',
            email='super@ifrn.edu.br',
            password='SenhaForte!Super1',
            first_name='Super',
            tipo='admin',
        )
        self.client.force_login(admin_comum)

        # Tentativa de editar e trocar senha do superuser
        self.client.post(
            reverse('gerenciar_usuarios'),
            {
                'acao': 'editar',
                'usuario_id': str(super_u.pk),
                'nome': 'Hackeado',
                'email': 'super@ifrn.edu.br',
                'tipo': 'professor',
                'senha': 'OutraSenhaForte!99',
            },
        )
        super_u.refresh_from_db()
        self.assertEqual(super_u.first_name, 'Super')
        self.assertTrue(super_u.check_password('SenhaForte!Super1'))

        # Tentativa de excluir superuser
        self.client.post(
            reverse('gerenciar_usuarios'),
            {'acao': 'excluir', 'usuario_id': str(super_u.pk)},
        )
        self.assertTrue(Usuario.objects.filter(pk=super_u.pk).exists())

    def test_politica_senhas_ativa_no_cadastro_e_gerenciar_usuarios(self):
        # Cadastro rejeita senha puramente numérica (NumericPasswordValidator)
        self.client.post(
            reverse('cadastro'),
            {
                'nome': 'Teste Numerica',
                'data_nascimento': '2001-01-01',
                'cidade': 'Canguaretama',
                'escola': 'IFRN',
                'tipo_participacao': 'bolsista',
                'eixos': ['01'],
                'email': 'numerica@exemplo.com',
                'password': '20262026',
                'aceite_lgpd': '1',
            },
        )
        self.assertFalse(Usuario.objects.filter(email='numerica@exemplo.com').exists())

        # Admin não consegue criar usuário com senha fraca "12345678"
        admin = Usuario.objects.create_superuser(
            username='adm.val@ifrn.edu.br',
            email='adm.val@ifrn.edu.br',
            password='SenhaForte!Adm99',
            tipo='admin',
        )
        self.client.force_login(admin)
        self.client.post(
            reverse('gerenciar_usuarios'),
            {
                'acao': 'criar',
                'nome': 'Prof Fraco',
                'email': 'prof.fraco@ifrn.edu.br',
                'tipo': 'professor',
                'senha': '12345678',
            },
        )
        self.assertFalse(Usuario.objects.filter(email='prof.fraco@ifrn.edu.br').exists())

    def test_aluna_desativada_oculta_no_portal_publico(self):
        aluna = Usuario.objects.create_user(
            username='desativada@exemplo.com',
            email='desativada@exemplo.com',
            password='SenhaForte!Aluna1',
            first_name='AlunaDesativada',
            tipo='aluna',
            is_active=False,
        )
        AlunaPerfil.objects.create(usuario=aluna, is_aprovada=True, tipo_participacao='bolsista')

        resp_perfil = self.client.get(reverse('perfil_aluna', args=[aluna.pk]))
        self.assertEqual(resp_perfil.status_code, 404)

        resp_hist = self.client.get(reverse('historico'))
        self.assertNotIn('AlunaDesativada', resp_hist.content.decode('utf-8'))

    def test_headers_seguranca_e_cache_no_store_em_rotas_privadas(self):
        admin = Usuario.objects.create_superuser(
            username='adm.hdr@ifrn.edu.br',
            email='adm.hdr@ifrn.edu.br',
            password='SenhaForte!Hdr99',
            tipo='admin',
        )
        self.client.force_login(admin)
        resp = self.client.get(reverse('painel'))
        self.assertEqual(resp.status_code, 200)
        self.assertIn('Permissions-Policy', resp)
        self.assertIn('Content-Security-Policy-Report-Only', resp)
        self.assertIn('no-store', resp.get('Cache-Control', ''))

    def test_logout_exige_post_e_rejeita_get(self):
        admin = Usuario.objects.create_superuser(
            username='adm.out@ifrn.edu.br',
            email='adm.out@ifrn.edu.br',
            password='SenhaForte!Out99',
            tipo='admin',
        )
        self.client.force_login(admin)
        resp_get = self.client.get(reverse('logout'))
        self.assertEqual(resp_get.status_code, 405)
        resp_post = self.client.post(reverse('logout'))
        self.assertEqual(resp_post.status_code, 302)

    def test_sanitizador_bloqueia_url_protocol_relative(self):
        from apps.conteudo.formatting import renderizar_conteudo_noticia

        html = str(renderizar_conteudo_noticia('Veja [este link](//evil.example/phish)'))
        self.assertNotIn('href="//evil.example', html)
        self.assertIn('este link', html)

    def test_ids_nao_numericos_nao_geram_erro_500(self):
        admin = Usuario.objects.create_superuser(
            username='adm.id@ifrn.edu.br',
            email='adm.id@ifrn.edu.br',
            password='SenhaForte!Id99',
            tipo='admin',
        )
        self.client.force_login(admin)
        r1 = self.client.post(reverse('gerenciar_alunas'), {'acao': 'editar', 'perfil_id': 'nao-numero'})
        r2 = self.client.post(reverse('gerenciar_usuarios'), {'acao': 'editar', 'usuario_id': 'nao-numero'})
        self.assertEqual(r1.status_code, 302)
        self.assertEqual(r2.status_code, 302)

    def test_foto_usa_nome_uuid_e_recusa_remove_arquivo(self):
        import io
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile
        from apps.galeria.models import Foto

        aluna = Usuario.objects.create_user(
            username='aluna.foto@exemplo.com',
            email='aluna.foto@exemplo.com',
            password='SenhaForte!Foto1',
            first_name='AlunaFoto',
            tipo='aluna',
        )
        AlunaPerfil.objects.create(usuario=aluna, is_aprovada=True)
        coord = Usuario.objects.create_superuser(
            username='coord.foto@ifrn.edu.br',
            email='coord.foto@ifrn.edu.br',
            password='SenhaForte!Coord1',
            tipo='admin',
        )

        buf = io.BytesIO()
        Image.new('RGB', (40, 40), color=(149, 21, 104)).save(buf, format='PNG')
        upload = SimpleUploadedFile('nome_previsivel_secreto.png', buf.getvalue(), content_type='image/png')

        self.client.force_login(aluna)
        self.client.post(reverse('enviar_foto'), {'imagens': [upload]})
        foto = Foto.objects.get(usuario=aluna)
        self.assertNotIn('nome_previsivel_secreto', foto.imagem.name)
        self.assertTrue(foto.imagem.name.endswith('.webp'))

        self.client.force_login(coord)
        self.client.post(
            reverse('moderar_foto', args=[foto.pk]),
            {'acao': 'recusar', 'motivo': 'Sem autorização de imagem'},
        )
        foto.refresh_from_db()
        self.assertTrue(foto.recusada)
        self.assertFalse(bool(foto.imagem))











class SolicitacaoExclusaoContaTests(TestCase):
    """Fluxo completo de solicitação de exclusão de conta com aprovação por professor/coordenação."""

    def setUp(self):
        self.aluna = Usuario.objects.create_user(
            username='aluna.excluir@ahd.test',
            email='aluna.excluir@ahd.test',
            password='SenhaForte!2026',
            first_name='Clara',
            last_name='Mendes',
            tipo='aluna',
        )
        AlunaPerfil.objects.create(
            usuario=self.aluna,
            cidade='Canguaretama',
            escola='IFRN',
            is_aprovada=True,
        )
        self.prof = Usuario.objects.create_user(
            username='prof.mod@ifrn.edu.br',
            email='prof.mod@ifrn.edu.br',
            password='SenhaForte!2026',
            first_name='Helber',
            last_name='Silva',
            tipo='professor',
        )
        self.admin = Usuario.objects.create_user(
            username='admin.unico@ifrn.edu.br',
            email='admin.unico@ifrn.edu.br',
            password='SenhaForte!2026',
            first_name='Tatiana',
            last_name='Sorrentino',
            tipo='admin',
            is_superuser=True,
        )

    def test_validacao_justificativa_e_senha_na_solicitacao(self):
        from apps.usuarios.models import SolicitacaoExclusaoConta

        self.client.force_login(self.aluna)
        # Justificativa curta demais
        self.client.post(
            reverse('solicitar_exclusao_conta'),
            {'justificativa': 'curta', 'senha_atual': 'SenhaForte!2026'},
        )
        self.assertEqual(SolicitacaoExclusaoConta.objects.count(), 0)

        # Senha errada
        self.client.post(
            reverse('solicitar_exclusao_conta'),
            {'justificativa': 'Não participo mais das atividades do projeto.', 'senha_atual': 'Errada123'},
        )
        self.assertEqual(SolicitacaoExclusaoConta.objects.count(), 0)

        # Solicitação válida
        resp = self.client.post(
            reverse('solicitar_exclusao_conta'),
            {'justificativa': 'Encerrei minha participação no projeto em 2026.', 'senha_atual': 'SenhaForte!2026'},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(SolicitacaoExclusaoConta.objects.filter(usuario=self.aluna, status='pendente').count(), 1)

        # Cancelar solicitação
        self.client.post(reverse('cancelar_exclusao_conta'))
        self.assertEqual(SolicitacaoExclusaoConta.objects.filter(usuario=self.aluna, status='pendente').count(), 0)

    def test_professor_recusa_e_aprova_solicitacao_de_exclusao(self):
        from apps.usuarios.models import SolicitacaoExclusaoConta

        sol = SolicitacaoExclusaoConta.objects.create(
            usuario=self.aluna,
            justificativa='Mudei de cidade e não continuarei no projeto.',
        )
        self.client.force_login(self.prof)

        # Recusar mantém conta ativa e registra motivo
        self.client.post(
            reverse('aprovar_cadastros'),
            {'acao': 'recusar_exclusao', 'solicitacao_id': str(sol.id), 'motivo_recusa': 'Converse com a coordenação antes.'},
        )
        sol.refresh_from_db()
        self.assertEqual(sol.status, 'recusada')
        self.assertEqual(sol.analisado_por, self.prof)
        self.assertTrue(Usuario.objects.filter(pk=self.aluna.pk).exists())

        # Nova solicitação e aprovação remove a conta
        sol2 = SolicitacaoExclusaoConta.objects.create(
            usuario=self.aluna,
            justificativa='Já conversei com a coordenação e confirmo o encerramento.',
        )
        self.client.post(
            reverse('aprovar_cadastros'),
            {'acao': 'aprovar_exclusao', 'solicitacao_id': str(sol2.id)},
        )
        self.assertFalse(Usuario.objects.filter(pk=self.aluna.pk).exists())

    def test_unico_admin_nao_pode_solicitar_exclusao(self):
        from apps.usuarios.models import SolicitacaoExclusaoConta

        self.client.force_login(self.admin)
        self.client.post(
            reverse('solicitar_exclusao_conta'),
            {'justificativa': 'Tentativa de remover o único administrador ativo.', 'senha_atual': 'SenhaForte!2026'},
        )
        self.assertEqual(SolicitacaoExclusaoConta.objects.filter(usuario=self.admin).count(), 0)
