import asyncio
from playwright.async_api import async_playwright
from robots.clinux import login_clinux, selecionar_todos_itens_clinux, definir_filtro_data

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        await login_clinux(page)
        await selecionar_todos_itens_clinux(page)
        await definir_filtro_data(page, "09/05/2026", "10/05/2026")

        await page.click('button:has-text("FILTRAR")')
        await page.wait_for_timeout(5000)

        seletores = [
            "tr",
            "tbody tr",
            ".v-data-table__wrapper tr",
            ".v-table tbody tr",
            ".ag-row",
            ".q-tr",
            "[role=row]",
        ]

        for s in seletores:
            try:
                total = await page.locator(s).count()
                print(s, "=", total)
            except Exception as e:
                print(s, e)

        input("ENTER...")
        await browser.close()

asyncio.run(main())
