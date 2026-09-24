import re
from config import URL_PAINEL_PS
from utils import normalizar, detectar_protocolo


def parece_lixo_painel(texto: str) -> bool:
    t = normalizar(texto)

    bloqueados = [
        "DOR TORACICA",
        "DOR TORÃƒÂCICA",
        "AFFEGO SAUDE",
        "AFFEGO SAÃƒÅ¡DE",
        "BRADESCO SAUDE",
        "BRADESCO SAÃƒÅ¡DE",
        "UNIMED",
        "IPASGO",
        "SAUDE CAIXA",
        "SAÃƒÅ¡DE CAIXA",
        "PRONTO SOCORRO",
        "CONVENIO",
        "CONVÃƒÅ NIO",
        "PARTICULAR",
    ]

    return any(x in t for x in bloqueados)


async def coletar_painel_ps(page) -> list[dict]:
    await page.goto(URL_PAINEL_PS, wait_until="domcontentloaded", timeout=60000)

    try:
        await page.wait_for_load_state("networkidle", timeout=15000)
    except Exception:
        pass

    try:
        linhas = await page.locator("table tbody tr").evaluate_all(
            """rows => rows.map((row, index) => ({
                index: index + 1,
                texto: row.innerText || "",
                colunas: Array.from(row.querySelectorAll("td")).map(td => (td.innerText || "").trim())
            }))"""
        )
    except Exception:
        linhas = []

    pacientes = []

    for item in linhas:
        colunas = item.get("colunas", [])
        texto_linha = item.get("texto", "")

        if not texto_linha or len(texto_linha.strip()) < 5:
            continue

        local = colunas[0].strip() if len(colunas) > 0 else ""
        entrada = colunas[1].strip() if len(colunas) > 1 else ""
        paciente = colunas[6].strip() if len(colunas) > 6 else ""
        convenio = colunas[7].strip() if len(colunas) > 7 else ""
        medico = colunas[8].strip() if len(colunas) > 8 else ""

        if not paciente or parece_lixo_painel(paciente):
            continue

        if not re.search(r"[A-Za-zÃƒâ‚¬-ÃƒÂ¿]", paciente):
            continue

        pacientes.append({
            "paciente": paciente,
            "local": local,
            "entrada_ps": entrada,
            "medico": medico,
            "convenio": convenio,
            "status_pendencia": "-",
            "protocolo": detectar_protocolo(texto_linha),
            "texto_linha": texto_linha,
            "colunas": colunas,
        })

    return pacientes