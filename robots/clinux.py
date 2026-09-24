import re
from datetime import datetime, timedelta
from config import URL_CLINUX, CLINUX_LOGIN, CLINUX_SENHA
from utils import normalizar, iniciais_do_nome_completo


def limpar_texto(texto: str) -> str:
    """Remove espacos extras do texto."""
    return re.sub(r"\s+", " ", str(texto or "")).strip()


def iniciais_compativeis(iniciais_ps: str, nome_clinux: str) -> bool:
    """Verifica se as iniciais do PS sao compativeis com o nome no Clinux."""
    if not iniciais_ps or not nome_clinux:
        return False
    return normalizar(iniciais_ps) == iniciais_do_nome_completo(nome_clinux)


def status_imagem_por_linha(status_txt: str) -> str:
    """Define o status da imagem baseado no texto da linha."""
    s = normalizar(status_txt)
    if "LIBERADO" in s:
        return "IMAGEM_LAUDO_LIBERADO"
    if "PENDENTE" in s or "PROCESSANDO" in s or "AGUARDANDO" in s:
        return "IMAGEM_AGUARDANDO_LAUDO"
    return "IMAGEM_AGUARDANDO_LAUDO"


def normalizar_procedimento(procedimento: str) -> str:
    """Normaliza o nome do procedimento para um tipo padrao."""
    if not procedimento:
        return ""
    p = normalizar(procedimento)
    tipos = {
        "TOMOGRAFIA": ["TOMOGRAFIA", "TC", "TOMOGRAFIA COMPUTADORIZADA"],
        "RESSONANCIA": ["RESSONANCIA", "RM"],
        "ULTRASSOM": ["ULTRASSOM", "USG", "ECOGRAFIA", "DOPPLER", "ULTRA-SOM"],
        "MAMOGRAFIA": ["MAMOGRAFIA", "MAMO"],
        "ANGIOGRAFIA": ["ANGIOGRAFIA", "ANGIO", "ANGIOTOMOGRAFIA"],
        "RX": ["RX", "RAIO-X", "RADIOGRAFIA", "RADIO", "RAIO X"],
    }
    for tipo, palavras in tipos.items():
        for palavra in palavras:
            if palavra in p:
                return tipo
    return procedimento[:27] + "..." if len(procedimento) > 30 else procedimento


async def texto_pagina(page) -> str:
    """Obtem o texto completo da pagina."""
    try:
        return await page.locator("body").inner_text(timeout=10000)
    except Exception:
        return ""


async def esta_na_tela_login(page) -> bool:
    """Verifica se esta na tela de login do Clinux."""
    t = normalizar(await texto_pagina(page))
    return ("LOGIN/E-MAIL" in t or "LOGIN" in t) and "SENHA" in t


async def esta_na_tela_exames(page) -> bool:
    """Verifica se esta na tela de exames do Clinux."""
    t = normalizar(await texto_pagina(page))
    return "LAUDO" in t and "IMAGEM" in t and "PROTOCOLO" in t


async def login_clinux(page) -> bool:
    """Realiza login no sistema Clinux."""
    if not CLINUX_LOGIN or not CLINUX_SENHA:
        print("CLINUX_LOGIN/CLINUX_SENHA nao configurados.")
        return False
    print("Acessando Clinux...")
    for tentativa in range(1, 4):
        print(f"Login Clinux tentativa {tentativa}/3")
        await page.goto(URL_CLINUX, wait_until="domcontentloaded", timeout=90000)
        await page.wait_for_timeout(5000)
        try:
            await page.fill("#input-20", CLINUX_LOGIN, timeout=10000)
            await page.fill("#password", CLINUX_SENHA, timeout=10000)
        except Exception as e:
            print(f"Nao preencheu login/senha: {repr(e)}")
            continue
        try:
            await page.click('button:has-text("LOGIN")', timeout=10000)
        except Exception as e:
            print(f"Nao clicou em LOGIN: {repr(e)}")
            continue
        await page.wait_for_timeout(10000)
        if await esta_na_tela_exames(page) or "exames" in page.url:
            print("Clinux acessado.")
            return True
    print("Login Clinux falhou.")
    return False



async def selecionar_todos_itens_clinux(page):
    """
    Seleciona 'Todos' nos dois filtros/combos de quantidade antes de filtrar.
    """
    try:
        print("Tentando selecionar TODOS nos combos...")

        combos = page.locator('input[readonly="readonly"]')
        total = await combos.count()
        print(f"Combos readonly encontrados: {total}")

        for i in range(total):
            try:
                combo = combos.nth(i)

                if not await combo.is_visible():
                    continue

                valor_atual = await combo.input_value()
                print(f"Combo {i}: valor atual = {valor_atual}")

                await combo.click(timeout=5000)
                await page.wait_for_timeout(700)

                clicou = False
                for seletor in [
                    'text="Todos"',
                    'text="TODOS"',
                    '[role="option"]:has-text("Todos")',
                    '.v-list-item:has-text("Todos")',
                    '.v-list-item__title:has-text("Todos")',
                ]:
                    try:
                        await page.locator(seletor).last.click(timeout=2500)
                        clicou = True
                        print(f"Combo {i}: selecionado Todos")
                        break
                    except Exception:
                        pass

                if not clicou:
                    await page.keyboard.press("Escape")
                    print(f"Combo {i}: n?o tinha op??o Todos")

                await page.wait_for_timeout(1000)

            except Exception as e:
                print(f"Combo {i}: erro {repr(e)}")
                try:
                    await page.keyboard.press("Escape")
                except Exception:
                    pass

        print("Finalizou ajuste dos combos.")

    except Exception as e:
        print(f"Erro geral ao selecionar Todos: {repr(e)}")
async def definir_filtro_data(page, data_inicio: str, data_fim: str) -> bool:
    """Define o filtro de data sem clicar no input, para evitar overlay do Vuetify."""
    try:
        print(f"Preenchendo periodo: {data_inicio} ate {data_fim}")
        for _ in range(3):
            try:
                await page.keyboard.press("Escape")
                await page.wait_for_timeout(500)
            except Exception:
                pass
        try:
            await page.evaluate("""
                () => {
                    document.querySelectorAll('.v-overlay__scrim, .v-overlay--active').forEach(el => {
                        el.style.pointerEvents = 'none';
                        el.style.display = 'none';
                    });
                }
            """)
            await page.wait_for_timeout(500)
        except Exception:
            pass

        sucesso = await page.evaluate("""
            ([dataInicio, dataFim]) => {
                const ignorar = ['checkbox', 'radio', 'button', 'submit', 'hidden'];
                const inputs = Array.from(document.querySelectorAll('input'))
                    .filter(inp => {
                        const tipo = (inp.getAttribute('type') || 'text').toLowerCase();
                        const rect = inp.getBoundingClientRect();
                        const visivel = rect.width > 0 && rect.height > 0;
                        return visivel && !ignorar.includes(tipo);
                    });
                if (inputs.length < 2) {
                    return {ok: false, total: inputs.length};
                }
                const candidatos = inputs.filter(inp => {
                    const ref = [
                        inp.placeholder || '',
                        inp.getAttribute('aria-label') || '',
                        inp.getAttribute('autocomplete') || '',
                        inp.value || ''
                    ].join(' ').toLowerCase();
                    return ref.includes('data') || ref.includes('date') || /\\d{2}\\/\\d{2}\\/\\d{4}/.test(ref);
                });
                const campos = candidatos.length >= 2 ? candidatos.slice(0, 2) : inputs.slice(0, 2);
                campos[0].value = dataInicio;
                campos[0].dispatchEvent(new Event('input', {bubbles: true}));
                campos[0].dispatchEvent(new Event('change', {bubbles: true}));
                campos[0].dispatchEvent(new Event('blur', {bubbles: true}));
                campos[1].value = dataFim;
                campos[1].dispatchEvent(new Event('input', {bubbles: true}));
                campos[1].dispatchEvent(new Event('change', {bubbles: true}));
                campos[1].dispatchEvent(new Event('blur', {bubbles: true}));
                return {
                    ok: true,
                    total: inputs.length,
                    usados: campos.map(c => ({
                        id: c.id,
                        placeholder: c.placeholder,
                        value: c.value,
                        type: c.type
                    }))
                };
            }
        """, [data_inicio, data_fim])
        print(f"Resultado preenchimento datas: {sucesso}")
        if not sucesso or not sucesso.get("ok"):
            print("Nao conseguiu preencher datas.")
            return False
        try:
            await page.keyboard.press("Escape")
            await page.wait_for_timeout(500)
        except Exception:
            pass
        print("Datas preenchidas.")
        return True
    except Exception as e:
        print(f"Erro ao definir data: {repr(e)}")
        return False


async def coletar_todos_exames_periodo(page, data_inicio: str, data_fim: str) -> list:
    """Coleta todos os exames do período especificado."""
    exames = []
    await selecionar_todos_itens_clinux(page)
    try:
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(1000)
    except Exception:
        pass
    ok_data = await definir_filtro_data(page, data_inicio, data_fim)
    if not ok_data:
        print("Filtro de data falhou. Continuando sem travar.")
        return []
    try:
        await page.keyboard.press("Escape")
        await page.wait_for_timeout(700)
    except Exception:
        pass
    try:
        await page.click('button:has-text("FILTRAR")', timeout=10000)
        print("Filtro aplicado.")
        await page.wait_for_timeout(5000)
    except Exception as e:
        print(f"Erro ao clicar em FILTRAR: {repr(e)}")
        return []
    for _ in range(5):
        try:
            await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            await page.wait_for_timeout(1000)
        except Exception:
            pass
    try:
        rows = await page.evaluate("""
            () => {
                const linhas = Array.from(document.querySelectorAll('tr'));
                return linhas.map(row => {
                    const cells = Array.from(row.querySelectorAll('td'))
                        .map(td => td.innerText.trim())
                        .filter(Boolean);
                    return cells;
                }).filter(cells => cells.length >= 4);
            }
        """)
        print(f"Linhas lidas no Clinux: {len(rows)}")
        for row in rows:
            texto_linha = " | ".join(row)
            protocolo = ""
            for cell in row:
                if re.search(r"\d{5,}", cell):
                    protocolo = cell
                    break
            
            # Extrair nome do paciente (evitando datas)
            paciente_nome = ""
            if len(row) >= 2:
                # Verifica se a célula não é uma data
                if not re.search(r"\d{2}/\d{2}/\d{4}", row[1]):
                    paciente_nome = row[1]
                elif len(row) >= 3 and not re.search(r"\d{2}/\d{2}/\d{4}", row[2]):
                    paciente_nome = row[2]
            
            # Extrair procedimento
            procedimento = ""
            procedimento_raw = ""
            for cell in row:
                if "TC" in cell or "TOMOGRAFIA" in cell:
                    procedimento = "TOMOGRAFIA"
                    procedimento_raw = cell
                    break
                elif "RM" in cell or "RESSONANCIA" in cell:
                    procedimento = "RESSONANCIA"
                    procedimento_raw = cell
                    break
                elif "USG" in cell or "ULTRASSOM" in cell:
                    procedimento = "ULTRASSOM"
                    procedimento_raw = cell
                    break
            
            if protocolo:
                exames.append({
                    "protocolo": protocolo,
                    "paciente": paciente_nome,
                    "procedimento": procedimento,
                    "procedimento_raw": procedimento_raw,
                    "linha_completa": texto_linha,
                    "status": "IMAGEM_LAUDO_LIBERADO",
                    "data": datetime.now().strftime("%d/%m/%Y"),
                })
        print(f"Total de exames coletados: {len(exames)}")
    except Exception as e:
        print(f"Erro ao coletar exames: {repr(e)}")
        return []
    return exames


async def consultar_clinux_para_paciente(page, paciente_ps: dict, todos_exames: list = None, exames_anteriores: list = None) -> dict:
    """
    Consulta exames no Clinux para um paciente específico.
    Se exames_anteriores for fornecido, preserva e adiciona novos.
    """
    iniciais_ps = paciente_ps.get("paciente", "")
    medico_ps = paciente_ps.get("medico", "")
    
    retorno = {
        "sistema": "CLINUX",
        "status": "SEM_EXAME_IMAGEM",
        "paciente_imagem": "",
        "protocolo": "",
        "procedimento": "",
        "exames": [],
        "todos_exames": [],
        "novos_exames": [],
        "total_exames": 0,
        "observacao": "",
        "candidatos": [],
    }
    
    if await esta_na_tela_login(page):
        if not await login_clinux(page):
            retorno["observacao"] = "Clinux não autenticado."
            return retorno
    
    if todos_exames is None:
        data_fim = datetime.now().strftime("%d/%m/%Y")
        data_inicio = (datetime.now() - timedelta(days=30)).strftime("%d/%m/%Y")
        todos_exames = await coletar_todos_exames_periodo(page, data_inicio, data_fim)
    
    if not todos_exames:
        retorno["observacao"] = "Nenhum exame encontrado."
        return retorno
    
    # Encontrar exames compatíveis com o paciente
    candidatos = []
    for e in todos_exames:
        nome = e.get("paciente", "")
        if not nome:
            continue
        if not iniciais_compativeis(iniciais_ps, nome):
            continue
        pontos = 10
        if medico_ps and e.get("medico"):
            med_ps_norm = normalizar(medico_ps).replace("DR.(A)", "").strip()
            med_img_norm = normalizar(e.get("medico"))
            if med_ps_norm and med_ps_norm.split()[0] in med_img_norm:
                pontos += 2
        candidatos.append({**e, "pontos": pontos})
    
    candidatos.sort(key=lambda x: x.get("pontos", 0), reverse=True)
    retorno["candidatos"] = candidatos
    retorno["total_exames"] = len(candidatos)
    
    if not candidatos:
        retorno["observacao"] = f"Paciente {iniciais_ps} não encontrado."
        return retorno
    
    # PEGA OS EXAMES ATUAIS (candidatos)
    exames_atual = candidatos.copy()
    
    # PRESERVA EXAMES ANTERIORES
    todos_exames_final = []
    if exames_anteriores:
        protocolos_atuais = [e.get("protocolo") for e in exames_atual if e.get("protocolo")]
        for ex_ant in exames_anteriores:
            if ex_ant.get("protocolo") not in protocolos_atuais:
                todos_exames_final.append(ex_ant)
    
    # Adiciona exames atuais
    todos_exames_final.extend(exames_atual)
    
    # Remove duplicatas por protocolo
    exames_unicos = {}
    for e in todos_exames_final:
        chave = e.get("protocolo", "")
        if chave:
            exames_unicos[chave] = e
    todos_exames_final = list(exames_unicos.values())
    
    # Detecta novos exames
    novos_exames = []
    if exames_anteriores:
        protocolos_anteriores = [e.get("protocolo") for e in exames_anteriores if e.get("protocolo")]
        for e in exames_atual:
            if e.get("protocolo") not in protocolos_anteriores:
                novos_exames.append(e)
    
    retorno["novos_exames"] = novos_exames
    retorno["todos_exames"] = todos_exames_final
    
    # Atualiza o nome do paciente se estiver vazio
    if not retorno.get("paciente_imagem") and candidatos:
        retorno["paciente_imagem"] = candidatos[0].get("paciente", "")
    
    # Determina status geral
    status_geral = (
        "IMAGEM_AGUARDANDO_LAUDO"
        if any(c.get("status") == "IMAGEM_AGUARDANDO_LAUDO" for c in todos_exames_final)
        else "IMAGEM_LAUDO_LIBERADO" if todos_exames_final else "SEM_EXAME_IMAGEM"
    )
    
    escolhido = candidatos[0] if candidatos else {}
    retorno.update({
        "status": status_geral,
        "paciente_imagem": escolhido.get("paciente", ""),
        "protocolo": escolhido.get("protocolo", ""),
        "procedimento": escolhido.get("procedimento", ""),
        "exames": todos_exames_final,
        "observacao": f"{len(todos_exames_final)} exame(s) no total. {len(novos_exames)} novo(s).",
    })
    
    return retorno


async def buscar_todos_exames_periodo(page, pacientes_ativos: list) -> list:
    """Busca todos os exames do periodo para os pacientes ativos."""
    if not pacientes_ativos:
        return []
    if await esta_na_tela_login(page):
        if not await login_clinux(page):
            return []
    data_fim = datetime.now().strftime("%d/%m/%Y")
    data_inicio = (datetime.now() - timedelta(days=7)).strftime("%d/%m/%Y")
    print(f"Buscando exames do periodo: {data_inicio} ate {data_fim}")
    return await coletar_todos_exames_periodo(page, data_inicio, data_fim)
