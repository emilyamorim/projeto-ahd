from django.urls import path

from . import views

urlpatterns = [
    path("painel/fotos/albuns/criar/", views.criar_album_view, name="criar_album"),
    path("painel/fotos/albuns/editar/<int:album_id>/", views.editar_album_view, name="editar_album"),
    path("painel/fotos/albuns/excluir/<int:album_id>/", views.excluir_album_view, name="excluir_album"),
    path("painel/fotos/editar/<int:foto_id>/", views.editar_foto_painel_view, name="editar_foto_painel"),
    path("painel/fotos/moderar/<int:foto_id>/", views.moderar_foto, name="moderar_foto"),
    path("fotos/", views.fotos_publicas_view, name="fotos"),
    path("fotos/album/<int:album_id>/", views.album_detalhe_view, name="album_detalhe"),
    path("minha-area/fotos/", views.minhas_fotos, name="minhas_fotos"),
    path("minha-area/fotos/enviar/", views.enviar_foto, name="enviar_foto"),
    path("minha-area/fotos/excluir/<int:foto_id>/", views.excluir_foto, name="excluir_foto"),
]