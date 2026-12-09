from django.db import models
from django.contrib.auth.models import AbstractUser

class Usuario(AbstractUser):
    TIPO_CHOICES = (
        ('aluna', 'Aluna/Bolsista'),
        ('professor', 'Professor/Orientador'),
        ('admin', 'Administrador'),
    )
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default='aluna')
    foto_perfil = models.ImageField(upload_to='avatares/', blank=True, null=True)
    cidade = models.CharField(max_length=100, blank=True)
    bio = models.TextField(blank=True, verbose_name="Biografia / Apresentação")
    cargo = models.CharField(max_length=100, blank=True, default="Professor(a)")
    instituicao = models.CharField(max_length=150, blank=True, default="IFRN - Campus Canguaretama")
    link_lattes = models.URLField(max_length=255, blank=True, verbose_name="Currículo Lattes")
    link_linkedin = models.URLField(max_length=255, blank=True, verbose_name="LinkedIn")
    link_github = models.URLField(max_length=255, blank=True, verbose_name="GitHub")
    link_instagram = models.URLField(max_length=255, blank=True, verbose_name="Instagram")

    def __str__(self):
        return f"{self.first_name} {self.last_name}".strip() or self.username

    def esta_aguardando_aprovacao(self):
        """Retorna True se a aluna ainda não foi aprovada pela coordenação."""
        if self.is_superuser or self.tipo != 'aluna':
            return False
        try:
            return not self.perfil_aluna.is_aprovada
        except AlunaPerfil.DoesNotExist:
            return True

    def eh_coordenacao(self):
        """Retorna True para superusuários, professores e administradores."""
        return self.is_superuser or self.tipo in ('professor', 'admin')

    def eh_equipe_divulgacao(self):
        """Retorna True se a aluna aprovada participa do eixo Divulgação das Atividades (Eixo 07)."""
        if self.tipo != 'aluna':
            return False
        try:
            perfil = self.perfil_aluna
        except AlunaPerfil.DoesNotExist:
            return False
        if not perfil.is_aprovada:
            return False
        return perfil.eixos.filter(
            models.Q(nome__icontains='divulga') | models.Q(descricao__icontains='07')
        ).exists()

    def pode_gerenciar_divulgacao(self):
        """Permissão para publicar notícias e gerenciar fotos/álbuns (coordenação + eixo Divulgação)."""
        return self.eh_coordenacao() or self.eh_equipe_divulgacao()

    def progresso_perfil(self):
        """Retorna percentual de preenchimento do perfil da aluna e próximo passo sugerido."""
        itens = [
            (bool(self.foto_perfil), 'Adicionar foto de perfil', 'meu_perfil'),
            (bool((self.bio or '').strip()), 'Escrever sua apresentação', 'meu_perfil'),
            (self.atividades.exists(), 'Registrar um curso ou atividade', 'minhas_atividades'),
            (self.relatos.exists(), 'Publicar seu primeiro relato', 'meus_relatos'),
        ]
        feitos = sum(1 for ok, _, _ in itens if ok)
        percentual = int((feitos / len(itens)) * 100)
        proximo = next(((rotulo, rota) for ok, rotulo, rota in itens if not ok), None)
        return {
            'percentual': percentual,
            'feitos': feitos,
            'total': len(itens),
            'proximo_rotulo': proximo[0] if proximo else '',
            'proximo_rota': proximo[1] if proximo else '',
        }


class Eixo(models.Model):
    nome = models.CharField(max_length=100)
    descricao = models.TextField(blank=True)

    def __str__(self):
        return self.nome


class AlunaPerfil(models.Model):
    usuario = models.OneToOneField(Usuario, on_delete=models.CASCADE, related_name='perfil_aluna')
    data_nascimento = models.DateField(null=True, blank=True)
    cidade = models.CharField(max_length=100, blank=True)
    escola = models.CharField(max_length=150, blank=True)
    TIPO_PARTICIPACAO_CHOICES = (
        ('bolsista', 'Bolsista'),
        ('cursista', 'Cursista'),
    )
    tipo_participacao = models.CharField(max_length=20, choices=TIPO_PARTICIPACAO_CHOICES, default='cursista')
    ano_ingresso = models.IntegerField(null=True, blank=True)
    eixos = models.ManyToManyField(Eixo, blank=True)
    is_aprovada = models.BooleanField(default=False)
    aceite_lgpd_em = models.DateTimeField(null=True, blank=True, verbose_name="Aceite LGPD em")
    aceite_responsavel_em = models.DateTimeField(null=True, blank=True, verbose_name="Aceite do responsável em")

    def __str__(self):
        return f"Perfil: {self.usuario.username}"


class SolicitacaoExclusaoConta(models.Model):
    STATUS_CHOICES = (
        ('pendente', 'Pendente'),
        ('recusada', 'Recusada'),
    )
    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name='solicitacoes_exclusao',
    )
    justificativa = models.TextField(verbose_name="Justificativa")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pendente')
    motivo_recusa = models.TextField(blank=True, default='', verbose_name="Motivo da recusa")
    criado_em = models.DateTimeField(auto_now_add=True)
    analisado_em = models.DateTimeField(null=True, blank=True)
    analisado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='exclusoes_analisadas',
    )

    class Meta:
        ordering = ['-criado_em']
        verbose_name = "Solicitação de exclusão de conta"
        verbose_name_plural = "Solicitações de exclusão de conta"

    def __str__(self):
        return f"Exclusão ({self.get_status_display()}): {self.usuario.username}"
