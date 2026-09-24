import re
import unicodedata
from datetime import datetime, timedelta


def normalizar(texto: str) -> str:
    texto = str(texto or "")
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = re.sub(r"\s+", " ", texto)
    return texto.strip().upper()


def iniciais_do_nome_completo(nome: str) -> str:
    ignorar = {"DE", "DA", "DO", "DOS", "DAS", "E"}
    partes = []

    for p in normalizar(nome).split():
        if p in ignorar:
            continue
        partes.append(p[0])

    return " ".join(partes)


def iniciais_compativeis(iniciais_ps: str, nome_completo: str) -> bool:
    return normalizar(iniciais_ps) == iniciais_do_nome_completo(nome_completo)


def hora_para_minutos(hora: str):
    try:
        m = re.search(r"(\d{2}):(\d{2})", str(hora or ""))
        if not m:
            return None
        return int(m.group(1)) * 60 + int(m.group(2))
    except Exception:
        return None


def inferir_datetime_entrada_ps(hora_entrada: str):
    try:
        entrada_min = hora_para_minutos(hora_entrada)
        if entrada_min is None:
            return None

        agora = datetime.now()

        entrada_dt = datetime.combine(
            agora.date(),
            datetime.strptime(hora_entrada[:5], "%H:%M").time()
        )

        agora_min = agora.hour * 60 + agora.minute

        if entrada_min > agora_min + 120:
            entrada_dt -= timedelta(days=1)

        return entrada_dt

    except Exception:
        return None


def detectar_protocolo(texto: str) -> str:
    t = normalizar(texto)

    if "DOR TORACICA" in t or "DOR TORÃCICA" in t:
        return "DOR_TORACICA"

    if "AVC" in t:
        return "AVC"

    if "SEPSE" in t:
        return "SEPSE"

    if "ECG" in t:
        return "ECG"

    return ""


def gerar_chave_painel(paciente: str, entrada: str, local: str):
    return f"{normalizar(paciente)}|{entrada}|{normalizar(local)}"


def agora():
    return datetime.now()