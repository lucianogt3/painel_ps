import asyncio
from playwright.async_api import async_playwright
from robots.clinux import login_clinux, coletar_todos_exames_periodo
from utils import iniciais_do_nome_completo

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        ok = await login_clinux(page)
        print("LOGIN=", ok)

        exames = await coletar_todos_exames_periodo(page, "09/05/2026", "10/05/2026")

        for e in exames:
            nome = e.get("paciente", "")
            iniciais = iniciais_do_nome_completo(nome)
            if "MARIA" in nome.upper() or iniciais == "M A H":
                print(e)

        await browser.close()

asyncio.run(main())
