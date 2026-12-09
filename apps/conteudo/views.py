import logging
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import get_user_model, logout
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from config.media_utils import otimizar_imagem_upload
from .formatting import normalizar_busca
from .models import AtividadeAluna, CategoriaNoticia, Noticia, NoticiaImagem, Relato

Usuario = get_user_model()

logger = logging.getLogger(__name__)

CATEGORIAS_PADRAO = [
    ('Eventos', 'eventos'),
    ('Olimpíadas', 'olimpiadas'),
    ('Oficinas', 'oficinas'),
    ('Conquistas', 'conquistas'),
    ('Pesquisa', 'pesquisa'),
    ('Avisos', 'avisos'),
]

ORDENS_VALIDAS = ('recentes', 'antigas', 'alfabetica')
STATUS_VALIDOS = {'rascunho', 'agendada', 'publicada', 'arquivada'}
NOTICIAS_POR_PAGINA = 6


def _garantir_categorias_padrao():
    if not CategoriaNoticia.objects.exists():
        for idx, (nome, slug) in enumerate(CATEGORIAS_PADRAO):
            CategoriaNoticia.objects.get_or_create(slug=slug, defaults={'nome': nome, 'ordem': idx})


def _gerar_slug_unico(nome, ignorar_id=None):
    base = slugify(nome) or 'categoria'
    slug = base[:85]
    i = 2
    while CategoriaNoticia.objects.filter(slug=slug).exclude(id=ignorar_id).exists():
        slug = f"{base[:80]}-{i}"
        i += 1
    return slug


def _filtro_publicadas_q(prefixo=''):
    hoje = timezone.localdate()
    return Q(**{f'{prefixo}status': 'publicada'}) | Q(
        **{f'{prefixo}status': 'agendada', f'{prefixo}data__lte': hoje}
    )


def _ordenar_noticias_qs(qs, ordem):
    if ordem == 'antigas':
        return qs.order_by('data', 'criado_em')
    if ordem == 'alfabetica':
        return qs.order_by('titulo', '-data')
    return qs.order_by('-data', '-criado_em')


def _filtrar_noticias_publicas(qs, categoria='', busca='', ordem='recentes'):
    if categoria:
        qs = qs.filter(Q(categoria_obj__slug=categoria) | Q(categoria=categoria))

    qs = _ordenar_noticias_qs(qs, ordem)

    termo_norm = normalizar_busca(busca)
    if not termo_norm:
        return list(qs)

    termos = [t for t in termo_norm.split() if t]
    resultados = []
    for n in qs:
        blocos_texto = ' '.join(filter(None, [
            n.titulo,
            n.subtitulo,
            n.resumo,
            n.conteudo,
            n.palavras_chave,
            n.nome_categoria,
            n.nome_autor,
        ]))
        alvo_norm = normalizar_busca(blocos_texto)
        if all(t in alvo_norm for t in termos):
            resultados.append(n)
    return resultados


def _selecionar_noticia_destaque(qs_publicadas):
    destaque = qs_publicadas.filter(destaque=True).order_by('-data', '-criado_em').first()
    if destaque:
        return destaque
    return qs_publicadas.order_by('-data', '-criado_em').first()


def _montar_query_retorno(request):
    params = {}
    for chave in ('categoria', 'busca', 'ordem'):
        val = request.GET.get(chave, '').strip()
        if val and not (chave == 'ordem' and val == 'recentes'):
            params[chave] = val
    return urlencode(params)


@login_required
def publicar_noticia_view(request):
    if not request.user.pode_gerenciar_divulgacao():
        messages.error(request, 'Acesso restrito à coordenação e à equipe de divulgação.')
        return redirect('home')

    _garantir_categorias_padrao()

    noticia_edit = None
    edit_id = request.GET.get('editar') or request.POST.get('noticia_id')
    if edit_id and str(edit_id).isdigit():
        noticia_edit = (
            Noticia.objects.select_related('categoria_obj')
            .prefetch_related('galeria')
            .filter(id=int(edit_id))
            .first()
        )

    if request.method == 'POST':
        titulo = request.POST.get('titulo', '').strip()
        subtitulo = request.POST.get('subtitulo', '').strip()
        resumo = request.POST.get('resumo', '').strip()
        data = request.POST.get('data', '').strip()
        categoria_id = request.POST.get('categoria', '').strip()
        conteudo = request.POST.get('conteudo', '').strip()
        palavras_chave = request.POST.get('palavras_chave', '').strip()
        meta_description = request.POST.get('meta_description', '').strip()
        alt_capa = request.POST.get('alt_capa', '').strip()
        legenda_capa = request.POST.get('legenda_capa', '').strip()
        creditos_capa = request.POST.get('creditos_capa', '').strip()
        status = request.POST.get('status', 'publicada').strip()
        if status not in STATUS_VALIDOS:
            status = 'publicada'
        destaque = request.POST.get('destaque') == '1'
        imagem_capa = request.FILES.get('imagem_capa')
        remover_capa = request.POST.get('remover_capa') == '1'
        galeria_arquivos = request.FILES.getlist('galeria_imagens')
        galeria_legenda = request.POST.get('galeria_legenda', '').strip()
        galeria_creditos = request.POST.get('galeria_creditos', '').strip()

        categoria_obj = None
        if categoria_id.isdigit():
            categoria_obj = CategoriaNoticia.objects.filter(id=int(categoria_id)).first()
        if not categoria_obj:
            categoria_obj = CategoriaNoticia.objects.first()

        categoria_slug = categoria_obj.slug if categoria_obj else 'eventos'

        if not (titulo and data and conteudo):
            messages.error(request, 'Preencha o título, a data e o conteúdo da notícia.')
        elif noticia_edit:
            noticia_edit.titulo = titulo[:200]
            noticia_edit.subtitulo = subtitulo[:255]
            noticia_edit.resumo = resumo
            noticia_edit.data = data
            noticia_edit.categoria = categoria_slug
            noticia_edit.categoria_obj = categoria_obj
            noticia_edit.conteudo = conteudo
            noticia_edit.palavras_chave = palavras_chave[:255]
            noticia_edit.meta_description = meta_description[:160]
            noticia_edit.alt_capa = alt_capa[:200]
            noticia_edit.legenda_capa = legenda_capa[:240]
            noticia_edit.creditos_capa = creditos_capa[:160]
            noticia_edit.status = status
            noticia_edit.destaque = destaque
            if remover_capa and noticia_edit.imagem_capa:
                try:
                    noticia_edit.imagem_capa.delete(save=False)
                except Exception:
                    logger.warning('Erro ao remover capa antiga da notícia %s', noticia_edit.id, exc_info=True)
                noticia_edit.imagem_capa = None
            if imagem_capa:
                noticia_edit.imagem_capa = otimizar_imagem_upload(imagem_capa, max_lado=1600, qualidade=84)
            noticia_edit.save()

            ordem_atual = noticia_edit.galeria.count()
            for idx, arq in enumerate(galeria_arquivos[:10]):
                NoticiaImagem.objects.create(
                    noticia=noticia_edit,
                    imagem=otimizar_imagem_upload(arq, max_lado=1600, qualidade=82),
                    legenda=galeria_legenda[:240],
                    creditos=galeria_creditos[:160],
                    alt=galeria_legenda[:200] or noticia_edit.titulo[:200],
                    ordem=ordem_atual + idx,
                )

            cache.delete('home_dados_publicos')
            messages.success(request, 'Notícia atualizada com sucesso!')
            return redirect('publicar_noticia')
        else:
            nova = Noticia.objects.create(
                titulo=titulo[:200],
                subtitulo=subtitulo[:255],
                resumo=resumo,
                data=data,
                categoria=categoria_slug,
                categoria_obj=categoria_obj,
                conteudo=conteudo,
                palavras_chave=palavras_chave[:255],
                meta_description=meta_description[:160],
                alt_capa=alt_capa[:200],
                legenda_capa=legenda_capa[:240],
                creditos_capa=creditos_capa[:160],
                status=status,
                destaque=destaque,
                imagem_capa=otimizar_imagem_upload(imagem_capa, max_lado=1600, qualidade=84) if imagem_capa else None,
                autor=request.user,
            )
            for idx, arq in enumerate(galeria_arquivos[:10]):
                NoticiaImagem.objects.create(
                    noticia=nova,
                    imagem=otimizar_imagem_upload(arq, max_lado=1600, qualidade=82),
                    legenda=galeria_legenda[:240],
                    creditos=galeria_creditos[:160],
                    alt=galeria_legenda[:200] or nova.titulo[:200],
                    ordem=idx,
                )

            cache.delete('home_dados_publicos')
            if status == 'rascunho':
                messages.success(request, 'Rascunho salvo com sucesso! Use o botão de pré-visualização para revisar.')
            elif status == 'agendada':
                messages.success(request, 'Notícia agendada com sucesso!')
            else:
                messages.success(request, 'Notícia publicada com sucesso!')
            return redirect('publicar_noticia')

    noticias_qs = (
        Noticia.objects.select_related('autor', 'categoria_obj')
        .prefetch_related('galeria')
        .order_by('-destaque', '-data', '-criado_em')
    )
    noticias_page = Paginator(noticias_qs, 10).get_page(request.GET.get('pagina', 1))
    categorias = CategoriaNoticia.objects.annotate(total_noticias=Count('noticias')).order_by('ordem', 'nome')
    return render(request, 'painel/publicar_noticia.html', {
        'noticias': noticias_page.object_list,
        'noticias_page': noticias_page,
        'total_noticias': noticias_page.paginator.count,
        'categorias': categorias,
        'noticia_edit': noticia_edit,
        'status_choices': Noticia.STATUS_CHOICES,
        'data_hoje': timezone.localdate().isoformat(),
    })


@login_required
@require_POST
def alternar_destaque_noticia_view(request, noticia_id):
    if not request.user.pode_gerenciar_divulgacao():
        messages.error(request, 'Acesso restrito à coordenação e à equipe de divulgação.')
        return redirect('home')

    noticia = Noticia.objects.filter(id=noticia_id).first()
    if not noticia:
        return redirect('publicar_noticia')

    noticia.destaque = not noticia.destaque
    noticia.save()
    cache.delete('home_dados_publicos')
    if noticia.destaque:
        messages.success(request, f'"{noticia.titulo}" definida como notícia em destaque.')
    else:
        messages.success(request, f'"{noticia.titulo}" removida do destaque principal.')
    return redirect('publicar_noticia')


@login_required
@require_POST
def excluir_imagem_noticia_view(request, imagem_id):
    if not request.user.pode_gerenciar_divulgacao():
        messages.error(request, 'Acesso restrito à coordenação e à equipe de divulgação.')
        return redirect('home')

    img = NoticiaImagem.objects.select_related('noticia').filter(id=imagem_id).first()
    if not img:
        return redirect('publicar_noticia')

    noticia_id = img.noticia_id
    if img.imagem:
        try:
            img.imagem.delete(save=False)
        except Exception:
            logger.warning('Erro ao remover imagem de galeria %s', imagem_id, exc_info=True)
    img.delete()
    messages.success(request, 'Imagem removida da galeria da notícia.')
    return redirect(f"{reverse('publicar_noticia')}?editar={noticia_id}")


@login_required
def criar_categoria_noticia_view(request):
    if not request.user.pode_gerenciar_divulgacao():
        messages.error(request, 'Acesso restrito à coordenação e à equipe de divulgação.')
        return redirect('home')
    if request.method != 'POST':
        return redirect('publicar_noticia')

    nome = request.POST.get('nome', '').strip()
    if not nome:
        messages.error(request, 'Informe um nome para a categoria.')
        return redirect('publicar_noticia')
    if CategoriaNoticia.objects.filter(nome__iexact=nome).exists():
        messages.error(request, f'Já existe uma categoria chamada "{nome}".')
        return redirect('publicar_noticia')

    CategoriaNoticia.objects.create(nome=nome[:80], slug=_gerar_slug_unico(nome))
    messages.success(request, f'Categoria "{nome}" criada com sucesso!')
    return redirect('publicar_noticia')


@login_required
def editar_categoria_noticia_view(request, categoria_id):
    if not request.user.pode_gerenciar_divulgacao():
        messages.error(request, 'Acesso restrito à coordenação e à equipe de divulgação.')
        return redirect('home')
    if request.method != 'POST':
        return redirect('publicar_noticia')

    cat = CategoriaNoticia.objects.filter(id=categoria_id).first()
    if not cat:
        return redirect('publicar_noticia')

    nome = request.POST.get('nome', '').strip()
    if not nome:
        messages.error(request, 'O nome da categoria não pode ficar vazio.')
        return redirect('publicar_noticia')
    if CategoriaNoticia.objects.filter(nome__iexact=nome).exclude(id=cat.id).exists():
        messages.error(request, f'Já existe outra categoria chamada "{nome}".')
        return redirect('publicar_noticia')

    cat.nome = nome[:80]
    cat.slug = _gerar_slug_unico(nome, ignorar_id=cat.id)
    cat.save(update_fields=['nome', 'slug'])
    cat.noticias.update(categoria=cat.slug)
    messages.success(request, f'Categoria renomeada para "{nome}".')
    return redirect('publicar_noticia')


@login_required
def excluir_categoria_noticia_view(request, categoria_id):
    if not request.user.pode_gerenciar_divulgacao():
        messages.error(request, 'Acesso restrito à coordenação e à equipe de divulgação.')
        return redirect('home')
    if request.method != 'POST':
        return redirect('publicar_noticia')

    cat = CategoriaNoticia.objects.filter(id=categoria_id).first()
    if not cat:
        return redirect('publicar_noticia')

    nome = cat.nome
    cat.delete()
    messages.success(request, f'Categoria "{nome}" excluída. As notícias continuam publicadas.')
    return redirect('publicar_noticia')


@login_required
def excluir_noticia_view(request, noticia_id):
    if not request.user.pode_gerenciar_divulgacao():
        messages.error(request, 'Acesso restrito à coordenação e à equipe de divulgação.')
        return redirect('home')
    if request.method != 'POST':
        return redirect('publicar_noticia')

    noticia = Noticia.objects.prefetch_related('galeria').filter(id=noticia_id).first()
    if not noticia:
        return redirect('publicar_noticia')

    if noticia.imagem_capa:
        try:
            noticia.imagem_capa.delete(save=False)
        except Exception:
            logger.warning('Erro ao remover capa da notícia %s', noticia_id, exc_info=True)
    for img in noticia.galeria.all():
        if img.imagem:
            try:
                img.imagem.delete(save=False)
            except Exception:
                logger.warning('Erro ao remover foto da galeria da notícia %s', noticia_id, exc_info=True)
    noticia.delete()
    cache.delete('home_dados_publicos')
    messages.success(request, 'Notícia excluída.')
    return redirect('publicar_noticia')


@login_required
def meus_relatos_view(request):
    if request.user.tipo != 'aluna':
        messages.error(request, 'Página restrita para alunas.')
        return redirect('home')
    if request.user.esta_aguardando_aprovacao():
        logout(request)
        messages.warning(request, 'Seu cadastro ainda está em análise pela coordenação. Aguarde a aprovação para acessar sua conta.')
        return redirect('login')

    if request.method == 'POST':
        conteudo = request.POST.get('conteudo', '').strip()
        if conteudo:
            Relato.objects.create(
                autor=request.user,
                conteudo=conteudo
            )
            cache.delete('home_dados_publicos')
            messages.success(request, 'Seu relato foi enviado e publicado com sucesso!')
            return redirect('meus_relatos')
        messages.error(request, 'Escreva seu relato antes de publicar.')

    relatos_qs = Relato.objects.filter(autor=request.user).order_by('-criado_em')
    relatos_page = Paginator(relatos_qs, 10).get_page(request.GET.get('pagina', 1))
    context = {
        'relatos': relatos_page.object_list,
        'page': relatos_page,
        'total_relatos': relatos_page.paginator.count,
    }
    return render(request, 'aluna/meus_relatos.html', context)


@login_required
@require_POST
def editar_relato_view(request, relato_id):
    if request.user.tipo != 'aluna':
        messages.error(request, 'Página restrita para alunas.')
        return redirect('home')
    if request.user.esta_aguardando_aprovacao():
        logout(request)
        messages.warning(request, 'Seu cadastro ainda está em análise pela coordenação. Aguarde a aprovação para acessar sua conta.')
        return redirect('login')

    relato = get_object_or_404(Relato, id=relato_id, autor=request.user)
    conteudo = request.POST.get('conteudo', '').strip()
    if not conteudo:
        messages.error(request, 'O relato não pode ficar vazio.')
        return redirect('meus_relatos')

    relato.conteudo = conteudo
    relato.save(update_fields=['conteudo'])
    messages.success(request, 'Relato atualizado com sucesso!')
    return redirect('meus_relatos')


@login_required
@require_POST
def excluir_relato_view(request, relato_id):
    if request.user.tipo != 'aluna':
        messages.error(request, 'Página restrita para alunas.')
        return redirect('home')
    if request.user.esta_aguardando_aprovacao():
        logout(request)
        messages.warning(request, 'Seu cadastro ainda está em análise pela coordenação. Aguarde a aprovação para acessar sua conta.')
        return redirect('login')

    relato = get_object_or_404(Relato, id=relato_id, autor=request.user)
    relato.delete()
    messages.success(request, 'Relato excluído.')
    return redirect('meus_relatos')


def noticias_publicas_view(request):
    """Portal editorial público de notícias com busca, filtros, ordenação, destaque e API JSON."""
    _garantir_categorias_padrao()

    categoria = request.GET.get('categoria', '').strip()
    busca = request.GET.get('busca', '').strip()
    ordem = request.GET.get('ordem', 'recentes').strip()
    if ordem not in ORDENS_VALIDAS:
        ordem = 'recentes'

    qs_base = Noticia.objects.publicadas().select_related('autor', 'categoria_obj')
    total_geral = qs_base.count()

    categorias = (
        CategoriaNoticia.objects
        .annotate(total_noticias=Count('noticias', filter=_filtro_publicadas_q('noticias__')))
        .filter(total_noticias__gt=0)
        .order_by('ordem', 'nome')
    )

    filtros_ativos = bool(categoria or busca)
    noticia_destaque = None
    if not filtros_ativos and total_geral > 0 and ordem == 'recentes':
        noticia_destaque = _selecionar_noticia_destaque(qs_base)

    qs_grade = qs_base
    if noticia_destaque:
        qs_grade = qs_grade.exclude(pk=noticia_destaque.pk)

    lista_filtrada = _filtrar_noticias_publicas(
        qs_grade,
        categoria=categoria,
        busca=busca,
        ordem=ordem,
    )
    total_resultados = len(lista_filtrada) + (1 if noticia_destaque else 0)

    paginator = Paginator(lista_filtrada, NOTICIAS_POR_PAGINA)
    page = paginator.get_page(request.GET.get('pagina', 1))

    voltar_query = _montar_query_retorno(request)
    is_json = (
        request.GET.get('formato') == 'json'
        or request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    )

    if is_json:
        cards_html = ''.join(
            render_to_string(
                'publico/noticias_partials/_card_noticia.html',
                {'n': n, 'voltar_query': voltar_query},
                request=request,
            )
            for n in page.object_list
        )
        destaque_html = ''
        if noticia_destaque and page.number == 1:
            destaque_html = render_to_string(
                'publico/noticias_partials/_featured_noticia.html',
                {'noticia': noticia_destaque, 'voltar_query': voltar_query},
                request=request,
            )
        return JsonResponse({
            'cards_html': cards_html,
            'destaque_html': destaque_html,
            'tem_destaque': bool(noticia_destaque),
            'total_resultados': total_resultados,
            'total_grade': len(lista_filtrada),
            'total_geral': total_geral,
            'pagina': page.number,
            'total_paginas': paginator.num_pages,
            'tem_proxima': page.has_next(),
            'proxima_pagina': page.next_page_number() if page.has_next() else None,
            'filtros_ativos': filtros_ativos,
            'ordem': ordem,
            'categoria': categoria,
            'busca': busca,
        })

    return render(request, 'publico/noticias.html', {
        'page': page,
        'noticia_destaque': noticia_destaque,
        'categorias': categorias,
        'categoria_atual': categoria,
        'busca_atual': busca,
        'ordem_atual': ordem,
        'filtros_ativos': filtros_ativos,
        'total_geral': total_geral,
        'total_resultados': total_resultados,
        'total_grade': len(lista_filtrada),
        'voltar_query': voltar_query,
    })


def _pode_visualizar_noticia(request, noticia):
    if noticia.esta_publicada_publicamente:
        return True, False
    if request.user.is_authenticated and request.user.pode_gerenciar_divulgacao():
        return True, True
    return False, False


def _buscar_relacionadas(noticia, limite=3):
    qs_pub = (
        Noticia.objects.publicadas()
        .exclude(pk=noticia.pk)
        .select_related('autor', 'categoria_obj')
    )
    escolhidas = []
    ids_usados = {noticia.pk}

    # 1. Mesma categoria
    if noticia.categoria_obj_id:
        for item in qs_pub.filter(categoria_obj_id=noticia.categoria_obj_id).order_by('-data', '-criado_em')[:limite]:
            escolhidas.append(item)
            ids_usados.add(item.pk)

    # 2. Palavras-chave em comum
    if len(escolhidas) < limite and noticia.lista_palavras_chave:
        q_kw = Q()
        for kw in noticia.lista_palavras_chave[:5]:
            q_kw |= Q(palavras_chave__icontains=kw) | Q(titulo__icontains=kw)
        for item in qs_pub.exclude(pk__in=ids_usados).filter(q_kw).order_by('-data', '-criado_em')[: limite - len(escolhidas)]:
            escolhidas.append(item)
            ids_usados.add(item.pk)

    # 3. Mais recentes como complemento
    if len(escolhidas) < limite:
        for item in qs_pub.exclude(pk__in=ids_usados).order_by('-data', '-criado_em')[: limite - len(escolhidas)]:
            escolhidas.append(item)
            ids_usados.add(item.pk)

    return escolhidas


def noticia_detalhe_pk_view(request, pk):
    """Rota legada /noticias/<pk>/ redireciona permanentemente para /noticias/<slug>/."""
    noticia = get_object_or_404(Noticia, pk=pk)
    permitido, modo_preview = _pode_visualizar_noticia(request, noticia)
    if not permitido:
        raise Http404('Notícia não encontrada.')
    url = noticia.get_absolute_url()
    qs_str = request.META.get('QUERY_STRING', '')
    if qs_str:
        url = f'{url}?{qs_str}'
    return redirect(url, permanent=not modo_preview)


def noticia_detalhe_slug_view(request, slug):
    noticia = get_object_or_404(
        Noticia.objects.select_related('autor', 'categoria_obj').prefetch_related('galeria'),
        slug=slug,
    )
    permitido, modo_preview = _pode_visualizar_noticia(request, noticia)
    if not permitido:
        raise Http404('Notícia não encontrada.')

    relacionadas = _buscar_relacionadas(noticia, limite=3)

    # Navegação cronológica entre notícias publicadas
    qs_pub = Noticia.objects.publicadas().exclude(pk=noticia.pk)
    noticia_anterior = (
        qs_pub.filter(Q(data__lt=noticia.data) | Q(data=noticia.data, criado_em__lt=noticia.criado_em))
        .order_by('-data', '-criado_em')
        .first()
    )
    noticia_proxima = (
        qs_pub.filter(Q(data__gt=noticia.data) | Q(data=noticia.data, criado_em__gt=noticia.criado_em))
        .order_by('data', 'criado_em')
        .first()
    )

    voltar_query = _montar_query_retorno(request)
    voltar_url = reverse('noticias')
    if voltar_query:
        voltar_url = f'{voltar_url}?{voltar_query}'

    url_absoluta = request.build_absolute_uri(noticia.get_absolute_url())
    galeria_fotos = list(noticia.galeria.all())
    artigo_curto = len(noticia.conteudo or '') < 900

    return render(request, 'publico/noticia_detalhe.html', {
        'noticia': noticia,
        'modo_preview': modo_preview,
        'relacionadas': relacionadas,
        'noticia_anterior': noticia_anterior,
        'noticia_proxima': noticia_proxima,
        'voltar_url': voltar_url,
        'url_absoluta': url_absoluta,
        'galeria_fotos': galeria_fotos,
        'artigo_curto': artigo_curto,
    })


def sitemap_xml_view(request):
    """Sitemap XML dinâmico contendo páginas públicas e notícias publicadas."""
    base = f"{request.scheme}://{request.get_host()}"
    rotas_fixas = [
        ('/', 'weekly', '1.0'),
        (reverse('noticias'), 'daily', '0.9'),
        (reverse('historico'), 'weekly', '0.8'),
        (reverse('fotos'), 'weekly', '0.8'),
        (reverse('sobre'), 'monthly', '0.7'),
        (reverse('privacidade'), 'yearly', '0.3'),
        (reverse('termos'), 'yearly', '0.3'),
    ]

    linhas = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for caminho, freq, prio in rotas_fixas:
        linhas.append(
            f'  <url><loc>{base}{caminho}</loc><changefreq>{freq}</changefreq><priority>{prio}</priority></url>'
        )

    for noticia in Noticia.objects.publicadas().only('slug', 'atualizado_em', 'data').order_by('-data'):
        lastmod = (noticia.atualizado_em.date() if noticia.atualizado_em else noticia.data).isoformat()
        linhas.append(
            f'  <url><loc>{base}{noticia.get_absolute_url()}</loc>'
            f'<lastmod>{lastmod}</lastmod><changefreq>monthly</changefreq><priority>0.8</priority></url>'
        )

    linhas.append('</urlset>')
    return HttpResponse('\n'.join(linhas), content_type='application/xml; charset=utf-8')


def robots_txt_view(request):
    """Arquivo robots.txt liberando páginas públicas e protegendo rotas internas."""
    sitemap_url = request.build_absolute_uri(reverse('sitemap_xml'))
    conteudo = '\n'.join([
        'User-agent: *',
        'Allow: /',
        'Disallow: /admin/',
        'Disallow: /painel/',
        'Disallow: /minha-area/',
        f'Sitemap: {sitemap_url}',
        '',
    ])
    return HttpResponse(conteudo, content_type='text/plain; charset=utf-8')


@login_required
def minhas_atividades_view(request):
    if request.user.tipo != 'aluna':
        messages.error(request, 'Página restrita para alunas.')
        return redirect('home')
    if request.user.esta_aguardando_aprovacao():
        logout(request)
        messages.warning(request, 'Seu cadastro ainda está em análise pela coordenação. Aguarde a aprovação para acessar sua conta.')
        return redirect('login')

    if request.method == 'POST':
        titulo = request.POST.get('titulo', '').strip()
        tipo = request.POST.get('tipo', 'curso').strip()
        data = request.POST.get('data', '').strip()
        descricao = request.POST.get('descricao', '').strip()

        if tipo not in dict(AtividadeAluna.TIPOS):
            tipo = 'curso'

        if titulo and data:
            AtividadeAluna.objects.create(
                aluna=request.user,
                titulo=titulo[:160],
                tipo=tipo,
                data=data,
                descricao=descricao,
                criado_por=request.user,
            )
            messages.success(request, 'Atividade adicionada ao seu histórico!')
            return redirect('minhas_atividades')
        messages.error(request, 'Preencha pelo menos o título e a data da atividade.')

    atividades_qs = AtividadeAluna.objects.filter(aluna=request.user)
    atividades_page = Paginator(atividades_qs, 10).get_page(request.GET.get('pagina', 1))
    return render(request, 'aluna/minhas_atividades.html', {
        'atividades': atividades_page.object_list,
        'page': atividades_page,
        'total_atividades': atividades_page.paginator.count,
        'tipos': AtividadeAluna.TIPOS,
        'data_hoje': timezone.localdate().isoformat(),
    })


@login_required
def editar_atividade_view(request, atividade_id):
    if request.user.tipo != 'aluna':
        messages.error(request, 'Página restrita para alunas.')
        return redirect('home')
    if request.user.esta_aguardando_aprovacao():
        logout(request)
        messages.warning(request, 'Seu cadastro ainda está em análise pela coordenação. Aguarde a aprovação para acessar sua conta.')
        return redirect('login')
    if request.method != 'POST':
        return redirect('minhas_atividades')

    atividade = AtividadeAluna.objects.filter(id=atividade_id, aluna=request.user).first()
    if not atividade:
        return redirect('minhas_atividades')

    titulo = request.POST.get('titulo', '').strip()
    tipo = request.POST.get('tipo', atividade.tipo).strip()
    data = request.POST.get('data', '').strip()
    descricao = request.POST.get('descricao', '').strip()

    if tipo not in dict(AtividadeAluna.TIPOS):
        tipo = atividade.tipo
    if not titulo or not data:
        messages.error(request, 'Título e data são obrigatórios.')
        return redirect('minhas_atividades')

    atividade.titulo = titulo[:160]
    atividade.tipo = tipo
    atividade.data = data
    atividade.descricao = descricao
    atividade.save(update_fields=['titulo', 'tipo', 'data', 'descricao'])
    messages.success(request, 'Atividade atualizada!')
    return redirect('minhas_atividades')


@login_required
def excluir_atividade_view(request, atividade_id):
    if request.user.tipo != 'aluna':
        messages.error(request, 'Página restrita para alunas.')
        return redirect('home')
    if request.user.esta_aguardando_aprovacao():
        logout(request)
        messages.warning(request, 'Seu cadastro ainda está em análise pela coordenação. Aguarde a aprovação para acessar sua conta.')
        return redirect('login')
    if request.method != 'POST':
        return redirect('minhas_atividades')

    atividade = AtividadeAluna.objects.filter(id=atividade_id, aluna=request.user).first()
    if atividade:
        atividade.delete()
        messages.success(request, 'Atividade excluída.')
    return redirect('minhas_atividades')


@login_required
def adicionar_atividade_aluna_painel_view(request, usuario_id):
    if not request.user.eh_coordenacao():
        messages.error(request, 'Acesso restrito à coordenação.')
        return redirect('home')
    if request.method != 'POST':
        return redirect('gerenciar_alunas')

    aluna = Usuario.objects.filter(id=usuario_id, tipo='aluna').first()
    if not aluna:
        return redirect('gerenciar_alunas')

    titulo = request.POST.get('titulo', '').strip()
    tipo = request.POST.get('tipo', 'curso').strip()
    data = request.POST.get('data', '').strip()
    descricao = request.POST.get('descricao', '').strip()

    if tipo not in dict(AtividadeAluna.TIPOS):
        tipo = 'curso'
    if not titulo or not data:
        messages.error(request, 'Preencha o título e a data da atividade.')
        return redirect('gerenciar_alunas')

    AtividadeAluna.objects.create(
        aluna=aluna,
        titulo=titulo[:160],
        tipo=tipo,
        data=data,
        descricao=descricao,
        criado_por=request.user,
    )
    messages.success(request, f'Atividade adicionada ao histórico de {aluna.get_full_name() or aluna.username}!')
    return redirect('gerenciar_alunas')
