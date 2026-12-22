FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=80

WORKDIR /app

# Dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Código da aplicação
COPY . .

# Permissões e diretórios de mídia/estáticos
RUN chmod +x /app/entrypoint.sh \
    && mkdir -p /app/media /app/staticfiles \
    && SECRET_KEY="build-time-collectstatic-only-not-used-at-runtime" \
       DEBUG=False \
       python manage.py collectstatic --noinput

EXPOSE 80

ENTRYPOINT ["/app/entrypoint.sh"]
