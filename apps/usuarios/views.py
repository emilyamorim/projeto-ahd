import logging

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model, logout
from django.db import transaction
from django.utils import timezone
from django.contrib.auth.views import LoginView
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse
from .models import AlunaPerfil, Eixo

logger = logging.getLogger(__name__)
Usuario = get_user_model()


# Nomes oficiais dos eixos temáticos do projeto (usados no cadastro e nas exibições)
EIXOS_OFICIAIS = {
    '01': ('Letramento Digital', 'Eixo 01'),
    '02': ('Robótica Educacional', 'Eixo 02'),
    '03': ('Olimpíadas do Conhecimento', 'Eixo 03'),
    '04': ('Eventos para Formação Integral', 'Eixo 04'),
    '05': ('Pesquisa Científica', 'Eixo 05'),
    '06': ('Acompanhamento das Egressas', 'Eixo 06'),
    '07': ('Divulgação das Atividades', 'Eixo 07'),
}


# Equipe exibida na aba "Nosso time" da página Sobre (ordem de exibição).
# Se existir uma conta com o mesmo e-mail, a foto e o link do perfil vêm do banco.
EQUIPE_PROJETO = [
    ("Tatiana Amaral Sorrentino", "Coordenadora do projeto", "tatiana.sorrentino@ifrn.edu.br"),
    ("Helber Wagner da Silva", "Professor coordenador", "helber.silva@ifrn.edu.br"),
    ("Eberton Marinho", "Professor coordenador", "eberton.marinho@ifrn.edu.br"),
    ("Creusa Ribeiro", "Professora coordenadora", "creusa.ribeiro@ifrn.edu.br"),
    ("Ana Barros", "Professora colaboradora", "ana.barros@ifrn.edu.br"),
    ("Bruno Vitorino", "Professor colaborador", "bruno.vitorino@ifrn.edu.br"),
]


def sobre_view(request):
    emails = [email for _, _, email in EQUIPE_PROJETO]
    contas = {
        u.email.lower(): u
        for u in Usuario.objects.filter(email__in=emails, tipo__in=['professor', 'admin'])
    }
    equipe = []
    for nome, cargo, email in EQUIPE_PROJETO:
        conta = contas.get(email.lower())
        equipe.append({
            'nome': (conta.get_full_name() if conta else '') or nome,
            'cargo': cargo,
            'email': email,
            'conta': conta,
            'iniciais': ''.join(p[0] for p in nome.split()[:2]).upper(),
        })
    return render(request, 'publico/sobre.html', {'equipe': equipe})


class CustomLoginView(LoginView):
    """Login que redireciona cada usuário para a sua área conforme o tipo."""
    template_name = "auth/login.html"
    redirect_authenticated_user = True

    def form_valid(self, form):
        user = form.get_user()
        if user.esta_aguardando_aprovacao():
            form.add_error(
                None,
                "Seu cadastro ainda está em análise pela coordenação. Aguarde a aprovação para acessar sua conta.",
            )
            return self.form_invalid(form)
        return super().form_valid(form)

    def get_success_url(self):
        # Respeita o ?next= quando a pessoa tentou acessar uma página protegida
        next_url = self.get_redirect_url()
        if next_url:
            return next_url
        user = self.request.user
        tipo = getattr(user, "tipo", None)
        # Superusuário primeiro: o campo tipo tem 'aluna' como padrão
        if user.is_superuser or tipo in ("professor", "admin"):
            return reverse("painel")
        if tipo == "aluna":
            return reverse("meu_perfil")
        return reverse("home")

def cadastro_view(request):
    if request.user.is_authenticated:
        return redirect('home')
        
    if request.method == 'POST':
        # Captura os dados do Wizard (nomes usados no HTML)
        nome_completo = request.POST.get('nome', '').strip()
        data_nascimento = request.POST.get('data_nascimento')
        cidade = request.POST.get('cidade')
        escola = request.POST.get('escola')
        tipo_participacao = request.POST.get('tipo_participacao') # 'bolsista' ou 'cursista'
        eixos_selecionados = request.POST.getlist('eixos') # Lista com IDs selecionados ('01', '02', etc.)
        
        email = request.POST.get('email', '').strip()
        confirm_email = request.POST.get('confirm_email', '').strip()
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        # Validações Básicas
        if email != confirm_email:
            messages.error(request, 'Os e-mails não conferem.')
            return render(request, 'auth/cadastro.html')
            
        if password != confirm_password:
            messages.error(request, 'As senhas não conferem.')
            return render(request, 'auth/cadastro.html')

        if Usuario.objects.filter(email=email).exists() or Usuario.objects.filter(username=email).exists():
            messages.error(request, 'Já existe um cadastro com este e-mail.')
            return render(request, 'auth/cadastro.html')

        # Divide o nome completo em first_name e last_name
        partes_nome = nome_completo.split(' ', 1)
        first_name = partes_nome[0]
        last_name = partes_nome[1] if len(partes_nome) > 1 else ''

        try:
            with transaction.atomic():
                # 1. Cria o Usuário base
                user = Usuario.objects.create_user(
                    username=email, # O login será o e-mail
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    tipo='aluna'
                )

                # 2. Cria o perfil conectado ao usuário
                perfil = AlunaPerfil.objects.create(
                    usuario=user,
                    data_nascimento=data_nascimento or None,
                    cidade=cidade,
                    escola=escola,
                    tipo_participacao=tipo_participacao or 'cursista',
                    ano_ingresso=timezone.now().year,
                    is_aprovada=False
                )

                # 3. Associa os eixos usando os nomes oficiais do projeto
                for eixo_str_id in eixos_selecionados:
                    nome_eixo, desc_eixo = EIXOS_OFICIAIS.get(
                        eixo_str_id,
                        (f"Eixo {eixo_str_id}", "Eixo temático do projeto"),
                    )
                    eixo_obj, _ = Eixo.objects.get_or_create(
                        nome=nome_eixo,
                        defaults={'descricao': desc_eixo},
                    )
                    perfil.eixos.add(eixo_obj)

            messages.success(request, f'Cadastro realizado com sucesso, {first_name}! Sua conta ficará em análise pela coordenação.')
            return redirect('login')

        except Exception as e:
            messages.error(request, f'Erro ao realizar o cadastro: {str(e)}')
            return render(request, 'auth/cadastro.html')

    # GET request
    return render(request, 'auth/cadastro.html')

def perfil_aluna_view(request, pk):
    aluna = get_object_or_404(Usuario, pk=pk, tipo='aluna')
    try:
        perfil = aluna.perfil_aluna
    except AlunaPerfil.DoesNotExist:
        perfil = None
        
    context = {
        'aluna': aluna,
        'perfil': perfil,
    }
    return render(request, 'publico/perfil_aluna.html', context)


@login_required
def aprovar_cadastros_view(request):
    if request.user.tipo == 'aluna':
        messages.error(request, 'Acesso restrito à coordenação.')
        return redirect('home')

    if request.method == 'POST':
        acao = request.POST.get('acao')
        perfil_id = request.POST.get('perfil_id')
        
        if acao and perfil_id:
            perfil = get_object_or_404(AlunaPerfil, id=perfil_id)
            
            if acao == 'aprovar':
                perfil.is_aprovada = True
                perfil.save()
                if perfil.usuario.email:
                    login_url = request.build_absolute_uri(reverse('login'))
                    corpo = render_to_string('auth/email_cadastro_aprovado.txt', {
                        'nome': perfil.usuario.first_name or perfil.usuario.username,
                        'login_url': login_url,
                    })
                    try:
                        send_mail(
                            subject='Cadastro aprovado! Bem-vinda ao Ampliando Horizontes Digitais',
                            message=corpo,
                            from_email=None,
                            recipient_list=[perfil.usuario.email],
                            fail_silently=False,
                        )
                        messages.success(
                            request,
                            f'Cadastro de {perfil.usuario.first_name} aprovado com sucesso! E-mail de confirmação enviado.',
                        )
                    except Exception:
                        logger.error(
                            'Erro ao enviar e-mail de aprovação para %s',
                            perfil.usuario.email,
                            exc_info=True,
                        )
                        messages.success(request, f'Cadastro de {perfil.usuario.first_name} aprovado com sucesso!')
                        messages.warning(request, 'Não foi possível enviar o e-mail de aviso automático.')
                else:
                    messages.success(request, f'Cadastro de {perfil.usuario.first_name} aprovado com sucesso!')
            elif acao == 'recusar':
                user = perfil.usuario
                user.delete()
                messages.success(request, 'Cadastro recusado e excluído do sistema.')
                
        return redirect('aprovar_cadastros')

    pendentes = AlunaPerfil.objects.filter(is_aprovada=False).order_by('-usuario__date_joined')
    
    return render(request, 'painel/aprovar_cadastros.html', {'pendentes': pendentes})


@login_required
def dashboard_view(request):
    if request.user.tipo not in ['professor', 'admin']:
        messages.error(request, 'Acesso restrito à coordenação.')
        return redirect('home')
        
    total_bolsistas = AlunaPerfil.objects.filter(is_aprovada=True, tipo_participacao='bolsista').count()
    total_cursistas = AlunaPerfil.objects.filter(is_aprovada=True, tipo_participacao='cursista').count()
    total_pendentes = AlunaPerfil.objects.filter(is_aprovada=False).count()
    total_relatos = 0 # Placeholder for future implementation
    
    pendentes_recentes = AlunaPerfil.objects.filter(is_aprovada=False).order_by('-usuario__date_joined')[:3]
    alunas_recentes = AlunaPerfil.objects.filter(is_aprovada=True).order_by('-usuario__date_joined')[:3]
    
    context = {
        'total_bolsistas': total_bolsistas,
        'total_cursistas': total_cursistas,
        'total_pendentes': total_pendentes,
        'total_relatos': total_relatos,
        'pendentes_recentes': pendentes_recentes,
        'alunas_recentes': alunas_recentes,
    }
    
    return render(request, 'painel/dashboard.html', context)

@login_required
def gerenciar_alunas_view(request):
    if request.user.tipo not in ['professor', 'admin']:
        messages.error(request, 'Acesso restrito à coordenação.')
        return redirect('home')
        
    alunas = AlunaPerfil.objects.filter(is_aprovada=True).order_by('usuario__first_name')
    return render(request, 'painel/gerenciar_alunas.html', {'alunas': alunas})

@login_required
def gerenciar_usuarios_view(request):
    if not (request.user.is_superuser or request.user.tipo == 'admin'):
        messages.error(request, 'Acesso restrito aos administradores.')
        return redirect('home')

    if request.method == 'POST':
        acao = request.POST.get('acao', '').strip()

        if acao == 'criar':
            nome = request.POST.get('nome', '').strip()
            email = request.POST.get('email', '').strip().lower()
            tipo = request.POST.get('tipo', 'professor').strip()
            cargo = request.POST.get('cargo', '').strip()
            senha = request.POST.get('senha', '')

            if tipo not in ('professor', 'admin'):
                tipo = 'professor'

            if not nome or not email or not senha:
                messages.error(request, 'Preencha nome, e-mail e senha para criar o usuário.')
                return redirect('gerenciar_usuarios')
            if len(senha) < 6:
                messages.error(request, 'A senha deve ter pelo menos 6 caracteres.')
                return redirect('gerenciar_usuarios')
            if Usuario.objects.filter(email__iexact=email).exists() or Usuario.objects.filter(username__iexact=email).exists():
                messages.error(request, 'Já existe uma conta cadastrada com este e-mail.')
                return redirect('gerenciar_usuarios')

            partes = nome.split(' ', 1)
            novo_usuario = Usuario.objects.create_user(
                username=email,
                email=email,
                password=senha,
                first_name=partes[0],
                last_name=partes[1] if len(partes) > 1 else '',
                tipo=tipo,
                cargo=cargo or ('Coordenação' if tipo == 'admin' else 'Professor(a)'),
                is_staff=(tipo == 'admin'),
                is_active=True,
            )
            login_url = request.build_absolute_uri(reverse('login'))
            redefinir_url = request.build_absolute_uri(reverse('redefinir_senha'))
            corpo = render_to_string('auth/email_boas_vindas_usuario.txt', {
                'nome': novo_usuario.first_name or nome,
                'perfil': novo_usuario.get_tipo_display(),
                'email': email,
                'login_url': login_url,
                'redefinir_url': redefinir_url,
            })
            try:
                send_mail(
                    subject='Seu acesso ao Ampliando Horizontes Digitais foi criado!',
                    message=corpo,
                    from_email=None,
                    recipient_list=[email],
                    fail_silently=False,
                )
                messages.success(request, f'Usuário "{nome}" criado e e-mail de boas-vindas enviado para {email}!')
            except Exception:
                logger.error('Erro ao enviar e-mail de boas-vindas para %s', email, exc_info=True)
                messages.success(request, f'Usuário "{nome}" criado com sucesso!')
                messages.warning(request, 'Não foi possível enviar o e-mail automático de boas-vindas.')
            return redirect('gerenciar_usuarios')

        if acao == 'editar':
            uid = request.POST.get('usuario_id', '').strip()
            alvo = Usuario.objects.filter(id=uid, tipo__in=['professor', 'admin']).first()
            if not alvo:
                return redirect('gerenciar_usuarios')

            nome = request.POST.get('nome', '').strip()
            email = request.POST.get('email', '').strip().lower()
            tipo = request.POST.get('tipo', alvo.tipo).strip()
            cargo = request.POST.get('cargo', '').strip()
            nova_senha = request.POST.get('senha', '')

            if tipo not in ('professor', 'admin'):
                tipo = alvo.tipo
            if not nome or not email:
                messages.error(request, 'Nome e e-mail são obrigatórios.')
                return redirect('gerenciar_usuarios')
            if Usuario.objects.filter(email__iexact=email).exclude(id=alvo.id).exists():
                messages.error(request, 'Outro usuário já utiliza este e-mail.')
                return redirect('gerenciar_usuarios')
            if nova_senha and len(nova_senha) < 6:
                messages.error(request, 'A nova senha deve ter pelo menos 6 caracteres.')
                return redirect('gerenciar_usuarios')

            partes = nome.split(' ', 1)
            alvo.first_name = partes[0]
            alvo.last_name = partes[1] if len(partes) > 1 else ''
            alvo.email = email
            alvo.cargo = cargo or alvo.cargo
            if alvo.id != request.user.id:
                alvo.tipo = tipo
                alvo.is_staff = (tipo == 'admin')
            if nova_senha:
                alvo.set_password(nova_senha)
            alvo.save()
            messages.success(request, f'Usuário "{nome}" atualizado com sucesso!')
            return redirect('gerenciar_usuarios')

        if acao == 'excluir':
            uid = request.POST.get('usuario_id', '').strip()
            alvo = Usuario.objects.filter(id=uid, tipo__in=['professor', 'admin']).first()
            if not alvo:
                return redirect('gerenciar_usuarios')
            if alvo.id == request.user.id:
                messages.error(request, 'Você não pode excluir a sua própria conta.')
                return redirect('gerenciar_usuarios')
            nome_alvo = alvo.get_full_name() or alvo.email
            alvo.delete()
            messages.success(request, f'Usuário "{nome_alvo}" excluído.')
            return redirect('gerenciar_usuarios')

    usuarios = Usuario.objects.filter(tipo__in=['professor', 'admin']).order_by('first_name', 'last_name')
    return render(request, 'painel/gerenciar_usuarios.html', {'usuarios': usuarios})

def _atualizar_foto_usuario(request, user):
    foto = request.FILES.get('foto_perfil')
    if foto:
        if not foto.content_type.startswith('image/'):
            messages.error(request, 'Envie um arquivo de imagem (JPG, PNG ou WEBP).')
            return False
        if foto.size > 5 * 1024 * 1024:
            messages.error(request, 'A foto deve ter no máximo 5 MB.')
            return False
        if user.foto_perfil:
            try:
                user.foto_perfil.delete(save=False)
            except Exception:
                logger.warning("Não foi possível remover a foto anterior do storage.", exc_info=True)
        user.foto_perfil = foto
    elif request.POST.get('remover_foto') == '1' and user.foto_perfil:
        try:
            user.foto_perfil.delete(save=False)
        except Exception:
            logger.warning("Não foi possível remover a foto anterior do storage.", exc_info=True)
        user.foto_perfil = None
    return True


@login_required
def meu_perfil_aluna_view(request):
    if request.user.tipo != 'aluna':
        messages.error(request, 'Página restrita para alunas.')
        return redirect('home')
    if request.user.esta_aguardando_aprovacao():
        logout(request)
        messages.warning(request, 'Seu cadastro ainda está em análise pela coordenação. Aguarde a aprovação para acessar sua conta.')
        return redirect('login')

    user = request.user
    perfil, _ = AlunaPerfil.objects.get_or_create(usuario=user)

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        if not first_name:
            messages.error(request, 'O nome não pode ficar vazio.')
            return redirect('meu_perfil')

        user.first_name = first_name
        user.last_name = request.POST.get('last_name', '').strip()
        cidade = request.POST.get('cidade', '').strip()
        user.cidade = cidade
        perfil.cidade = cidade
        perfil.escola = request.POST.get('escola', '').strip()

        data_nasc = request.POST.get('data_nascimento', '').strip()
        perfil.data_nascimento = data_nasc if data_nasc else None

        user.bio = request.POST.get('bio', '').strip()
        user.link_github = request.POST.get('link_github', '').strip()
        user.link_lattes = request.POST.get('link_lattes', '').strip()
        user.link_instagram = request.POST.get('link_instagram', '').strip()

        if not _atualizar_foto_usuario(request, user):
            return redirect('meu_perfil')

        user.save()
        perfil.save()
        messages.success(request, 'Seu perfil foi atualizado com sucesso!')
        return redirect('meu_perfil')

    context = {
        'user': user,
        'perfil': perfil,
    }
    return render(request, 'aluna/meu_perfil.html', context)


def perfil_aluna_view(request, pk):
    aluna = get_object_or_404(Usuario, pk=pk, tipo='aluna')
    try:
        perfil = aluna.perfil_aluna
    except AlunaPerfil.DoesNotExist:
        perfil = None

    relatos = aluna.relatos.all().order_by('-criado_em')
    fotos_aprovadas = aluna.fotos.filter(aprovada=True).order_by('-enviado_em')
    outras_alunas = (
        Usuario.objects
        .filter(tipo='aluna', perfil_aluna__is_aprovada=True)
        .exclude(pk=pk)
        .select_related('perfil_aluna')[:3]
    )

    context = {
        'aluna': aluna,
        'perfil': perfil,
        'relatos': relatos,
        'fotos_aprovadas': fotos_aprovadas,
        'outras_alunas': outras_alunas,
    }
    return render(request, 'publico/perfil_aluna.html', context)


def perfil_professor_view(request, pk):
    professor = get_object_or_404(Usuario, pk=pk, tipo__in=['professor', 'admin'])
    outros_professores = Usuario.objects.filter(tipo__in=['professor', 'admin']).exclude(pk=pk)[:3]
    return render(request, 'publico/perfil_professor.html', {
        'professor': professor,
        'outros_professores': outros_professores,
    })


@login_required
def editar_perfil_professor_view(request):
    user = request.user
    if not (user.is_superuser or user.tipo in ['professor', 'admin']):
        messages.error(request, 'Acesso restrito à coordenação.')
        return redirect('home')

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        if not first_name:
            messages.error(request, 'O nome não pode ficar vazio.')
            return redirect('editar_perfil_professor')

        user.first_name = first_name
        user.last_name = request.POST.get('last_name', '').strip()
        user.cidade = request.POST.get('cidade', '').strip()
        user.cargo = request.POST.get('cargo', '').strip()
        user.instituicao = request.POST.get('instituicao', '').strip()
        user.bio = request.POST.get('bio', '').strip()
        user.link_lattes = request.POST.get('link_lattes', '').strip()
        user.link_github = request.POST.get('link_github', '').strip()
        user.link_instagram = request.POST.get('link_instagram', '').strip()

        if not _atualizar_foto_usuario(request, user):
            return redirect('editar_perfil_professor')

        user.save()
        messages.success(request, 'Perfil atualizado com sucesso!')
        return redirect('editar_perfil_professor')

    return render(request, 'painel/editar_perfil.html')




def historico_view(request):
    """Histórico público das alunas aprovadas (filtros por tipo, eixo e nome)."""
    from django.db.models import Prefetch, Q
    from apps.conteudo.models import Relato

    tipo = request.GET.get('tipo', 'bolsista')
    if tipo not in ('bolsista', 'cursista'):
        tipo = 'bolsista'
    eixo = request.GET.get('eixo', '')
    busca = request.GET.get('q', '').strip()

    qs = (
        AlunaPerfil.objects
        .filter(is_aprovada=True, tipo_participacao=tipo)
        .select_related('usuario')
        .prefetch_related(
            'eixos',
            Prefetch('usuario__relatos', queryset=Relato.objects.order_by('-criado_em')),
        )
        .order_by('usuario__first_name', 'usuario__last_name')
    )
    if eixo.isdigit():
        qs = qs.filter(eixos__id=int(eixo))
    if busca:
        qs = qs.filter(Q(usuario__first_name__icontains=busca) | Q(usuario__last_name__icontains=busca))

    return render(request, 'publico/historico.html', {
        'perfis': qs.distinct(),
        'eixos': Eixo.objects.order_by('descricao', 'id'),
        'tipo': tipo,
        'eixo': eixo,
        'busca': busca,
    })
