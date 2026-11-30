from django.core.cache import cache


def obter_ip_cliente(request):
    """Obtém o IP real do visitante respeitando o proxy reverso do Render."""
    xff = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def excedeu_limite(request, chave_prefixo, limite=10, janela_segundos=900):
    """Incrementa contador por IP no cache e retorna True se exceder o limite."""
    ip = obter_ip_cliente(request)
    chave = f"rl:{chave_prefixo}:{ip}"
    atual = cache.get(chave, 0)
    if atual >= limite:
        return True
    cache.set(chave, atual + 1, janela_segundos)
    return False
