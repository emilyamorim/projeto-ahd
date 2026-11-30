import io
import os

from django.core.files.uploadedfile import InMemoryUploadedFile
from PIL import Image, ImageOps

FORMATOS_IMAGEM_PERMITIDOS = {"JPEG", "PNG", "WEBP"}
MAX_PIXELS_IMAGEM = 40_000_000  # ~40 MP para prevenir decompression bombs


def validar_imagem_real(arquivo):
    """Valida o conteúdo binário real da imagem (não confia só em extensão/MIME).

    Retorna (True, None) se válida ou (False, mensagem_erro) se inválida/corrompida.
    """
    if not arquivo:
        return False, "Arquivo vazio."
    try:
        arquivo.seek(0)
        with Image.open(arquivo) as img:
            fmt = (img.format or "").upper()
            if fmt not in FORMATOS_IMAGEM_PERMITIDOS:
                return False, "Formato de imagem não permitido. Use JPG, PNG ou WEBP."
            largura, altura = img.size
            if largura <= 0 or altura <= 0 or (largura * altura) > MAX_PIXELS_IMAGEM:
                return False, "Dimensões da imagem inválidas ou muito grandes."
            img.verify()
        arquivo.seek(0)
        return True, None
    except Exception:
        try:
            arquivo.seek(0)
        except Exception:
            pass
        return False, "Arquivo de imagem inválido ou corrompido."


def otimizar_imagem_upload(arquivo, max_lado=1280, qualidade=82):
    """Redimensiona e converte um arquivo de imagem enviado para WebP otimizado.

    Corrige orientação EXIF (fotos de celular), remove metadados EXIF/GPS na
    re-codificação WebP, limita o maior lado a `max_lado` e devolve um
    InMemoryUploadedFile pronto para salvar no Django/S3.
    """
    if not arquivo:
        return arquivo
    try:
        arquivo.seek(0)
        img = Image.open(arquivo)
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            img = img.convert("RGBA")
        else:
            img = img.convert("RGB")

        img.thumbnail((max_lado, max_lado), Image.Resampling.LANCZOS)

        buf = io.BytesIO()
        img.save(buf, format="WEBP", quality=qualidade, method=5)
        tamanho = buf.tell()
        buf.seek(0)

        stem = os.path.splitext(os.path.basename(arquivo.name))[0] or "imagem"
        return InMemoryUploadedFile(
            file=buf,
            field_name=getattr(arquivo, "field_name", None),
            name=f"{stem}.webp",
            content_type="image/webp",
            size=tamanho,
            charset=None,
        )
    except Exception:
        try:
            arquivo.seek(0)
        except Exception:
            pass
        return arquivo
