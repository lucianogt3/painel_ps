import json
from database import SessionLocal
from models import AtendimentoPS, EventoAtendimento
from utils import gerar_chave_painel, inferir_datetime_entrada_ps, agora


def registrar_evento(db, atendimento_id: int, tipo: str, descricao: str):
    evento = EventoAtendimento(
        atendimento_id=atendimento_id,
        tipo=tipo,
        descricao=descricao
    )
    db.add(evento)


def atualizar_atendimentos_painel(pacientes_painel: list[dict]):
    db = SessionLocal()

    try:
        chaves_ativas = set()

        for p in pacientes_painel:
            chave = gerar_chave_painel(
                p.get("paciente"),
                p.get("entrada_ps"),
                p.get("local")
            )

            chaves_ativas.add(chave)

            atendimento = db.query(AtendimentoPS).filter(
                AtendimentoPS.chave_painel == chave
            ).first()

            if not atendimento:
                atendimento = AtendimentoPS(
                    chave_painel=chave,
                    paciente_iniciais=p.get("paciente"),
                    local=p.get("local"),
                    entrada_ps=p.get("entrada_ps"),
                    entrada_ps_dt=inferir_datetime_entrada_ps(p.get("entrada_ps")),
                    medico=p.get("medico"),
                    convenio=p.get("convenio"),
                    protocolo=p.get("protocolo"),
                    status_painel=p.get("status_pendencia"),
                    ativo=True,
                )

                db.add(atendimento)
                db.flush()

                registrar_evento(
                    db,
                    atendimento.id,
                    "NOVO_PACIENTE",
                    "Paciente entrou no painel."
                )

            else:
                atendimento.ultima_vez_painel = agora()
                atendimento.local = p.get("local")
                atendimento.medico = p.get("medico")
                atendimento.convenio = p.get("convenio")
                atendimento.status_painel = p.get("status_pendencia")
                atendimento.ativo = True
                atendimento.updated_at = agora()

        ativos = db.query(AtendimentoPS).filter(
            AtendimentoPS.ativo == True
        ).all()

        for atendimento in ativos:
            if atendimento.chave_painel not in chaves_ativas:
                atendimento.ativo = False
                atendimento.saiu_painel_em = agora()

                if atendimento.entrada_ps_dt:
                    atendimento.tempo_total_ps_min = int(
                        (atendimento.saiu_painel_em - atendimento.entrada_ps_dt).total_seconds() / 60
                    )

                if atendimento.exames_ok_em:
                    atendimento.tempo_apos_exames_ok_min = int(
                        (atendimento.saiu_painel_em - atendimento.exames_ok_em).total_seconds() / 60
                    )

                registrar_evento(
                    db,
                    atendimento.id,
                    "SAIU_PAINEL",
                    "Paciente saiu do painel."
                )

        db.commit()

    finally:
        db.close()


def buscar_pacientes_ativos_para_exames():
    db = SessionLocal()
    try:
        return db.query(AtendimentoPS).filter(
            AtendimentoPS.ativo == True
        ).order_by(
            AtendimentoPS.primeira_vez_painel.asc()
        ).all()
    finally:
        db.close()


def has_only_cultures(exames_list: list) -> bool:
    """Verifica se todos os exames sÃ£o culturas (exames demorados que nÃ£o travam desfecho)"""
    if not exames_list:
        return False
    
    culturas = [
        'HEMOCULTURA', 'UROCULTURA', 'URUCULTURA', 'COPROCULTURA',
        'CULTURA', 'ANTIBIOGRAMA', 'FUNGOS', 'MICOLOGIA',
        'BACILOSCOPIA', 'BK', 'TUBERCULOSE'
    ]
    
    for exame in exames_list:
        nome = exame.get('exame', exame.get('nome', '')).upper()
        if not any(c in nome for c in culturas):
            return False
    return True


def aplicar_resultado_hemolabor(atendimento_id: int, resultado: dict):
    """
    Aplica resultado do Hemolabor preservando o histÃ³rico de exames.
    """
    db = SessionLocal()
    try:
        a = db.query(AtendimentoPS).get(atendimento_id)

        if not a:
            return

        # Carrega exames anteriores do banco
        exames_anteriores = []
        if a.exames_lab_json:
            try:
                exames_anteriores = json.loads(a.exames_lab_json)
                if not isinstance(exames_anteriores, list):
                    exames_anteriores = []
            except:
                exames_anteriores = []
        
        # ObtÃ©m exames atuais do resultado
        exames_atuais = resultado.get("todos_exames", resultado.get("exames", []))
        
        # PRESERVA EXAMES ANTERIORES
        todos_exames = []
        
        # Adiciona exames anteriores que nÃ£o estÃ£o nos atuais
        if exames_anteriores:
            seq_atuais = [e.get("seq") for e in exames_atuais if e.get("seq")]
            for ex_ant in exames_anteriores:
                if ex_ant.get("seq") not in seq_atuais:
                    todos_exames.append(ex_ant)
        
        # Adiciona exames atuais
        todos_exames.extend(exames_atuais)
        
        # Remove duplicatas
        unicos = {}
        for e in todos_exames:
            chave = e.get("seq", "")
            if chave:
                unicos[chave] = e
        todos_exames = list(unicos.values())
        
        # Ordena por data (mais recente primeiro)
        todos_exames.sort(key=lambda x: x.get("dt_prescricao", ""), reverse=True)

        # Detecta novos exames
        novos_exames = []
        if exames_anteriores:
            seq_anteriores = [e.get("seq") for e in exames_anteriores if e.get("seq")]
            for e in exames_atuais:
                if e.get("seq") not in seq_anteriores:
                    novos_exames.append(e)

        a.status_laboratorio = resultado.get("status", "SEM_DADOS")
        a.paciente_nome_lab = resultado.get("paciente_laboratorio") or a.paciente_nome_lab
        a.atendimento_hemo = resultado.get("numero_atendimento")
        a.prescricao_hemo = resultado.get("prescricao_hemo")
        a.exames_lab_json = json.dumps(todos_exames, ensure_ascii=False)
        a.updated_at = agora()

        # Log de novos exames
        if novos_exames:
            nomes_novos = [e.get("exame", "?")[:30] for e in novos_exames]
            registrar_evento(
                db,
                a.id,
                "NOVOS_EXAMES_LAB",
                f"{len(novos_exames)} novo(s) exame(s): {', '.join(nomes_novos)}"
            )
            print(f"   ðŸ†• NOVOS EXAMES LAB: {len(novos_exames)}")

        atualizar_status_final(a)

        registrar_evento(
            db,
            a.id,
            "HEMOLABOR",
            f"Status: {a.status_laboratorio} | Total: {len(todos_exames)} exames"
        )

        db.commit()

    finally:
        db.close()


def aplicar_resultado_clinux(atendimento_id: int, resultado: dict):
    """
    Aplica resultado do Clinux preservando o histÃ³rico de exames.
    """
    db = SessionLocal()
    try:
        a = db.query(AtendimentoPS).get(atendimento_id)

        if not a:
            return

        # Carrega exames anteriores do banco
        exames_anteriores = []
        if a.exames_img_json:
            try:
                dados_antigos = json.loads(a.exames_img_json)
                exames_anteriores = dados_antigos.get("exames", [])
            except:
                pass
        
        # ObtÃ©m exames atuais do resultado
        exames_atuais = resultado.get("exames", [])
        todos_exames = []
        
        # Preserva exames anteriores
        if exames_anteriores:
            protocolos_atuais = [e.get("protocolo") for e in exames_atuais if e.get("protocolo")]
            for ex_ant in exames_anteriores:
                if ex_ant.get("protocolo") not in protocolos_atuais:
                    todos_exames.append(ex_ant)
        
        # Adiciona exames atuais
        todos_exames.extend(exames_atuais)
        
        # Remove duplicatas
        unicos = {}
        for e in todos_exames:
            chave = e.get("protocolo", "")
            if chave:
                unicos[chave] = e
        todos_exames = list(unicos.values())
        
        # Detecta novos exames
        novos_exames = []
        if exames_anteriores:
            protocolos_anteriores = [e.get("protocolo") for e in exames_anteriores if e.get("protocolo")]
            for e in exames_atuais:
                if e.get("protocolo") not in protocolos_anteriores:
                    novos_exames.append(e)

        # Atualiza resultado com a lista completa para o JSON
        resultado_completo = resultado.copy()
        resultado_completo["exames"] = todos_exames
        status_historico = "SEM_EXAME_IMAGEM"
        tem_liberado = any("LIBERADO" in str(e.get("status", "")).upper() for e in todos_exames)
        tem_aguardando = any(
            "AGUARDANDO" in str(e.get("status", "")).upper() or "PENDENTE" in str(e.get("status", "")).upper()
            for e in todos_exames
        )

        if tem_liberado and tem_aguardando:
            status_historico = "IMAGEM_PARCIALMENTE_LIBERADO"
        elif tem_liberado:
            status_historico = "IMAGEM_LAUDO_LIBERADO"
        elif tem_aguardando:
            status_historico = "IMAGEM_AGUARDANDO_LAUDO"

        resultado_completo["status"] = status_historico
        a.status_imagem = status_historico
        a.paciente_nome_imagem = resultado.get("paciente_imagem") or a.paciente_nome_imagem
        a.protocolo_clinux = resultado.get("protocolo")
        a.exames_img_json = json.dumps(resultado_completo, ensure_ascii=False)
        a.updated_at = agora()

        # Log de novos exames
        if novos_exames:
            nomes_novos = [e.get("procedimento", "?")[:30] for e in novos_exames]
            registrar_evento(
                db,
                a.id,
                "NOVOS_EXAMES_IMAGEM",
                f"{len(novos_exames)} novo(s) exame(s): {', '.join(nomes_novos)}"
            )
            print(f"   ðŸ†• NOVOS EXAMES IMAGEM: {len(novos_exames)}")

        atualizar_status_final(a)

        registrar_evento(
            db,
            a.id,
            "CLINUX",
            f"Status: {a.status_imagem} | Total: {len(todos_exames)} exames"
        )

        db.commit()

    finally:
        db.close()


def atualizar_status_final(a: AtendimentoPS):
    """
    REGRA CORRIGIDA COM CULTURAS:
    
    - Exames de cultura (hemocultura, urocultura, etc.) NÃƒO travam o desfecho
    - Se sÃ³ tem culturas pendentes, considera como SEM_EXAMES_RELEVANTES
    - Culturas aparecem no modal mas nÃ£o bloqueiam a alta
    """
    
    lab = a.status_laboratorio or "NAO_CONSULTADO"
    img = a.status_imagem or "NAO_CONSULTADO"
    
    # Carrega exames para verificar se sÃ£o apenas culturas
    exames_lab = []
    if a.exames_lab_json:
        try:
            exames_lab = json.loads(a.exames_lab_json)
            if not isinstance(exames_lab, list):
                exames_lab = []
        except:
            pass
    
    # Verifica se os exames pendentes sÃ£o APENAS culturas
    lab_pendente = lab in [
        "TEM_EXAME_PENDENTE",
        "PENDENTE_OU_PROCESSANDO",
        "PARCIALMENTE_LIBERADO_COM_PENDENCIA",
        "STATUS_NAO_IDENTIFICADO",
        "SEM_EXAMES_NA_TELA",
    ]
    
    img_pendente = img in [
        "IMAGEM_AGUARDANDO_LAUDO",
    ]
    
    lab_liberado = lab == "TUDO_LIBERADO"
    img_liberada = img == "IMAGEM_LAUDO_LIBERADO"
    
    lab_sem = lab in [
        "SEM_EXAME_SOLICITADO",
        "NAO_CONSULTADO",
        "SEM_DADOS",
        "",
    ]
    
    img_sem = img in [
        "SEM_EXAME_IMAGEM",
        "NAO_CONSULTADO",
        "SEM_DADOS",
        "",
    ]
    
    # SE SÃ“ TEM CULTURAS PENDENTES, NÃƒO TRAVA O DESFECHO
    if lab_pendente and has_only_cultures(exames_lab):
        lab_pendente = False
        lab_sem = True  # Trata como se nÃ£o tivesse exames relevantes
    
    # Qualquer pendÃªncia que nÃ£o seja cultura -> AGUARDANDO_EXAME
    if lab_pendente or img_pendente:
        a.status_final = "AGUARDANDO_EXAME"
        return
    
    # Ambos liberados
    if lab_liberado and img_liberada:
        a.status_final = "EXAMES_OK_AGUARDANDO_DESFECHO"
        if not a.exames_ok_em:
            a.exames_ok_em = agora()
        return
    
    # Apenas laboratÃ³rio liberado (ou sÃ³ culturas)
    if lab_liberado and img_sem:
        a.status_final = "LAB_OK_SEM_IMAGEM"
        if not a.exames_ok_em:
            a.exames_ok_em = agora()
        return
    
    # Apenas imagem liberada
    if img_liberada and lab_sem:
        a.status_final = "IMAGEM_OK_SEM_LAB"
        if not a.exames_ok_em:
            a.exames_ok_em = agora()
        return
    
    # Nenhum exame relevante encontrado (ou sÃ³ culturas)
    if lab_sem and img_sem:
        a.status_final = "SEM_EXAMES_SOLICITADOS"
        return
    
    a.status_final = "EM_ANALISE"




