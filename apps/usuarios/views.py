import logging

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model, logout
from django.core.cache import cache
from django.db import transaction
from django.db.models import Case, Count, IntegerField, Q, When
from django.utils import timezone
from django.contrib.auth.views import LoginView, PasswordResetConfirmView, PasswordResetView
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.http import require_POST
from config.audit import registrar_auditoria
from config.media_utils import otimizar_imagem_upload, validar_imagem_real
from config.ratelimit import excedeu_limite
from .forms import NovaSenhaDiferenteForm
from .models import AlunaPerfil, Eixo, SolicitacaoExclusaoConta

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

# Resumo curto de cada eixo (Home e cadastro): (id, nome, frase, ícone)
EIXOS_INFO = [
    ('01', 'Letramento Digital', 'Use computador e internet com segurança e criatividade.', 'ti-device-laptop'),
    ('02', 'Robótica Educacional', 'Monte e programe robôs de verdade.', 'ti-robot'),
    ('03', 'Olimpíadas do Conhecimento', 'Prepare-se para olimpíadas de matemática, ciências e robótica.', 'ti-medal'),
    ('04', 'Eventos para Formação Integral', 'Palestras, visitas e encontros com mulheres inspiradoras.', 'ti-users'),
    ('05', 'Pesquisa Científica', 'Faça sua primeira pesquisa com orientação de professores.', 'ti-microscope'),
    ('06', 'Acompanhamento das Egressas', 'Continue conectada ao projeto depois de concluir.', 'ti-school'),
    ('07', 'Divulgação das Atividades', 'Produza fotos, notícias e posts sobre o projeto.', 'ti-speakerphone'),
]

# Descrições institucionais completas dos 7 eixos para a página Sobre
EIXOS_SOBRE_DETALHES = {
    '01': {
        'descricao': (
            'Capacitação das alunas no uso consciente, seguro e criativo das tecnologias digitais '
            '— computadores, internet, aplicativos e ferramentas essenciais para os estudos, o cotidiano e o mundo do trabalho.'
        ),
        'foco': 'Autonomia digital e ferramentas práticas',
    },
    '02': {
        'descricao': (
            'Introdução prática à montagem, eletrônica básica e programação de robôs, despertando o raciocínio lógico, '
            'a resolução de problemas e o interesse pelas engenharias e pela computação.'
        ),
        'foco': 'Lógica, montagem e programação',
    },
    '03': {
        'descricao': (
            'Estudo orientado e preparação para olimpíadas científicas — como OBR (Olimpíada Brasileira de Robótica), '
            'OBMEP (Matemática) e outras competições que ampliam o horizonte acadêmico das estudantes.'
        ),
        'foco': 'OBR, OBMEP e desafios científicos',
    },
    '04': {
        'descricao': (
            'Realização de palestras, rodas de conversa, visitas técnicas e encontros formativos com mulheres da ciência '
            'e tecnologia, fortalecendo a cidadania, o protagonismo e a autoconfiança.'
        ),
        'foco': 'Cidadania, encontros e protagonismo',
    },
    '05': {
        'descricao': (
            'Iniciação científica orientada por docentes, envolvendo o desenvolvimento de projetos de pesquisa, '
            'participação em eventos acadêmicos como a SECITEX e incentivo à produção científica.'
        ),
        'foco': 'Iniciação científica e eventos acadêmicos',
    },
    '06': {
        'descricao': (
            'Continuidade do vínculo com as participantes após o encerramento do ciclo de atividades, oferecendo orientação '
            'para a permanência escolar, o ingresso no ensino técnico ou superior e novas oportunidades.'
        ),
        'foco': 'Permanência e continuidade da trajetória',
    },
    '07': {
        'descricao': (
            'Registro e comunicação das ações do projeto no site institucional, nas redes sociais e em eventos — com '
            'produção de notícias, fotografias, vídeos e materiais de divulgação científica.'
        ),
        'foco': 'Comunicação, memória e divulgação',
    },
}

# Lista institucional de bolsistas 2026 organizada por eixo (sem duplicidades)
BOLSISTAS_2026_POR_EIXO = [
    {
        'codigo': '01',
        'titulo': 'Letramento Digital',
        'icone': 'ti-device-laptop',
        'tom': 'magenta',
        'nomes': [
            'Ana Carolina da Silva Bezerril',
            'Ana Letícia Cirilo de Lima',
            'Carolina Oliveira Nogueira',
            'Dayana Vitória Freire da Silva',
            'Ester Eloiza Da Silva',
            'Ingrid Samara Torres Dias',
            'Jamilly Costa Silva',
            'Leticce Marianne Maximino',
            'Lilianny da Silva Fernandes',
            'Manuele Silva de Oliveira',
            'Maria Eduarda Cavalcante',
            'Maria Eloiza de Lima Nascimento',
            'Maria Gabrielle da Rocha Freire',
            'Maria Luiza Nascimento Galdino',
            'Maria Luiza Pessoa Freire',
            'Maria Rita Azevedo de Carvalho',
            'Mariana Cristina Nascimento',
            'Samira Oliveira da Cruz',
            'Sônia Maria Martins de Lima',
            'Sthefanny Karoline Bezerra',
            'Welyda Evelly Soares da Silva',
        ],
    },
    {
        'codigo': '02',
        'titulo': 'Robótica Educacional',
        'icone': 'ti-robot',
        'tom': 'azul',
        'nomes': [
            'Adi Hillary Soares de Oliveira',
            'Adriely Da Silva Martins',
            'Ághatta Sophya Soares da Silva',
            'Aíla Ludmila Gonçalves Silva',
            'Alice Jacielly Silva da Costa',
            'Ana Clara da Silva Pimentel',
            'Anna Clara Dias Da Cunha',
            'Cassiane do Nascimento Silva',
            'Emanuela Guedes de Macedo',
            'Evelly Isabelle Bernardo',
            'Evellyn Da Silva Santos',
            'Priscila Bianca Soares',
        ],
    },
    {
        'codigo': '03',
        'titulo': 'Olimpíadas do Conhecimento',
        'icone': 'ti-medal',
        'tom': 'magenta',
        'nomes': [
            'Laura Vitória Silva de Medeiros',
            'Maria Clara Dias de Souza',
        ],
    },
    {
        'codigo': '04',
        'titulo': 'Eventos para Formação Integral',
        'icone': 'ti-users',
        'tom': 'azul',
        'nomes': [
            'Emilly Thayna da Silva Galdino',
            'Fabiana dos Santos Bezerra',
            'Fernanda Clara Paulino da Silva',
        ],
    },
    {
        'codigo': '06',
        'titulo': 'Acompanhamento das Egressas',
        'icone': 'ti-school',
        'tom': 'magenta',
        'nomes': [
            'Emily Amorim do Nascimento',
            'Giseliane da Silva Lima',
            'Iasmim Dias de Oliveira Galdino',
        ],
    },
    {
        'codigo': '07',
        'titulo': 'Divulgação das Atividades',
        'icone': 'ti-speakerphone',
        'tom': 'azul',
        'nomes': [
            'Alicia Sophia Pegado de Lima',
            'Gabrielly da Silva Nascimento',
            'Kemili Soares de Oliveira',
        ],
    },
]

ANO_INICIO_PROJETO = 2025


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


CARROSSEL_PADRAO = [
    ('img/carrossel_1.webp', 'Certificações do Projeto'),
    ('img/carrossel_2.webp', 'Robótica Educacional'),
    ('img/carrossel_3.webp', 'Letramento Digital'),
    ('img/carrossel_4.webp', 'Eventos do Projeto'),
]


def _selecionar_fotos_carrossel(limite=4):
    """Seleciona até `limite` fotos aprovadas priorizando fotos horizontais de álbuns distintos."""
    from django.conf import settings as django_settings
    from apps.galeria.models import Foto

    candidatas = list(
        Foto.objects.filter(aprovada=True)
        .exclude(imagem='')
        .select_related('album')
        .order_by('-enviado_em')[:120]
    )

    storage_remoto = getattr(django_settings, 'USA_ARMAZENAMENTO_EXTERNO', False)
    horizontais = []
    outras = []
    for f in candidatas:
        w, h = f.largura, f.altura
        # Em armazenamento externo (S3/Supabase/R2), nunca baixar a imagem pela rede na requisição
        if (not w or not h) and not storage_remoto:
            try:
                w, h = f.imagem.width, f.imagem.height
            except Exception:
                w, h = None, None

        if w and h and (w / h) >= 1.15:
            horizontais.append(f)
        else:
            outras.append(f)

    # Prioriza variedade entre álbuns diferentes, mantendo apenas horizontais quando houver suficientes
    escolhidas = []
    albuns_vistos = set()
    ids_vistos = set()

    for lista in (horizontais, outras):
        for f in lista:
            if len(escolhidas) >= limite:
                break
            if f.album_id and f.album_id not in albuns_vistos:
                escolhidas.append(f)
                albuns_vistos.add(f.album_id)
                ids_vistos.add(f.pk)
        for f in lista:
            if len(escolhidas) >= limite:
                break
            if f.pk not in ids_vistos:
                escolhidas.append(f)
                ids_vistos.add(f.pk)
        if len(escolhidas) >= limite:
            break

    return escolhidas


def _encontrar_eixo_db(codigo, nome_oficial, eixos_lista):
    """Encontra o Eixo correspondente no banco por nome normalizado ou código ('Eixo XX')."""
    from apps.conteudo.formatting import normalizar_busca

    alvo_nome = normalizar_busca(nome_oficial)
    alvo_cod = normalizar_busca(f'Eixo {codigo}')
    for e in eixos_lista:
        if normalizar_busca(e.nome) == alvo_nome:
            return e
    for e in eixos_lista:
        desc_norm = normalizar_busca(e.descricao or '')
        nome_norm = normalizar_busca(e.nome or '')
        if alvo_cod in desc_norm or alvo_cod in nome_norm or alvo_nome in nome_norm:
            return e
    return None


def _carregar_dados_home():
    """Agrega todos os dados públicos da Home com o mínimo de queries (cacheável)."""
    from apps.conteudo.models import Noticia, Relato
    from apps.galeria.models import Foto

    # 1. Contadores reais em queries enxutas
    from apps.conteudo.models import AtividadeAluna
    contagens = AlunaPerfil.objects.filter(is_aprovada=True, usuario__is_active=True).aggregate(
        bolsistas=Count('id', filter=Q(tipo_participacao='bolsista')),
        cursistas=Count('id', filter=Q(tipo_participacao='cursista')),
    )
    total_bolsistas = contagens['bolsistas'] or 0
    total_cursistas = contagens['cursistas'] or 0
    total_participantes = total_bolsistas + total_cursistas
    total_atividades = AtividadeAluna.objects.count()
    total_fotos_aprovadas = Foto.objects.filter(aprovada=True).exclude(imagem='').count()
    total_noticias_pub = Noticia.objects.publicadas().count()

    # 2. Relatos recentes apenas de alunas aprovadas e ativas (até 3 para grade equilibrada)
    relatos = list(
        Relato.objects
        .filter(autor__perfil_aluna__is_aprovada=True, autor__is_active=True)
        .exclude(conteudo='')
        .select_related('autor', 'autor__perfil_aluna')
        .prefetch_related('autor__perfil_aluna__eixos')
        .order_by('-criado_em')[:3]
    )
    relato_destaque = relatos[0] if relatos else None

    # 3. Bolsistas aprovadas e ativas (priorizando quem já tem foto real; limite de 6 na Home)
    bolsistas = list(
        AlunaPerfil.objects
        .filter(is_aprovada=True, usuario__is_active=True, tipo_participacao='bolsista')
        .select_related('usuario')
        .prefetch_related('eixos')
        .annotate(
            sem_foto=Case(
                When(Q(usuario__foto_perfil='') | Q(usuario__foto_perfil__isnull=True), then=1),
                default=0,
                output_field=IntegerField(),
            )
        )
        .order_by('sem_foto', 'usuario__first_name', 'usuario__last_name')[:6]
    )
    bolsistas_restantes = max(0, total_bolsistas - len(bolsistas))

    # 4. Últimas notícias publicadas (até 3, ordenadas pelas mais recentes)
    noticias = list(
        Noticia.objects.publicadas()
        .select_related('autor', 'categoria_obj')
        .order_by('-data', '-criado_em')[:3]
    )

    # 5. Galeria editorial + imagens reais horizontais para Hero e Apresentação Institucional
    fotos_reais = _selecionar_fotos_carrossel(limite=4)
    carrossel = [
        {
            'url': f.imagem.url,
            'legenda': f.album.nome if f.album else (f.nome_original or 'Registro do projeto'),
            'album': f.album.nome if f.album else '',
            'estatico': False,
        }
        for f in fotos_reais
    ]
    if len(carrossel) < 4:
        for caminho, legenda in CARROSSEL_PADRAO[: 4 - len(carrossel)]:
            carrossel.append({'url': caminho, 'legenda': legenda, 'album': '', 'estatico': True})

    hero_foto = carrossel[0] if carrossel else {'url': 'img/carrossel_1.webp', 'legenda': 'Certificações do Projeto', 'estatico': True}
    sobre_foto = carrossel[2] if len(carrossel) > 2 else {'url': 'img/carrossel_3.webp', 'legenda': 'Letramento Digital', 'estatico': True}

    # 6. Os 7 Eixos ligados aos IDs reais e contagem de participantes no banco
    eixos_lista = list(
        Eixo.objects.annotate(
            total_alunas=Count('alunaperfil', filter=Q(alunaperfil__is_aprovada=True, alunaperfil__usuario__is_active=True))
        )
    )
    eixos_cards = []
    for eid, enome, efrase, eicone in EIXOS_INFO:
        eixo_obj = _encontrar_eixo_db(eid, enome, eixos_lista)
        eixos_cards.append({
            'codigo': eid,
            'nome': enome,
            'frase': efrase,
            'icone': eicone,
            'id': eixo_obj.id if eixo_obj else None,
            'total_alunas': eixo_obj.total_alunas if eixo_obj else 0,
        })

    return {
        'relatos': relatos,
        'relato_destaque': relato_destaque,
        'bolsistas': bolsistas,
        'bolsistas_restantes': bolsistas_restantes,
        'noticias': noticias,
        'carrossel': carrossel,
        'hero_foto': hero_foto,
        'sobre_foto': sobre_foto,
        'total_bolsistas': total_bolsistas,
        'total_cursistas': total_cursistas,
        'total_participantes': total_participantes,
        'total_atividades': total_atividades,
        'total_fotos_aprovadas': total_fotos_aprovadas,
        'total_noticias_pub': total_noticias_pub,
        'anos_projeto': max(1, timezone.localdate().year - ANO_INICIO_PROJETO + 1),
        'ano_inicio': ANO_INICIO_PROJETO,
        'eixos_cards': eixos_cards,
    }


def home_view(request):
    """Página inicial com dados reais do banco, carrossel dinâmico e cache de 3 min."""
    dados = cache.get_or_set('home_dados_publicos', _carregar_dados_home, 180)
    return render(request, 'publico/home.html', dados)


def _encontrar_conta_equipe(nome, email, contas_ativas):
    """Vincula um integrante de EQUIPE_PROJETO à sua conta ativa por e-mail ou nome."""
    from django.utils.text import slugify as _slugify

    email_norm = (email or '').strip().lower()
    for u in contas_ativas:
        if (u.email or '').strip().lower() == email_norm:
            return u
    partes_alvo = [p for p in _slugify(nome or '').split('-') if p]
    if len(partes_alvo) >= 2:
        primeiro_alvo, ultimo_alvo = partes_alvo[0], partes_alvo[-1]
        for u in contas_ativas:
            partes_u = [p for p in _slugify(u.get_full_name() or '').split('-') if p]
            if len(partes_u) >= 2 and partes_u[0] == primeiro_alvo and partes_u[-1] == ultimo_alvo:
                return u
    return None


def sobre_view(request):
    """Página institucional Sobre o Projeto com 4 abas estruturadas e dados reais."""
    from django.utils.text import slugify as _slugify

    aba_param = (request.GET.get('aba') or 'projeto').strip().lower()
    if aba_param not in ('projeto', 'eixos', 'time', 'identidade'):
        aba_param = 'projeto'

    # 1. Equipe de coordenação e docentes colaboradores (vinculados às contas reais)
    contas_ativas = list(
        Usuario.objects.filter(tipo__in=['professor', 'admin'], is_active=True)
        .order_by('first_name', 'last_name')
    )

    def _eh_conta_generica_coordenacao(u):
        nome_slug = _slugify(u.get_full_name() or u.username or '')
        return nome_slug in ('coordenacao-ahd', 'coordenacao', 'admin', 'administrador')

    contas_usadas_ids = set()
    equipe = []
    for idx, (nome, cargo, email) in enumerate(EQUIPE_PROJETO):
        conta = _encontrar_conta_equipe(nome, email, contas_ativas)
        # Se a Coordenação Geral (Tatiana) ainda estiver com a conta admin/superuser genérica, vincula a ela
        if not conta and idx == 0:
            admins = [u for u in contas_ativas if (u.tipo == 'admin' or u.is_superuser)]
            admins.sort(key=lambda u: (not bool(u.foto_perfil), not u.is_superuser, u.pk))
            if admins:
                conta = admins[0]
        if conta:
            contas_usadas_ids.add(conta.pk)
        nome_conta = (conta.get_full_name().strip() if conta else '')
        if conta and _eh_conta_generica_coordenacao(conta):
            nome_exibicao = nome
        else:
            nome_exibicao = nome_conta or nome
        cargo_conta = (conta.cargo.strip() if (conta and conta.cargo) else '')
        if cargo_conta.lower() in ('professor(a)', 'professor', 'admin', 'administrador'):
            cargo_exibicao = cargo
        else:
            cargo_exibicao = cargo_conta or cargo
        slug_membro = _slugify(nome)
        equipe.append({
            'nome': nome_exibicao,
            'cargo': cargo_exibicao,
            'email': email,
            'conta': conta,
            'slug': slug_membro,
            'url_perfil': reverse('perfil_professor', args=[conta.pk]) if conta else reverse('perfil_equipe', args=[slug_membro]),
            'iniciais': ''.join(p[0] for p in nome_exibicao.split()[:2]).upper(),
            'destaque': idx == 0,
        })

    # Inclui eventuais outros docentes cadastrados no banco além da lista base
    # (oculta contas genéricas de sistema como "Coordenação AHD" para não duplicar a Coordenação Geral)
    for conta in contas_ativas:
        if conta.pk in contas_usadas_ids:
            continue
        if _eh_conta_generica_coordenacao(conta):
            continue
        nome_exibicao = conta.get_full_name().strip() or conta.username
        equipe.append({
            'nome': nome_exibicao,
            'cargo': (conta.cargo or '').strip() or (
                'Coordenação' if (conta.is_superuser or conta.tipo == 'admin') else 'Docente'
            ),
            'email': '',
            'conta': conta,
            'slug': '',
            'url_perfil': reverse('perfil_professor', args=[conta.pk]),
            'iniciais': ''.join(p[0] for p in nome_exibicao.split()[:2]).upper() or 'AD',
            'destaque': False,
        })

    # 2. Os 7 eixos temáticos com descrições completas e vínculo aos IDs reais do banco
    eixos_lista = list(
        Eixo.objects.annotate(
            total_alunas=Count('alunaperfil', filter=Q(alunaperfil__is_aprovada=True, alunaperfil__usuario__is_active=True))
        )
    )
    eixos_sobre = []
    for eid, enome, efrase, eicone in EIXOS_INFO:
        eixo_obj = _encontrar_eixo_db(eid, enome, eixos_lista)
        det = EIXOS_SOBRE_DETALHES.get(eid, {})
        eixos_sobre.append({
            'codigo': eid,
            'nome': enome,
            'frase': efrase,
            'descricao': det.get('descricao', efrase),
            'foco': det.get('foco', ''),
            'icone': eicone,
            'id': eixo_obj.id if eixo_obj else None,
            'total_alunas': eixo_obj.total_alunas if eixo_obj else 0,
        })

    # 3. Bolsistas 2026 vinculadas dinamicamente a perfis públicos aprovados (sem ID hardcoded)
    alunas_aprovadas_map = {}
    for perfil in AlunaPerfil.objects.filter(is_aprovada=True).select_related('usuario'):
        nome_completo = perfil.usuario.get_full_name().strip().lower()
        if nome_completo:
            alunas_aprovadas_map[nome_completo] = perfil.usuario.pk

    bolsistas_grupos = []
    total_bolsistas_lista = 0
    for grupo in BOLSISTAS_2026_POR_EIXO:
        itens = []
        for nome_bolsista in grupo['nomes']:
            pk_perfil = alunas_aprovadas_map.get(nome_bolsista.strip().lower())
            itens.append({
                'nome': nome_bolsista,
                'perfil_pk': pk_perfil,
            })
        total_bolsistas_lista += len(itens)
        bolsistas_grupos.append({
            'codigo': grupo['codigo'],
            'titulo': grupo['titulo'],
            'icone': grupo['icone'],
            'tom': grupo['tom'],
            'alunas': itens,
            'total': len(itens),
        })

    # 4. Carrossel de fotos principais (horizontais aprovadas + fallback institucional)
    fotos_reais = _selecionar_fotos_carrossel(limite=4)
    carrossel = [
        {
            'url': f.imagem.url,
            'legenda': f.album.nome if f.album else (f.nome_original or 'Registro do projeto'),
            'estatico': False,
        }
        for f in fotos_reais
    ]
    if len(carrossel) < 4:
        for caminho, legenda in CARROSSEL_PADRAO[: 4 - len(carrossel)]:
            carrossel.append({'url': caminho, 'legenda': legenda, 'estatico': True})

    contexto = {
        'aba_ativa': aba_param,
        'equipe': equipe,
        'coordenadora': equipe[0] if equipe else None,
        'equipe_demais': equipe[1:] if len(equipe) > 1 else [],
        'eixos_sobre': eixos_sobre,
        'bolsistas_grupos': bolsistas_grupos,
        'total_bolsistas_lista': total_bolsistas_lista,
        'ano_inicio': ANO_INICIO_PROJETO,
        'carrossel': carrossel,
    }
    return render(request, 'publico/sobre.html', contexto)


class CustomLoginView(LoginView):
    """Login que redireciona cada usuário para a sua área conforme o tipo."""
    template_name = "auth/login.html"
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        username_tentado = (request.POST.get("username") or "").strip().lower()
        if excedeu_limite(request, "login", limite=10, janela_segundos=900, identificador_extra=username_tentado or None):
            messages.error(request, "Muitas tentativas de login. Aguarde alguns minutos e tente novamente.")
            return redirect("login")
        return super().post(request, *args, **kwargs)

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


class CustomPasswordResetView(PasswordResetView):
    """Redefinição de senha com rate limit e suporte a reenvio/correção sem expor contas."""

    def get_initial(self):
        initial = super().get_initial()
        if self.request.GET.get("editar") == "1":
            email_sessao = self.request.session.get("reset_email_solicitado", "")
            if email_sessao:
                initial["email"] = email_sessao
        return initial

    def post(self, request, *args, **kwargs):
        email_tentado = (request.POST.get("email") or request.session.get("reset_email_solicitado") or "").strip().lower()
        if excedeu_limite(request, "reset", limite=5, janela_segundos=900, identificador_extra=email_tentado or None):
            messages.error(request, "Muitas solicitações de recuperação em sequência. Aguarde alguns minutos e tente novamente.")
            return redirect("redefinir_senha")
        # Permite reenvio direto a partir da tela de confirmação usando o e-mail da sessão
        if request.POST.get("reenviar") == "1" and not request.POST.get("email"):
            email_sessao = request.session.get("reset_email_solicitado", "")
            if email_sessao:
                dados_post = request.POST.copy()
                dados_post["email"] = email_sessao
                request.POST = dados_post
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        email = (form.cleaned_data.get("email") or "").strip().lower()
        if email:
            self.request.session["reset_email_solicitado"] = email
        return super().form_valid(form)


def redefinir_senha_enviado_view(request):
    """Tela de confirmação genérica (nunca revela se o e-mail existe no sistema)."""
    tem_email_sessao = bool(request.session.get("reset_email_solicitado"))
    return render(
        request,
        "auth/redefinir_senha_enviado.html",
        {"tem_email_sessao": tem_email_sessao},
    )


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    """Definição de nova senha com proteção de cabeçalhos e notificação de segurança."""

    form_class = NovaSenhaDiferenteForm

    def dispatch(self, *args, **kwargs):
        response = super().dispatch(*args, **kwargs)
        # "same-origin" (e não "no-referrer"): com "no-referrer" os navegadores enviam
        # "Origin: null" no POST do formulário e o Django recusa com "Verificação CSRF falhou".
        # O token já não vaza na URL, pois o Django o troca por "/set-password/" na sessão.
        response["Referrer-Policy"] = "same-origin"
        response["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        return response

    def form_valid(self, form):
        user = form.user
        response = super().form_valid(form)
        self.request.session.pop("reset_email_solicitado", None)
        if user and user.email:
            try:
                corpo = render_to_string(
                    "auth/email_senha_alterada.txt",
                    {"nome": user.first_name or user.username},
                )
                send_mail(
                    subject="Sua senha foi alterada — Ampliando Horizontes Digitais",
                    message=corpo,
                    from_email=None,
                    recipient_list=[user.email],
                    fail_silently=True,
                )
            except Exception:
                logger.warning("Não foi possível enviar notificação de senha alterada.", exc_info=True)
        return response

def _calcular_idade(data_nasc, hoje):
    """Calcula a idade em anos completos a partir da data de nascimento."""
    return hoje.year - data_nasc.year - ((hoje.month, hoje.day) < (data_nasc.month, data_nasc.day))


SENHAS_COMUNS_BLOQUEADAS = {
    '12345678', '123456789', '1234567890', 'password', 'senha123',
    'senha1234', 'qwerty123', 'abc12345', '00000000', '11111111',
}


def cadastro_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    from datetime import date as date_cls
    from django.core.exceptions import ValidationError
    from django.core.validators import validate_email
    from django.db import IntegrityError

    hoje = timezone.localdate()
    hoje_iso = hoje.isoformat()

    def _erro(msg, dados, passo_erro=None):
        messages.error(request, msg)
        return render(
            request,
            'auth/cadastro.html',
            {
                'dados': dados,
                'eixos_info': EIXOS_INFO,
                'hoje_iso': hoje_iso,
                'ano_atual': hoje.year,
                'passo_inicial': passo_erro or 1,
            },
        )

    if request.method == 'POST':
        if excedeu_limite(request, "cadastro", limite=5, janela_segundos=900):
            messages.error(request, "Muitas tentativas de cadastro em sequência. Aguarde alguns minutos e tente novamente.")
            return redirect('cadastro')

        nome_completo = ' '.join(request.POST.get('nome', '').split())
        data_nascimento_str = request.POST.get('data_nascimento', '').strip()
        cidade = ' '.join(request.POST.get('cidade', '').split())
        escola = ' '.join(request.POST.get('escola', '').split())
        tipo_participacao = request.POST.get('tipo_participacao', '').strip()
        ano_ingresso_raw = request.POST.get('ano_ingresso', '').strip()
        ano_ingresso_val = hoje.year
        if ano_ingresso_raw.isdigit():
            ano_int = int(ano_ingresso_raw)
            if 2025 <= ano_int <= 2035:
                ano_ingresso_val = ano_int

        # Preserva a ordem exata de prioridade (principal -> secundário) sem duplicatas
        ordem_raw = [x.strip() for x in request.POST.get('eixos_ordem', '').split(',') if x.strip()]
        brutos = ordem_raw if ordem_raw else request.POST.getlist('eixos')
        eixos_selecionados = []
        for eid in brutos:
            if eid in EIXOS_OFICIAIS and eid not in eixos_selecionados:
                eixos_selecionados.append(eid)
            if len(eixos_selecionados) == 2:
                break

        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')
        aceite_lgpd = request.POST.get('aceite_lgpd') == '1'
        aceite_responsavel = request.POST.get('aceite_responsavel') == '1'

        dados = {
            'nome': nome_completo,
            'data_nascimento': data_nascimento_str,
            'cidade': cidade,
            'escola': escola,
            'tipo_participacao': tipo_participacao,
            'ano_ingresso': ano_ingresso_val,
            'eixos': eixos_selecionados,
            'eixos_ordem': ','.join(eixos_selecionados),
            'email': email,
            'aceite_lgpd': aceite_lgpd,
            'aceite_responsavel': aceite_responsavel,
        }

        # Validação da Etapa 1 — Dados pessoais
        if not all([nome_completo, data_nascimento_str, cidade, escola]):
            return _erro('Preencha todos os campos obrigatórios de dados pessoais.', dados, passo_erro=1)
        try:
            data_nasc_obj = date_cls.fromisoformat(data_nascimento_str)
        except ValueError:
            return _erro('Informe uma data de nascimento válida.', dados, passo_erro=1)
        if data_nasc_obj > hoje or data_nasc_obj.year < 1900:
            return _erro('Informe uma data de nascimento válida (não pode ser futura).', dados, passo_erro=1)

        eh_menor = _calcular_idade(data_nasc_obj, hoje) < 18

        # Validação da Etapa 2 — Participação
        if tipo_participacao not in ('bolsista', 'cursista'):
            return _erro('Selecione sua modalidade de participação (Bolsista ou Cursista).', dados, passo_erro=2)
        if not eixos_selecionados:
            return _erro('Selecione pelo menos um eixo de atuação.', dados, passo_erro=2)

        # Validação da Etapa 3 — Acesso e autorizações
        if not email:
            return _erro('Informe um endereço de e-mail válido.', dados, passo_erro=3)
        try:
            validate_email(email)
        except ValidationError:
            return _erro('Informe um endereço de e-mail válido.', dados, passo_erro=3)

        from django.contrib.auth.password_validation import validate_password

        if len(password) < 8:
            return _erro('A senha deve ter pelo menos 8 caracteres.', dados, passo_erro=3)
        if password.lower() in SENHAS_COMUNS_BLOQUEADAS or password.isdigit() and len(set(password)) <= 2:
            return _erro('Escolha uma senha mais segura, evitando sequências ou senhas muito comuns.', dados, passo_erro=3)
        partes_preview = nome_completo.split(' ', 1)
        usuario_preview = Usuario(
            username=email,
            email=email,
            first_name=partes_preview[0],
            last_name=partes_preview[1] if len(partes_preview) > 1 else '',
        )
        try:
            validate_password(password, user=usuario_preview)
        except ValidationError as exc:
            return _erro(' '.join(exc.messages), dados, passo_erro=3)
        if not aceite_lgpd:
            return _erro('É necessário concordar com os Termos de Uso e registrar ciência da Política de Privacidade.', dados, passo_erro=3)
        if eh_menor and not aceite_responsavel:
            return _erro('Para participantes menores de 18 anos, confirme a ciência e autorização do responsável legal.', dados, passo_erro=3)

        if Usuario.objects.filter(email__iexact=email).exists() or Usuario.objects.filter(username__iexact=email).exists():
            return _erro('Não foi possível concluir com este e-mail. Se você já possui cadastro, tente entrar ou recuperar sua senha.', dados, passo_erro=3)

        partes_nome = nome_completo.split(' ', 1)
        first_name = partes_nome[0]
        last_name = partes_nome[1] if len(partes_nome) > 1 else ''

        try:
            with transaction.atomic():
                user = Usuario.objects.create_user(
                    username=email,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    cidade=cidade,
                    tipo='aluna',
                )
                agora = timezone.now()
                perfil = AlunaPerfil.objects.create(
                    usuario=user,
                    data_nascimento=data_nasc_obj,
                    cidade=cidade,
                    escola=escola,
                    tipo_participacao=tipo_participacao,
                    ano_ingresso=ano_ingresso_val,
                    is_aprovada=False,
                    aceite_lgpd_em=agora if aceite_lgpd else None,
                    aceite_responsavel_em=agora if (eh_menor and aceite_responsavel) else None,
                )
                for eixo_str_id in eixos_selecionados:
                    nome_eixo, desc_eixo = EIXOS_OFICIAIS[eixo_str_id]
                    eixo_obj, _ = Eixo.objects.get_or_create(
                        nome=nome_eixo,
                        defaults={'descricao': desc_eixo},
                    )
                    perfil.eixos.add(eixo_obj)
        except IntegrityError:
            return _erro('Não foi possível concluir com este e-mail. Se você já possui cadastro, tente entrar ou recuperar sua senha.', dados, passo_erro=3)
        except Exception:
            logger.error('Erro ao realizar cadastro de %s', email, exc_info=True)
            return _erro('Não foi possível concluir o cadastro agora. Tente novamente em instantes.', dados, passo_erro=3)

        return render(
            request,
            'auth/cadastro_enviado.html',
            {'nome': first_name, 'email': email},
        )

    return render(
        request,
        'auth/cadastro.html',
        {'dados': {}, 'eixos_info': EIXOS_INFO, 'hoje_iso': hoje_iso, 'ano_atual': hoje.year, 'passo_inicial': 1},
    )


@login_required
def aprovar_cadastros_view(request):
    if not request.user.eh_coordenacao():
        messages.error(request, 'Acesso restrito à coordenação.')
        return redirect('home')

    if request.method == 'POST':
        acao = request.POST.get('acao')
        solicitacao_id = request.POST.get('solicitacao_id')
        if acao in ('aprovar_exclusao', 'recusar_exclusao') and solicitacao_id and str(solicitacao_id).strip().isdigit():
            with transaction.atomic():
                solicitacao = get_object_or_404(
                    SolicitacaoExclusaoConta.objects.select_for_update().select_related('usuario'),
                    id=int(str(solicitacao_id).strip()),
                )
                if solicitacao.status != 'pendente':
                    messages.info(request, 'Esta solicitação de exclusão já foi analisada.')
                    return redirect('aprovar_cadastros')

                alvo = solicitacao.usuario
                nome_alvo = alvo.get_full_name() or alvo.email or alvo.username

                if acao == 'aprovar_exclusao':
                    if alvo.pk == request.user.pk:
                        messages.error(request, 'Você não pode aprovar a exclusão da sua própria conta. Peça a outro docente ou coordenador.')
                        return redirect('aprovar_cadastros')
                    if alvo.is_superuser and not request.user.is_superuser:
                        messages.error(request, 'Apenas um superusuário pode aprovar a exclusão desta conta administrativa.')
                        return redirect('aprovar_cadastros')
                    if alvo.tipo == 'admin' or alvo.is_superuser:
                        outros_admins = Usuario.objects.select_for_update().filter(
                            Q(is_superuser=True) | Q(tipo='admin'),
                            is_active=True,
                        ).exclude(pk=alvo.pk).exists()
                        if not outros_admins:
                            messages.error(request, 'Não é possível excluir o último administrador ativo do sistema.')
                            return redirect('aprovar_cadastros')

                    alvo_pk = alvo.pk
                    justificativa_log = (solicitacao.justificativa or '')[:120]
                    if alvo.foto_perfil:
                        try:
                            alvo.foto_perfil.delete(save=False)
                        except Exception:
                            logger.warning('Erro ao remover foto de perfil do usuário %s', alvo_pk, exc_info=True)
                    for foto in alvo.fotos.all():
                        if foto.imagem:
                            try:
                                foto.imagem.delete(save=False)
                            except Exception:
                                logger.warning('Erro ao remover foto %s do usuário %s', foto.pk, alvo_pk, exc_info=True)
                    alvo.delete()
                    cache.delete('home_dados_publicos')
                    registrar_auditoria(
                        request.user,
                        'exclusao_conta_aprovada',
                        'Usuario',
                        alvo_pk,
                        detalhes=f'justificativa={justificativa_log}',
                    )
                    messages.success(request, f'Exclusão da conta de {nome_alvo} aprovada e concluída com sucesso.')
                    return redirect('aprovar_cadastros')

                if acao == 'recusar_exclusao':
                    motivo = request.POST.get('motivo_recusa', '').strip()[:500]
                    solicitacao.status = 'recusada'
                    solicitacao.motivo_recusa = motivo
                    solicitacao.analisado_em = timezone.now()
                    solicitacao.analisado_por = request.user
                    solicitacao.save(update_fields=['status', 'motivo_recusa', 'analisado_em', 'analisado_por'])
                    registrar_auditoria(
                        request.user,
                        'exclusao_conta_recusada',
                        'SolicitacaoExclusaoConta',
                        solicitacao.pk,
                    )
                    messages.info(request, f'Solicitação de exclusão de {nome_alvo} recusada. A conta permanece ativa.')
                    return redirect('aprovar_cadastros')

        perfil_id = request.POST.get('perfil_id')

        if acao and perfil_id and str(perfil_id).strip().isdigit():
            with transaction.atomic():
                perfil = get_object_or_404(
                    AlunaPerfil.objects.select_for_update().select_related('usuario'),
                    id=int(str(perfil_id).strip()),
                )

                if acao == 'aprovar':
                    if perfil.is_aprovada:
                        messages.info(request, f'O cadastro de {perfil.usuario.first_name} já havia sido aprovado.')
                        return redirect('aprovar_cadastros')
                    perfil.is_aprovada = True
                    perfil.save(update_fields=['is_aprovada'])
                    registrar_auditoria(request.user, 'cadastro_aprovado', 'AlunaPerfil', perfil.pk)
                    cache.delete('home_dados_publicos')
                    email_destino = perfil.usuario.email
                    nome_destino = perfil.usuario.first_name or perfil.usuario.username
                elif acao == 'recusar':
                    alvo_uid = perfil.usuario_id
                    perfil.usuario.delete()
                    registrar_auditoria(request.user, 'cadastro_recusado', 'Usuario', alvo_uid)
                    cache.delete('home_dados_publicos')
                    messages.success(request, 'Cadastro recusado e removido do sistema.')
                    return redirect('aprovar_cadastros')
                else:
                    return redirect('aprovar_cadastros')

            if acao == 'aprovar':
                if email_destino:
                    login_url = request.build_absolute_uri(reverse('login'))
                    corpo = render_to_string('auth/email_cadastro_aprovado.txt', {
                        'nome': nome_destino,
                        'login_url': login_url,
                    })
                    try:
                        send_mail(
                            subject='Cadastro aprovado! Bem-vinda ao Ampliando Horizontes Digitais',
                            message=corpo,
                            from_email=None,
                            recipient_list=[email_destino],
                            fail_silently=False,
                        )
                        messages.success(
                            request,
                            f'Cadastro de {nome_destino} aprovado com sucesso! E-mail de confirmação enviado.',
                        )
                    except Exception:
                        logger.error(
                            'Erro ao enviar e-mail de aprovação para %s',
                            email_destino,
                            exc_info=True,
                        )
                        messages.success(request, f'Cadastro de {nome_destino} aprovado com sucesso!')
                        messages.warning(request, 'Não foi possível enviar o e-mail de aviso automático.')
                else:
                    messages.success(request, f'Cadastro de {nome_destino} aprovado com sucesso!')

        return redirect('aprovar_cadastros')

    from django.core.paginator import Paginator
    pendentes_qs = (
        AlunaPerfil.objects
        .filter(is_aprovada=False)
        .select_related('usuario')
        .prefetch_related('eixos')
        .order_by('-usuario__date_joined')
    )
    pendentes_page = Paginator(pendentes_qs, 15).get_page(request.GET.get('pagina', 1))
    exclusoes_qs = (
        SolicitacaoExclusaoConta.objects
        .filter(status='pendente')
        .select_related('usuario')
        .order_by('-criado_em')
    )
    exclusoes_page = Paginator(exclusoes_qs, 15).get_page(request.GET.get('pag_exclusoes', 1))

    response = render(request, 'painel/aprovar_cadastros.html', {
        'pendentes': pendentes_page.object_list,
        'page': pendentes_page,
        'total_pendentes': pendentes_page.paginator.count,
        'exclusoes_pendentes': exclusoes_page.object_list,
        'exclusoes_page': exclusoes_page,
        'total_exclusoes_pendentes': exclusoes_page.paginator.count,
    })
    response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    return response


@login_required
def dashboard_view(request):
    if not request.user.eh_coordenacao():
        messages.error(request, 'Acesso restrito à coordenação.')
        return redirect('home')

    from apps.conteudo.models import AtividadeAluna, Noticia, Relato
    from apps.galeria.models import Foto

    contagens = AlunaPerfil.objects.aggregate(
        bolsistas=Count('id', filter=Q(is_aprovada=True, tipo_participacao='bolsista')),
        cursistas=Count('id', filter=Q(is_aprovada=True, tipo_participacao='cursista')),
        pendentes=Count('id', filter=Q(is_aprovada=False)),
    )
    total_bolsistas = contagens['bolsistas'] or 0
    total_cursistas = contagens['cursistas'] or 0
    total_pendentes = contagens['pendentes'] or 0
    total_relatos = Relato.objects.count()
    total_atividades = AtividadeAluna.objects.count()
    total_fotos_pendentes = Foto.objects.filter(aprovada=False, recusada=False).count()
    total_fotos_publicadas = Foto.objects.filter(aprovada=True).count()
    total_noticias_pub = Noticia.objects.publicadas().count()
    total_noticias_rascunho = Noticia.objects.filter(status='rascunho').count()

    pendentes_recentes = (
        AlunaPerfil.objects
        .filter(is_aprovada=False)
        .select_related('usuario')
        .prefetch_related('eixos')
        .order_by('-usuario__date_joined')[:4]
    )
    alunas_recentes = (
        AlunaPerfil.objects
        .filter(is_aprovada=True)
        .select_related('usuario')
        .prefetch_related('eixos')
        .order_by('-usuario__date_joined')[:5]
    )

    context = {
        'total_bolsistas': total_bolsistas,
        'total_cursistas': total_cursistas,
        'total_participantes': total_bolsistas + total_cursistas,
        'total_pendentes': total_pendentes,
        'total_relatos': total_relatos,
        'total_atividades': total_atividades,
        'total_fotos_pendentes': total_fotos_pendentes,
        'total_fotos_publicadas': total_fotos_publicadas,
        'total_noticias_pub': total_noticias_pub,
        'total_noticias_rascunho': total_noticias_rascunho,
        'total_pendencias_geral': total_pendentes + total_fotos_pendentes,
        'pendentes_recentes': pendentes_recentes,
        'alunas_recentes': alunas_recentes,
    }

    response = render(request, 'painel/dashboard.html', context)
    response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    return response


@login_required
def gerenciar_alunas_view(request):
    if not request.user.eh_coordenacao():
        messages.error(request, 'Acesso restrito à coordenação.')
        return redirect('home')

    if request.method == 'POST':
        acao = request.POST.get('acao', '').strip()
        perfil_id = request.POST.get('perfil_id', '').strip()
        if not perfil_id.isdigit():
            return redirect('gerenciar_alunas')
        perfil = AlunaPerfil.objects.select_related('usuario').filter(id=int(perfil_id)).first()

        if not perfil:
            return redirect('gerenciar_alunas')

        if acao == 'editar':
            tipo_part = request.POST.get('tipo_participacao', perfil.tipo_participacao).strip()
            if tipo_part in ('bolsista', 'cursista'):
                perfil.tipo_participacao = tipo_part

            ano = request.POST.get('ano_ingresso', '').strip()
            if ano.isdigit():
                ano_int = int(ano)
                if 2020 <= ano_int <= 2035:
                    perfil.ano_ingresso = ano_int
            elif ano == '':
                perfil.ano_ingresso = None

            perfil.escola = ' '.join(request.POST.get('escola', '').split())
            cidade = ' '.join(request.POST.get('cidade', '').split())
            perfil.cidade = cidade
            perfil.usuario.cidade = cidade
            perfil.usuario.is_active = request.POST.get('is_active') == '1'
            perfil.usuario.save(update_fields=['cidade', 'is_active'])
            perfil.save()

            eixo_ids = [int(eid) for eid in request.POST.getlist('eixos') if eid.isdigit()]
            perfil.eixos.set(Eixo.objects.filter(id__in=eixo_ids))
            registrar_auditoria(
                request.user,
                'aluna_editada',
                'AlunaPerfil',
                perfil.pk,
                detalhes=f'tipo={perfil.tipo_participacao},ativa={perfil.usuario.is_active}',
            )
            cache.delete('home_dados_publicos')

            messages.success(request, f'Dados de "{perfil.usuario.get_full_name() or perfil.usuario.username}" atualizados!')
            return redirect('gerenciar_alunas')

        if acao == 'excluir':
            nome = perfil.usuario.get_full_name() or perfil.usuario.username
            alvo_uid = perfil.usuario_id
            perfil.usuario.delete()
            registrar_auditoria(request.user, 'aluna_excluida', 'Usuario', alvo_uid)
            cache.delete('home_dados_publicos')
            messages.success(request, f'Aluna "{nome}" excluída.')
            return redirect('gerenciar_alunas')

    from django.core.paginator import Paginator
    from apps.conteudo.formatting import normalizar_busca
    from apps.conteudo.models import AtividadeAluna

    busca = request.GET.get('q', '').strip()
    tipo_filtro = request.GET.get('tipo', 'todas').strip()
    if tipo_filtro not in ('todas', 'bolsista', 'cursista'):
        tipo_filtro = 'todas'
    eixo_filtro = request.GET.get('eixo', '').strip()
    status_filtro = request.GET.get('status', 'todas').strip()
    if status_filtro not in ('todas', 'ativas', 'inativas'):
        status_filtro = 'todas'

    qs = (
        AlunaPerfil.objects
        .filter(is_aprovada=True)
        .select_related('usuario')
        .prefetch_related('eixos')
        .order_by('usuario__first_name', 'usuario__last_name', 'id')
    )
    total_geral = qs.count()

    if tipo_filtro in ('bolsista', 'cursista'):
        qs = qs.filter(tipo_participacao=tipo_filtro)
    if eixo_filtro.isdigit():
        qs = qs.filter(eixos__id=int(eixo_filtro)).distinct()
    if status_filtro == 'ativas':
        qs = qs.filter(usuario__is_active=True)
    elif status_filtro == 'inativas':
        qs = qs.filter(usuario__is_active=False)

    perfis = list(qs)
    termo_norm = normalizar_busca(busca)
    if termo_norm:
        termos = [t for t in termo_norm.split() if t]
        perfis = [
            p for p in perfis
            if all(
                t in normalizar_busca(' '.join(filter(None, [
                    p.usuario.get_full_name(),
                    p.usuario.email,
                    p.escola,
                    p.cidade or p.usuario.cidade,
                    ' '.join(e.nome for e in p.eixos.all()),
                ])))
                for t in termos
            )
        ]

    total_filtradas = len(perfis)
    paginator = Paginator(perfis, 20)
    page = paginator.get_page(request.GET.get('pagina', 1))

    eixos = Eixo.objects.order_by('descricao', 'id')
    response = render(request, 'painel/gerenciar_alunas.html', {
        'alunas': page.object_list,
        'page': page,
        'eixos': eixos,
        'busca': busca,
        'tipo_filtro': tipo_filtro,
        'eixo_filtro': eixo_filtro,
        'status_filtro': status_filtro,
        'filtros_ativos': bool(busca or tipo_filtro != 'todas' or eixo_filtro or status_filtro != 'todas'),
        'total_geral': total_geral,
        'total_filtradas': total_filtradas,
        'tipos_atividade': AtividadeAluna.TIPOS,
        'data_hoje': timezone.localdate().isoformat(),
    })
    response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    return response


@login_required
def gerenciar_usuarios_view(request):
    from django.contrib.auth.password_validation import validate_password
    from django.core.exceptions import ValidationError
    from django.core.validators import validate_email

    if not (request.user.is_superuser or request.user.tipo == 'admin'):
        messages.error(request, 'Acesso restrito aos administradores.')
        return redirect('home')

    if request.method == 'POST':
        acao = request.POST.get('acao', '').strip()

        if acao == 'criar':
            nome = ' '.join(request.POST.get('nome', '').split())
            email = request.POST.get('email', '').strip().lower()
            tipo = request.POST.get('tipo', 'professor').strip()
            cargo = ' '.join(request.POST.get('cargo', '').split())
            senha = request.POST.get('senha', '')

            if tipo not in ('professor', 'admin'):
                tipo = 'professor'

            if not nome or not email or not senha:
                messages.error(request, 'Preencha nome, e-mail e senha para criar o usuário.')
                return redirect('gerenciar_usuarios')
            try:
                validate_email(email)
            except ValidationError:
                messages.error(request, 'Informe um endereço de e-mail válido.')
                return redirect('gerenciar_usuarios')
            if len(senha) < 8:
                messages.error(request, 'A senha inicial deve ter pelo menos 8 caracteres.')
                return redirect('gerenciar_usuarios')
            partes_preview = nome.split(' ', 1)
            try:
                validate_password(
                    senha,
                    user=Usuario(
                        username=email,
                        email=email,
                        first_name=partes_preview[0],
                        last_name=partes_preview[1] if len(partes_preview) > 1 else '',
                    ),
                )
            except ValidationError as exc:
                messages.error(request, ' '.join(exc.messages))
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
            registrar_auditoria(request.user, 'usuario_criado', 'Usuario', novo_usuario.pk, detalhes=f'tipo={tipo}')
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
            if not uid.isdigit():
                return redirect('gerenciar_usuarios')
            with transaction.atomic():
                alvo = Usuario.objects.select_for_update().filter(id=int(uid), tipo__in=['professor', 'admin']).first()
                if not alvo:
                    return redirect('gerenciar_usuarios')
                if alvo.is_superuser and not request.user.is_superuser:
                    messages.error(request, 'Apenas um superusuário pode alterar esta conta.')
                    return redirect('gerenciar_usuarios')

                nome = ' '.join(request.POST.get('nome', '').split())
                email = request.POST.get('email', '').strip().lower()
                tipo = request.POST.get('tipo', alvo.tipo).strip()
                cargo = ' '.join(request.POST.get('cargo', '').split())
                nova_senha = request.POST.get('senha', '')

                if tipo not in ('professor', 'admin'):
                    tipo = alvo.tipo
                if not nome or not email:
                    messages.error(request, 'Nome e e-mail são obrigatórios.')
                    return redirect('gerenciar_usuarios')
                try:
                    validate_email(email)
                except ValidationError:
                    messages.error(request, 'Informe um endereço de e-mail válido.')
                    return redirect('gerenciar_usuarios')
                if Usuario.objects.filter(email__iexact=email).exclude(id=alvo.id).exists():
                    messages.error(request, 'Outro usuário já utiliza este e-mail.')
                    return redirect('gerenciar_usuarios')
                if nova_senha:
                    if len(nova_senha) < 8:
                        messages.error(request, 'A nova senha deve ter pelo menos 8 caracteres.')
                        return redirect('gerenciar_usuarios')
                    if alvo.check_password(nova_senha):
                        messages.error(request, 'A nova senha não pode ser igual à senha atual deste usuário.')
                        return redirect('gerenciar_usuarios')
                    try:
                        validate_password(nova_senha, user=alvo)
                    except ValidationError as exc:
                        messages.error(request, ' '.join(exc.messages))
                        return redirect('gerenciar_usuarios')

                # Proteção do último administrador ativo
                if alvo.tipo == 'admin' and tipo != 'admin':
                    outros_admins = Usuario.objects.select_for_update().filter(
                        Q(is_superuser=True) | Q(tipo='admin'),
                        is_active=True,
                    ).exclude(id=alvo.id).exists()
                    if not outros_admins:
                        messages.error(request, 'Não é possível remover o perfil de administrador do último administrador ativo.')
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
                registrar_auditoria(request.user, 'usuario_editado', 'Usuario', alvo.pk, detalhes=f'tipo={alvo.tipo}')
            messages.success(request, f'Usuário "{nome}" atualizado com sucesso!')
            return redirect('gerenciar_usuarios')

        if acao == 'excluir':
            uid = request.POST.get('usuario_id', '').strip()
            if not uid.isdigit():
                return redirect('gerenciar_usuarios')
            with transaction.atomic():
                alvo = Usuario.objects.select_for_update().filter(id=int(uid), tipo__in=['professor', 'admin']).first()
                if not alvo:
                    return redirect('gerenciar_usuarios')
                if alvo.id == request.user.id:
                    messages.error(request, 'Você não pode excluir a sua própria conta.')
                    return redirect('gerenciar_usuarios')
                if alvo.is_superuser and not request.user.is_superuser:
                    messages.error(request, 'Apenas um superusuário pode excluir esta conta.')
                    return redirect('gerenciar_usuarios')
                if alvo.tipo == 'admin' or alvo.is_superuser:
                    outros_admins = Usuario.objects.select_for_update().filter(
                        Q(is_superuser=True) | Q(tipo='admin'),
                        is_active=True,
                    ).exclude(id=alvo.id).exists()
                    if not outros_admins:
                        messages.error(request, 'Não é possível excluir o último administrador ativo do sistema.')
                        return redirect('gerenciar_usuarios')
                nome_alvo = alvo.get_full_name() or alvo.email
                alvo_pk = alvo.pk
                alvo.delete()
                registrar_auditoria(request.user, 'usuario_excluido', 'Usuario', alvo_pk)
            messages.success(request, f'Usuário "{nome_alvo}" excluído.')
            return redirect('gerenciar_usuarios')

    from django.core.paginator import Paginator
    busca = request.GET.get('q', '').strip()
    qs_usr = Usuario.objects.filter(tipo__in=['professor', 'admin']).order_by('first_name', 'last_name')
    if busca:
        qs_usr = qs_usr.filter(
            Q(first_name__icontains=busca)
            | Q(last_name__icontains=busca)
            | Q(email__icontains=busca)
            | Q(cargo__icontains=busca)
        )
    usr_page = Paginator(qs_usr, 15).get_page(request.GET.get('pagina', 1))
    response = render(request, 'painel/gerenciar_usuarios.html', {
        'usuarios': usr_page.object_list,
        'page': usr_page,
        'busca': busca,
        'total_usuarios': usr_page.paginator.count,
    })
    response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    return response

def _validar_url_social(url_str):
    """Valida URL opcional de rede social/portfólio aceitando apenas http(s)."""
    from urllib.parse import urlparse
    from django.core.exceptions import ValidationError
    from django.core.validators import URLValidator

    url = (url_str or '').strip()
    if not url:
        return ''
    parsed = urlparse(url)
    if parsed.scheme not in ('http', 'https') or not parsed.netloc:
        return None
    validador = URLValidator(schemes=['http', 'https'])
    try:
        validador(url)
    except ValidationError:
        return None
    return url


def _atualizar_foto_usuario(request, user):
    foto = request.FILES.get('foto_perfil')
    if foto:
        if foto.size > 5 * 1024 * 1024:
            messages.error(request, 'A foto deve ter no máximo 5 MB.')
            return False
        ok_img, erro_img = validar_imagem_real(foto)
        if not ok_img:
            messages.error(request, erro_img or 'Envie uma imagem válida nos formatos JPG, PNG ou WEBP.')
            return False
        if user.foto_perfil:
            try:
                user.foto_perfil.delete(save=False)
            except Exception:
                logger.warning("Não foi possível remover a foto anterior do storage.", exc_info=True)
        user.foto_perfil = otimizar_imagem_upload(foto, max_lado=480, qualidade=84)
        cache.delete('home_dados_publicos')
    elif request.POST.get('remover_foto') == '1' and user.foto_perfil:
        try:
            user.foto_perfil.delete(save=False)
        except Exception:
            logger.warning("Não foi possível remover a foto anterior do storage.", exc_info=True)
        user.foto_perfil = None
        cache.delete('home_dados_publicos')
    return True


@login_required
def meu_perfil_aluna_view(request):
    from datetime import date as date_cls

    if request.user.tipo != 'aluna':
        messages.error(request, 'Página restrita para alunas.')
        return redirect('home')
    if request.user.esta_aguardando_aprovacao():
        logout(request)
        messages.warning(request, 'Seu cadastro ainda está em análise pela coordenação. Aguarde a aprovação para acessar sua conta.')
        return redirect('login')

    user = request.user
    perfil, _ = AlunaPerfil.objects.get_or_create(usuario=user)
    hoje = timezone.localdate()

    if request.method == 'POST':
        first_name = ' '.join(request.POST.get('first_name', '').split())
        if not first_name:
            messages.error(request, 'O nome não pode ficar vazio.')
            return redirect('meu_perfil')

        data_nasc_str = request.POST.get('data_nascimento', '').strip()
        if data_nasc_str:
            try:
                data_nasc_obj = date_cls.fromisoformat(data_nasc_str)
            except ValueError:
                messages.error(request, 'Informe uma data de nascimento válida.')
                return redirect('meu_perfil')
            if data_nasc_obj > hoje or data_nasc_obj.year < 1900:
                messages.error(request, 'A data de nascimento não pode ser futura.')
                return redirect('meu_perfil')
            perfil.data_nascimento = data_nasc_obj
        else:
            perfil.data_nascimento = None

        bio = request.POST.get('bio', '').strip()
        if len(bio) > 1000:
            messages.error(request, 'Sua apresentação deve ter no máximo 1.000 caracteres.')
            return redirect('meu_perfil')

        links_validados = {}
        for campo_link, rotulo in (
            ('link_github', 'GitHub'),
            ('link_lattes', 'Currículo Lattes'),
            ('link_instagram', 'Instagram'),
        ):
            val = _validar_url_social(request.POST.get(campo_link, ''))
            if val is None:
                messages.error(request, f'Informe um endereço válido (começando com https://) para {rotulo}.')
                return redirect('meu_perfil')
            links_validados[campo_link] = val

        user.first_name = first_name
        user.last_name = ' '.join(request.POST.get('last_name', '').split())
        cidade = ' '.join(request.POST.get('cidade', '').split())
        user.cidade = cidade
        perfil.cidade = cidade
        perfil.escola = ' '.join(request.POST.get('escola', '').split())

        ano_ingresso = request.POST.get('ano_ingresso', '').strip()
        if ano_ingresso.isdigit():
            ano_int = int(ano_ingresso)
            if 2020 <= ano_int <= 2035:
                perfil.ano_ingresso = ano_int
        elif ano_ingresso == '':
            perfil.ano_ingresso = None

        user.bio = bio
        user.link_github = links_validados['link_github']
        user.link_lattes = links_validados['link_lattes']
        user.link_instagram = links_validados['link_instagram']

        if not _atualizar_foto_usuario(request, user):
            return redirect('meu_perfil')

        user.save()
        perfil.save()
        messages.success(request, 'Seu perfil foi atualizado com sucesso!')
        return redirect('meu_perfil')

    context = {
        'user': user,
        'perfil': perfil,
        'hoje_iso': hoje.isoformat(),
        'total_fotos_aprovadas': user.fotos.filter(aprovada=True).count(),
        'total_fotos_enviadas': user.fotos.count(),
        'total_atividades': user.atividades.count(),
        'solicitacao_exclusao_pendente': SolicitacaoExclusaoConta.objects.filter(usuario=user, status='pendente').first(),
        'ultima_exclusao_recusada': SolicitacaoExclusaoConta.objects.filter(usuario=user, status='recusada').first(),
    }
    response = render(request, 'aluna/meu_perfil.html', context)
    response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    return response


def perfil_aluna_view(request, pk):
    from urllib.parse import urlencode
    from django.http import Http404

    aluna = get_object_or_404(
        Usuario.objects.select_related('perfil_aluna').prefetch_related('perfil_aluna__eixos'),
        pk=pk,
        tipo='aluna',
    )
    try:
        perfil = aluna.perfil_aluna
    except AlunaPerfil.DoesNotExist:
        perfil = None

    # Segurança: perfis não aprovados ou desativados ficam restritos à própria aluna e à coordenação
    eh_publico = bool(perfil and perfil.is_aprovada and aluna.is_active)
    eh_dona = bool(request.user.is_authenticated and request.user.pk == aluna.pk)
    eh_autorizado = eh_dona or bool(request.user.is_authenticated and request.user.eh_coordenacao())
    if not eh_publico and not eh_autorizado:
        raise Http404('Perfil não encontrado.')

    relatos = list(aluna.relatos.all().order_by('-criado_em'))
    atividades = list(aluna.atividades.all().order_by('-data', '-criado_em'))
    fotos_aprovadas = list(aluna.fotos.filter(aprovada=True).order_by('-enviado_em'))

    # Enriquecer eixos com ícones e descrições oficiais
    eixos_info_map = {nome.lower(): (eid, frase, icone) for eid, nome, frase, icone in EIXOS_INFO}
    eixos_perfil = list(perfil.eixos.all()) if perfil else []
    eixos_detalhes = []
    for eixo in eixos_perfil:
        codigo, frase, icone = eixos_info_map.get(eixo.nome.lower(), ('', eixo.descricao or 'Área de atuação no projeto.', 'ti-compass'))
        eixos_detalhes.append({
            'id': eixo.id,
            'nome': eixo.nome,
            'codigo': codigo,
            'descricao': frase,
            'icone': icone,
        })

    # Recomendações: prioriza participantes dos mesmos eixos, sem rankings
    eixos_ids = [e.id for e in eixos_perfil]
    qs_outras = (
        Usuario.objects
        .filter(tipo='aluna', is_active=True, perfil_aluna__is_aprovada=True)
        .exclude(pk=pk)
        .select_related('perfil_aluna')
        .prefetch_related('perfil_aluna__eixos')
    )
    outras_alunas = []
    ids_usados = {pk}
    if eixos_ids:
        for u in qs_outras.filter(perfil_aluna__eixos__id__in=eixos_ids).distinct().order_by('first_name', 'last_name')[:3]:
            outras_alunas.append(u)
            ids_usados.add(u.pk)
    if len(outras_alunas) < 3:
        for u in qs_outras.exclude(pk__in=ids_usados).order_by('first_name', 'last_name')[: 3 - len(outras_alunas)]:
            outras_alunas.append(u)

    # Tipos distintos de atividades para filtro discreto quando houver variedade
    tipos_atividades = []
    vistos = set()
    for ativ in atividades:
        if ativ.tipo not in vistos:
            vistos.add(ativ.tipo)
            tipos_atividades.append((ativ.tipo, ativ.get_tipo_display()))

    params_volta = {}
    for k in ('q', 'eixo', 'tipo', 'ordem', 'modo'):
        v = request.GET.get(k, '').strip()
        if v and not (k == 'tipo' and v == 'todas') and not (k == 'ordem' and v == 'nome') and not (k == 'modo' and v == 'cards'):
            params_volta[k] = v
    voltar_url = reverse('historico')
    if params_volta:
        voltar_url = f"{voltar_url}?{urlencode(params_volta)}"

    context = {
        'aluna': aluna,
        'perfil': perfil,
        'eh_dona': eh_dona,
        'relatos': relatos,
        'atividades': atividades,
        'fotos_aprovadas': fotos_aprovadas,
        'eixos_detalhes': eixos_detalhes,
        'outras_alunas': outras_alunas,
        'tipos_atividades': tipos_atividades,
        'ano_ingresso_exibicao': (perfil.ano_ingresso if perfil and perfil.ano_ingresso else aluna.date_joined.year),
        'voltar_url': voltar_url,
    }
    return render(request, 'publico/perfil_aluna.html', context)


def perfil_professor_view(request, pk):
    """Portfólio público docente com dados reais, privacidade por padrão e contribuições verificadas."""
    from apps.conteudo.models import AtividadeAluna, Noticia

    professor = get_object_or_404(
        Usuario,
        pk=pk,
        tipo__in=['professor', 'admin'],
        is_active=True,
    )
    eh_dono = request.user.is_authenticated and request.user.pk == professor.pk

    nome_publico = professor.get_full_name().strip() or professor.username
    iniciais = ''.join(p[0] for p in nome_publico.split()[:2]).upper() or 'AD'
    cargo_publico = (professor.cargo or '').strip()
    instituicao_publica = (professor.instituicao or '').strip()
    cidade_publica = (professor.cidade or '').strip()
    bio_publica = (professor.bio or '').strip()

    # Vínculo institucional real (sem inventar títulos acadêmicos como Dr./Me.)
    vinculo_projeto = (
        'Coordenação do projeto'
        if (professor.is_superuser or professor.tipo == 'admin')
        else 'Equipe docente'
    )

    # Redes acadêmicas validadas (apenas esquemas http/https seguros)
    redes_academicas = []
    for campo, nome_plat, desc_plat, icone in (
        ('link_lattes', 'Currículo Lattes', 'Produção e trajetória acadêmica (CNPq)', 'ti-file-certificate'),
        ('link_github', 'GitHub', 'Projetos, códigos e repositórios', 'ti-brand-github'),
        ('link_instagram', 'Instagram', 'Divulgação e bastidores do projeto', 'ti-brand-instagram'),
    ):
        url_limpa = _validar_url_social(getattr(professor, campo, '') or '')
        if url_limpa:
            redes_academicas.append({
                'nome': nome_plat,
                'descricao': desc_plat,
                'url': url_limpa,
                'icone': icone,
            })

    # Linha do tempo real: notícias publicadas pelo docente + atividades acadêmicas registradas
    contribuicoes = []
    noticias_autor = (
        Noticia.objects.publicadas()
        .filter(autor=professor)
        .select_related('categoria_obj')
        .order_by('-data', '-criado_em')[:6]
    )
    for n in noticias_autor:
        contribuicoes.append({
            'data': n.data,
            'titulo': n.titulo,
            'descricao': n.resumo_exibicao,
            'categoria': n.nome_categoria,
            'tipo_label': 'Publicação no portal',
            'tom': 'azul',
            'icone': 'ti-news',
            'url': n.get_absolute_url(),
        })

    atividades_reg = (
        AtividadeAluna.objects.filter(criado_por=professor)
        .order_by('-data', '-criado_em')[:6]
    )
    # Agrupa atividades idênticas (mesmo título e data) para não poluir a linha do tempo
    atividades_vistas = set()
    for a in atividades_reg:
        chave = (a.titulo.strip().lower(), a.data)
        if chave in atividades_vistas:
            continue
        atividades_vistas.add(chave)
        contribuicoes.append({
            'data': a.data,
            'titulo': a.titulo,
            'descricao': (a.descricao or '').strip() or 'Atividade acadêmica registrada e orientada no projeto.',
            'categoria': a.get_tipo_display(),
            'tipo_label': 'Orientação e formação',
            'tom': 'magenta',
            'icone': 'ti-school',
            'url': '',
        })

    contribuicoes.sort(key=lambda item: item['data'], reverse=True)
    contribuicoes = contribuicoes[:8]

    # Outros integrantes ativos da equipe (excluindo o próprio docente)
    outros_qs = (
        Usuario.objects.filter(tipo__in=['professor', 'admin'], is_active=True)
        .exclude(pk=professor.pk)
        .order_by('first_name', 'last_name')[:4]
    )
    outros_professores = []
    for outro in outros_qs:
        nome_outro = outro.get_full_name().strip() or outro.username
        outros_professores.append({
            'pk': outro.pk,
            'url': reverse('perfil_professor', args=[outro.pk]),
            'nome': nome_outro,
            'iniciais': ''.join(p[0] for p in nome_outro.split()[:2]).upper() or 'AD',
            'cargo': (outro.cargo or '').strip() or (
                'Coordenação' if (outro.is_superuser or outro.tipo == 'admin') else 'Docente'
            ),
            'instituicao': (outro.instituicao or '').strip(),
            'foto_url': outro.foto_perfil.url if outro.foto_perfil else '',
        })

    return render(request, 'publico/perfil_professor.html', {
        'professor': professor,
        'eh_dono': eh_dono,
        'nome_publico': nome_publico,
        'iniciais': iniciais,
        'cargo_publico': cargo_publico,
        'instituicao_publica': instituicao_publica,
        'cidade_publica': cidade_publica,
        'bio_publica': bio_publica,
        'vinculo_projeto': vinculo_projeto,
        'redes_academicas': redes_academicas,
        'contribuicoes': contribuicoes,
        'outros_professores': outros_professores,
    })


def perfil_equipe_view(request, slug):
    """Perfil público institucional para integrante de EQUIPE_PROJETO ainda sem conta de login."""
    from django.utils.text import slugify as _slugify

    encontrado = None
    for idx, (nome, cargo, email) in enumerate(EQUIPE_PROJETO):
        if _slugify(nome) == slug:
            encontrado = (idx, nome, cargo, email)
            break

    if not encontrado:
        raise Http404('Integrante da equipe não encontrado.')

    idx, nome, cargo, email = encontrado
    contas_ativas = list(
        Usuario.objects.filter(tipo__in=['professor', 'admin'], is_active=True)
        .order_by('first_name', 'last_name')
    )
    conta = _encontrar_conta_equipe(nome, email, contas_ativas)
    if conta:
        return redirect('perfil_professor', pk=conta.pk)

    iniciais = ''.join(p[0] for p in nome.split()[:2]).upper() or 'AD'
    vinculo_projeto = 'Coordenação do projeto' if idx == 0 else 'Equipe docente'

    outros_professores = []
    for o_idx, (o_nome, o_cargo, o_email) in enumerate(EQUIPE_PROJETO):
        if o_idx == idx:
            continue
        o_conta = _encontrar_conta_equipe(o_nome, o_email, contas_ativas)
        o_slug = _slugify(o_nome)
        outros_professores.append({
            'pk': o_conta.pk if o_conta else None,
            'url': reverse('perfil_professor', args=[o_conta.pk]) if o_conta else reverse('perfil_equipe', args=[o_slug]),
            'nome': (o_conta.get_full_name().strip() if o_conta else '') or o_nome,
            'iniciais': ''.join(p[0] for p in o_nome.split()[:2]).upper() or 'AD',
            'cargo': (o_conta.cargo.strip() if (o_conta and o_conta.cargo) else '') or o_cargo,
            'instituicao': 'IFRN Campus Canguaretama',
            'foto_url': o_conta.foto_perfil.url if (o_conta and o_conta.foto_perfil) else '',
        })
        if len(outros_professores) >= 4:
            break

    return render(request, 'publico/perfil_professor.html', {
        'professor': None,
        'eh_dono': False,
        'nome_publico': nome,
        'iniciais': iniciais,
        'cargo_publico': cargo,
        'instituicao_publica': 'IFRN Campus Canguaretama',
        'cidade_publica': 'Canguaretama - RN',
        'bio_publica': '',
        'vinculo_projeto': vinculo_projeto,
        'redes_academicas': [],
        'contribuicoes': [],
        'outros_professores': outros_professores,
    })


@login_required
def editar_perfil_professor_view(request):
    user = request.user
    if not (user.is_superuser or user.tipo in ['professor', 'admin']):
        messages.error(request, 'Acesso restrito à coordenação.')
        return redirect('home')

    if request.method == 'POST':
        first_name = ' '.join(request.POST.get('first_name', '').split())
        if not first_name:
            messages.error(request, 'O nome não pode ficar vazio.')
            return redirect('editar_perfil_professor')

        bio = request.POST.get('bio', '').strip()
        if len(bio) > 1000:
            messages.error(request, 'A apresentação deve ter no máximo 1.000 caracteres.')
            return redirect('editar_perfil_professor')

        links_validados = {}
        for campo_link, rotulo in (
            ('link_lattes', 'Currículo Lattes'),
            ('link_github', 'GitHub'),
            ('link_instagram', 'Instagram'),
        ):
            val = _validar_url_social(request.POST.get(campo_link, ''))
            if val is None:
                messages.error(request, f'Informe um endereço válido (começando com https://) para {rotulo}.')
                return redirect('editar_perfil_professor')
            links_validados[campo_link] = val

        user.first_name = first_name
        user.last_name = ' '.join(request.POST.get('last_name', '').split())
        user.cidade = ' '.join(request.POST.get('cidade', '').split())
        user.cargo = ' '.join(request.POST.get('cargo', '').split())
        user.instituicao = ' '.join(request.POST.get('instituicao', '').split())
        user.bio = bio
        user.link_lattes = links_validados['link_lattes']
        user.link_github = links_validados['link_github']
        user.link_instagram = links_validados['link_instagram']

        if not _atualizar_foto_usuario(request, user):
            return redirect('editar_perfil_professor')

        user.save()
        messages.success(request, 'Perfil atualizado com sucesso!')
        return redirect('editar_perfil_professor')

    response = render(request, 'painel/editar_perfil.html', {
        'solicitacao_exclusao_pendente': SolicitacaoExclusaoConta.objects.filter(usuario=user, status='pendente').first(),
        'ultima_exclusao_recusada': SolicitacaoExclusaoConta.objects.filter(usuario=user, status='recusada').first(),
    })
    response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    return response


@login_required
@require_POST
def solicitar_exclusao_conta_view(request):
    user = request.user
    destino = 'meu_perfil' if user.tipo == 'aluna' else 'editar_perfil_professor'

    if user.esta_aguardando_aprovacao():
        logout(request)
        messages.warning(request, 'Seu cadastro ainda está em análise pela coordenação.')
        return redirect('login')

    if SolicitacaoExclusaoConta.objects.filter(usuario=user, status='pendente').exists():
        messages.info(request, 'Você já possui uma solicitação de exclusão aguardando análise.')
        return redirect(destino)

    if user.tipo == 'admin' or user.is_superuser:
        outros_admins = Usuario.objects.filter(
            Q(is_superuser=True) | Q(tipo='admin'),
            is_active=True,
        ).exclude(pk=user.pk).exists()
        if not outros_admins:
            messages.error(request, 'Você é o único administrador ativo do sistema e não pode solicitar a exclusão desta conta.')
            return redirect(destino)

    justificativa = ' '.join((request.POST.get('justificativa') or '').split())
    senha_atual = request.POST.get('senha_atual') or ''

    if len(justificativa) < 10:
        messages.error(request, 'Informe uma justificativa com pelo menos 10 caracteres explicando o motivo da exclusão.')
        return redirect(destino)
    if len(justificativa) > 1000:
        messages.error(request, 'A justificativa deve ter no máximo 1.000 caracteres.')
        return redirect(destino)
    if not senha_atual or not user.check_password(senha_atual):
        messages.error(request, 'Senha atual incorreta. Confirme sua senha para enviar a solicitação de exclusão.')
        return redirect(destino)

    sol = SolicitacaoExclusaoConta.objects.create(
        usuario=user,
        justificativa=justificativa,
    )
    registrar_auditoria(user, 'exclusao_conta_solicitada', 'SolicitacaoExclusaoConta', sol.pk)
    messages.success(
        request,
        'Solicitação de exclusão enviada! Ela será analisada por um professor ou pela coordenação.',
    )
    return redirect(destino)


@login_required
@require_POST
def cancelar_exclusao_conta_view(request):
    user = request.user
    destino = 'meu_perfil' if user.tipo == 'aluna' else 'editar_perfil_professor'
    apagadas, _ = SolicitacaoExclusaoConta.objects.filter(usuario=user, status='pendente').delete()
    if apagadas:
        registrar_auditoria(user, 'exclusao_conta_cancelada', 'Usuario', user.pk)
        messages.info(request, 'Sua solicitação de exclusão de conta foi cancelada.')
    return redirect(destino)




def historico_view(request):
    """Vitrine pública de Alunas e Trajetórias com busca sem acento, filtros, ordenação, paginação e API JSON."""
    from urllib.parse import urlencode
    from django.core.paginator import Paginator
    from django.db.models import Count, Prefetch, Q
    from django.http import JsonResponse
    from apps.conteudo.formatting import normalizar_busca
    from apps.conteudo.models import AtividadeAluna, Relato

    tipo = request.GET.get('tipo', 'todas').strip()
    if tipo not in ('todas', 'bolsista', 'cursista'):
        tipo = 'todas'
    eixo = request.GET.get('eixo', '').strip()
    busca = (request.GET.get('q') or request.GET.get('busca') or '').strip()
    ordem = request.GET.get('ordem', 'nome').strip()
    if ordem not in ('nome', 'nome_desc', 'ingresso_recente', 'ingresso_antigo'):
        ordem = 'nome'
    modo = request.GET.get('modo', 'cards').strip()
    if modo not in ('cards', 'lista'):
        modo = 'cards'

    qs = (
        AlunaPerfil.objects
        .filter(is_aprovada=True, usuario__is_active=True)
        .select_related('usuario')
        .prefetch_related(
            'eixos',
            Prefetch('usuario__relatos', queryset=Relato.objects.order_by('-criado_em')),
            Prefetch('usuario__atividades', queryset=AtividadeAluna.objects.order_by('-data', '-criado_em')),
        )
        .annotate(
            total_atividades=Count('usuario__atividades', distinct=True),
            total_relatos=Count('usuario__relatos', distinct=True),
            total_fotos=Count('usuario__fotos', filter=Q(usuario__fotos__aprovada=True), distinct=True),
        )
    )
    if tipo in ('bolsista', 'cursista'):
        qs = qs.filter(tipo_participacao=tipo)

    eixos_todos = list(Eixo.objects.order_by('descricao', 'id'))
    eixo_ativo_nome = ''
    if eixo:
        if eixo.startswith('c') and eixo[1:] in EIXOS_OFICIAIS:
            cod = eixo[1:]
            nome_of = EIXOS_OFICIAIS[cod][0]
            eixo_obj = _encontrar_eixo_db(cod, nome_of, eixos_todos)
            eixo_ativo_nome = eixo_obj.nome if eixo_obj else nome_of
            if eixo_obj:
                eixo = str(eixo_obj.id)
                qs = qs.filter(eixos__id=eixo_obj.id)
            else:
                qs = qs.none()
        elif eixo.isdigit():
            eixo_id_int = int(eixo)
            eixo_obj = next((e for e in eixos_todos if e.id == eixo_id_int), None)
            if eixo_obj:
                eixo_ativo_nome = eixo_obj.nome
            qs = qs.filter(eixos__id=eixo_id_int)

    # Ordenação estável (sem rankings de atividades/relatos)
    if ordem == 'nome_desc':
        qs = qs.order_by('-usuario__first_name', '-usuario__last_name', 'id')
    elif ordem == 'ingresso_recente':
        qs = qs.order_by('-ano_ingresso', 'usuario__first_name', 'usuario__last_name', 'id')
    elif ordem == 'ingresso_antigo':
        qs = qs.order_by('ano_ingresso', 'usuario__first_name', 'usuario__last_name', 'id')
    else:
        qs = qs.order_by('usuario__first_name', 'usuario__last_name', 'id')

    perfis = list(qs.distinct())

    # Busca tolerante a acentos apenas em campos públicos (nome, eixos, município, instituição)
    termo_norm = normalizar_busca(busca)
    if termo_norm:
        termos = [t for t in termo_norm.split() if t]
        filtrados = []
        for p in perfis:
            nomes_eixos = ' '.join(e.nome for e in p.eixos.all())
            alvo = normalizar_busca(' '.join(filter(None, [
                p.usuario.get_full_name(),
                p.cidade or p.usuario.cidade,
                p.escola,
                nomes_eixos,
            ])))
            if all(t in alvo for t in termos):
                filtrados.append(p)
        perfis = filtrados

    total_resultados = len(perfis)
    paginator = Paginator(perfis, 12)
    page = paginator.get_page(request.GET.get('pagina', 1))

    params_volta = {}
    if busca:
        params_volta['q'] = busca
    if eixo:
        params_volta['eixo'] = eixo
    if tipo != 'todas':
        params_volta['tipo'] = tipo
    if ordem != 'nome':
        params_volta['ordem'] = ordem
    if modo != 'cards':
        params_volta['modo'] = modo
    voltar_query = urlencode(params_volta)

    is_json = (
        request.GET.get('formato') == 'json'
        or request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    )
    if is_json:
        cards_html = ''.join(
            render_to_string(
                'publico/alunas_partials/_card_aluna.html',
                {'p': p, 'voltar_query': voltar_query},
                request=request,
            )
            for p in page.object_list
        )
        return JsonResponse({
            'cards_html': cards_html,
            'total_resultados': total_resultados,
            'exibidas': len(page.object_list),
            'pagina': page.number,
            'total_paginas': paginator.num_pages,
            'tem_proxima': page.has_next(),
            'proxima_pagina': page.next_page_number() if page.has_next() else None,
            'tipo': tipo,
            'eixo': eixo,
            'busca': busca,
            'ordem': ordem,
            'modo': modo,
        })

    return render(request, 'publico/historico.html', {
        'perfis': page.object_list,
        'page': page,
        'total_resultados': total_resultados,
        'eixos': eixos_todos,
        'tipo': tipo,
        'eixo': eixo,
        'eixo_ativo_nome': eixo_ativo_nome,
        'busca': busca,
        'ordem': ordem,
        'modo': modo,
        'voltar_query': voltar_query,
        'filtros_ativos': bool(busca or eixo or tipo != 'todas' or ordem != 'nome'),
    })
