"""
Lógica de gestão de posições abertas de opções.

Regras de domínio (Diego):
- VENDA: o que importa é o STRIKE (binário no vencimento), não o BE.
  Risco = Delta atual (proxy de probabilidade de virar ITM) + dias restantes.
  Pode reverter 100% até o último pregão. Erro a evitar: deixar prejuízo
  correr desproporcional (ex: -500%) sem critério.
- COMPRA: o que importa é o BE (precisa cobrir o prêmio pago).
  Prejuízo limitado ao prêmio, lucro ilimitado.
  Se andar contra logo no início, raramente compensa esperar reverter.
  Se prêmio já caiu muito (pouco a perder) e há tempo: segurar.
  Últimas 1-2 semanas: Theta acelera, recuperar fração > deixar virar pó.
"""
from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass
class Posicao:
    id_base: str
    acao: str
    operacao: str  # "VENDA DE PUT", "VENDA DE CALL", "COMPRA DE PUT", "COMPRA DE CALL"
    opcao: str
    strike: float
    preco_ativo: float
    be: float
    preco_opcao: float
    delta: float
    volatilidade: float
    quantidade: int
    preco_entrada: float
    theta_rs: float
    vencimento: date
    total_alocado: float
    lucro_prejuizo: float
    pct: float

    @property
    def is_venda(self) -> bool:
        return self.operacao.startswith("VENDA")

    @property
    def is_call(self) -> bool:
        return "CALL" in self.operacao

    @property
    def dias_venc(self) -> int:
        return (self.vencimento - date.today()).days

    @property
    def delta_abs(self) -> float:
        return abs(self.delta)

    @property
    def pct_extraido(self) -> Optional[float]:
        """Só faz sentido quando a posição vendida está no lucro."""
        if not self.is_venda or self.pct < 0:
            return None
        if self.preco_entrada == 0:
            return None
        return (self.preco_entrada - self.preco_opcao) / self.preco_entrada

    @property
    def pct_premio_perdido(self) -> Optional[float]:
        """Para compradas: quanto do prêmio pago já evaporou (0 a 1+)."""
        if self.is_venda:
            return None
        if self.preco_entrada == 0:
            return None
        return max(0.0, (self.preco_entrada - self.preco_opcao) / self.preco_entrada)

    @property
    def distancia_strike_pct(self) -> float:
        """Distância do preço atual ao strike, em % do preço do ativo.
        Positivo = preço está do lado seguro (OTM); negativo = ITM."""
        if self.preco_ativo == 0:
            return 0.0
        if self.is_call:
            # Para call vendida: seguro se preço < strike
            return (self.strike - self.preco_ativo) / self.preco_ativo
        else:
            # Para put vendida: seguro se preço > strike
            return (self.preco_ativo - self.strike) / self.preco_ativo


def classificar_venda(p: Posicao, vol_tipica: float = 0.35) -> dict:
    """
    Classifica risco de uma posição VENDIDA.
    Núcleo: distância até o STRIKE (não BE) relativizada pela volatilidade
    típica do ativo e pelos dias restantes — não um corte fixo de Delta.

    Ideia: um movimento "normal" esperado até o vencimento é proporcional a
    vol_tipica * sqrt(dias/252). Comparamos a distância real ao strike com
    esse movimento esperado para saber se o strike está "perto" ou "longe"
    em termos do próprio comportamento do ativo.
    """
    import math

    dias = max(p.dias_venc, 0)
    distancia_pct = abs(p.distancia_strike_pct)
    movimento_esperado = vol_tipica * math.sqrt(dias / 252) if dias > 0 else 0.0

    # Quantos "desvios" de movimento esperado o strike está de distância
    razao = distancia_pct / movimento_esperado if movimento_esperado > 0 else 99

    itm = p.distancia_strike_pct < 0  # já passou do strike

    if itm:
        status = "ja_itm"
        cor = "red"
        acao = "Já está do lado desfavorável do strike — decisão real: rolar, travar ou aceitar exercício"
    elif razao < 0.5 and dias <= 20:
        status = "risco_exercicio"
        cor = "red"
        acao = f"Strike está a só {distancia_pct:.1%}, dentro do movimento típico do ativo em {dias}d — risco real, não só MTM"
    elif razao < 1.0:
        status = "observar_proximidade"
        cor = "amber"
        acao = f"Strike a {distancia_pct:.1%} de distância, perto do movimento normal esperado em {dias}d — observar"
    elif p.pct_extraido is not None and p.pct_extraido >= 0.70:
        status = "considerar_realizar"
        cor = "green"
        acao = "Já capturou a maior parte do prêmio — considerar travar o ganho"
    elif p.pct < 0:
        status = "perda_mtm_controlada"
        cor = "gray"
        acao = f"Prejuízo é só MTM — strike está a {distancia_pct:.1%}, fora do movimento típico esperado em {dias}d. O que importa é o strike no vencimento, não esse número"
    else:
        status = "tranquila"
        cor = "gray"
        acao = "Sem ação necessária"

    return {
        "status": status,
        "cor": cor,
        "acao_sugerida": acao,
        "delta_abs": p.delta_abs,
        "dias_venc": dias,
        "distancia_strike_pct": distancia_pct,
        "razao_movimento": razao,
        "metrica_chave": f"Strike a {distancia_pct:.1%} / mov. típico {movimento_esperado:.1%} em {dias}d",
    }


def classificar_compra(p: Posicao) -> dict:
    """
    Classifica risco de uma posição COMPRADA.
    Núcleo: quanto do prêmio já evaporou x dias restantes.
    BE é o que importa (precisa cobrir o prêmio), não o strike.
    """
    pct_perdido = p.pct_premio_perdido or 0.0
    dias = p.dias_venc

    # Já perdeu quase tudo + ainda tem tempo -> pouco a perder, segurar
    if pct_perdido >= 0.85 and dias > 14:
        status = "pouco_a_perder"
        cor = "gray"
        acao = "Prêmio já caiu muito — custo de oportunidade baixo, considerar deixar correr"
    # Últimas 2 semanas, ainda com prêmio relevante -> Theta vai acelerar
    elif dias <= 14 and pct_perdido < 0.85:
        status = "decisao_urgente_theta"
        cor = "red"
        acao = "Últimas semanas: Theta acelera. Recuperar uma fração agora pode valer mais que esperar virar pó"
    # Andou contra desde o início, ainda no começo do prazo -> stop precoce
    elif p.pct <= -0.30 and dias > 21:
        status = "stop_precoce"
        cor = "amber"
        acao = "Andou contra logo no início — avaliar stop em vez de esperar reverter"
    elif p.pct >= 0.30:
        status = "no_lucro"
        cor = "green"
        acao = "No lucro — avaliar realizar, parcial ou deixar correr conforme momentum"
    else:
        status = "tranquila"
        cor = "gray"
        acao = "Sem ação necessária"

    return {
        "status": status,
        "cor": cor,
        "acao_sugerida": acao,
        "pct_premio_perdido": pct_perdido,
        "dias_venc": dias,
        "metrica_chave": f"{pct_perdido:.0%} do prêmio perdido / {dias}d",
    }


def classificar_posicao(p: Posicao, vol_tipica: float = 0.35) -> dict:
    base = classificar_venda(p, vol_tipica) if p.is_venda else classificar_compra(p)
    base["tipo"] = "venda" if p.is_venda else "compra"
    return base


PRIORIDADE_STATUS = {
    "ja_itm": 0,
    "risco_exercicio": 0,
    "decisao_urgente_theta": 0,
    "stop_precoce": 1,
    "observar_proximidade": 1,
    "considerar_realizar": 2,
    "no_lucro": 2,
    "pouco_a_perder": 3,
    "perda_mtm_controlada": 3,
    "tranquila": 4,
}
