import logging
import os

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.http import require_POST

from config.audit import registrar_auditoria
from config.media_utils import otimizar_imagem_upload, validar_imagem_real
from config.ratelimit import excedeu_limite
from .forms import UploadFotoForm
from .models import Album, Foto

logger = logging.getLogger(__name__)

TAMANHO_MAXIMO = 5 * 1024 * 1024
MAX_FOTOS_POR_ENVIO = 10
TIPOS_PERMITIDOS = ("image/jpeg", "image/png", "image/webp")


@login_required
def minhas_fotos(request):
    if request.user.esta_aguardando_aprovacao():
        logout(request)
        messages.warning(request, 'Seu cadastro ainda está em análise pela coordenação. Aguarde a aprovação para acessar sua conta.')
        return redirect('login')

    fotos_qs = Foto.objects.filter(usuario=request.user).select_related("album").order_by("-enviado_em")
    total_fotos = fotos_qs.count()
    paginator = Paginator(fotos_qs, 12)
    page = paginator.get_page(request.GET.get("pagina", 1))
    form = UploadFotoForm(usuario=request.user)
    contexto = {
        "fotos": page.object_list,
        "page": page,
        "form": form,
        "total_fotos": total_fotos,
    }
    return render(request, "aluna/minhas_fotos.html", contexto)


@login_required
@require_POST
def enviar_foto(request):
    if request.user.esta_aguardando_aprovacao():
        logout(request)
        messages.warning(request, 'Seu cadastro ainda está em análise pela coordenação. Aguarde a aprovação para acessar sua conta.')
        return redirect('login')

    eh_divulgacao = request.user.pode_gerenciar_divulgacao()
    destino = "gerenciar_fotos" if (eh_divulgacao and request.POST.get("origem") == "painel") else "minhas_fotos"
    max_fotos = 30 if eh_divulgacao else MAX_FOTOS_POR_ENVIO
    limite_hora = 60 if eh_divulgacao else 20

    if excedeu_limite(
        request,
        "upload_foto",
        limite=limite_hora,
        janela_segundos=3600,
        identificador_extra=f"user:{request.user.pk}",
    ):
        messages.error(request, "Você atingiu o limite temporário de envios de fotos. Tente novamente mais tarde.")
        return redirect(destino)

    album = None
    album_id = (request.POST.get("album") or "").strip()
    if album_id:
        if not album_id.isdigit():
            messages.error(request, "Álbum inválido.")
            return redirect(destino)
        album = get_object_or_404(Album, id=int(album_id))

    arquivos = request.FILES.getlist("imagens")
    if not arquivos:
        messages.error(request, "Selecione ao menos uma foto.")
        return redirect(destino)
    if len(arquivos) > max_fotos:
        messages.error(request, f"Você pode enviar no máximo {max_fotos} fotos por vez.")
        return redirect(destino)

    titulo_base = request.POST.get("titulo", "").strip()
    total_arquivos = len(arquivos)
    enviados = 0
    for idx, arquivo in enumerate(arquivos, start=1):
        if arquivo.content_type not in TIPOS_PERMITIDOS:
            messages.warning(request, f'"{arquivo.name}" foi ignorada: formato não permitido.')
            continue
        if arquivo.size > TAMANHO_MAXIMO:
            messages.warning(request, f'"{arquivo.name}" foi ignorada: maior que 5MB.')
            continue
        valida, erro_img = validar_imagem_real(arquivo)
        if not valida:
            messages.warning(request, f'"{arquivo.name}" foi ignorada: {erro_img}')
            continue

        if titulo_base:
            nome_exibicao = f"{titulo_base} ({idx})" if total_arquivos > 1 else titulo_base
        else:
            stem = os.path.splitext(arquivo.name)[0].replace("_", " ").replace("-", " ").strip()
            nome_exibicao = stem or (album.nome if album else "Foto do projeto")

        arquivo_otimizado = otimizar_imagem_upload(arquivo, max_lado=1280, qualidade=82)
        largura_img, altura_img = None, None
        try:
            from PIL import Image as PilImage
            arquivo_otimizado.seek(0)
            with PilImage.open(arquivo_otimizado) as im_dim:
                largura_img, altura_img = im_dim.size
            arquivo_otimizado.seek(0)
        except Exception:
            try:
                arquivo_otimizado.seek(0)
            except Exception:
                pass

        Foto.objects.create(
            usuario=request.user,
            album=album,
            imagem=arquivo_otimizado,
            largura=largura_img,
            altura=altura_img,
            nome_original=nome_exibicao[:255],
            # Fotos da coordenação e da equipe de divulgação já entram publicadas
            aprovada=eh_divulgacao,
        )
        enviados += 1

    if enviados:
        cache.delete("home_dados_publicos")
        if eh_divulgacao:
            messages.success(request, f"{enviados} foto(s) publicada(s) com sucesso.")
        else:
            messages.success(request, f"{enviados} foto(s) enviada(s)! Elas aparecerão na galeria após a aprovação da coordenação.")
    return redirect(destino)


@login_required
def excluir_foto(request, foto_id):
    if request.user.esta_aguardando_aprovacao():
        logout(request)
        messages.warning(request, 'Seu cadastro ainda está em análise pela coordenação. Aguarde a aprovação para acessar sua conta.')
        return redirect('login')
    if request.method != "POST":
        return redirect("minhas_fotos")

    foto = Foto.objects.filter(id=foto_id, usuario=request.user).first()
    if not foto:
        return redirect("minhas_fotos")

    if foto.imagem:
        try:
            foto.imagem.delete(save=False)
        except Exception:
            logger.warning("Erro ao remover arquivo da foto %s do armazenamento", foto_id, exc_info=True)
    foto.delete()
    cache.delete("home_dados_publicos")
    messages.success(request, "Foto excluída.")
    return redirect("minhas_fotos")

def _coordenacao(user):
    return user.pode_gerenciar_divulgacao()


@login_required
def gerenciar_fotos_view(request):
    if not _coordenacao(request.user):
        messages.error(request, 'Acesso restrito à coordenação.')
        return redirect('home')

    todos_albuns = list(Album.objects.all().order_by('nome'))
    albuns_qs = Album.objects.all().prefetch_related('fotos').order_by('-id')
    pendentes_qs = Foto.objects.filter(aprovada=False, recusada=False).select_related('usuario', 'album').order_by('-enviado_em')
    aprovadas_qs = Foto.objects.filter(aprovada=True).select_related('usuario', 'album').order_by('-enviado_em')

    album_pub_filtro = (request.GET.get('album_pub') or '').strip()
    if album_pub_filtro == 'sem':
        aprovadas_qs = aprovadas_qs.filter(album__isnull=True)
    elif album_pub_filtro.isdigit():
        aprovadas_qs = aprovadas_qs.filter(album_id=int(album_pub_filtro))
    else:
        album_pub_filtro = ''

    albuns_page = Paginator(albuns_qs, 6).get_page(request.GET.get('pag_albuns', 1))
    pendentes_page = Paginator(pendentes_qs, 12).get_page(request.GET.get('pag_pendentes', 1))
    aprovadas_page = Paginator(aprovadas_qs, 16).get_page(request.GET.get('pag_aprovadas', 1))

    context = {
        'todos_albuns': todos_albuns,
        'albuns': albuns_page.object_list,
        'albuns_page': albuns_page,
        'total_albuns': albuns_page.paginator.count,
        'fotos_pendentes': pendentes_page.object_list,
        'pendentes_page': pendentes_page,
        'total_pendentes': pendentes_page.paginator.count,
        'fotos_aprovadas': aprovadas_page.object_list,
        'aprovadas_page': aprovadas_page,
        'total_aprovadas': aprovadas_page.paginator.count,
        'album_pub_filtro': album_pub_filtro,
    }
    return render(request, 'painel/gerenciar_fotos.html', context)


@login_required
@require_POST
def criar_album_view(request):
    if not _coordenacao(request.user):
        messages.error(request, 'Acesso restrito à coordenação.')
        return redirect('home')

    nome = request.POST.get('nome', '').strip()
    if not nome:
        messages.error(request, 'Informe um nome para o álbum.')
        return redirect('gerenciar_fotos')

    Album.objects.create(nome=nome, usuario=request.user)
    messages.success(request, f'Álbum "{nome}" criado com sucesso!')
    return redirect('gerenciar_fotos')


@login_required
@require_POST
def editar_album_view(request, album_id):
    if not _coordenacao(request.user):
        messages.error(request, 'Acesso restrito à coordenação.')
        return redirect('home')

    album = get_object_or_404(Album, id=album_id)
    nome = request.POST.get('nome', '').strip()
    if not nome:
        messages.error(request, 'O nome do álbum não pode ficar vazio.')
        return redirect('gerenciar_fotos')

    album.nome = nome
    album.save(update_fields=['nome'])
    messages.success(request, f'Álbum renomeado para "{nome}".')
    return redirect('gerenciar_fotos')


@login_required
def excluir_album_view(request, album_id):
    if not _coordenacao(request.user):
        messages.error(request, 'Acesso restrito à coordenação.')
        return redirect('home')
    if request.method != 'POST':
        return redirect('gerenciar_fotos')

    album = Album.objects.filter(id=album_id).first()
    if not album:
        return redirect('gerenciar_fotos')

    nome = album.nome
    # Desvincula as fotos antes de apagar o álbum para não perder imagens aprovadas
    album.fotos.update(album=None)
    album.delete()
    messages.success(request, f'Álbum "{nome}" excluído. As fotos continuam salvas sem álbum.')
    return redirect('gerenciar_fotos')


@login_required
def editar_foto_painel_view(request, foto_id):
    """Permite à coordenação renomear uma foto e colocá-la ou movê-la de álbum."""
    if not _coordenacao(request.user):
        messages.error(request, 'Acesso restrito à coordenação.')
        return redirect('home')
    if request.method != 'POST':
        return redirect('gerenciar_fotos')

    foto = Foto.objects.filter(id=foto_id).first()
    if not foto:
        return redirect('gerenciar_fotos')

    titulo = request.POST.get('titulo', '').strip()
    album_id = request.POST.get('album', '').strip()

    if titulo:
        foto.nome_original = titulo[:255]

    if album_id and album_id.isdigit():
        foto.album = Album.objects.filter(id=int(album_id)).first()
    else:
        foto.album = None

    foto.save(update_fields=['nome_original', 'album'])
    messages.success(request, 'Foto atualizada com sucesso!')
    return redirect('gerenciar_fotos')


@login_required
@require_POST
def moderar_foto(request, foto_id):
    """Aprova (publica) ou recusa (com justificativa e e-mail) uma foto enviada por aluna."""
    if not _coordenacao(request.user):
        messages.error(request, 'Acesso restrito à coordenação.')
        return redirect('home')
    foto = get_object_or_404(Foto, id=foto_id)
    if request.POST.get('acao') == 'aprovar':
        titulo = request.POST.get('titulo', '').strip()
        if titulo:
            foto.nome_original = titulo[:255]
        if 'album' in request.POST:
            album_id = request.POST.get('album', '').strip()
            foto.album = Album.objects.filter(id=int(album_id)).first() if (album_id and album_id.isdigit()) else None
        foto.aprovada = True
        foto.recusada = False
        foto.motivo_recusa = ''
        foto.save(update_fields=['nome_original', 'album', 'aprovada', 'recusada', 'motivo_recusa'])
        registrar_auditoria(request.user, 'foto_aprovada', 'Foto', foto.pk)
        cache.delete('home_dados_publicos')
        messages.success(request, 'Foto aprovada e publicada na galeria.')
    elif request.POST.get('acao') == 'recusar':
        motivo = request.POST.get('motivo', '').strip()
        if foto.imagem:
            try:
                foto.imagem.delete(save=False)
            except Exception:
                logger.warning("Não foi possível remover arquivo binário da foto recusada %s.", foto.pk, exc_info=True)
        foto.imagem = None
        foto.aprovada = False
        foto.recusada = True
        foto.motivo_recusa = motivo
        foto.save(update_fields=['imagem', 'aprovada', 'recusada', 'motivo_recusa'])
        registrar_auditoria(request.user, 'foto_recusada', 'Foto', foto.pk)
        cache.delete('home_dados_publicos')
        if foto.usuario.email:
            fotos_url = request.build_absolute_uri(reverse('minhas_fotos'))
            corpo = render_to_string('auth/email_foto_recusada.txt', {
                'nome': foto.usuario.first_name or foto.usuario.username,
                'nome_foto': foto.nome_original or 'Foto enviada',
                'motivo': motivo,
                'fotos_url': fotos_url,
            })
            try:
                send_mail(
                    subject='Aviso sobre a foto enviada — Ampliando Horizontes Digitais',
                    message=corpo,
                    from_email=None,
                    recipient_list=[foto.usuario.email],
                    fail_silently=False,
                )
                messages.success(request, 'Foto recusada e aluna notificada por e-mail.')
            except Exception:
                logger.error('Erro ao enviar e-mail de recusa de foto para %s', foto.usuario.email, exc_info=True)
                messages.success(request, 'Foto recusada com justificativa registrada.')
                messages.warning(request, 'Não foi possível enviar o e-mail de aviso automático.')
        else:
            messages.success(request, 'Foto recusada com justificativa registrada.')
    return redirect('gerenciar_fotos')


def fotos_publicas_view(request):
    """Galeria institucional pública: somente fotos aprovadas, com busca sem acento, filtros, álbuns e API JSON."""
    from urllib.parse import urlencode
    from django.http import JsonResponse
    from apps.conteudo.formatting import normalizar_busca

    busca = request.GET.get('q', '').strip()
    ordem = request.GET.get('ordem', 'recentes').strip()
    if ordem not in ('recentes', 'antigas', 'alfabetica'):
        ordem = 'recentes'
    album_filtro = request.GET.get('album', '').strip()
    ano_filtro = request.GET.get('ano', '').strip()
    modo = request.GET.get('modo', 'albuns').strip()
    if modo not in ('albuns', 'fotos'):
        modo = 'albuns'

    fotos_base = (
        Foto.objects.filter(aprovada=True)
        .exclude(imagem='')
        .select_related('album', 'usuario')
    )
    total_fotos_acervo = fotos_base.count()

    todos_albuns = list(
        Album.objects
        .filter(fotos__aprovada=True)
        .distinct()
        .order_by('nome')
    )
    anos_disponiveis = sorted(
        {d.year for d in fotos_base.dates('enviado_em', 'year')},
        reverse=True,
    )

    qs = fotos_base
    if album_filtro.isdigit():
        qs = qs.filter(album_id=int(album_filtro))
    if ano_filtro.isdigit():
        qs = qs.filter(enviado_em__year=int(ano_filtro))

    if ordem == 'antigas':
        qs = qs.order_by('enviado_em')
    elif ordem == 'alfabetica':
        qs = qs.order_by('nome_original', '-enviado_em')
    else:
        qs = qs.order_by('-enviado_em')

    lista_fotos = list(qs)

    # Busca tolerante a acentuação em título da foto e nome do álbum (nunca em dados privados)
    termo_norm = normalizar_busca(busca)
    if termo_norm:
        termos = [t for t in termo_norm.split() if t]
        filtradas = []
        for f in lista_fotos:
            alvo = normalizar_busca(' '.join(filter(None, [
                f.nome_original,
                f.album.nome if f.album_id else '',
            ])))
            if all(t in alvo for t in termos):
                filtradas.append(f)
        lista_fotos = filtradas

    grupos = {}
    soltas = []
    for f in lista_fotos:
        if f.album_id:
            grupos.setdefault(f.album, []).append(f)
        else:
            soltas.append(f)

    albuns = []
    for album_obj, fs in grupos.items():
        albuns.append({
            'album': album_obj,
            'fotos': fs,
            'capa': fs[0],
            'total_fotos': len(fs),
            'ultima_data': fs[0].enviado_em,
        })

    if ordem == 'alfabetica':
        albuns.sort(key=lambda item: item['album'].nome.lower())

    filtros_ativos = bool(busca or album_filtro or ano_filtro or ordem != 'recentes')

    # Destaque apenas quando há 2+ álbuns, modo álbuns e sem filtros ativos
    album_destaque = None
    albuns_grade = albuns
    if modo == 'albuns' and not filtros_ativos and len(albuns) >= 2:
        album_destaque = albuns[0]
        albuns_grade = albuns[1:]

    params_volta = {}
    if busca:
        params_volta['q'] = busca
    if album_filtro:
        params_volta['album'] = album_filtro
    if ano_filtro:
        params_volta['ano'] = ano_filtro
    if ordem != 'recentes':
        params_volta['ordem'] = ordem
    if modo != 'albuns':
        params_volta['modo'] = modo
    voltar_query = urlencode(params_volta)

    pagina_num = request.GET.get('pagina', 1)
    if modo == 'fotos':
        galeria_page = Paginator(lista_fotos, 24).get_page(pagina_num)
        todas_fotos_exibidas = galeria_page.object_list
        albuns_grade_exibidos = albuns_grade
    else:
        galeria_page = Paginator(albuns_grade, 9).get_page(pagina_num)
        albuns_grade_exibidos = galeria_page.object_list
        todas_fotos_exibidas = lista_fotos

    is_json = (
        request.GET.get('formato') == 'json'
        or request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    )
    if is_json:
        conteudo_html = render_to_string(
            'publico/galeria_partials/_conteudo_galeria.html',
            {
                'album_destaque': album_destaque if galeria_page.number == 1 else None,
                'albuns': albuns,
                'albuns_grade': albuns_grade_exibidos,
                'soltas': soltas if galeria_page.number == 1 else [],
                'todas_fotos': todas_fotos_exibidas,
                'galeria_page': galeria_page,
                'modo': modo,
                'voltar_query': voltar_query,
            },
            request=request,
        )
        return JsonResponse({
            'conteudo_html': conteudo_html,
            'total_albuns': len(albuns),
            'total_fotos': len(lista_fotos),
            'total_acervo': total_fotos_acervo,
            'filtros_ativos': filtros_ativos,
        })

    return render(request, 'publico/fotos.html', {
        'album_destaque': album_destaque if galeria_page.number == 1 else None,
        'albuns': albuns,
        'albuns_grade': albuns_grade_exibidos,
        'soltas': soltas if galeria_page.number == 1 else [],
        'todas_fotos': todas_fotos_exibidas,
        'galeria_page': galeria_page,
        'todos_albuns': todos_albuns,
        'anos_disponiveis': anos_disponiveis,
        'album_filtro': album_filtro,
        'ano_filtro': ano_filtro,
        'busca': busca,
        'ordem': ordem,
        'modo': modo,
        'filtros_ativos': filtros_ativos,
        'total_fotos_acervo': total_fotos_acervo,
        'total_fotos_filtradas': len(lista_fotos),
        'voltar_query': voltar_query,
    })


def album_detalhe_view(request, album_id):
    """Página individual de álbum público: exibe somente fotos aprovadas e retorna 404 se não houver."""
    from urllib.parse import urlencode
    from django.http import Http404

    album = get_object_or_404(Album, id=album_id)
    fotos_qs = (
        Foto.objects.filter(album=album, aprovada=True)
        .exclude(imagem='')
        .select_related('usuario')
        .order_by('-enviado_em')
    )
    total_fotos = fotos_qs.count()
    if not total_fotos:
        raise Http404('Álbum não encontrado ou sem fotografias públicas.')

    album_page = Paginator(fotos_qs, 24).get_page(request.GET.get('pagina', 1))
    fotos = album_page.object_list

    outros_albuns_qs = (
        Album.objects
        .filter(fotos__aprovada=True)
        .exclude(id=album.id)
        .distinct()
        .order_by('-id')[:3]
    )
    albuns_relacionados = []
    for outro in outros_albuns_qs:
        capa = Foto.objects.filter(album=outro, aprovada=True).exclude(imagem='').order_by('-enviado_em').first()
        total = Foto.objects.filter(album=outro, aprovada=True).exclude(imagem='').count()
        if capa:
            albuns_relacionados.append({
                'album': outro,
                'capa': capa,
                'total_fotos': total,
                'ultima_data': capa.enviado_em,
            })

    params_volta = {}
    for k in ('q', 'album', 'ano', 'ordem', 'modo'):
        v = request.GET.get(k, '').strip()
        if v and not (k == 'ordem' and v == 'recentes') and not (k == 'modo' and v == 'albuns'):
            params_volta[k] = v
    voltar_query = urlencode(params_volta)
    voltar_url = reverse('fotos')
    if voltar_query:
        voltar_url = f"{voltar_url}?{voltar_query}"

    return render(request, 'publico/album_detalhe.html', {
        'album': album,
        'fotos': fotos,
        'album_page': album_page,
        'total_fotos': total_fotos,
        'capa': fotos_qs.first(),
        'albuns_relacionados': albuns_relacionados,
        'voltar_url': voltar_url,
        'voltar_query': voltar_query,
        'url_absoluta': request.build_absolute_uri(reverse('album_detalhe', kwargs={'album_id': album.id})),
    })
