import asyncio
from playwright.async_api import async_playwright
from robots.clinux import login_clinux, coletar_todos_exames_periodo

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, slow_mo=300)
        page = await browser.new_page()

        ok = await login_clinux(page)
        print("LOGIN_CLINUX=", ok)

        if ok:
            exames = await coletar_todos_exames_periodo(page, "09/05/2026", "10/05/2026")
            print("TOTAL_EXAMES=", len(exames))
            for e in exames[:10]:
                print(e)

        input("ENTER PARA FECHAR...")
        await browser.close()

asyncio.run(main())
