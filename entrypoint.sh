#!/usr/bin/env bash
set -o errexit

# Garante que o diretório de mídia exista (inclusive quando montado via Persistent Directory)
mkdir -p /app/media

# Aplica migrações no banco de dados configurado (MySQL/PostgreSQL/SQLite)
python manage.py migrate --noinput

# Cria o superusuário inicial (coordenação) apenas se as variáveis forem informadas
python manage.py shell -c "
import os
from apps.usuarios.models import Usuario

email = os.environ.get('DJANGO_SUPERUSER_EMAIL', '').strip()
password = os.environ.get('DJANGO_SUPERUSER_PASSWORD', '')
if not email or not password:
    print('DJANGO_SUPERUSER_EMAIL/PASSWORD nao definidos: superusuario nao criado.')
elif Usuario.objects.filter(email=email).exists():
    print(f'Superusuario {email} ja existe.')
else:
    Usuario.objects.create_superuser(
        username=email,
        email=email,
        password=password,
        tipo='admin',
        first_name='Tatiana',
        last_name='Amaral Sorrentino',
        cargo='Coordenadora do projeto',
    )
    print(f'Superusuario {email} criado com sucesso!')
"

# Sobe o Gunicorn na porta configurada (padrão CapRover: 80)
exec gunicorn config.wsgi:application \
    --bind "0.0.0.0:${PORT:-80}" \
    --workers "${GUNICORN_WORKERS:-3}" \
    --timeout 120 \
    --access-logfile - \
    --error-logfile -
