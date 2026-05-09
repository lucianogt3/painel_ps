import sys
import asyncio
from pathlib import Path

# Adicionar o diretório atual ao path
sys.path.insert(0, str(Path(__file__).parent))

from playwright.async_api import async_playwright
from robots.clinux import login_clinux, coletar_todos_exames_periodo
from datetime import datetime, timedelta

async def testar_clinux():
    print("=== TESTANDO CLINUX ===")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        if await login_clinux(page):
            print("Login OK!")
            data_fim = datetime.now().strftime("%d/%m/%Y")
            data_inicio = (datetime.now() - timedelta(days=7)).strftime("%d/%m/%Y")
            print(f"Buscando exames de {data_inicio} a {data_fim}")
            
            exames = await coletar_todos_exames_periodo(page, data_inicio, data_fim)
            print(f"\nTotal de exames encontrados: {len(exames)}")
            
            if exames:
                print("\nPrimeiros 5 exames:")
                for i, e in enumerate(exames[:5]):
                    print(f"{i+1}. Protocolo: {e.get('protocolo')}")
                    print(f"   Paciente: {e.get('paciente')}")
                    print(f"   Procedimento: {e.get('procedimento_raw')}")
                    print()
        else:
            print("Falha no login")
        
        input("Pressione Enter para fechar...")
        await browser.close()

asyncio.run(testar_clinux())
