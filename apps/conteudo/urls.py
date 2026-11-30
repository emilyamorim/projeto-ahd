"""
URLs do app de conteúdo (notícias, categorias, relatos e atividades).
"""

from django.urls import path
from . import views

urlpatterns = [
    path("noticias/", views.noticias_publicas_view, name="noticias"),
    path("noticias/<int:pk>/", views.noticia_detalhe_pk_view, name="noticia_detalhe"),
    path("noticias/<slug:slug>/", views.noticia_detalhe_slug_view, name="noticia_detalhe_slug"),
    path("painel/noticias/excluir/<int:noticia_id>/", views.excluir_noticia_view, name="excluir_noticia"),
    path("painel/noticias/destaque/<int:noticia_id>/", views.alternar_destaque_noticia_view, name="alternar_destaque_noticia"),
    path("painel/noticias/galeria/excluir/<int:imagem_id>/", views.excluir_imagem_noticia_view, name="excluir_imagem_noticia"),
    path("painel/noticias/categorias/criar/", views.criar_categoria_noticia_view, name="criar_categoria_noticia"),
    path("painel/noticias/categorias/editar/<int:categoria_id>/", views.editar_categoria_noticia_view, name="editar_categoria_noticia"),
    path("painel/noticias/categorias/excluir/<int:categoria_id>/", views.excluir_categoria_noticia_view, name="excluir_categoria_noticia"),
    path("minha-area/relatos/", views.meus_relatos_view, name="meus_relatos"),
    path("minha-area/relatos/editar/<int:relato_id>/", views.editar_relato_view, name="editar_relato"),
    path("minha-area/relatos/excluir/<int:relato_id>/", views.excluir_relato_view, name="excluir_relato"),
    path("minha-area/atividades/", views.minhas_atividades_view, name="minhas_atividades"),
    path("minha-area/atividades/editar/<int:atividade_id>/", views.editar_atividade_view, name="editar_atividade"),
    path("minha-area/atividades/excluir/<int:atividade_id>/", views.excluir_atividade_view, name="excluir_atividade"),
    path("painel/alunas/atividade/<int:usuario_id>/", views.adicionar_atividade_aluna_painel_view, name="adicionar_atividade_aluna_painel"),
]
