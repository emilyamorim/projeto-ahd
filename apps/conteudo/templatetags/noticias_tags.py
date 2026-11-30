from django import template
from apps.conteudo.formatting import normalizar_busca, renderizar_conteudo_noticia

register = template.Library()

_CATEGORIA_MAP = {
    'avisos': 'avisos',
    'aviso': 'avisos',
    'editais': 'avisos',
    'conquistas': 'conquistas',
    'conquista': 'conquistas',
    'premiacoes': 'conquistas',
    'eventos': 'eventos',
    'evento': 'eventos',
    'oficinas': 'oficinas',
    'oficina': 'oficinas',
    'robotica': 'oficinas',
    'olimpiadas': 'olimpiadas',
    'olimpiada': 'olimpiadas',
    'pesquisa': 'pesquisa',
    'pesquisas': 'pesquisa',
    'ciencia': 'pesquisa',
}


@register.filter(name='render_noticia')
def render_noticia(value):
    """Renderiza conteúdo editorial sanitizado em HTML semântico."""
    return renderizar_conteudo_noticia(value)


@register.filter(name='placeholder_categoria')
def placeholder_categoria(slug_ou_nome):
    """Normaliza a categoria para um dos 6 tipos de ilustração SVG (ou 'geral')."""
    chave = normalizar_busca(slug_ou_nome)
    if chave in _CATEGORIA_MAP:
        return _CATEGORIA_MAP[chave]
    for prefixo, destino in _CATEGORIA_MAP.items():
        if prefixo in chave:
            return destino
    return 'geral'
