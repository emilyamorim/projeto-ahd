import hashlib
import logging

from django.core.cache import cache

logger = logging.getLogger(__name__)


def obter_ip_cliente(request):
    """Obtém o IP real do visitante resistente a spoofing de X-Forwarded-For.

    Atrás de um proxy reverso confiável (Render), o proxy acrescenta o IP real
    do cliente ao final de X-Forwarded-For; ler o primeiro elemento permitiria
    que um cliente falsificasse o cabeçalho.
    """
    xff = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if xff:
        partes = [p.strip() for p in xff.split(",") if p.strip()]
        if partes:
            return partes[-1]
    return request.META.get("REMOTE_ADDR", "unknown")


def _incrementar_chave(chave, limite, janela_segundos):
    atual = cache.get(chave, 0)
    if atual >= limite:
        return True
    cache.set(chave, atual + 1, janela_segundos)
    return False


def excedeu_limite(request, chave_prefixo, limite=10, janela_segundos=900, identificador_extra=None):
    """Incrementa contador por IP (e opcionalmente por conta) no cache."""
    ip = obter_ip_cliente(request)
    chave_ip = f"rl:{chave_prefixo}:ip:{ip}"
    if _incrementar_chave(chave_ip, limite, janela_segundos):
        logger.warning("Rate limit excedido em '%s' para IP %s", chave_prefixo, ip)
        return True

    if identificador_extra:
        digest = hashlib.sha256(str(identificador_extra).strip().lower().encode("utf-8")).hexdigest()[:16]
        chave_id = f"rl:{chave_prefixo}:id:{digest}"
        if _incrementar_chave(chave_id, limite, janela_segundos):
            logger.warning("Rate limit excedido em '%s' para identificador %s", chave_prefixo, digest)
            return True
    return False
