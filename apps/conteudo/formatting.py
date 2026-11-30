"""
Utilitários de formatação editorial segura (anti-XSS) e busca normalizada
para o módulo de notícias do Ampliando Horizontes Digitais.
"""

import re
import unicodedata
from django.utils.html import escape
from django.utils.safestring import mark_safe

_LINK_RE = re.compile(r'\[([^\]]+)\]\(([^)\s]+)\)')
_BOLD_RE = re.compile(r'\*\*(.+?)\*\*')
_ITALIC_RE = re.compile(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)')
_ORDERED_RE = re.compile(r'^\d+\.\s+(.*)$')
_UNORDERED_RE = re.compile(r'^[-*•]\s+(.*)$')


def normalizar_busca(texto: str) -> str:
    """Remove acentos e converte para minúsculas para busca tolerante a acentuação."""
    if not texto:
        return ''
    decomp = unicodedata.normalize('NFKD', str(texto))
    sem_acentos = ''.join(ch for ch in decomp if not unicodedata.combining(ch))
    return sem_acentos.lower().strip()


def texto_plano(texto: str) -> str:
    """Remove marcações simples (markdown leve) para resumos e cálculo de tempo de leitura."""
    if not texto:
        return ''
    s = str(texto)
    s = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1', s)
    s = re.sub(r'^#{1,6}\s+', '', s, flags=re.MULTILINE)
    s = re.sub(r'^>\s?', '', s, flags=re.MULTILINE)
    s = re.sub(r'^[-*•]\s+', '', s, flags=re.MULTILINE)
    s = re.sub(r'^\d+\.\s+', '', s, flags=re.MULTILINE)
    s = s.replace('**', '').replace('*', '')
    s = re.sub(r'\s+', ' ', s).strip()
    return s


def _sanitizar_url(url: str) -> str:
    """Permite apenas URLs seguras (http, https, mailto ou caminhos relativos locais)."""
    u = url.strip()
    lower = u.lower()
    if lower.startswith(('http://', 'https://', 'mailto:')):
        return u
    if lower.startswith('/') and not lower.startswith('//'):
        return u
    return ''


def _formatar_inline(linha: str) -> str:
    """Escapa HTML e aplica formatação inline segura: links, negrito e itálico."""
    escaped = escape(linha)

    def _substituir_link(match):
        label = match.group(1)
        href = _sanitizar_url(match.group(2))
        if not href:
            return label
        ext = href.startswith(('http://', 'https://'))
        attrs = ' target="_blank" rel="noopener noreferrer"' if ext else ''
        return f'<a href="{href}"{attrs}>{label}</a>'

    escaped = _LINK_RE.sub(_substituir_link, escaped)
    escaped = _BOLD_RE.sub(r'<strong>\1</strong>', escaped)
    escaped = _ITALIC_RE.sub(r'<em>\1</em>', escaped)
    return escaped


def renderizar_conteudo_noticia(texto: str) -> str:
    """
    Converte conteúdo editorial em HTML semântico sanitizado:
    - ## / ### -> subtítulos h2 / h3
    - > ... -> bloco de citação estilizado
    - - / * / • -> lista não ordenada
    - 1. -> lista ordenada
    - **negrito**, *itálico*, [texto](https://...)
    Todo HTML bruto do usuário é escapado antes de qualquer conversão.
    """
    if not texto:
        return ''

    linhas = str(texto).replace('\r\n', '\n').replace('\r', '\n').split('\n')
    blocos = []
    i = 0
    total = len(linhas)

    while i < total:
        linha = linhas[i].strip()

        if not linha:
            i += 1
            continue

        # Subtítulos H2 e H3
        if linha.startswith('### '):
            blocos.append(f'<h3>{_formatar_inline(linha[4:].strip())}</h3>')
            i += 1
            continue
        if linha.startswith('## '):
            blocos.append(f'<h2>{_formatar_inline(linha[3:].strip())}</h2>')
            i += 1
            continue

        # Bloco de citação (> ...)
        if linha.startswith('>'):
            citacao_linhas = []
            while i < total and linhas[i].strip().startswith('>'):
                conteudo_q = linhas[i].strip()[1:].strip()
                if conteudo_q:
                    citacao_linhas.append(_formatar_inline(conteudo_q))
                i += 1
            if citacao_linhas:
                blocos.append(
                    '<blockquote class="noticia-quote"><p>'
                    + '<br>'.join(citacao_linhas)
                    + '</p></blockquote>'
                )
            continue

        # Lista não ordenada
        if _UNORDERED_RE.match(linha):
            itens = []
            while i < total and _UNORDERED_RE.match(linhas[i].strip()):
                m = _UNORDERED_RE.match(linhas[i].strip())
                itens.append(f'<li>{_formatar_inline(m.group(1))}</li>')
                i += 1
            blocos.append('<ul>' + ''.join(itens) + '</ul>')
            continue

        # Lista ordenada
        if _ORDERED_RE.match(linha):
            itens = []
            while i < total and _ORDERED_RE.match(linhas[i].strip()):
                m = _ORDERED_RE.match(linhas[i].strip())
                itens.append(f'<li>{_formatar_inline(m.group(1))}</li>')
                i += 1
            blocos.append('<ol>' + ''.join(itens) + '</ol>')
            continue

        # Parágrafo normal (agrupa linhas consecutivas até linha vazia ou bloco especial)
        paragrafo = []
        while i < total:
            atual = linhas[i].strip()
            if (
                not atual
                or atual.startswith(('## ', '### ', '>'))
                or _UNORDERED_RE.match(atual)
                or _ORDERED_RE.match(atual)
            ):
                break
            paragrafo.append(_formatar_inline(atual))
            i += 1
        if paragrafo:
            blocos.append('<p>' + '<br>'.join(paragrafo) + '</p>')

    return mark_safe('\n'.join(blocos))
