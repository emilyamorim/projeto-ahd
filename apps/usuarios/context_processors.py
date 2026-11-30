from apps.galeria.models import Foto
from apps.usuarios.models import AlunaPerfil


def painel_contadores(request):
    """Fornece contadores reais de pendências para a sidebar do Painel da Coordenação."""
    user = getattr(request, 'user', None)
    if (
        not user
        or not user.is_authenticated
        or not getattr(user, 'eh_coordenacao', False)
        or not request.path.startswith('/painel/')
    ):
        return {}

    return {
        'sidebar_cadastros_pendentes': AlunaPerfil.objects.filter(is_aprovada=False).count(),
        'sidebar_fotos_pendentes': Foto.objects.filter(aprovada=False, recusada=False).count(),
    }
