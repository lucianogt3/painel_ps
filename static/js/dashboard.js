// dashboard.js - Monitor Inteligente PS (VERSÃO CORRIGIDA)
let dadosGlobais = [];
let ultimaAtualizacao = null;
let intervaloCarregar = null;

// ==================== CONFIGURAÇÕES ====================
const CONFIG = {
    autoRefreshInterval: 10000,  // 10 segundos
    debug: true                   // Ativa logs para debug
};

// ==================== UTILITÁRIOS ====================
function log(msg, tipo = 'info') {
    if (!CONFIG.debug) return;
    const prefix = tipo === 'error' ? '❌' : tipo === 'success' ? '✅' : '📊';
    console.log(`${prefix} [Dashboard] ${msg}`);
}

function setText(id, valor) {
    const el = document.getElementById(id);
    if (el && el.innerText !== String(valor)) {
        el.innerText = valor;
        log(`Atualizado ${id}: ${valor}`);
    }
}

function escapeHtml(str) {
    if (!str) return '';
    return str.replace(/[&<>]/g, m => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[m]));
}

function badge(status) {
    const s = status || '-';
    const textoUpper = s.toUpperCase();
    
    let tipo = 'neutral';
    if (textoUpper.includes('LIBERADO') || textoUpper.includes('EXAMES_OK') || textoUpper.includes('TUDO_LIBERADO')) {
        tipo = 'ok';
    } else if (textoUpper.includes('PENDENTE') || textoUpper.includes('AGUARDANDO') || textoUpper.includes('NAO_CONSULTADO')) {
        tipo = 'warn';
    } else if (textoUpper.includes('CRITICO') || textoUpper.includes('ERRO')) {
        tipo = 'danger';
    } else if (textoUpper.includes('INFO')) {
        tipo = 'info';
    }
    
    const textoExibicao = s.replace(/_/g, ' ');
    return `<span class="badge badge-${tipo}">${escapeHtml(textoExibicao)}</span>`;
}

function calcularTempoPermanencia(a) {
    const entradaStr = a.entrada_ps;
    if (!entradaStr) return '-';
    
    // Parse do horário "HH:MM"
    const partes = entradaStr.match(/(\d{2}):(\d{2})/);
    if (!partes) return '-';
    
    const agora = new Date();
    const entrada = new Date();
    entrada.setHours(parseInt(partes[1]), parseInt(partes[2]), 0, 0);
    
    // Se a hora de entrada for maior que agora, é do dia anterior
    if (entrada > agora) {
        entrada.setDate(entrada.getDate() - 1);
    }
    
    let diffMs = agora - entrada;
    if (diffMs < 0) diffMs = 0;
    
    const minutosTotal = Math.floor(diffMs / 60000);
    const horas = Math.floor(minutosTotal / 60);
    const minutos = minutosTotal % 60;
    return `${String(horas).padStart(2, '0')}h ${String(minutos).padStart(2, '0')}min`;
}

function obterMedicoExibicao(medico) {
    if (!medico) return '-';
    const upper = medico.trim().toUpperCase();
    if (upper === 'DOR TORACICA' || upper === 'SEPSE' || upper === 'AVC') return '-';
    return escapeHtml(medico);
}

function textoStatusPrincipal(a) {
    const s = a.status_final || 'ATIVO';
    const mapa = {
        'EXAMES_OK_AGUARDANDO_DESFECHO': '✅ Aguardando desfecho',
        'LAB_OK_SEM_IMAGEM': '📋 Lab OK',
        'IMAGEM_OK_SEM_LAB': '🖼️ Imagem OK',
        'AGUARDANDO_EXAME': '⏳ Aguardando exame',
        'SEM_EXAMES_SOLICITADOS': '📭 Sem exames',
        'EM_ANALISE': '🔍 Em análise',
        'ATIVO': '🟢 Ativo'
    };
    return mapa[s] || s;
}

function classeLinha(a) {
    const final = a.status_final;
    if (final === 'EXAMES_OK_AGUARDANDO_DESFECHO' ||
        final === 'LAB_OK_SEM_IMAGEM' ||
        final === 'IMAGEM_OK_SEM_LAB') {
        return 'pisca-ok';
    }
    return '';
}

function atualizarCardsResumo(dados) {
    const ativos = dados.length;
    const pacientesOk = dados.filter(a =>
        a.status_final === 'EXAMES_OK_AGUARDANDO_DESFECHO' ||
        a.status_final === 'LAB_OK_SEM_IMAGEM' ||
        a.status_final === 'IMAGEM_OK_SEM_LAB'
    ).length;
    const pacientesPendentes = dados.filter(a =>
        a.status_final === 'AGUARDANDO_EXAME'
    ).length;
    
    setText('ativos', ativos);
    setText('ok', pacientesOk);
    setText('pendentes', pacientesPendentes);
}

function renderizarTabela(dados) {
    const tbody = document.getElementById('tbody');
    if (!tbody) {
        log('Elemento tbody não encontrado!', 'error');
        return false;
    }
    
    log(`Renderizando ${dados.length} pacientes na tabela`);
    
    if (!dados.length) {
        tbody.innerHTML = `<tr><td colspan="10" style="text-align:center;">Nenhum paciente encontrado</td></tr>`;
        return true;
    }
    
    const html = dados.map(a => {
        const medico = obterMedicoExibicao(a.medico);
        const nomeEncontrado = a.paciente_nome_lab || a.paciente_nome_imagem || '-';
        const statusText = textoStatusPrincipal(a);
        
        return `
            <tr class="${classeLinha(a)}">
                <td><strong>${escapeHtml(a.paciente_iniciais || '-')}</strong></td>
                <td>${escapeHtml(nomeEncontrado)}</td>
                <td>${escapeHtml(a.local || '-')}</td>
                <td>${escapeHtml(a.entrada_ps || '-')}</td>
                <td>${calcularTempoPermanencia(a)}</td>
                <td>${medico}</td>
                <td>${escapeHtml(a.protocolo || '-')}</td>
                <td>${badge(a.status_laboratorio)}</td>
                <td>${badge(a.status_imagem)}</td>
                <td>${badge(statusText)}</td>
            </tr>
        `;
    }).join('');
    
    tbody.innerHTML = html;
    log(`Tabela atualizada com ${dados.length} linhas`);
    return true;
}

function aplicarFiltros(dados) {
    const buscaEl = document.getElementById('busca');
    if (!buscaEl) return dados;
    
    const busca = buscaEl.value.trim().toUpperCase();
    if (!busca) return dados;
    
    return dados.filter(a => {
        const texto = [
            a.paciente_iniciais,
            a.paciente_nome_lab,
            a.paciente_nome_imagem,
            a.local,
            a.medico,
            a.status_laboratorio,
            a.status_imagem,
            a.status_final
        ].join(' ').toUpperCase();
        return texto.includes(busca);
    });
}

// ==================== CARREGAMENTO DE DADOS ====================
async function carregarDados() {
    try {
        log('Carregando dados da API...');
        const resposta = await fetch('/api/atendimentos/ativos', {
            headers: { 'Cache-Control': 'no-cache' }
        });
        
        if (!resposta.ok) throw new Error(`HTTP ${resposta.status}`);
        
        const novosDados = await resposta.json();
        const novoJson = JSON.stringify(novosDados);
        const antigoJson = JSON.stringify(dadosGlobais);
        
        if (novoJson !== antigoJson) {
            log(`Dados alterados! Antes: ${dadosGlobais.length}, Agora: ${novosDados.length}`, 'success');
            dadosGlobais = novosDados;
            ultimaAtualizacao = new Date();
            renderizar();
        } else {
            log('Nenhuma mudança nos dados', 'info');
        }
        
        return true;
    } catch (e) {
        log(`Erro ao carregar: ${e.message}`, 'error');
        return false;
    }
}

function renderizar() {
    if (!dadosGlobais.length) {
        log('Sem dados para renderizar ainda');
        const tbody = document.getElementById('tbody');
        if (tbody) tbody.innerHTML = `<tr><td colspan="10" style="text-align:center;">Carregando...</td></tr>`;
        return;
    }
    
    atualizarCardsResumo(dadosGlobais);
    const dadosFiltrados = aplicarFiltros(dadosGlobais);
    renderizarTabela(dadosFiltrados);
    
    // Atualiza timestamp da última atualização
    const timestampEl = document.getElementById('ultimaAtualizacao');
    if (timestampEl && ultimaAtualizacao) {
        timestampEl.innerText = `Última atualização: ${ultimaAtualizacao.toLocaleTimeString()}`;
    }
}

// ==================== AÇÕES MANUAIS ====================
async function rodarPainel() {
    log('Forçando atualização do painel...');
    const btn = document.querySelector('.btn-atualizar');
    const originalText = btn?.innerHTML;
    
    if (btn) {
        btn.disabled = true;
        btn.innerHTML = '⏳ Atualizando...';
    }
    
    try {
        const response = await fetch('/api/rodar-painel', { 
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        
        log('Painel atualizado com sucesso!', 'success');
        
        // Aguarda 2 segundos e recarrega os dados
        setTimeout(() => {
            carregarDados();
        }, 2000);
        
    } catch (e) {
        log(`Erro ao rodar painel: ${e.message}`, 'error');
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = originalText || '⟳ Atualizar agora';
        }
    }
}

// ==================== INICIALIZAÇÃO ====================
function iniciarAtualizacoes() {
    log('Iniciando monitor PS...', 'success');
    
    // Limpa intervalo anterior se existir
    if (intervaloCarregar) clearInterval(intervaloCarregar);
    
    // Carrega imediatamente
    carregarDados();
    
    // Configura refresh automático
    intervaloCarregar = setInterval(() => {
        carregarDados();
    }, CONFIG.autoRefreshInterval);
    
    log(`Auto-refresh configurado a cada ${CONFIG.autoRefreshInterval / 1000} segundos`);
}

// Adiciona timestamp no dashboard
function adicionarTimestamp() {
    const panel = document.querySelector('.panel');
    if (panel && !document.getElementById('ultimaAtualizacao')) {
        const div = document.createElement('div');
        div.id = 'ultimaAtualizacao';
        div.style.cssText = 'padding: 0.5rem 1.5rem; font-size: 0.7rem; color: #64748b; text-align: right; border-top: 1px solid #e2e8f0;';
        panel.appendChild(div);
    }
}

// Exporta para escopo global
window.rodarPainel = rodarPainel;

// Inicia quando o DOM estiver pronto
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
        adicionarTimestamp();
        iniciarAtualizacoes();
    });
} else {
    adicionarTimestamp();
    iniciarAtualizacoes();
}