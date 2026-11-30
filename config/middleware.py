"""Middleware de cabeçalhos de segurança HTTP e controle de cache em rotas privadas."""


class SegurancaHttpMiddleware:
    """Adiciona Permissions-Policy, CSP-Report-Only e Cache-Control: no-store em rotas privadas."""

    PREFIXOS_PRIVADOS = ("/minha-area/", "/painel/", "/redefinir-senha/")
    CSP_REPORT_ONLY = (
        "default-src 'self'; "
        "img-src 'self' data: blob: https:; "
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com https://cdn.jsdelivr.net; "
        "font-src 'self' data: https://fonts.gstatic.com https://cdn.jsdelivr.net; "
        "script-src 'self' 'unsafe-inline'; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "frame-ancestors 'none'; "
        "form-action 'self'"
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        response.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=(), payment=()",
        )
        response.setdefault(
            "Content-Security-Policy-Report-Only",
            self.CSP_REPORT_ONLY,
        )

        if request.path.startswith(self.PREFIXOS_PRIVADOS):
            response["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response["Pragma"] = "no-cache"

        return response
