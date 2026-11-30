"""Trilha estruturada de auditoria para operações administrativas e sensíveis.

Nunca registra senhas, tokens, e-mails completos ou dados pessoais desnecessários.
"""

import logging

audit_logger = logging.getLogger("config.auditoria")


def registrar_auditoria(ator, acao, alvo_tipo, alvo_id, detalhes=""):
    """Registra evento de auditoria com identificador do ator, ação e alvo."""
    ator_id = getattr(ator, "pk", None)
    ator_tipo = getattr(ator, "tipo", "sistema")
    if getattr(ator, "is_superuser", False):
        ator_tipo = "superuser"
    extra = f" detalhes={detalhes}" if detalhes else ""
    audit_logger.info(
        "AUDIT acao=%s ator_id=%s ator_tipo=%s alvo=%s:%s%s",
        acao,
        ator_id,
        ator_tipo,
        alvo_tipo,
        alvo_id,
        extra,
    )
