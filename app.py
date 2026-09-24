import sys
import os
import json
from datetime import datetime, timedelta
from pathlib import Path

from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
from dotenv import load_dotenv

# ===================== CONFIGURAÃƒÆ’Ã¢â‚¬Â¡ÃƒÆ’Ã†â€™O INICIAL =====================
# Carrega variÃƒÆ’Ã‚Â¡veis do .env
env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=env_path)

# Fallback manual para credenciais (caso o .env nÃƒÆ’Ã‚Â£o carregue)
if not os.getenv("HEMO_LOGIN"):
    os.environ["HEMO_LOGIN"] = "rlc"
    os.environ["HEMO_SENHA"] = "hemo2016"
    os.environ["CLINUX_LOGIN"] = "Dicomvix"
    os.environ["CLINUX_SENHA"] = "imagem"

# Adiciona o diretÃƒÆ’Ã‚Â³rio atual ao path do Python
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

# Pastas de templates e estÃƒÆ’Ã‚Â¡ticos
template_dir = current_dir / "templates"
static_dir = current_dir / "static"

print("=" * 50)
print(f"ÃƒÂ°Ã…Â¸Ã¢â‚¬ÂÃ‚Â HEMO_LOGIN: {os.getenv('HEMO_LOGIN')}")
print(f"ÃƒÂ°Ã…Â¸Ã¢â‚¬ÂÃ‚Â CLINUX_LOGIN: {os.getenv('CLINUX_LOGIN')}")
print(f"ÃƒÂ°Ã…Â¸Ã…Â¡Ã¢â€šÂ¬ Iniciando Monitor PS...")
print(f"ÃƒÂ°Ã…Â¸Ã¢â‚¬Å“Ã‚Â Template dir: {template_dir} (existe: {template_dir.exists()})")
print(f"ÃƒÂ°Ã…Â¸Ã¢â‚¬Å“Ã‚Â Static dir: {static_dir} (existe: {static_dir.exists()})")
print("=" * 50)

if not template_dir.exists():
    print("ÃƒÂ¢Ã‚ÂÃ…â€™ PASTA DE TEMPLATES NÃƒÆ’Ã†â€™O ENCONTRADA!")
    print(f"   Procurei em: {template_dir}")
    print("   Certifique-se que dashboard.html estÃƒÆ’Ã‚Â¡ em backend/templates/")

# ===================== CRIAÃƒÆ’Ã¢â‚¬Â¡ÃƒÆ’Ã†â€™O DO APP =====================
app = Flask(__name__,
            template_folder=str(template_dir),
            static_folder=str(static_dir))
CORS(app)

# ===================== IMPORTAÃƒÆ’Ã¢â‚¬Â¡ÃƒÆ’Ã†â€™O DOS MÃƒÆ’Ã¢â‚¬Å“DULOS LOCAIS =====================
from database import init_db, SessionLocal
from models import AtendimentoPS
from scheduler import iniciar_scheduler, ciclo_painel

# ===================== FUNÃƒÆ’Ã¢â‚¬Â¡ÃƒÆ’Ã†â€™O AUXILIAR DE SERIALIZAÃƒÆ’Ã¢â‚¬Â¡ÃƒÆ’Ã†â€™O =====================
def serialize_atendimento(a: AtendimentoPS) -> dict:
    """Converte um objeto AtendimentoPS em dicionÃƒÆ’Ã‚Â¡rio para JSON."""
    import json
    
    # Carregar exames de imagem do JSON
    exames_img = []
    if a.exames_img_json:
        try:
            dados = json.loads(a.exames_img_json)
            exames_img = dados.get('exames', [])
        except:
            exames_img = []
    
    return {
        "id": a.id,
        "paciente_nome": a.paciente_nome_lab or a.paciente_nome_imagem or a.paciente_iniciais,
        "paciente_iniciais": a.paciente_iniciais,
        "paciente_nome_lab": a.paciente_nome_lab,
        "paciente_nome_imagem": a.paciente_nome_imagem,
        "local": a.local,
        "entrada_ps": a.entrada_ps,
        "medico": a.medico,
        "convenio": a.convenio,
        "protocolo": a.protocolo,
        "status_painel": a.status_painel,
        "status_laboratorio": a.status_laboratorio,
        "status_imagem": a.status_imagem,
        "status_final": a.status_final,
        "atendimento_hemo": a.atendimento_hemo,
        "protocolo_clinux": a.protocolo_clinux,
        "ecg_realizado": a.ecg_realizado,
        "ecg_realizado_em": a.ecg_realizado_em.isoformat() if a.ecg_realizado_em else None,
        "exames_img": exames_img,  # <-- CAMPO ADICIONADO
        "ativo": a.ativo,
        "tempo_total_ps_min": a.tempo_total_ps_min,
        "tempo_apos_exames_ok_min": a.tempo_apos_exames_ok_min,
        "primeira_vez_painel": a.primeira_vez_painel.isoformat() if a.primeira_vez_painel else None,
        "ultima_vez_painel": a.ultima_vez_painel.isoformat() if a.ultima_vez_painel else None,
        "exames_ok_em": a.exames_ok_em.isoformat() if a.exames_ok_em else None,
        "saiu_painel_em": a.saiu_painel_em.isoformat() if a.saiu_painel_em else None,
    }
@app.route("/")
def index():
    return render_template("dashboard.html")

@app.route("/historico")
def historico():
    return render_template("historico.html")

@app.route("/indicadores")
def pagina_indicadores():
    return render_template("indicadores.html")

# ===================== ROTAS DE API =====================
@app.route("/api/atendimentos/ativos")
def api_ativos():
    db = SessionLocal()
    try:
        atendimentos = db.query(AtendimentoPS).filter(
            AtendimentoPS.ativo == True
        ).order_by(
            AtendimentoPS.primeira_vez_painel.desc()
        ).all()
        return jsonify([serialize_atendimento(a) for a in atendimentos])
    finally:
        db.close()

@app.route("/api/atendimentos/historico")
def api_historico():
    db = SessionLocal()
    try:
        atendimentos = db.query(AtendimentoPS).order_by(
            AtendimentoPS.created_at.desc()
        ).limit(300).all()
        return jsonify([serialize_atendimento(a) for a in atendimentos])
    finally:
        db.close()

@app.route("/api/status")
def api_status():
    db = SessionLocal()
    try:
        ativos = db.query(AtendimentoPS).filter(
            AtendimentoPS.ativo == True,
            AtendimentoPS.saiu_painel_em == None
        ).all()
        resumo = {}
        for a in ativos:
            resumo[a.status_final] = resumo.get(a.status_final, 0) + 1
        return jsonify({
            "ativos": len(ativos),
            "resumo": resumo,
        })
    finally:
        db.close()

@app.route("/api/rodar-painel", methods=["POST"])
def api_rodar_painel():
    ciclo_painel()
    return jsonify({"ok": True})

@app.route("/api/atendimentos/<int:id>/detalhes")
def api_detalhes_atendimento(id):
    db = SessionLocal()
    try:
        a = db.query(AtendimentoPS).get(id)
        if not a:
            return jsonify({"error": "Atendimento nÃƒÆ’Ã‚Â£o encontrado"}), 404
        
        exames_lab = []
        if a.exames_lab_json:
            try:
                exames_lab = json.loads(a.exames_lab_json)
            except:
                pass
        
        exames_img = {}
        if a.exames_img_json:
            try:
                exames_img = json.loads(a.exames_img_json)
            except:
                pass
        
        return jsonify({
            "id": a.id,
            "paciente_nome": a.paciente_nome_lab or a.paciente_nome_imagem or a.paciente_iniciais,
        "paciente_iniciais": a.paciente_iniciais,
            "entrada_ps": a.entrada_ps,
            "local": a.local,
            "medico": a.medico,
            "status_laboratorio": a.status_laboratorio,
            "status_imagem": a.status_imagem,
            "exames_lab": exames_lab if isinstance(exames_lab, list) else [],
            "exames_img": exames_img,
            "atendimento_hemo": a.atendimento_hemo,
            "protocolo_clinux": a.protocolo_clinux
        })
    finally:
        db.close()

@app.route("/api/indicadores/completo")
def api_indicadores_completo():
    """
    Endpoint para a pÃƒÆ’Ã‚Â¡gina de indicadores.
    ParÃƒÆ’Ã‚Â¢metros:
        data (YYYY-MM-DD) ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“ opcional, padrÃƒÆ’Ã‚Â£o hoje
        turno (todos, diurno, noturno) ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“ opcional, padrÃƒÆ’Ã‚Â£o todos
    """
    from sqlalchemy import func

    db = SessionLocal()
    try:
        data_str = request.args.get('data')
        turno_filtro = request.args.get('turno', 'todos').lower()

        if data_str:
            try:
                data_ref = datetime.strptime(data_str, '%Y-%m-%d')
            except:
                return jsonify({"error": "Formato de data invÃƒÆ’Ã‚Â¡lido. Use YYYY-MM-DD"}), 400
        else:
            data_ref = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

        inicio_dia = data_ref
        fim_dia = inicio_dia + timedelta(days=1)

        # --------------------------------------------------------------
        # 1. Protocolos abertos (pacientes ativos que entraram no dia)
        # --------------------------------------------------------------
        ativos = db.query(AtendimentoPS).filter(
            AtendimentoPS.ativo == True,
            AtendimentoPS.entrada_ps_dt >= inicio_dia,
            AtendimentoPS.entrada_ps_dt < fim_dia
        ).all()

        def detectar_protocolo(p):
            if p.protocolo and p.protocolo in ('AVC', 'DOR_TORACICA', 'SEPSE'):
                return p.protocolo
            texto = f"{p.protocolo or ''} {p.medico or ''}".upper()
            if 'AVC' in texto:
                return 'AVC'
            if 'DOR TORACICA' in texto or 'DOR TORÃƒÆ’Ã‚ÂCICA' in texto:
                return 'DOR_TORACICA'
            if 'SEPSE' in texto or 'SEPSI' in texto:
                return 'SEPSE'
            return None

        protocolos = {'AVC': 0, 'DOR_TORACICA': 0, 'SEPSE': 0}
        for p in ativos:
            proto = detectar_protocolo(p)
            if proto in protocolos:
                protocolos[proto] += 1

        # --------------------------------------------------------------
        # 2. Todos os pacientes que passaram pelo PS na data
        # --------------------------------------------------------------
        todos_pacientes_dia = db.query(AtendimentoPS).filter(
            AtendimentoPS.entrada_ps_dt >= inicio_dia,
            AtendimentoPS.entrada_ps_dt < fim_dia
        ).all()

        # ---- Exames solicitados ----
        total_exames_lab = 0
        total_exames_img = 0
        for p in todos_pacientes_dia:
            if p.exames_lab_json:
                try:
                    lab = json.loads(p.exames_lab_json)
                    total_exames_lab += len(lab) if isinstance(lab, list) else 0
                except:
                    pass
            if p.exames_img_json:
                try:
                    img = json.loads(p.exames_img_json)
                    total_exames_img += len(img.get('exames', []))
                except:
                    pass

        # ---- ConvÃƒÆ’Ã‚Âªnios atendidos ----
        convenios = {}
        for p in todos_pacientes_dia:
            conv = p.convenio or "NÃƒÆ’Ã‚Â£o informado"
            convenios[conv] = convenios.get(conv, 0) + 1

        # ---- Boxes mais utilizados ----
        boxes = {}
        for p in todos_pacientes_dia:
            box = p.local or "N/I"
            boxes[box] = boxes.get(box, 0) + 1
        top_boxes = sorted(boxes.items(), key=lambda x: x[1], reverse=True)[:5]

        # --------------------------------------------------------------
        # 3. MÃƒÆ’Ã‚Â©dicos que mais atenderam (top 5)
        # --------------------------------------------------------------
        medicos_atendimentos = {}
        for p in todos_pacientes_dia:
            medico = p.medico or "NÃƒÆ’Ã‚Â£o informado"
            medicos_atendimentos[medico] = medicos_atendimentos.get(medico, 0) + 1
        top_medicos = sorted(medicos_atendimentos.items(), key=lambda x: x[1], reverse=True)[:5]

        # --------------------------------------------------------------
        # 4. Tempo mÃƒÆ’Ã‚Â©dio de permanÃƒÆ’Ã‚Âªncia (apenas finalizados, por turno)
        # --------------------------------------------------------------
        finalizados_dia = db.query(AtendimentoPS).filter(
            AtendimentoPS.ativo == False,
            AtendimentoPS.saiu_painel_em.isnot(None),
            AtendimentoPS.entrada_ps_dt >= inicio_dia,
            AtendimentoPS.entrada_ps_dt < fim_dia
        ).all()

        tempos_por_turno = {'diurno': [], 'noturno': []}
        for p in finalizados_dia:
            if p.tempo_total_ps_min:
                hora = p.entrada_ps_dt.hour
                turno = 'diurno' if 7 <= hora <= 18 else 'noturno'
                tempos_por_turno[turno].append(p.tempo_total_ps_min)

        def media(tempos):
            return int(sum(tempos) / len(tempos)) if tempos else 0

        tempo_medio = {
            'diurno': media(tempos_por_turno['diurno']),
            'noturno': media(tempos_por_turno['noturno']),
            'geral': media(tempos_por_turno['diurno'] + tempos_por_turno['noturno'])
        }

        if turno_filtro == 'diurno':
            tempo_medio_exib = tempo_medio['diurno']
        elif turno_filtro == 'noturno':
            tempo_medio_exib = tempo_medio['noturno']
        else:
            tempo_medio_exib = tempo_medio  # objeto completo

        # --------------------------------------------------------------
        # 5. Mapa de calor (entradas por hora)
        # --------------------------------------------------------------
        mapa_calor = [0] * 24
        for p in todos_pacientes_dia:
            if p.entrada_ps_dt:
                hora = p.entrada_ps_dt.hour
                mapa_calor[hora] += 1

        return jsonify({
            "data_referencia": data_ref.strftime("%d/%m/%Y"),
            "total_atendimentos": len(todos_pacientes_dia),
            "protocolos": protocolos,
            "exames": {"laboratorio": total_exames_lab, "imagem": total_exames_img},
            "convenios": convenios,
            "top_boxes": [{"box": box, "quantidade": qtd} for box, qtd in top_boxes],
            "top_medicos": [{"medico": med, "pacientes": qtd} for med, qtd in top_medicos],
            "tempo_medio_permanencia": tempo_medio_exib,
            "tempo_medio_detalhado": tempo_medio,
            "mapa_calor": mapa_calor
        })
    finally:
        db.close()

# ===================== INICIALIZAÃƒÆ’Ã¢â‚¬Â¡ÃƒÆ’Ã†â€™O DO BANCO E SCHEDULER =====================
init_db()

# ===================== PONTO DE ENTRADA =====================

@app.route("/api/atendimentos/<int:id>/ecg-realizado", methods=["POST"])
def marcar_ecg_realizado(id):
    import sqlite3
    from datetime import datetime
    from flask import jsonify
    from config import DATABASE_PATH

    try:
        con = sqlite3.connect(str(DATABASE_PATH))
        cur = con.cursor()

        cur.execute("""
            UPDATE atendimentos_ps
            SET ecg_realizado = 1,
                ecg_realizado_em = ?
            WHERE id = ?
        """, (datetime.now().isoformat(), id))

        con.commit()

        return jsonify({
            "ok": True,
            "id": id,
            "ecg_realizado": True
        })

    except Exception as e:
        return jsonify({
            "ok": False,
            "erro": str(e)
        }), 500

if __name__ == "__main__":
    iniciar_scheduler()
    app.run(
        host="127.0.0.1",
        port=5055,
        debug=False,
        use_reloader=False
    )

