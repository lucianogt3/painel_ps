import asyncio
from pathlib import Path
from playwright.async_api import async_playwright
from robots.clinux import login_clinux, selecionar_todos_itens_clinux, definir_filtro_data

async def main():
    debug = Path("debug")
    debug.mkdir(exist_ok=True)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, slow_mo=300)
        page = await browser.new_page()

        ok = await login_clinux(page)
        print("LOGIN=", ok)

        await selecionar_todos_itens_clinux(page)
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(1000)

        ok_data = await definir_filtro_data(page, "09/05/2026", "10/05/2026")
        print("OK_DATA=", ok_data)

        await page.keyboard.press("Escape")
        await page.wait_for_timeout(700)

        try:
            await page.click('button:has-text("FILTRAR")', timeout=10000)
            print("Filtro clicado.")
        except Exception as e:
            print("Erro filtro:", repr(e))

        await page.wait_for_timeout(6000)

        for _ in range(10):
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await page.wait_for_timeout(800)

        await page.screenshot(path="debug/clinux_pos_filtro.png", full_page=True)

        texto = await page.locator("body").inner_text(timeout=15000)
        Path("debug/clinux_texto_pos_filtro.txt").write_text(texto, encoding="utf-8")

        rows = await page.evaluate("""
        () => Array.from(document.querySelectorAll('tr')).map((row, i) => ({
            index: i,
            text: row.innerText,
            cells: Array.from(row.querySelectorAll('td')).map(td => td.innerText.trim())
        }))
        """)

        import json; Path("debug/clinux_rows_pos_filtro.txt").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

        print("Linhas capturadas:", len(rows))
        for r in rows:
            txt = (r.get("text") or "").upper()
            if "ABADIA" in txt or "3890988" in txt or "MARIA" in txt:
                print("ACHOU:", r)

        input("ENTER PARA FECHAR...")
        await browser.close()

asyncio.run(main())

