import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)

URL_PAINEL_PS = os.getenv("URL_PAINEL_PS", "https://sistemas.hcorgoias.com.br/painel/painel_ps.php")
URL_HEMOLABOR = os.getenv("URL_HEMOLABOR", "https://resultexames.hemolabor.com.br/LaboratorioWeb/indexLaboratorio.jsp")
URL_CLINUX = os.getenv("URL_CLINUX", "https://web.clinux.com.br/solicitante/hcor/login")

HEMO_LOGIN = os.getenv("HEMO_LOGIN", "")
HEMO_SENHA = os.getenv("HEMO_SENHA", "")
CLINUX_LOGIN = os.getenv("CLINUX_LOGIN", "")
CLINUX_SENHA = os.getenv("CLINUX_SENHA", "")

INTERVALO_PAINEL_SEGUNDOS = int(os.getenv("INTERVALO_PAINEL_SEGUNDOS", "60"))
INTERVALO_EXAMES_SEGUNDOS = int(os.getenv("INTERVALO_EXAMES_SEGUNDOS", "300"))

DEBUG_DIR = BASE_DIR / "debug"
PDF_DIR = BASE_DIR / "pdfs"
PRINT_DIR = BASE_DIR / "prints"
INSTANCE_DIR = BASE_DIR / "instance"

DEBUG_DIR.mkdir(exist_ok=True)
PDF_DIR.mkdir(exist_ok=True)
PRINT_DIR.mkdir(exist_ok=True)
INSTANCE_DIR.mkdir(exist_ok=True)

DATABASE_URL = f"sqlite:///{INSTANCE_DIR / 'painel_ps.db'}"
DATABASE_PATH = str(INSTANCE_DIR / "painel_ps.db")

print(f"DEBUG_DIR: {DEBUG_DIR}")
print(f"PDF_DIR: {PDF_DIR}")
print(f"PRINT_DIR: {PRINT_DIR}")
print(f"Instance: {INSTANCE_DIR}")
print(f"HEMO_LOGIN: {HEMO_LOGIN}")
print(f"CLINUX_LOGIN: {CLINUX_LOGIN}")