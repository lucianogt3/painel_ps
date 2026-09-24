import asyncio
from playwright.async_api import async_playwright
from robots.hemolabor import login_hemolabor, consultar_hemolabor_para_paciente

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        ok = await login_hemolabor(page)
        print("LOGIN=", ok)

        paciente = {
            "paciente": "D A C",
            "entrada_ps": "22:40",
            "medico": "Dr.(a) Tales"
        }

        r = await consultar_hemolabor_para_paciente(page, paciente)
        print(r)

        input("ENTER PARA FECHAR...")
        await browser.close()

asyncio.run(main())
