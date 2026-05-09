# test_buscar_paciente.py
import sys
import asyncio
from pathlib import Path

backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

from config import HEMO_LOGIN, HEMO_SENHA, CLINUX_LOGIN, CLINUX_SENHA
from robots.hemolabor import login_hemolabor, coletar_atendimentos_hemolabor
from robots.clinux import login_clinux, coletar_exames_clinux
from playwright.async_api import async_playwright

async def test_buscar_todos_atendimentos():
    print("=" * 60)
    print("BUSCANDO TODOS OS ATENDIMENTOS DO HEMOLABOR")
    print("=" * 60)
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(ignore_https_errors=True)
        page = await context.new_page()
        
        # Login
        sucesso = await login_hemolabor(page)
        if not sucesso:
            print("❌ Login falhou")
            await browser.close()
            return
        
        # Coleta todos os atendimentos
        print("\n📋 Coletando atendimentos...")
        atendimentos = await coletar_atendimentos_hemolabor(page)
        
        print(f"\n📊 ENCONTRADOS {len(atendimentos)} ATENDIMENTOS:")
        print("-" * 60)
        
        for i, a in enumerate(atendimentos[:10], 1):  # Mostra até 10
            print(f"{i}. Paciente: {a.get('paciente', 'N/A')}")
            print(f"   Iniciais: {a.get('iniciais', 'N/A')}")
            print(f"   Data/Hora: {a.get('data', '')} {a.get('hora', '')}")
            print(f"   Médico: {a.get('medico', 'N/A')}")
            print(f"   Protocolo: {a.get('numero_atendimento', 'N/A')}")
            print("-" * 40)
        
        await browser.close()

async def test_clinux_buscar_exames():
    print("\n" + "=" * 60)
    print("BUSCANDO EXAMES DO CLINUX")
    print("=" * 60)
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(ignore_https_errors=True)
        page = await context.new_page()
        
        sucesso = await login_clinux(page)
        if not sucesso:
            print("❌ Login Clinux falhou")
            await browser.close()
            return
        
        # Tenta buscar exames sem filtro específico
        print("\n📋 Coletando exames do Clinux...")
        
        # Força um filtro com data atual
        from datetime import datetime
        from robots.clinux import aplicar_filtro_clinux, coletar_exames_clinux
        
        paciente_teste = {
            "paciente": "D P B C",  # Qualquer paciente
            "entrada_ps": datetime.now().strftime("%H:%M"),
            "medico": ""
        }
        
        await aplicar_filtro_clinux(page, paciente_teste)
        exames = await coletar_exames_clinux(page)
        
        print(f"\n📊 ENCONTRADOS {len(exames)} EXAMES:")
        for e in exames[:10]:
            print(f"   Paciente: {e.get('paciente', 'N/A')}")
            print(f"   Iniciais: {e.get('iniciais', 'N/A')}")
            print(f"   Status: {e.get('status', 'N/A')}")
            print(f"   Protocolo: {e.get('protocolo', 'N/A')}")
            print("-" * 40)
        
        await browser.close()

if __name__ == "__main__":
    print("\n🔍 ESCOLHA UMA OPÇÃO:")
    print("1 - Buscar todos atendimentos do Hemolabor")
    print("2 - Buscar exames do Clinux")
    print("3 - Ambos")
    
    opcao = input("Opção (1/2/3): ")
    
    if opcao in ["1", "3"]:
        asyncio.run(test_buscar_todos_atendimentos())
    if opcao in ["2", "3"]:
        asyncio.run(test_clinux_buscar_exames())