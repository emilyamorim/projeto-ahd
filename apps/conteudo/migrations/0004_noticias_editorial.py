from django.db import migrations, models
import django.db.models.deletion
from django.utils.text import slugify


def popular_slugs_noticias(apps, schema_editor):
    Noticia = apps.get_model('conteudo', 'Noticia')
    usados = set()
    for noticia in Noticia.objects.all().order_by('id'):
        base = (slugify(noticia.titulo or '') or f'noticia-{noticia.id}')[:200]
        candidato = base
        idx = 2
        while candidato in usados or Noticia.objects.filter(slug=candidato).exclude(pk=noticia.pk).exists():
            candidato = f'{base[:192]}-{idx}'
            idx += 1
        usados.add(candidato)
        noticia.slug = candidato
        noticia.save(update_fields=['slug'])


def reverter_slugs(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    # Necessário no PostgreSQL (Render): esta migração combina AddField,
    # RunPython (UPDATE em conteudo_noticia) e AlterField (UNIQUE em slug).
    # Em uma única transação atômica, o PostgreSQL rejeita o ALTER TABLE com
    # "cannot ALTER TABLE because it has pending trigger events".
    atomic = False

    dependencies = [
        ('conteudo', '0003_atividade_aluna'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='categorianoticia',
            options={'ordering': ['ordem', 'nome']},
        ),
        migrations.AlterModelOptions(
            name='noticia',
            options={'ordering': ['-data', '-criado_em']},
        ),
        migrations.AddField(
            model_name='categorianoticia',
            name='cor',
            field=models.CharField(blank=True, default='', max_length=20),
        ),
        migrations.AddField(
            model_name='categorianoticia',
            name='descricao',
            field=models.CharField(blank=True, default='', max_length=200),
        ),
        migrations.AddField(
            model_name='categorianoticia',
            name='icone',
            field=models.CharField(blank=True, default='', max_length=40),
        ),
        migrations.AddField(
            model_name='categorianoticia',
            name='ordem',
            field=models.PositiveSmallIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='noticia',
            name='alt_capa',
            field=models.CharField(blank=True, default='', max_length=200),
        ),
        migrations.AddField(
            model_name='noticia',
            name='atualizado_em',
            field=models.DateTimeField(auto_now=True),
        ),
        migrations.AddField(
            model_name='noticia',
            name='creditos_capa',
            field=models.CharField(blank=True, default='', max_length=160),
        ),
        migrations.AddField(
            model_name='noticia',
            name='destaque',
            field=models.BooleanField(db_index=True, default=False),
        ),
        migrations.AddField(
            model_name='noticia',
            name='legenda_capa',
            field=models.CharField(blank=True, default='', max_length=240),
        ),
        migrations.AddField(
            model_name='noticia',
            name='meta_description',
            field=models.CharField(blank=True, default='', max_length=160),
        ),
        migrations.AddField(
            model_name='noticia',
            name='palavras_chave',
            field=models.CharField(blank=True, default='', max_length=255),
        ),
        migrations.AddField(
            model_name='noticia',
            name='resumo',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='noticia',
            name='slug',
            field=models.SlugField(blank=True, default='', max_length=220),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='noticia',
            name='status',
            field=models.CharField(
                choices=[
                    ('rascunho', 'Rascunho'),
                    ('agendada', 'Agendada'),
                    ('publicada', 'Publicada'),
                    ('arquivada', 'Arquivada'),
                ],
                db_index=True,
                default='publicada',
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name='noticia',
            name='subtitulo',
            field=models.CharField(blank=True, default='', max_length=255),
        ),
        migrations.AlterField(
            model_name='noticia',
            name='data',
            field=models.DateField(db_index=True),
        ),
        migrations.RunPython(popular_slugs_noticias, reverter_slugs),
        migrations.AlterField(
            model_name='noticia',
            name='slug',
            field=models.SlugField(blank=True, max_length=220, unique=True),
        ),
        migrations.CreateModel(
            name='NoticiaImagem',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('imagem', models.ImageField(upload_to='noticias/galeria/')),
                ('alt', models.CharField(blank=True, default='', max_length=200)),
                ('legenda', models.CharField(blank=True, default='', max_length=240)),
                ('creditos', models.CharField(blank=True, default='', max_length=160)),
                ('ordem', models.PositiveSmallIntegerField(default=0)),
                ('criado_em', models.DateTimeField(auto_now_add=True)),
                (
                    'noticia',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='galeria',
                        to='conteudo.noticia',
                    ),
                ),
            ],
            options={
                'ordering': ['ordem', 'id'],
            },
        ),
    ]
