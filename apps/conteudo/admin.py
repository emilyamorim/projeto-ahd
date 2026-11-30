from django.contrib import admin
from .models import AtividadeAluna, CategoriaNoticia, Noticia, NoticiaImagem, Relato


class NoticiaImagemInline(admin.TabularInline):
    model = NoticiaImagem
    extra = 0


@admin.register(CategoriaNoticia)
class CategoriaNoticiaAdmin(admin.ModelAdmin):
    list_display = ('nome', 'slug', 'ordem')
    prepopulated_fields = {'slug': ('nome',)}


@admin.register(Noticia)
class NoticiaAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'categoria_obj', 'status', 'destaque', 'data', 'autor')
    list_filter = ('status', 'destaque', 'categoria_obj', 'data')
    search_fields = ('titulo', 'subtitulo', 'resumo', 'conteudo', 'palavras_chave')
    prepopulated_fields = {'slug': ('titulo',)}
    inlines = [NoticiaImagemInline]


admin.site.register(Relato)
admin.site.register(AtividadeAluna)
