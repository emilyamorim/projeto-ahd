from django.db import migrations


EIXOS_MAP = [
    ("01", "Letramento Digital", "Eixo 01"),
    ("02", "Robótica Educacional", "Eixo 02"),
    ("03", "Olimpíadas do Conhecimento", "Eixo 03"),
    ("04", "Eventos para Formação Integral", "Eixo 04"),
    ("05", "Pesquisa Científica", "Eixo 05"),
    ("06", "Acompanhamento das Egressas", "Eixo 06"),
]


def atualizar_nomes_eixos(apps, schema_editor):
    Eixo = apps.get_model("usuarios", "Eixo")
    AlunaPerfil = apps.get_model("usuarios", "AlunaPerfil")

    for codigo, nome_oficial, descricao in EIXOS_MAP:
        nome_antigo = f"Eixo {codigo}"
        antigo = Eixo.objects.filter(nome=nome_antigo).first()
        oficial = Eixo.objects.filter(nome=nome_oficial).first()

        if antigo and not oficial:
            antigo.nome = nome_oficial
            antigo.descricao = descricao
            antigo.save(update_fields=["nome", "descricao"])
        elif antigo and oficial:
            for perfil in AlunaPerfil.objects.filter(eixos=antigo):
                perfil.eixos.add(oficial)
                perfil.eixos.remove(antigo)
            antigo.delete()
            if not oficial.descricao:
                oficial.descricao = descricao
                oficial.save(update_fields=["descricao"])
        elif not oficial:
            Eixo.objects.create(nome=nome_oficial, descricao=descricao)
        elif not oficial.descricao:
            oficial.descricao = descricao
            oficial.save(update_fields=["descricao"])


class Migration(migrations.Migration):

    dependencies = [
        ("usuarios", "0003_usuario_bio_usuario_cargo_usuario_instituicao_and_more"),
    ]

    operations = [
        migrations.RunPython(atualizar_nomes_eixos, migrations.RunPython.noop),
    ]
