"""
URLs do app de conteúdo.

Por enquanto vazio — as rotas serão adicionadas
quando as views do backend forem implementadas.
"""

from django.urls import path
from . import views

urlpatterns = [
    path("noticias/", views.noticias_publicas_view, name="noticias"),
    path("noticias/<int:pk>/", views.noticia_detalhe_view, name="noticia_detalhe"),
    path("painel/noticias/excluir/<int:noticia_id>/", views.excluir_noticia_view, name="excluir_noticia"),
    path("minha-area/relatos/", views.meus_relatos_view, name="meus_relatos"),
    path("minha-area/relatos/editar/<int:relato_id>/", views.editar_relato_view, name="editar_relato"),
    path("minha-area/relatos/excluir/<int:relato_id>/", views.excluir_relato_view, name="excluir_relato"),
]