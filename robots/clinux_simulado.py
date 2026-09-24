async def login_clinux(*args, **kwargs):
    print("ℹ️ Clinux simulado: login ignorado.")
    return True


async def consultar_clinux_para_paciente(*args, **kwargs):
    return {
        "status": "NAO_CONSULTADO",
        "status_imagem": "NAO_CONSULTADO",
        "exames": [],
        "todos_exames": [],
        "paciente_nome_imagem": "",
        "protocolo_clinux": "",
        "observacao": "Clinux simulado"
    }


async def coletar_todos_exames_periodo(*args, **kwargs):
    return []