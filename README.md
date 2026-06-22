# Sistema de opções — módulo de gestão (v1)

App para apoiar a decisão sobre posições de opções já abertas, usando a
lógica de assimetria compra vs venda definida com o Diego.

## v1 — o que faz e o que ainda não faz

**Faz:** lê um CSV exportado da planilha (Excel + Profit/RTD) e classifica
cada posição por urgência, separando a lógica de venda (o que importa é o
strike, não o BE) da lógica de compra (o que importa é o BE, e o
comportamento nos primeiros dias / últimas semanas antes do vencimento).

**Não faz ainda:** não lê o Profit em tempo real. RTD só funciona dentro do
Excel local — o app lê um snapshot que você exporta da planilha. Evoluir a
frequência de atualização é o próximo passo, depois que a v1 estiver
validada no dia a dia.

## Como usar

1. Na planilha do Excel, copie a tabela principal (linha de cabeçalho +
   posições abertas) para um CSV com exatamente estas colunas:

   ```
   ID_BASE,Acao,Operacao,Opcao,Strike,Preco_Ativo,BE,Preco_Opcao,Delta,
   Volatilidade,Quantidade,Preco_Entrada,Theta_RS,Vencimento,
   Total_Alocado,Lucro_Prejuizo,Pct
   ```

   - `Operacao`: exatamente `VENDA DE PUT`, `VENDA DE CALL`, `COMPRA DE PUT`
     ou `COMPRA DE CALL` (igual à planilha)
   - `Vencimento`: formato `AAAA-MM-DD`
   - `Delta`: negativo para puts vendidas (igual ao RTD do Profit)
   - `Volatilidade`, `Pct`: em decimal (0.25 para 25%, não 25)

2. Abra o app e envie esse CSV pela barra lateral (ou use os dados de
   exemplo, que são as 12 posições reais vistas nos prints da conversa).

3. As posições aparecem ordenadas por urgência — não pela ordem da
   planilha. As mais urgentes (já passaram o strike, ou opção comprada na
   janela final de Theta) aparecem primeiro.

## Arquivos do projeto

- `app.py` — interface Streamlit
- `logica_gestao.py` — regras de classificação (venda vs compra)
- `contexto_ativos.py` — ficha de característica dos ~12 ativos operados
  (volatilidade típica, driver de correlação). **Os números de volatilidade
  são estimativas iniciais, ainda não calibradas com dado histórico real —
  ajustar quando possível.**
- `posicoes_exemplo.csv` — dados reais de exemplo para testar sem precisar
  exportar nada

## Próximos passos (não incluídos nesta v1)

- Calibrar `vol_tipica` de cada ativo com volatilidade histórica real
  (ex: via API brapi), em vez dos valores estimados atuais
- Resolver a automação da exportação periódica do Excel (hoje é manual)
- Módulo de seleção de novas operações (regras de IV/gregas para escolher
  o que tomar, ainda não implementado)
