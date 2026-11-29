import logging

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.utils import timezone
from django.views.decorators.http import require_POST
from .models import Noticia, Relato

logger = logging.getLogger(__name__)


@login_required
def publicar_noticia_view(request):
    if not request.user.pode_gerenciar_divulgacao():
        messages.error(request, 'Acesso restrito à coordenação e à equipe de divulgação.')
        return redirect('home')

    noticia_edit = None
    edit_id = request.GET.get('editar') or request.POST.get('noticia_id')
    if edit_id:
        noticia_edit = Noticia.objects.filter(id=edit_id).first()

    if request.method == 'POST':
        titulo = request.POST.get('titulo', '').strip()
        data = request.POST.get('data', '').strip()
        categoria = request.POST.get('categoria', 'eventos').strip()
        conteudo = request.POST.get('conteudo', '').strip()
        imagem_capa = request.FILES.get('imagem_capa')
        remover_capa = request.POST.get('remover_capa') == '1'

        categorias_validas = dict(Noticia.CATEGORIAS)
        if categoria not in categorias_validas:
            categoria = 'eventos'

        if not (titulo and data and conteudo):
            messages.error(request, 'Preencha o título, a data e o conteúdo da notícia.')
        elif noticia_edit:
            noticia_edit.titulo = titulo[:200]
            noticia_edit.data = data
            noticia_edit.categoria = categoria
            noticia_edit.conteudo = conteudo
            if remover_capa and noticia_edit.imagem_capa:
                try:
                    noticia_edit.imagem_capa.delete(save=False)
                except Exception:
                    logger.warning('Erro ao remover capa antiga da notícia %s', noticia_edit.id, exc_info=True)
                noticia_edit.imagem_capa = None
            if imagem_capa:
                noticia_edit.imagem_capa = imagem_capa
            noticia_edit.save()
            messages.success(request, 'Notícia atualizada com sucesso!')
            return redirect('publicar_noticia')
        else:
            Noticia.objects.create(
                titulo=titulo[:200],
                data=data,
                categoria=categoria,
                conteudo=conteudo,
                imagem_capa=imagem_capa,
                autor=request.user,
            )
            messages.success(request, 'Notícia publicada com sucesso!')
            return redirect('publicar_noticia')

    noticias = Noticia.objects.select_related('autor').order_by('-data', '-criado_em')
    return render(request, 'painel/publicar_noticia.html', {
        'noticias': noticias,
        'categorias': Noticia.CATEGORIAS,
        'noticia_edit': noticia_edit,
        'data_hoje': timezone.localdate().isoformat(),
    })


@login_required
def excluir_noticia_view(request, noticia_id):
    if not request.user.pode_gerenciar_divulgacao():
        messages.error(request, 'Acesso restrito à coordenação e à equipe de divulgação.')
        return redirect('home')
    if request.method != 'POST':
        return redirect('publicar_noticia')

    noticia = Noticia.objects.filter(id=noticia_id).first()
    if not noticia:
        return redirect('publicar_noticia')

    if noticia.imagem_capa:
        try:
            noticia.imagem_capa.delete(save=False)
        except Exception:
            logger.warning('Erro ao remover capa da notícia %s', noticia_id, exc_info=True)
    noticia.delete()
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
            messages.success(request, 'Seu relato foi enviado e publicado com sucesso!')
            return redirect('meus_relatos')
        messages.error(request, 'Escreva seu relato antes de publicar.')

    relatos = Relato.objects.filter(autor=request.user).order_by('-criado_em')
    context = {
        'relatos': relatos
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
    """Lista pública de notícias (mais recentes primeiro), com paginação."""
    categoria = request.GET.get('categoria', '')
    qs = Noticia.objects.select_related('autor').order_by('-data', '-criado_em')
    if categoria in dict(Noticia.CATEGORIAS):
        qs = qs.filter(categoria=categoria)
    page = Paginator(qs, 9).get_page(request.GET.get('pagina'))
    return render(request, 'publico/noticias.html', {
        'page': page,
        'categorias': Noticia.CATEGORIAS,
        'categoria_atual': categoria,
    })


def noticia_detalhe_view(request, pk):
    noticia = get_object_or_404(Noticia, pk=pk)
    return render(request, 'publico/noticia_detalhe.html', {'noticia': noticia})
