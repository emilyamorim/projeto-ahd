from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from apps.conteudo.formatting import renderizar_conteudo_noticia
from apps.conteudo.models import CategoriaNoticia, Noticia

Usuario = get_user_model()


class NoticiasPortalTests(TestCase):
    def setUp(self):
        self.client = Client(HTTP_HOST='localhost')
        self.hoje = timezone.localdate()

        self.cat_eventos, _ = CategoriaNoticia.objects.get_or_create(slug='eventos', defaults={'nome': 'Eventos'})
        self.cat_conquistas, _ = CategoriaNoticia.objects.get_or_create(slug='conquistas', defaults={'nome': 'Conquistas'})
        self.cat_pesquisa, _ = CategoriaNoticia.objects.get_or_create(slug='pesquisa', defaults={'nome': 'Pesquisa'})

        self.prof = Usuario.objects.create_user(
            username='prof_teste',
            email='prof@ifrn.edu.br',
            password='SenhaSegura123!',
            first_name='Tatiana',
            last_name='Sorrentino',
            tipo='professor',
        )
        self.aluna_comum = Usuario.objects.create_user(
            username='aluna_comum',
            email='aluna@ifrn.edu.br',
            password='SenhaSegura123!',
            first_name='Maria',
            last_name='Silva',
            tipo='aluna',
        )

        self.n_destaque = Noticia.objects.create(
            titulo='Alunas vencem etapa regional de Robótica Educacional',
            subtitulo='Equipe do IFRN Canguaretama conquista primeiro lugar.',
            data=self.hoje - timedelta(days=1),
            categoria_obj=self.cat_conquistas,
            conteudo='## Vitória histórica\n\nAs estudantes apresentaram projetos de **robótica**.\n\n> A ciência transforma futuros.',
            palavras_chave='robótica, prêmio, IFRN',
            status='publicada',
            destaque=True,
            autor=self.prof,
        )
        self.n_recente = Noticia.objects.create(
            titulo='Oficina aberta de programação na SECITEX',
            data=self.hoje,
            categoria_obj=self.cat_eventos,
            conteudo='Evento reuniu estudantes para atividades práticas de lógica e programação.',
            palavras_chave='SECITEX, programação',
            status='publicada',
            autor=self.prof,
        )
        self.n_rascunho = Noticia.objects.create(
            titulo='Rascunho interno da coordenação',
            data=self.hoje,
            categoria_obj=self.cat_pesquisa,
            conteudo='Conteúdo ainda em revisão.',
            status='rascunho',
            autor=self.prof,
        )
        self.n_agendada_futura = Noticia.objects.create(
            titulo='Chamada futura agendada',
            data=self.hoje + timedelta(days=5),
            categoria_obj=self.cat_eventos,
            conteudo='Será publicada na próxima semana.',
            status='agendada',
            autor=self.prof,
        )
        self.n_arquivada = Noticia.objects.create(
            titulo='Aviso antigo arquivado',
            data=self.hoje - timedelta(days=30),
            categoria_obj=self.cat_eventos,
            conteudo='Não deve aparecer publicamente.',
            status='arquivada',
            autor=self.prof,
        )

    def test_slug_unico_e_destaque_unico_atomico(self):
        self.assertTrue(self.n_destaque.slug.startswith('alunas-vencem-etapa-regional'))
        duplicada = Noticia.objects.create(
            titulo=self.n_destaque.titulo,
            data=self.hoje,
            categoria_obj=self.cat_conquistas,
            conteudo='Segunda notícia com mesmo título.',
            status='publicada',
            destaque=True,
            autor=self.prof,
        )
        self.assertNotEqual(duplicada.slug, self.n_destaque.slug)
        self.n_destaque.refresh_from_db()
        self.assertFalse(self.n_destaque.destaque)
        self.assertTrue(duplicada.destaque)

    def test_listagem_publica_filtra_rascunhos_e_nao_duplica_destaque(self):
        resp = self.client.get(reverse('noticias'))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertIn(self.n_destaque.titulo, html)
        self.assertIn(self.n_recente.titulo, html)
        self.assertNotIn(self.n_rascunho.titulo, html)
        self.assertNotIn(self.n_agendada_futura.titulo, html)
        self.assertNotIn(self.n_arquivada.titulo, html)
        # Destaque não aparece duplicado na grade
        self.assertEqual(resp.context['noticia_destaque'].pk, self.n_destaque.pk)
        pks_grade = [n.pk for n in resp.context['page'].object_list]
        self.assertNotIn(self.n_destaque.pk, pks_grade)
        self.assertIn(self.n_recente.pk, pks_grade)

    def test_busca_sem_acento_filtro_e_ordenacao_json(self):
        # Busca sem acento ("robotica" encontra "Robótica")
        resp = self.client.get(reverse('noticias'), {'busca': 'robotica', 'formato': 'json'})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['total_resultados'], 1)
        self.assertFalse(data['tem_destaque'])
        self.assertIn(self.n_destaque.titulo, data['cards_html'])

        # Filtro por categoria
        resp_cat = self.client.get(reverse('noticias'), {'categoria': 'eventos', 'formato': 'json'})
        data_cat = resp_cat.json()
        self.assertEqual(data_cat['total_resultados'], 1)
        self.assertIn(self.n_recente.titulo, data_cat['cards_html'])

        # Ordenação alfabética
        resp_ord = self.client.get(reverse('noticias'), {'ordem': 'alfabetica', 'formato': 'json'})
        data_ord = resp_ord.json()
        self.assertEqual(data_ord['total_resultados'], 2)
        pos_a = data_ord['cards_html'].find(self.n_destaque.titulo)
        pos_o = data_ord['cards_html'].find(self.n_recente.titulo)
        self.assertTrue(0 <= pos_a < pos_o)

    def test_detalhe_slug_seo_e_redirect_legado_301(self):
        # Redirect 301 da rota antiga /noticias/<pk>/
        resp_old = self.client.get(reverse('noticia_detalhe', kwargs={'pk': self.n_destaque.pk}))
        self.assertEqual(resp_old.status_code, 301)
        self.assertEqual(resp_old['Location'], self.n_destaque.get_absolute_url())

        # Página individual por slug
        resp = self.client.get(self.n_destaque.get_absolute_url())
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertIn('"@type": "NewsArticle"', html)
        self.assertIn('og:type" content="article"', html)
        self.assertIn('rel="canonical"', html)
        self.assertIn('<h2>Vitória histórica</h2>', html)
        self.assertIn('<blockquote class="noticia-quote">', html)
        self.assertIn(self.n_recente.titulo, html)  # relacionada / próxima

    def test_controle_acesso_rascunho_e_preview_autorizado(self):
        # Visitante anônimo recebe 404 em rascunho, agendada futura e arquivada
        for oculta in (self.n_rascunho, self.n_agendada_futura, self.n_arquivada):
            self.assertEqual(self.client.get(oculta.get_absolute_url()).status_code, 404)
            self.assertEqual(
                self.client.get(reverse('noticia_detalhe', kwargs={'pk': oculta.pk})).status_code,
                404,
            )

        # Aluna comum também recebe 404
        self.client.force_login(self.aluna_comum)
        self.assertEqual(self.client.get(self.n_rascunho.get_absolute_url()).status_code, 404)

        # Professora/coordenação pode pré-visualizar
        self.client.force_login(self.prof)
        resp = self.client.get(self.n_rascunho.get_absolute_url())
        self.assertEqual(resp.status_code, 200)
        self.assertIn('Modo de pré-visualização', resp.content.decode('utf-8'))

    def test_sanitizacao_xss_formatador(self):
        malicioso = '<script>alert("xss")</script>\n\n[Clique](javascript:alert(1))\n\n[IFRN](https://portal.ifrn.edu.br)'
        html = str(renderizar_conteudo_noticia(malicioso))
        self.assertNotIn('<script>', html)
        self.assertNotIn('javascript:', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertIn('href="https://portal.ifrn.edu.br"', html)

    def test_sitemap_e_robots(self):
        resp_map = self.client.get(reverse('sitemap_xml'))
        self.assertEqual(resp_map.status_code, 200)
        xml = resp_map.content.decode('utf-8')
        self.assertIn(self.n_destaque.get_absolute_url(), xml)
        self.assertNotIn(self.n_rascunho.get_absolute_url(), xml)
        self.assertNotIn(self.n_arquivada.get_absolute_url(), xml)

        resp_rob = self.client.get(reverse('robots_txt'))
        self.assertEqual(resp_rob.status_code, 200)
        txt = resp_rob.content.decode('utf-8')
        self.assertIn('Disallow: /painel/', txt)
        self.assertIn('Sitemap:', txt)

    def test_painel_alternar_destaque(self):
        self.client.force_login(self.prof)
        resp = self.client.post(
            reverse('alternar_destaque_noticia', kwargs={'noticia_id': self.n_recente.id})
        )
        self.assertEqual(resp.status_code, 302)
        self.n_recente.refresh_from_db()
        self.n_destaque.refresh_from_db()
        self.assertTrue(self.n_recente.destaque)
        self.assertFalse(self.n_destaque.destaque)
