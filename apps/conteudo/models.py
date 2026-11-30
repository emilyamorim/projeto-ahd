import math
from django.conf import settings
from django.db import models, transaction
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from .formatting import texto_plano


class CategoriaNoticia(models.Model):
    nome = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True)
    descricao = models.CharField(max_length=200, blank=True, default='')
    cor = models.CharField(max_length=20, blank=True, default='')
    icone = models.CharField(max_length=40, blank=True, default='')
    ordem = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['ordem', 'nome']

    def __str__(self):
        return self.nome


class NoticiaQuerySet(models.QuerySet):
    def publicadas(self):
        """Retorna apenas notícias visíveis publicamente (publicadas ou agendadas cuja data já chegou)."""
        hoje = timezone.localdate()
        return self.filter(
            Q(status='publicada') | Q(status='agendada', data__lte=hoje)
        )


class Noticia(models.Model):
    CATEGORIAS = (
        ('eventos', 'Eventos'),
        ('olimpiadas', 'Olimpíadas'),
        ('oficinas', 'Oficinas'),
        ('conquistas', 'Conquistas'),
        ('pesquisa', 'Pesquisa'),
        ('avisos', 'Avisos'),
    )
    STATUS_CHOICES = (
        ('rascunho', 'Rascunho'),
        ('agendada', 'Agendada'),
        ('publicada', 'Publicada'),
        ('arquivada', 'Arquivada'),
    )

    titulo = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    subtitulo = models.CharField(max_length=255, blank=True, default='')
    resumo = models.TextField(blank=True, default='')
    data = models.DateField(db_index=True)
    categoria = models.CharField(max_length=50, blank=True, default='eventos')
    categoria_obj = models.ForeignKey(
        CategoriaNoticia,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='noticias',
    )
    imagem_capa = models.ImageField(upload_to='noticias/capas/', blank=True, null=True)
    alt_capa = models.CharField(max_length=200, blank=True, default='')
    legenda_capa = models.CharField(max_length=240, blank=True, default='')
    creditos_capa = models.CharField(max_length=160, blank=True, default='')
    conteudo = models.TextField()
    palavras_chave = models.CharField(max_length=255, blank=True, default='')
    meta_description = models.CharField(max_length=160, blank=True, default='')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='publicada', db_index=True)
    destaque = models.BooleanField(default=False, db_index=True)
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='noticias')
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    objects = NoticiaQuerySet.as_manager()

    class Meta:
        ordering = ['-data', '-criado_em']

    def _gerar_slug_unico(self):
        base = slugify(self.titulo) or 'noticia'
        base = base[:200]
        candidato = base
        idx = 2
        while Noticia.objects.filter(slug=candidato).exclude(pk=self.pk).exists():
            candidato = f'{base[:192]}-{idx}'
            idx += 1
        return candidato

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._gerar_slug_unico()
        if self.categoria_obj_id and self.categoria_obj:
            self.categoria = self.categoria_obj.slug
        with transaction.atomic():
            if self.destaque:
                Noticia.objects.filter(destaque=True).exclude(pk=self.pk).update(destaque=False)
            super().save(*args, **kwargs)

    def get_absolute_url(self):
        if self.slug:
            return reverse('noticia_detalhe_slug', kwargs={'slug': self.slug})
        return reverse('noticia_detalhe', kwargs={'pk': self.pk})

    @property
    def nome_categoria(self):
        if self.categoria_obj_id and self.categoria_obj:
            return self.categoria_obj.nome
        return dict(self.CATEGORIAS).get(self.categoria, self.categoria or 'Geral')

    @property
    def slug_categoria(self):
        if self.categoria_obj_id and self.categoria_obj:
            return self.categoria_obj.slug
        return self.categoria or 'geral'

    @property
    def esta_publicada_publicamente(self):
        if self.status == 'publicada':
            return True
        if self.status == 'agendada' and self.data and self.data <= timezone.localdate():
            return True
        return False

    @property
    def nome_autor(self):
        if not self.autor:
            return 'Equipe AHD'
        nome = self.autor.get_full_name().strip()
        return nome or self.autor.username

    @property
    def resumo_exibicao(self):
        if self.resumo and self.resumo.strip():
            return self.resumo.strip()
        if self.subtitulo and self.subtitulo.strip():
            return self.subtitulo.strip()
        plano = texto_plano(self.conteudo)
        if len(plano) <= 185:
            return plano
        corte = plano[:185].rsplit(' ', 1)[0]
        return f'{corte}…'

    @property
    def meta_description_exibicao(self):
        if self.meta_description and self.meta_description.strip():
            return self.meta_description.strip()
        return self.resumo_exibicao[:160]

    @property
    def tempo_leitura(self):
        palavras = len(texto_plano(self.conteudo).split())
        return max(1, math.ceil(palavras / 200))

    @property
    def lista_palavras_chave(self):
        if not self.palavras_chave:
            return []
        return [p.strip() for p in self.palavras_chave.split(',') if p.strip()]

    @property
    def foi_atualizada(self):
        if not self.criado_em or not self.atualizado_em:
            return False
        return (self.atualizado_em - self.criado_em).total_seconds() >= 3600

    def __str__(self):
        return self.titulo


class NoticiaImagem(models.Model):
    noticia = models.ForeignKey(Noticia, on_delete=models.CASCADE, related_name='galeria')
    imagem = models.ImageField(upload_to='noticias/galeria/')
    alt = models.CharField(max_length=200, blank=True, default='')
    legenda = models.CharField(max_length=240, blank=True, default='')
    creditos = models.CharField(max_length=160, blank=True, default='')
    ordem = models.PositiveSmallIntegerField(default=0)
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['ordem', 'id']

    def __str__(self):
        return f'Foto da notícia {self.noticia_id}'


class Relato(models.Model):
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='relatos')
    conteudo = models.TextField()
    criado_em = models.DateTimeField(auto_now_add=True)
    lido = models.BooleanField(default=False)

    def __str__(self):
        return f"Relato de {self.autor} em {self.criado_em.strftime('%d/%m/%Y')}"


class AtividadeAluna(models.Model):
    TIPOS = (
        ('curso', 'Curso / Oficina'),
        ('evento', 'Evento'),
        ('premiacao', 'Olimpíada / Prêmio'),
        ('pesquisa', 'Pesquisa'),
        ('outro', 'Outra atividade'),
    )
    aluna = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='atividades')
    titulo = models.CharField(max_length=160)
    tipo = models.CharField(max_length=30, choices=TIPOS, default='curso')
    data = models.DateField()
    descricao = models.TextField(blank=True)
    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='atividades_registradas',
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-data', '-criado_em']

    def __str__(self):
        return f"{self.titulo} ({self.aluna})"
