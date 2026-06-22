"""
Sistema de Opções — Módulo de Gestão
Diego — v1

Lê um CSV exportado da planilha de gerenciamento de opções (Excel + Profit/RTD)
e aplica a lógica de decisão por tipo de operação (compra vs venda), com
contexto por ativo, conforme os princípios definidos junto com o Diego.

v1: dados vêm de snapshot/export manual, não tempo real contínuo.
"""
import streamlit as st
import pandas as pd
from datetime import datetime, date

from logica_gestao import Posicao, classificar_posicao, PRIORIDADE_STATUS
from contexto_ativos import get_contexto, ATIVOS_OPERADOS

st.set_page_config(page_title="Sistema de Opções — Gestão", layout="wide")

COR_MAP = {
    "red": "#f7c1c1",
    "amber": "#fac775",
    "green": "#c0dd97",
    "gray": "#d3d1c7",
}
COR_TEXTO_MAP = {
    "red": "#791f1f",
    "amber": "#633806",
    "green": "#27500a",
    "gray": "#444441",
}

STATUS_LABELS = {
    "ja_itm": "Já passou o strike",
    "risco_exercicio": "Risco real de exercício",
    "observar_proximidade": "Observar proximidade",
    "considerar_realizar": "Considerar travar ganho",
    "perda_mtm_controlada": "Prejuízo é só MTM",
    "tranquila": "Tranquila",
    "decisao_urgente_theta": "Decisão urgente (Theta)",
    "stop_precoce": "Avaliar stop precoce",
    "pouco_a_perder": "Pouco a perder, segurar",
    "no_lucro": "No lucro",
}


def carregar_csv(arquivo) -> list[Posicao]:
    df = pd.read_csv(arquivo)
    posicoes = []
    for _, row in df.iterrows():
        venc = row["Vencimento"]
        if isinstance(venc, str):
            venc = datetime.strptime(venc, "%Y-%m-%d").date()
        posicoes.append(Posicao(
            id_base=row["ID_BASE"], acao=row["Acao"], operacao=row["Operacao"],
            opcao=row["Opcao"], strike=float(row["Strike"]), preco_ativo=float(row["Preco_Ativo"]),
            be=float(row["BE"]), preco_opcao=float(row["Preco_Opcao"]), delta=float(row["Delta"]),
            volatilidade=float(row["Volatilidade"]), quantidade=int(row["Quantidade"]),
            preco_entrada=float(row["Preco_Entrada"]), theta_rs=float(row["Theta_RS"]),
            vencimento=venc, total_alocado=float(row["Total_Alocado"]),
            lucro_prejuizo=float(row["Lucro_Prejuizo"]), pct=float(row["Pct"]),
        ))
    return posicoes


st.title("Sistema de opções — gestão de posições")
st.caption(
    "v1 · dados vêm de um snapshot exportado da planilha (Excel + Profit/RTD), "
    "não é tempo real contínuo ainda."
)

with st.sidebar:
    st.header("Dados")
    arquivo = st.file_uploader("CSV exportado da planilha", type=["csv"])
    usar_exemplo = st.checkbox("Usar dados de exemplo (12 posições reais)", value=arquivo is None)
    st.divider()
    st.caption(
        "Volatilidade típica por ativo é estimativa inicial — "
        "recalibrar com dado histórico real quando possível."
    )

if arquivo is not None:
    posicoes = carregar_csv(arquivo)
elif usar_exemplo:
    posicoes = carregar_csv("posicoes_exemplo.csv")
else:
    st.info("Envie um CSV ou marque para usar os dados de exemplo.")
    st.stop()

# Classificar todas as posições
classificadas = []
for p in posicoes:
    ctx = get_contexto(p.acao)
    c = classificar_posicao(p, vol_tipica=ctx["vol_tipica"])
    classificadas.append((p, c))

classificadas.sort(key=lambda pc: PRIORIDADE_STATUS.get(pc[1]["status"], 9))

# Métricas de topo
total_pl = sum(p.lucro_prejuizo for p, _ in classificadas)
total_alocado = sum(p.total_alocado for p, _ in classificadas)
n_urgentes = sum(1 for _, c in classificadas if PRIORIDADE_STATUS.get(c["status"], 9) == 0)

col1, col2, col3, col4 = st.columns(4)
col1.metric("P&L total", f"R$ {total_pl:,.2f}")
col2.metric("Capital alocado", f"R$ {total_alocado:,.2f}")
col3.metric("Posições", len(classificadas))
col4.metric("Decisão urgente", n_urgentes)

st.divider()

for p, c in classificadas:
    cor_bg = COR_MAP[c["cor"]]
    cor_txt = COR_TEXTO_MAP[c["cor"]]
    label = STATUS_LABELS.get(c["status"], c["status"])

    with st.container(border=True):
        cols = st.columns([3, 2, 2, 2, 3])
        cols[0].markdown(f"**{p.acao} · {p.operacao.lower()}**")
        cols[0].caption(f"{p.opcao} · vence em {p.dias_venc} dias")
        cols[1].markdown(
            f"<span style='background:{cor_bg};color:{cor_txt};padding:2px 8px;"
            f"border-radius:6px;font-size:13px'>{label}</span>",
            unsafe_allow_html=True,
        )
        cols[2].metric("P&L", f"R$ {p.lucro_prejuizo:,.2f}", f"{p.pct:+.0%}")
        cols[3].caption(c["metrica_chave"])
        cols[4].write(c["acao_sugerida"])

        with st.expander("Detalhes"):
            d1, d2, d3, d4 = st.columns(4)
            d1.write(f"Strike: {p.strike:.2f}")
            d1.write(f"Preço ativo: {p.preco_ativo:.2f}")
            d2.write(f"BE: {p.be:.2f}")
            d2.write(f"Preço opção: {p.preco_opcao:.2f}")
            d3.write(f"Delta: {p.delta:.2f}")
            d3.write(f"Vol. implícita: {p.volatilidade:.1%}")
            d4.write(f"Theta R$: {p.theta_rs:.2f}")
            d4.write(f"Qtd: {p.quantidade}")

            ctx = get_contexto(p.acao)
            if ctx.get("contexto"):
                st.caption(f"Contexto do ativo: {ctx['contexto']}")
