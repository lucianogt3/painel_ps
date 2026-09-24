from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text
from datetime import datetime
from database import Base


class AtendimentoPS(Base):
    __tablename__ = "atendimentos_ps"

    id = Column(Integer, primary_key=True, index=True)

    chave_painel = Column(String(255), index=True)
    paciente_iniciais = Column(String(50), index=True)

    paciente_nome_lab = Column(String(255), nullable=True)
    paciente_nome_imagem = Column(String(255), nullable=True)

    local = Column(String(100), nullable=True)
    entrada_ps = Column(String(50), nullable=True)
    entrada_ps_dt = Column(DateTime, nullable=True)

    medico = Column(String(255), nullable=True)
    convenio = Column(String(255), nullable=True)
    protocolo = Column(String(100), nullable=True)

    status_painel = Column(String(100), nullable=True)
    status_laboratorio = Column(String(100), default="NAO_CONSULTADO")
    status_imagem = Column(String(100), default="NAO_CONSULTADO")
    status_final = Column(String(100), default="ATIVO")

    atendimento_hemo = Column(String(100), nullable=True)
    prescricao_hemo = Column(String(100), nullable=True)
    protocolo_clinux = Column(String(100), nullable=True)

    ecg_realizado = Column(Boolean, default=False)
    ecg_realizado_em = Column(DateTime, nullable=True)


    exames_lab_json = Column(Text, nullable=True)
    exames_img_json = Column(Text, nullable=True)

    primeira_vez_painel = Column(DateTime, default=datetime.now)
    ultima_vez_painel = Column(DateTime, default=datetime.now)

    exames_ok_em = Column(DateTime, nullable=True)
    saiu_painel_em = Column(DateTime, nullable=True)

    tempo_total_ps_min = Column(Integer, nullable=True)
    tempo_apos_exames_ok_min = Column(Integer, nullable=True)

    ativo = Column(Boolean, default=True)

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)


class EventoAtendimento(Base):
    __tablename__ = "eventos_atendimento"

    id = Column(Integer, primary_key=True, index=True)
    atendimento_id = Column(Integer, index=True)
    tipo = Column(String(100))
    descricao = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
