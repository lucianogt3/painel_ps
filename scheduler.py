import asyncio
import json
from apscheduler.schedulers.background import BackgroundScheduler
from playwright.async_api import async_playwright
from datetime import datetime, timedelta

from config import INTERVALO_PAINEL_SEGUNDOS, INTERVALO_EXAMES_SEGUNDOS
from robots.painel_ps import coletar_painel_ps
from robots.hemolabor import login_hemolabor, consultar_hemolabor_para_paciente
from robots.clinux import login_clinux, consultar_clinux_para_paciente, coletar_todos_exames_periodo

from services.monitor_service import (
    atualizar_atendimentos_painel,
    buscar_pacientes_ativos_para_exames,
    aplicar_resultado_hemolabor,
    aplicar_resultado_clinux,
)

scheduler = BackgroundScheduler()
_running_painel = False
_running_exames = False


async def ciclo_painel_async():
    print("ðŸ”„ Executando ciclo do painel...")
    browser = None
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=["--ignore-certificate-errors", "--ignore-ssl-errors=yes"]
            )
            context = await browser.new_context(ignore_https_errors=True)
            page = await context.new_page()
            pacientes = await coletar_painel_ps(page)
            atualizar_atendimentos_painel(pacientes)
    finally:
        if browser:
            await browser.close()
    print(f"âœ… Painel atualizado: {len(pacientes)} pacientes encontrados")


def ciclo_painel():
    global _running_painel
    if _running_painel:
        print("â³ Ciclo painel anterior ainda rodando...")
        return
    _running_painel = True
    try:
        asyncio.run(ciclo_painel_async())
    except Exception as e:
        print(f"âŒ Erro ciclo painel: {e}")
    finally:
        _running_painel = False


def atendimento_para_dict(a):
    return {
        "id": a.id,
        "paciente": a.paciente_iniciais,
        "entrada_ps": a.entrada_ps,
        "entrada_ps_dt": a.entrada_ps_dt,
        "local": a.local,
        "medico": a.medico,
        "convenio": a.convenio,
        "protocolo": a.protocolo,
        "status_painel": a.status_painel,
    }


def calcular_status_imagem_com_historico(exames_imagem):
    """
    Se houver exame liberado e exame aguardando, retorna parcialmente liberado.
    """
    if not exames_imagem:
        return "SEM_EXAME_IMAGEM"

    status_list = []

    for e in exames_imagem:
        if isinstance(e, dict):
            s = e.get("status", "")
        else:
            s = getattr(e, "status", "")

        status_list.append(str(s).upper())

    tem_liberado = any("LIBERADO" in s for s in status_list)
    tem_aguardando = any("AGUARDANDO" in s or "PENDENTE" in s for s in status_list)

    if tem_liberado and tem_aguardando:
        return "IMAGEM_PARCIALMENTE_LIBERADO"

    if tem_liberado:
        return "IMAGEM_LAUDO_LIBERADO"

    if tem_aguardando:
        return "IMAGEM_AGUARDANDO_LAUDO"

    return "SEM_EXAME_IMAGEM"


def extrair_exames_anteriores(atendimento, tipo):
    """
    Extrai exames anteriores do JSON armazenado.
    tipo: 'lab' ou 'img'
    """
    try:
        if tipo == 'lab':
            dados = json.loads(atendimento.exames_lab_json) if atendimento.exames_lab_json else []
            if isinstance(dados, list):
                return dados
            return []
        elif tipo == 'img':
            dados = json.loads(atendimento.exames_img_json) if atendimento.exames_img_json else {}
            if isinstance(dados, dict):
                return dados.get('exames', [])
            return []
    except (json.JSONDecodeError, TypeError, AttributeError):
        return []
    return []


async def ciclo_exames_async():
    print("ðŸ§ª Iniciando ciclo de exames...")
    atendimentos = buscar_pacientes_ativos_para_exames()
    if not atendimentos:
        print("âš ï¸ Nenhum paciente ativo para consultar exames")
        return
    
    print(f"ðŸ”Ž {len(atendimentos)} pacientes ativos para consultar")
    
    browser = None
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(
                headless=True,
                args=["--ignore-certificate-errors", "--ignore-ssl-errors=yes"]
            )
            context = await browser.new_context(
                ignore_https_errors=True,
                accept_downloads=True,
                viewport={"width": 1440, "height": 900},
            )
            
            page_hemo = await context.new_page()
            page_clinux = await context.new_page()
            
            # 1. Login no Hemolabor
            print("ðŸ” Fazendo login no Hemolabor...")
            hemo_ok = await login_hemolabor(page_hemo)
            print(f"   Hemolabor: {'âœ… OK' if hemo_ok else 'âŒ FALHOU'}")
            
            # 2. Login no Clinux
            print("ðŸ” Fazendo login no Clinux...")
            clinux_ok = await login_clinux(page_clinux)
            print(f"   Clinux: {'âœ… OK' if clinux_ok else 'âŒ FALHOU'}")
            
            # Determina perÃ­odo Clinux com base no paciente mais antigo do painel
            datas_entrada = []
            for item in atendimentos:
                if getattr(item, "entrada_ps_dt", None):
                    datas_entrada.append(item.entrada_ps_dt)
                elif getattr(item, "entrada_ps", None):
                    try:
                        dt = datetime.strptime(item.entrada_ps, "%d/%m/%Y %H:%M")
                        datas_entrada.append(dt)
                    except Exception:
                        pass

            if datas_entrada:
                data_inicio = min(datas_entrada).strftime("%d/%m/%Y")
            else:
                data_inicio = datetime.now().strftime("%d/%m/%Y")

            data_fim = datetime.now().strftime("%d/%m/%Y")
            print(f"ðŸ“… PerÃ­odo Clinux ajustado pelo painel: {data_inicio} atÃ© {data_fim}")
            
            # Busca TODOS os exames do perÃ­odo uma Ãºnica vez
            todos_exames = []
            if clinux_ok:
                todos_exames = await coletar_todos_exames_periodo(page_clinux, data_inicio, data_fim)
                print(f"ðŸ“Š Total de exames no perÃ­odo: {len(todos_exames)}")
            
            # 3. Processa cada paciente
            for a in atendimentos:
                paciente_dict = atendimento_para_dict(a)
                print(f"\nðŸ”Ž Processando: {a.paciente_iniciais} (entrada: {a.entrada_ps})")
                
                # Hemolabor - consulta COM exames anteriores para preservar histÃ³rico
                if hemo_ok:
                    try:
                        exames_anteriores_lab = extrair_exames_anteriores(a, 'lab')
                        if exames_anteriores_lab:
                            print(f"   ðŸ“š HistÃ³rico LAB anterior: {len(exames_anteriores_lab)} exame(s)")
                        
                        if a.status_laboratorio == "TUDO_LIBERADO" and exames_anteriores_lab:
                            print("   ? LAB j? liberado. Mantendo hist?rico salvo sem nova consulta.")
                            resultado_hemo = {
                                "status": "TUDO_LIBERADO",
                                "exames": exames_anteriores_lab,
                                "todos_exames": exames_anteriores_lab,
                                "paciente_laboratorio": a.paciente_nome_lab,
                                "numero_atendimento": a.atendimento_hemo,
                                "prescricao": getattr(a, "prescricao_hemo", None),
                            }
                        else:
                            resultado_hemo = await consultar_hemolabor_para_paciente(page_hemo, paciente_dict, exames_anteriores_lab)
                        aplicar_resultado_hemolabor(a.id, resultado_hemo)
                        
                        total_exames = len(resultado_hemo.get('todos_exames', resultado_hemo.get('exames', [])))
                        novos = resultado_hemo.get('novos_exames', [])
                        print(f"   ðŸ“‹ Lab: {resultado_hemo.get('status')} - Total acumulado: {total_exames} exame(s)")
                        if novos:
                            print(f"      ðŸ†• NOVOS EXAMES LAB: {len(novos)}")
                    except Exception as e:
                        print(f"   âŒ Erro Hemolabor: {e}")
                
                # Clinux - consulta COM exames anteriores para preservar histÃ³rico
                if clinux_ok:
                    try:
                        exames_anteriores_img = extrair_exames_anteriores(a, 'img')
                        if exames_anteriores_img:
                            print(f"   ðŸ“š HistÃ³rico IMAGEM anterior: {len(exames_anteriores_img)} exame(s)")
                        
                        resultado_clinux = await consultar_clinux_para_paciente(page_clinux, paciente_dict, todos_exames)
                        
                        # PRESERVA EXAMES ANTERIORES que nÃ£o estejam nos novos resultados
                        exames_preservados = []
                        if exames_anteriores_img:
                            protocolos_atuais = {e.get('protocolo') for e in resultado_clinux.get('exames', []) if e.get('protocolo')}
                            for ex_ant in exames_anteriores_img:
                                if ex_ant.get('protocolo') not in protocolos_atuais:
                                    exames_preservados.append(ex_ant)
                        
                        # Combina exames preservados com os novos
                        todos_exames_final = exames_preservados + resultado_clinux.get('exames', [])
                        
                        # Remove duplicatas por protocolo
                        exames_unicos = {}
                        for e in todos_exames_final:
                            chave = e.get('protocolo', '')
                            if chave:
                                exames_unicos[chave] = e
                        
                        resultado_clinux['exames'] = list(exames_unicos.values())
                        resultado_clinux['total_acumulado'] = len(resultado_clinux['exames'])
                        
                        aplicar_resultado_clinux(a.id, resultado_clinux)
                        print(f"   ðŸ–¼ï¸ Imagem: {resultado_clinux.get('status')} - Total acumulado: {len(resultado_clinux.get('exames', []))} exame(s)")
                        
                    except Exception as e:
                        print(f"   âŒ Erro Clinux: {e}")
    
    finally:
        if browser:
            await browser.close()
    
    print("âœ… Ciclo de exames concluÃ­do")


def ciclo_exames():
    global _running_exames
    if _running_exames:
        print("â³ Ciclo exames anterior ainda rodando...")
        return
    _running_exames = True
    try:
        asyncio.run(ciclo_exames_async())
    except Exception as e:
        print(f"âŒ Erro ciclo exames: {e}")
    finally:
        _running_exames = False


def iniciar_scheduler():
    print("ðŸš€ Iniciando scheduler...")

    scheduler.add_job(
        ciclo_painel,
        "interval",
        seconds=INTERVALO_PAINEL_SEGUNDOS,
        id="ciclo_painel",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=60,
    )
    print(f"   âœ… Painel: a cada {INTERVALO_PAINEL_SEGUNDOS}s")

    scheduler.add_job(
        ciclo_exames,
        "interval",
        seconds=INTERVALO_EXAMES_SEGUNDOS,
        id="ciclo_exames",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=300,
    )
    print(f"   âœ… Exames: a cada {INTERVALO_EXAMES_SEGUNDOS}s")

    if not scheduler.running:
        scheduler.start()

    print("ðŸ”„ Executando primeira rodada do painel...")
    ciclo_painel()

    print("â³ Ciclo de exames serÃ¡ executado pelo agendamento.")
