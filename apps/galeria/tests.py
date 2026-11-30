import io
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.galeria.models import Album, Foto
from apps.usuarios.models import AlunaPerfil

Usuario = get_user_model()


def _criar_png_valido(nome='teste.png', cor=(149, 21, 104)):
    buf = io.BytesIO()
    img = Image.new('RGB', (64, 48), color=cor)
    img.save(buf, format='PNG')
    return SimpleUploadedFile(nome, buf.getvalue(), content_type='image/png')


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class GaleriaFotosTests(TestCase):
    def setUp(self):
        self.client = Client(HTTP_HOST='localhost')
        self.prof = Usuario.objects.create_user(
            username='prof_gal',
            email='prof_gal@ifrn.edu.br',
            password='SenhaSegura123!',
            first_name='Tatiana',
            last_name='Sorrentino',
            tipo='professor',
        )
        self.aluna = Usuario.objects.create_user(
            username='aluna_gal',
            email='aluna_gal@ifrn.edu.br',
            password='SenhaSegura123!',
            first_name='Ana',
            last_name='Souza',
            tipo='aluna',
        )
        perfil, _ = AlunaPerfil.objects.get_or_create(usuario=self.aluna)
        perfil.is_aprovada = True
        perfil.save()

    def test_estado_vazio_acolhedor_nao_vaza_fotos_pendentes_ou_recusadas(self):
        album_pend = Album.objects.create(nome='Álbum Pendente', usuario=self.prof)
        Foto.objects.create(
            usuario=self.aluna,
            album=album_pend,
            imagem=_criar_png_valido('pendente.png'),
            nome_original='Foto pendente secreta',
            aprovada=False,
        )
        Foto.objects.create(
            usuario=self.aluna,
            album=album_pend,
            imagem=_criar_png_valido('recusada.png'),
            nome_original='Foto recusada secreta',
            aprovada=False,
            recusada=True,
        )

        resp = self.client.get(reverse('fotos'))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertIn('Nossa história está sendo construída.', html)
        self.assertNotIn('Foto pendente secreta', html)
        self.assertNotIn('Foto recusada secreta', html)
        self.assertNotIn('Álbum Pendente', html)

        # Acesso direto ao álbum sem fotos aprovadas retorna 404
        self.assertEqual(
            self.client.get(reverse('album_detalhe', kwargs={'album_id': album_pend.id})).status_code,
            404,
        )

    def test_galeria_preenchida_busca_sem_acento_destaque_e_album_individual(self):
        alb1 = Album.objects.create(nome='Oficina de Robótica', usuario=self.prof)
        alb2 = Album.objects.create(nome='Visita Técnica IFRN', usuario=self.prof)

        Foto.objects.create(
            usuario=self.prof,
            album=alb1,
            imagem=_criar_png_valido('rob1.png'),
            nome_original='Montagem de robôs',
            aprovada=True,
        )
        Foto.objects.create(
            usuario=self.prof,
            album=alb2,
            imagem=_criar_png_valido('vis1.png'),
            nome_original='Laboratório de informática',
            aprovada=True,
        )
        # Foto pendente no mesmo álbum nunca deve aparecer
        Foto.objects.create(
            usuario=self.aluna,
            album=alb1,
            imagem=_criar_png_valido('nao_aprovada.png'),
            nome_original='Ainda em moderação',
            aprovada=False,
        )

        # Página principal exibe ambos os álbuns (1 destaque + 1 grade) e não vaza pendente
        resp = self.client.get(reverse('fotos'))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertIn('Oficina de Robótica', html)
        self.assertIn('Visita Técnica IFRN', html)
        self.assertNotIn('Ainda em moderação', html)

        # Busca sem acento via API JSON ("robotica" encontra "Oficina de Robótica")
        resp_q = self.client.get(reverse('fotos'), {'q': 'robotica', 'formato': 'json'})
        self.assertEqual(resp_q.status_code, 200)
        data = resp_q.json()
        self.assertEqual(data['total_albuns'], 1)
        self.assertEqual(data['total_fotos'], 1)
        self.assertIn('Oficina de Robótica', data['conteudo_html'])
        self.assertNotIn('Visita Técnica IFRN', data['conteudo_html'])

        # Página individual do álbum exibe apenas aprovada, traz noindex e preserva filtros
        resp_alb = self.client.get(
            reverse('album_detalhe', kwargs={'album_id': alb1.id}),
            {'q': 'robotica'},
        )
        self.assertEqual(resp_alb.status_code, 200)
        html_alb = resp_alb.content.decode('utf-8')
        self.assertIn('Montagem de robôs', html_alb)
        self.assertNotIn('Ainda em moderação', html_alb)
        self.assertIn('noindex, follow', html_alb)
        self.assertIn('q=robotica', html_alb)

    def test_seguranca_upload_rejeita_arquivo_falso_e_respeita_moderacao(self):
        # Visitante anônimo é redirecionado para login
        resp_anon = self.client.post(reverse('enviar_foto'))
        self.assertEqual(resp_anon.status_code, 302)
        self.assertIn('/login/', resp_anon['Location'])

        # Aluna envia arquivo corrompido disfarçado de image/jpeg -> rejeitado
        self.client.force_login(self.aluna)
        falso = SimpleUploadedFile('evil.jpg', b'nao-eh-uma-imagem-real', content_type='image/jpeg')
        self.client.post(reverse('enviar_foto'), {'imagens': [falso]})
        self.assertEqual(Foto.objects.count(), 0)

        # Aluna envia PNG válido -> salvo como WebP e pendente de aprovação (aprovada=False)
        valido = _criar_png_valido('minha_foto.png')
        self.client.post(reverse('enviar_foto'), {'imagens': [valido], 'titulo': 'Oficina prática'})
        self.assertEqual(Foto.objects.count(), 1)
        foto = Foto.objects.first()
        self.assertFalse(foto.aprovada)
        self.assertTrue(foto.imagem.name.endswith('.webp'))
