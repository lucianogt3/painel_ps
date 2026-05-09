import os
from pathlib import Path
from dotenv import load_dotenv

# Carrega variÃ¡veis do arquivo .env na RAIZ do projeto
BASE_DIR = Path(__file__).resolve().parent.parent  # Volta uma pasta para a raiz
load_dotenv(BASE_DIR / ".env")

DATABASE_PATH = BASE_DIR / "instance" / "monitor_ps.db"

URL_PAINEL_PS = "https://sistemas.hcorgoias.com.br/painel/painel_ps.php"
URL_HEMOLABOR = "https://resultexames.hemolabor.com.br/LaboratorioWeb/indexLaboratorio.jsp"
URL_CLINUX = "https://web.clinux.com.br/dicomvix/hcor/"

INTERVALO_PAINEL_SEGUNDOS = int(os.getenv("INTERVALO_PAINEL_SEGUNDOS", "60"))
INTERVALO_EXAMES_SEGUNDOS = 180

HEMO_LOGIN = os.getenv("HEMO_LOGIN", "")
HEMO_SENHA = os.getenv("HEMO_SENHA", "")
CLINUX_LOGIN = os.getenv("CLINUX_LOGIN", "")
CLINUX_SENHA = os.getenv("CLINUX_SENHA", "")

# DiretÃ³rios
DEBUG_DIR = BASE_DIR / "debug"
PRINT_DIR = DEBUG_DIR / "prints"
PDF_DIR = BASE_DIR / "pdfs"

# Cria diretÃ³rios se nÃ£o existirem
DEBUG_DIR.mkdir(parents=True, exist_ok=True)
PRINT_DIR.mkdir(parents=True, exist_ok=True)
PDF_DIR.mkdir(parents=True, exist_ok=True)
(BASE_DIR / "instance").mkdir(parents=True, exist_ok=True)

print(f"ðŸ“ DEBUG_DIR: {DEBUG_DIR}")
print(f"ðŸ“ PDF_DIR: {PDF_DIR}")
print(f"ðŸ“ Instance: {BASE_DIR / 'instance'}")
print(f"ðŸ” HEMO_LOGIN: {HEMO_LOGIN}")
print(f"ðŸ” CLINUX_LOGIN: {CLINUX_LOGIN}")