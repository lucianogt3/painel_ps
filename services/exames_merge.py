from collections import defaultdict
from datetime import datetime


def chave_exame(ex):
    protocolo = str(ex.get("protocolo", "")).strip()
    nome = str(ex.get("exame", ex.get("procedimento_raw", ""))).strip().upper()

    return f"{protocolo}::{nome}"


def merge_exames(exames_anteriores, exames_novos):
    """
    Mantém histórico completo:
    - não duplica exame
    - atualiza status
    - adiciona exames/protocolos novos
    """

    exames_anteriores = exames_anteriores or []
    exames_novos = exames_novos or []

    mapa = {}

    # antigos
    for ex in exames_anteriores:
        mapa[chave_exame(ex)] = ex

    # novos sobrescrevem status
    for novo in exames_novos:
        chave = chave_exame(novo)

        antigo = mapa.get(chave)

        if antigo:
            antigo.update(novo)
            antigo["ultima_atualizacao"] = datetime.now().isoformat()
            mapa[chave] = antigo
        else:
            novo["primeira_vez"] = datetime.now().isoformat()
            novo["ultima_atualizacao"] = datetime.now().isoformat()
            mapa[chave] = novo

    resultado = list(mapa.values())

    resultado.sort(
        key=lambda x: (
            str(x.get("protocolo", "")),
            str(x.get("exame", x.get("procedimento_raw", "")))
        )
    )

    return resultado


def agrupar_por_protocolo(exames):
    protocolos = defaultdict(list)

    for ex in exames or []:
        prot = str(ex.get("protocolo", "SEM_PROTOCOLO"))
        protocolos[prot].append(ex)

    retorno = []

    for protocolo, lista in protocolos.items():
        retorno.append({
            "protocolo": protocolo,
            "quantidade_exames": len(lista),
            "exames": lista
        })

    return retorno


def recalcular_status_geral(exames_lab, exames_img):
    todos = (exames_lab or []) + (exames_img or [])

    if not todos:
        return "SEM_EXAME_SOLICITADO"

    pendentes = 0
    liberados = 0

    for ex in todos:
        st = str(ex.get("status", "")).upper()

        if st in [
            "PROCESSANDO",
            "PENDENTE",
            "AGUARDANDO",
            "TEM_EXAME_PENDENTE",
            "IMAGEM_AGUARDANDO_LAUDO",
            "IMAGEM_EM_ANDAMENTO",
            "NAO-LAUDADO",
        ]:
            pendentes += 1

        elif st in [
            "LIBERADO",
            "ASSINADO",
            "TUDO_LIBERADO",
            "IMAGEM_LAUDO_LIBERADO",
        ]:
            liberados += 1

    if pendentes and liberados:
        return "LIBERADO_PARCIALMENTE"

    if pendentes:
        return "AGUARDANDO_EXAME"

    if liberados:
        return "AGUARDANDO_DESFECHO"

    return "AGUARDANDO_EXAME"
