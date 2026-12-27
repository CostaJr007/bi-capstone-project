# Blueprint Arquitetural e Técnico do Dashboard — National Retail Chain BI Suite

**Fase:** Part 3 — Final Interactive Dashboard (Looker Studio / Power BI / Tableau)  
**Camada de Dados:** BigQuery Gold (`bi_analytics`) — Medallion Architecture (`bi_raw` → `bi_staging` → `bi_analytics`)  
**Alinhamento:** [SRD](file:///c:/Users/adeil/.gemini/antigravity/scratch/bi-capstone-project/docs/01_stakeholder_requirement_document.md) | [PRD](file:///c:/Users/adeil/.gemini/antigravity/scratch/bi-capstone-project/docs/02_project_requirement_document.md) | [BI Strategy](file:///c:/Users/adeil/.gemini/antigravity/scratch/bi-capstone-project/docs/03_bi_strategy_document.md) | [SQL README](file:///c:/Users/adeil/.gemini/antigravity/scratch/bi-capstone-project/sql/README.md)  
**Status:** Pronto para implementação

> **Nota de Pré-Requisito (Moeda):** O arquivo fonte `retail_sales_dataset.xlsx` não especifica a moeda. Confirmar o símbolo monetário oficial (ex.: `R$` ou `US$`) com o CRO antes da publicação executiva.

---

## 1. Visão Geral da Arquitetura do Dashboard

### 1.1 Conexão com o Star Schema & Marts (BigQuery `bi_analytics`)

| Tipo | Objeto BigQuery | Granularidade | Uso Principal no Dashboard |
| :--- | :--- | :--- | :--- |
| **Fato** | `fact_sales` | 1 linha por transação (`transaction_id`, 5.000 linhas) | Drill-down interativo, filtros cruzados e RLS (`region`, `category`) |
| **Dimensão** | `dim_date` | 1 linha por dia (`2023-01-01` a `2025-12-31`) | Eixo temporal, bandeiras `is_partial_year` e `is_within_data_range` |
| **Dimensão** | `dim_store` | 1 linha por loja (`5` lojas em `4` regiões) | Filtros regionais e normalização via `stores_in_region` |
| **Dimensão** | `dim_product` | 1 linha por produto (`50` SKUs) | Hierarquia `category` → `sub_category` → `product_name` e margem base |
| **Dimensão (Segura)** | `vw_analyst_customer_masked` | 1 linha por cliente (`200` clientes) | Uso padrão para `Analyst` / Marketing (PII mascarada) |
| **Dimensão (Restrita)** | `dim_customer` | 1 linha por cliente (`200` clientes) | Policy Tags `pii_restricted` em `first_name`, `last_name`, `birth_date` |
| **Mart** | `mart_executive_monthly` | 1 linha por mês | Performance `< 5s` na visão executiva (MoM e YoY mesmo mês) |
| **View Executiva** | `vw_executive_overview` | 1 linha por mês | Fonte sem PII autorizada para `Executive` |
| **Mart** | `mart_store_monthly` | 1 linha por mês × loja | Comparativo regional e por loja pré-agregado |
| **Mart** | `mart_category_discount` | 1 linha por categoria × subcategoria × desconto | Matriz de impacto de desconto (`0%`–`15%`) |
| **Mart** | `mart_customer_rfm_clv` | 1 linha por cliente (sem PII) | Segmentação RFM (`Champions`, `Loyal Customers`, `At Risk`, `Hibernating`, `Potential / Core`) e CLV |
| **Auditoria** | `dq_audit_summary` | 1 linha (última execução) | Monitoramento de reconciliação Bronze → Silver → Gold e anomalias |

### 1.2 Princípios de UX, Storytelling e Identidade Visual
- **Layout em padrão F (16:9, 1280×720 / 1920×1080):** Cabeçalho com título + filtros globais + badge de data da última carga → Faixa superior de KPIs (máx. 5 cartões) → Visuais primários de tendência/comparação → Detalhamento granular / tabela acionável.
- **Paleta acessível (daltonismo-segura):**
  - Primária (Receita / Positivo): Azul Petróleo `#0F4C81`
  - Secundária (Lucro / Margem): Verde Esmeralda `#1B9E77`
  - Alerta / Desconto / Ano Parcial: Âmbar `#D97706`
  - Risco / Queda / Anomalia: Vermelho Tijolo `#C0392B`
  - Neutro / Comparativo anterior: Cinza Ardósia `#64748B`
  - Fundo de canvas: `#F8FAFC` com cards `#FFFFFF` e borda `#E2E8F0`.
- **Hierarquia Tipográfica:** KPI Value `28–32pt Bold` | Título de Gráfico `13–14pt SemiBold` | Rótulos/Eixos `10pt Regular` | Nota de Governança/Caveat `9pt Italic`.
- **Rótulos Dinâmicos:** Sempre exibir período selecionado, indicador de `Ano Parcial (2023/2025)` quando aplicável e tooltip explicativo nos KPIs.

---

## 2. Estrutura das 5 Páginas / Visões por Audiência

### Página 1 — Executive Overview
- **Audiência Primária:** Chief Revenue Officer (CRO), BI Director  
- **Fonte Principal:** `vw_executive_overview` / `mart_executive_monthly` (fallback filtrado via `fact_sales` + `dim_date` + `dim_store` + `dim_product`)  
- **Perguntas do SRD Respondidas:**
  - **Q1** (receita/lucro por categoria — visão resumo)
  - **Q2** (tendências de vendas diárias, mensais e trimestrais)
  - **Q5** (impacto agregado de descontos na receita e lucro)
  - **Q6** (Average Order Value — AOV)
  - **Q7** (meios de pagamento mais usados)

#### Wireframe Textual / ASCII
```text
+----------------------------------------------------------------------------------+
| EXECUTIVE OVERVIEW — National Retail Chain          [Últ. Atualização: Daily]    |
| Filtros: [Date Range v] [Region/Store v] [Category v] [Demographics v]           |
| [!] Aviso: 2023 e 2025 são anos parciais (dados: 2023-09-10 a 2025-09-09)        |
+----------------------------------------------------------------------------------+
| [Total Revenue]  | [Total Profit]  | [Net Margin %] | [AOV]        | [YoY Same-Mo]
|  $XXX,XXX        |  $XX,XXX        |  XX.X%         |  $XXX.XX     |  +X.X% ▲
|  MoM: +X.X%      |  Disc: -$XX,XXX |  Meta: --      |  Tx: 5,000   |  (vs m. ant.)
+----------------------------------------------------------------------------------+
| (A) Receita & Lucro Mensal + YoY Comparável (Combo)   | (B) Receita por Categoria|
|  [Barras: Receita | Linha: Lucro | Linha tracej: PY]  |  [Bar Horizontal % + $]  |
|  (Área sombreada/sinalizada p/ meses parciais)        |  Electronics / Fashion / |
|                                                       |  Groceries               |
+-------------------------------------------------------+--------------------------+
| (C) Ponte de Receita: Bruta -> Desconto -> Líquida    | (D) Mix de Pagamento     |
|  [Waterfall Chart: gross_sales | -discount | total]   |  [Bar 100% / Horizontal] |
+-------------------------------------------------------+--------------------------+
| (E) Resumo Mensal Executivo (Tabela com sparkline e semáforo MoM / YoY)          |
+----------------------------------------------------------------------------------+
```

| Visual | Tipo de Gráfico Ideal | Campos Utilizados | Pergunta SRD |
| :--- | :--- | :--- | :--- |
| KPI Cards (5) | Scorecard com comparativo | `total_revenue`, `total_profit`, `profit_margin_pct`, `aov`, `yoy_same_month_growth_pct`, `mom_revenue_growth_pct` | Q2, Q5, Q6 |
| (A) Tendência Mensal | Combo (Colunas + Linhas) | `month_start` (`dim_date.is_partial_year`), `total_revenue`, `total_profit`, `prior_year_same_month_revenue` | Q2 |
| (B) Receita por Categoria | Barras Horizontais | `category`, `total_sales`, `profit`, `profit_margin_pct` (tooltip) | Q1 |
| (C) Waterfall de Desconto | Cascata (Waterfall) | `gross_revenue`, `-total_discount`, `total_revenue`, `total_cost`, `total_profit` | Q5 |
| (D) Meios de Pagamento | Barras Horizontais (% e valor) | `payment_method`, `transactions`, `total_sales`, `aov` (tooltip) | Q7 |
| (E) Tabela Executiva | Tabela dinâmica c/ condicional | `year_month`, `transactions`, `active_customers`, `total_revenue`, `total_profit`, `profit_margin_pct`, `mom_revenue_growth_pct`, `yoy_same_month_growth_pct` | Q2, Q5, Q6 |

---

### Página 2 — Product & Category Performance
- **Audiência Primária:** Product Category Managers, CRO  
- **Fonte Principal:** `mart_category_discount`, `fact_sales`, `dim_product`, `dim_date`  
- **Perguntas do SRD Respondidas:**
  - **Q1** (quais produtos e categorias geram mais receita e lucro)
  - **Q2** (sazonalidade e tendência por categoria)
  - **Q5** (como os descontos afetam receita e lucro)

#### Wireframe Textual / ASCII
```text
+----------------------------------------------------------------------------------+
| PRODUCT & CATEGORY PERFORMANCE                       [RLS: Escopo por Categoria] |
| Filtros: [Date v] [Category v] [SubCategory v] [Discount % v] [Store v]          |
+----------------------------------------------------------------------------------+
| [Total Revenue] | [Total Profit] | [Profit Margin %] | [Total Discount] | [Neg. Profit Tx]
|  $XXX,XXX       |  $XX,XXX       |  XX.X%            |  $XX,XXX         |  0 ✓
+----------------------------------------------------------------------------------+
| (A) Matriz Receita x Margem por Categoria/SubCat      | (B) Impacto do Desconto  |
|  [Scatter/Bubble: X=total_sales, Y=margin%,           |  [Combo: X=discount      |
|   Size=units_sold, Color=category]                    |   (0% a 15%), Bar=Rev,   |
|                                                       |   Line=Profit Margin %]  |
+-------------------------------------------------------+--------------------------+
| (C) Top 10 Produtos por Lucro  | (D) Bottom 10 Produtos por Lucro/Margem         |
|  [Bar Horizontal c/ SKU/Nome]  |  [Bar Horizontal — candidatos a revisão]        |
+--------------------------------+-------------------------------------------------+
| (E) Matriz Detalhada: Category > SubCategory > Product (Expandível c/ drill-down)|
|  | Units | Gross Sales | Discount | Net Sales | Total Cost | Profit | Margin % | |
+----------------------------------------------------------------------------------+
```

| Visual | Tipo de Gráfico Ideal | Campos Utilizados | Pergunta SRD |
| :--- | :--- | :--- | :--- |
| KPI Cards (5) | Scorecard | `total_revenue`, `total_profit`, `profit_margin_pct`, `total_discount`, `negative_profit_tx_count` | Q1, Q5 |
| (A) Portfólio Categoria | Dispersão (Bubble Chart) | `sub_category`, `total_sales`, `profit_margin_pct`, `units_sold`, `category` | Q1 |
| (B) Elasticidade de Desconto | Combo (Barras + Linha) | `discount` (`0%`–`15%`), `total_revenue`, `total_profit`, `profit_margin_pct` | Q5 |
| (C) Top 10 Produtos | Barras Horizontais (ordenado DESC) | `product_name`, `profit`, `total_sales`, `profit_margin_pct` (tooltip) | Q1 |
| (D) Bottom 10 Produtos | Barras Horizontais (ordenado ASC) | `product_name`, `profit`, `profit_margin_pct`, `is_profitable_at_15pct_disc` | Q1, Q5 |
| (E) Tabela Hierárquica | Matriz / Pivot expandível | `category` → `sub_category` → `product_name`, `quantity`, `gross_sales`, `discount_amount`, `total_sales`, `total_cost`, `profit`, `profit_margin_pct` | Q1, Q2, Q5 |

---

### Página 3 — Store & Regional Comparison
- **Audiência Primária:** Regional Store Managers, CRO  
- **Fonte Principal:** `mart_store_monthly`, `fact_sales`, `dim_store`, `dim_date`  
- **Perguntas do SRD Respondidas:**
  - **Q2** (tendência temporal por loja/região)
  - **Q3** (quais lojas ou regiões têm melhor desempenho)
  - **Q6** (AOV por loja/região)

#### Wireframe Textual / ASCII
```text
+----------------------------------------------------------------------------------+
| STORE & REGIONAL COMPARISON                       [RLS: Escopo por Região/Loja]  |
| Filtros: [Date v] [Region v] [Store v] [Category v] [Visualização: Total|Por Loja]
| [!] Nota: Região East possui 2 lojas (S002, S005); use métrica normalizada       |
+----------------------------------------------------------------------------------+
| [Best Store]    | [Avg Rev / Store] | [Top Region (Total)] | [Top Region (/Loja)]|
|  Store Name     |  $XX,XXX          |  East (2 lojas)      |  Region (1 loja)    |
+----------------------------------------------------------------------------------+
| (A) Total vs Normalizado por Loja (Região)            | (B) Ranking de Lojas     |
|  [Grouped Bar: total_revenue vs rev_per_store]        |  [Bar Horizontal: 5 lojas|
|                                                       |   Rev, Profit e Margem]  |
+-------------------------------------------------------+--------------------------+
| (C) Evolução Mensal por Loja / Região (Multi-line)                               |
|  [Line Chart: X=month_start, Y=total_revenue ou AOV, Legend=store_name / region] |
+----------------------------------------------------------------------------------+
| (D) Heatmap: Loja x Categoria (Margem % ou Receita)   | (E) Tabela Comparativa   |
|  [Matrix com escala de cor contínua]                  |  [store, city, region,   |
|                                                       |   stores_in_region,      |
|                                                       |   tx, rev, profit, aov]  |
+-------------------------------------------------------+--------------------------+
```

| Visual | Tipo de Gráfico Ideal | Campos Utilizados | Pergunta SRD |
| :--- | :--- | :--- | :--- |
| KPI Cards (4) | Scorecard contextual | `store_name`, `avg_revenue_per_store`, `region`, `stores_in_region` | Q3 |
| (A) Total vs Por Loja | Barras Agrupadas | `region`, `total_revenue`, `revenue_per_store` (`SUM(total_revenue) / MAX(stores_in_region)`) | Q3 |
| (B) Ranking de Lojas | Barras Horizontais | `store_name`, `city`, `total_revenue`, `total_profit`, `profit_margin_pct` | Q3 |
| (C) Tendência Regional | Linhas Múltiplas | `month_start`, `region`/`store_name`, `total_revenue`, `aov` | Q2, Q3, Q6 |
| (D) Mix Loja × Categoria | Matriz de Calor (Heatmap) | `store_name`, `category`, `total_sales` (ou `profit_margin_pct`) | Q1, Q3 |
| (E) Tabela de Lojas | Tabela ordenável | `store_id`, `store_name`, `city`, `region`, `stores_in_region`, `transactions`, `total_revenue`, `total_profit`, `aov`, `profit_margin_pct` | Q3, Q6 |

---

### Página 4 — Customer Demographics & Behavior
- **Audiência Primária:** Head of Marketing, BI Analysts  
- **Fonte Principal:** `mart_customer_rfm_clv`, `vw_analyst_customer_masked` (sem PII), `fact_sales`, `dim_date`  
- **Perguntas do SRD Respondidas:**
  - **Q4** (como demografia — idade, gênero, cidade — influencia vendas)
  - **Q6** (AOV, CLV e comportamento de recompra)
  - **Q7** (meios de pagamento mais usados por perfil)

#### Wireframe Textual / ASCII
```text
+----------------------------------------------------------------------------------+
| CUSTOMER DEMOGRAPHICS & BEHAVIOR                 [PII Mascarada: Sem Nome/Nasc.] |
| Filtros: [Date v] [Age Band v] [Gender v] [City v] [RFM Segment v] [Store v]     |
| [!] Tenure baseado em first_purchase_date (evita artefato de 996 tx pré-JoinDate)|
+----------------------------------------------------------------------------------+
| [Active Customers] | [Repeat Rate %] | [Avg CLV]   | [Avg Recency] | [Homonyms]  |
|  200               |  XX.X%          |  $X,XXX.XX  |  XX dias      |  1 par id.  |
+----------------------------------------------------------------------------------+
| (A) Receita e Clientes por Faixa Etária & Gênero      | (B) Segmentação RFM      |
|  [Stacked/Grouped Bar: age_band x gender]             |  [Treemap/Bar: Champions,|
|                                                       |   Loyal, Potential,      |
|                                                       |   At Risk, Hibernating]  |
+-------------------------------------------------------+--------------------------+
| (C) Receita por Cidade do Cliente                     | (D) Distribuição de CLV  |
|  [Bar Horizontal ou Mapa preenchido: city vs CLV/Rev] |  [Histograma: monetary_  |
|                                                       |   clv por customer_id]   |
+-------------------------------------------------------+--------------------------+
| (E) Pagamento por Faixa Etária (100% Stacked Bar)     | (F) Tabela RFM (Anônima) |
|  [age_band x payment_method]                          |  [customer_id, rfm_code, |
|                                                       |   segment, freq, clv,    |
|                                                       |   tenure_days (masked)]  |
+-------------------------------------------------------+--------------------------+
```

| Visual | Tipo de Gráfico Ideal | Campos Utilizados | Pergunta SRD |
| :--- | :--- | :--- | :--- |
| KPI Cards (5) | Scorecard | `active_customers`, `repeat_purchase_rate`, `avg_observed_clv`, `avg_recency_days`, `homonym_customer_rows` | Q4, Q6 |
| (A) Faixa Etária × Gênero | Barras Agrupadas | `age_band`, `gender`, `total_sales`, `active_customers` | Q4 |
| (B) Segmentos RFM | Treemap ou Barras Horizontais | `rfm_segment`, `customer_id` (COUNT), `monetary_clv` (SUM), `frequency` (AVG) | Q6 |
| (C) Receita por Cidade | Barras Horizontais / Mapa | `city`, `total_sales`, `observed_clv` (média) | Q4, Q6 |
| (D) Distribuição de CLV | Histograma | `monetary_clv` (faixas), `COUNT(DISTINCT customer_id)` | Q6 |
| (E) Pagamento × Demografia | Barras 100% Empilhadas | `age_band`, `payment_method`, `transactions` | Q4, Q7 |
| (F) Tabela de Clientes (Mascarada) | Tabela pesquisável | `customer_id`, `rfm_code`, `rfm_segment`, `gender`, `age_band`, `city`, `frequency`, `recency_days`, `monetary_clv`, `customer_tenure_days` | Q4, Q6 |

---

### Página 5 — Data Quality & Governance
- **Audiência Primária:** BI Director, Analysts / Data Stewards  
- **Fonte Principal:** `dq_audit_summary`, `fact_sales`, `dim_customer`, `dim_date`  
- **Perguntas do SRD / Requisitos PRD Atendidos:**
  - Requisito Não Funcional: **100% de alinhamento com a fonte (`bi_raw`)**
  - Monitoramento de refresh diário e latência `< 5s`
  - Visibilidade transparente de anomalias de dados sinalizadas no profiling

#### Wireframe Textual / ASCII
```text
+----------------------------------------------------------------------------------+
| DATA QUALITY & GOVERNANCE                         [Acesso: BI Director / Analyst]|
| Última Auditoria: [audit_run_at]  |  Pipeline Status: [● HEALTHY — Daily OK]     |
+----------------------------------------------------------------------------------+
| [Bronze Rows]  | [Silver Rows]  | [Gold Rows]   | [Reconciliation] | [Neg.Profit]|
|  5,000         |  5,000         |  5,000        |  100.0% ✓        |  0 ✓        |
+----------------------------------------------------------------------------------+
| (A) Funil / Reconciliação Medallion (Bronze -> Silver -> Gold)                   |
|  [Bar Chart: raw_tx_count = stg_tx_count = gold_tx_count | Receita Total Gold]   |
+----------------------------------------------------------------------------------+
| (B) Monitor de Anomalias Catalogadas (Profiling)      | (C) Pré-Join por Mês     |
|  - Pré-JoinDate: 996 tx (19.9%) [FLAGGED]             |  [Column Chart:          |
|  - Pares Homônimos: 1 par (2 linhas) [FLAGGED]        |   pre_join_tx_count      |
|  - Anos Parciais: 2023, 2025 [FLAGGED]                |   por month_start]       |
+-------------------------------------------------------+--------------------------+
| (D) Checklist de Asserções SQL (`01_data_quality_assertions.sql`)                |
|  | Regra                           | Status | Detalhe / Ação                   | |
|  | PK única & não nula (4 tabelas) | PASS ✓ | 0 duplicatas / 0 nulos           | |
|  | Integridade referencial         | PASS ✓ | 0 órfãos em fact_sales           | |
|  | Ranges numéricos (qty/price/dsc)| PASS ✓ | 0 negativos, disc em [0, 1)      | |
|  | Coerência JoinDate vs Date      | WARN ! | 996 tx marcadas (is_pre_join)    | |
+----------------------------------------------------------------------------------+
```

| Visual | Tipo de Gráfico Ideal | Campos Utilizados | Propósito |
| :--- | :--- | :--- | :--- |
| KPI Cards (5) | Scorecard com status | `raw_tx_count`, `stg_tx_count`, `gold_tx_count`, `reconciliation_pct`, `negative_profit_tx_count` | Comprovar 100% de acurácia PRD |
| (A) Reconciliação | Barras Horizontais | `raw_tx_count`, `stg_tx_count`, `gold_tx_count`, `gold_total_revenue`, `gold_total_profit` | Auditoria Medallion |
| (B) Painel de Anomalias | Tabela de badges / Cards | `anomaly_pre_join_tx_count`, `homonym_customer_rows`, `is_partial_year` | Transparência de profiling |
| (C) Pré-Join no Tempo | Colunas Mensais | `month_start`, `pre_join_tx_count` (`mart_executive_monthly`) | Monitorar concentração temporal |
| (D) Checklist Asserções | Tabela de status | Resultados de `sql/03_quality_checks/01_data_quality_assertions.sql` | Governança operacional |

---

## 3. Filtros Interativos Obrigatórios & Regras Anti-Armadilha

### 3.1 Filtros Globais Obrigatórios (PRD §1.5)

| Filtro | Origem (Coluna BigQuery) | Escopo Padrão | Comportamento |
| :--- | :--- | :--- | :--- |
| **Date** | `dim_date.date_day` (hierarquia `year` → `year_quarter` → `year_month`) | Período completo de dados (`2023-09-10` a `2025-09-09`) | Aplica-se a todas as páginas analíticas; oferece botão rápido **"Comparável YoY (2024 vs 2023/2025 mesmo mês)"** |
| **Store** | `dim_store.region` → `dim_store.store_name` | Todas as lojas autorizadas (respeitando RLS) | Cascata (`Region` filtra `Store`); exibe badge com `stores_in_region` |
| **Product Category** | `dim_product.category` → `dim_product.sub_category` | Todas as categorias autorizadas (respeitando RLS) | Cascata (`Category` filtra `SubCategory`) |
| **Customer Demographics** | `vw_analyst_customer_masked` / `mart_customer_rfm_clv`: `age_band`, `gender`, `city` | Todos os perfis | Filtro cruzado em `fact_sales` e `mart_customer_rfm_clv` (sem expor PII) |

### 3.2 Regras Obrigatórias para Evitar Armadilhas Reais do Dataset

| Armadilha Identificada no Profiling | Risco de Análise Incorreta | Regra de Design / Implementação Obrigatória |
| :--- | :--- | :--- |
| **Região `East` com 2 lojas (`S002`, `S005`)** enquanto `North`, `South` e `West` têm 1 loja cada | Concluir falsamente que `East` tem melhor performance operacional apenas pelo volume absoluto | Na Página 3, sempre exibir `Total Revenue` **ao lado** de `Revenue per Store` (`SUM(total_revenue) / COUNT(DISTINCT store_id)` ou `stores_in_region`), com nota fixa no cabeçalho e tooltip explicitando o número de lojas. |
| **Anos parciais `2023` e `2025`** (dados de `2023-09-10` a `2025-09-09`, 729 dias) | Comparar anualizado `2023` (3,7 meses) ou `2025` (8,3 meses) contra `2024` (12 meses), gerando falsas quedas/saltos | Usar `dim_date.is_partial_year` para destacar/hachurar barras parciais. **Proibir YoY de ano cheio.** Calcular YoY exclusivamente sobre **meses equivalentes** (`yoy_same_month_growth_pct` em `mart_executive_monthly`). |
| **`996` compras pré-`JoinDate` (`19,9%`)** (artefato sintético) | Subestimar ou gerar tenure negativo se usar `join_date` como base de antiguidade do cliente | Calcular `customer_tenure_days` preferencialmente a partir de `first_purchase_date` (conforme `dim_customer.sql`). Exibir toggle opcional `"Excluir tx pré-JoinDate"` apenas para análise de sensibilidade e documentar o flag `is_pre_join_purchase` nas Páginas 4 e 5. |
| **`1` par de homônimos** (`FirstName` + `LastName` idênticos, `BirthDate` e `CustomerID` distintos) | Agrupar 2 clientes distintos em 1 só ao contar ou agregar por nome completo | **Nunca** usar `first_name + last_name` como chave de agrupamento ou `COUNT DISTINCT`. Sempre utilizar **`customer_id`** como chave primária em gráficos, tabelas, RFM e CLV. |

---

## 4. Campos Calculados (DAX — Power BI & Looker Studio / SQL)

### 4.1 Medidas DAX (Power BI — Star Schema `bi_analytics`)

```dax
-- Métricas Base de Receita, Custo e Lucro
Gross Sales = SUM(fact_sales[gross_sales])
Total Discount = SUM(fact_sales[discount_amount])
Total Revenue = SUM(fact_sales[total_sales])
Total Cost = SUM(fact_sales[total_cost])
Total Profit = SUM(fact_sales[profit])

Profit Margin % =
DIVIDE([Total Profit], [Total Revenue], 0)

Discount Rate % =
DIVIDE([Total Discount], [Gross Sales], 0)

Profit per Unit =
DIVIDE([Total Profit], SUM(fact_sales[quantity]), 0)

-- Pedidos, Clientes e AOV
Total Transactions =
DISTINCTCOUNT(fact_sales[transaction_id])

Active Customers =
DISTINCTCOUNT(fact_sales[customer_id])

Average Order Value (AOV) =
DIVIDE([Total Revenue], [Total Transactions], 0)

-- Comparativo Regional Justo (evita viés da região East com 2 lojas)
Store Count =
DISTINCTCOUNT(fact_sales[store_id])

Revenue per Store =
DIVIDE([Total Revenue], [Store Count], 0)

Profit per Store =
DIVIDE([Total Profit], [Store Count], 0)

-- Crescimento MoM e YoY (apenas períodos equivalentes)
Prev Month Revenue =
CALCULATE([Total Revenue], PREVIOUSMONTH(dim_date[date_day]))

MoM Revenue Growth % =
DIVIDE([Total Revenue] - [Prev Month Revenue], [Prev Month Revenue], BLANK())

Prior Year Same Period Revenue =
CALCULATE([Total Revenue], SAMEPERIODLASTYEAR(dim_date[date_day]))

YoY Comparable Growth % =
IF(
    NOT ISBLANK([Prior Year Same Period Revenue]),
    DIVIDE([Total Revenue] - [Prior Year Same Period Revenue], [Prior Year Same Period Revenue], BLANK()),
    BLANK()
)

-- Cliente, Recompra e CLV (sempre via customer_id, nunca por nome)
Repeat Customers =
COUNTROWS(
    FILTER(
        VALUES(fact_sales[customer_id]),
        CALCULATE(DISTINCTCOUNT(fact_sales[transaction_id])) > 1
    )
)

Repeat Purchase Rate % =
DIVIDE([Repeat Customers], [Active Customers], 0)

Observed CLV (Avg) =
DIVIDE([Total Revenue], [Active Customers], 0)

-- Qualidade de Dados
Pre-Join Transactions =
CALCULATE([Total Transactions], fact_sales[is_pre_join_purchase] = TRUE())

Pre-Join Tx % =
DIVIDE([Pre-Join Transactions], [Total Transactions], 0)
```

### 4.2 Campos Calculados em Looker Studio & SQL (BigQuery)

| Métrica / Dimensão | Fórmula Looker Studio | Expressão SQL (BigQuery) |
| :--- | :--- | :--- |
| `total_revenue` | `SUM(total_sales)` | `SUM(quantity * unit_price * (1 - discount))` |
| `discount_amount` | `SUM(gross_sales) - SUM(total_sales)` | `SUM(gross_sales - total_sales)` |
| `profit_margin_pct` | `SUM(profit) / NULLIF(SUM(total_sales), 0)` | `SAFE_DIVIDE(SUM(profit), SUM(total_sales))` |
| `aov` | `SUM(total_sales) / COUNT_DISTINCT(transaction_id)` | `SAFE_DIVIDE(SUM(total_sales), COUNT(DISTINCT transaction_id))` |
| `revenue_per_store` | `SUM(total_sales) / COUNT_DISTINCT(store_id)` | `SAFE_DIVIDE(SUM(total_sales), COUNT(DISTINCT store_id))` |
| `discount_rate_pct` | `SUM(discount_amount) / NULLIF(SUM(gross_sales), 0)` | `SAFE_DIVIDE(SUM(discount_amount), SUM(gross_sales))` |
| `repeat_rate_pct` | `COUNT_DISTINCT(CASE WHEN total_transactions > 1 THEN customer_id ELSE NULL END) / COUNT_DISTINCT(customer_id)` | `SAFE_DIVIDE(COUNTIF(is_repeat_customer), COUNT(*))` |
| `pre_join_tx_pct` | `SUM(CASE WHEN is_pre_join_purchase THEN 1 ELSE 0 END) / COUNT_DISTINCT(transaction_id)` | `SAFE_DIVIDE(COUNTIF(is_pre_join_purchase), COUNT(*))` |
| `yoy_label_flag` | `CASE WHEN is_partial_year THEN "Parcial" ELSE "Completo" END` | `IF(is_partial_year, 'Parcial', 'Completo')` |
| `customer_tenure_days` | *(pré-calculado em `dim_customer`)* | `DATE_DIFF(DATE '2025-09-09', first_purchase_date, DAY)` |

---

## 5. Estratégia de Performance (`< 5s` por interação) e Refresh Diário

### 5.1 Otimizações no BigQuery (`bi_analytics`)
- **Particionamento e Clustering:** `fact_sales` está particionada por `transaction_date` e clusterizada por `store_id, category, product_id`, reduzindo drasticamente o volume escaneado nos filtros de data, loja e categoria.
- **Marts Pré-Agregados:** As páginas principais consomem tabelas `mart_*` (`mart_executive_monthly`, `mart_store_monthly`, `mart_category_discount`, `mart_customer_rfm_clv`) com dezenas a centenas de linhas, garantindo tempo de resposta sub-segundo.
- **Desnormalização para RLS sem Subquery:** `fact_sales` contém `region` e `category` diretamente na tabela fato, permitindo avaliação nativa das políticas de Row-Level Security sem *joins* extras em tempo de consulta.
- **BI Engine (opcional para escala):** Caso o volume cresça acima de milhões de linhas, ativar BigQuery BI Engine (reserva em memória) para manter SLA `< 5s`.

### 5.2 Otimizações na Ferramenta de BI
- **Power BI:**
  - Usar modo **Import** (ou Dual para `dim_*`) para dados de volume atual (5.000 transações) com **Scheduled Refresh diário**, atingindo interações `< 1s`.
  - Se exigido **DirectQuery** com RLS do BigQuery (identidade do usuário repassada via SSO/OAuth), apontar páginas de resumo para os `mart_*` e limitar visuais simultâneos por página a no máximo 8 componentes.
- **Looker Studio:**
  - Habilitar **Extract Data** ou cache padrão do conector BigQuery com expiração alinhada ao refresh diário (1× ao dia, após conclusão do ETL).
  - Evitar *data blending* pesado na interface; usar sempre os *marts* e *views* já modelados no Gold.
- **Tableau:**
  - Utilizar **Extracts (Hyper)** atualizados diariamente após a carga Gold; para RLS delegado ao BigQuery, usar Live Connection em `mart_*` e `fact_sales`.

### 5.3 Pipeline de Refresh Diário (Orquestração Recomendada)
```text
[03:00] Ingestão Bronze (bi_raw)
   │
   ▼
[03:10] Transformação Silver (bi_staging: stg_customers, stg_products, stg_stores, stg_transactions)
   │
   ▼
[03:20] Carga Gold Star Schema (dim_* -> fact_sales -> mart_*)
   │
   ▼
[03:30] Execução de Asserções (01_data_quality_assertions.sql -> atualiza dq_audit_summary)
   │    └── Se falhar ASSERT -> alerta BI Director & interrompe publicação
   ▼
[03:35] Refresh do Dashboard / Invalidação de Cache (SLA: disponível às 04:00, < 5s/interação)
```

---

## 6. Matriz de Acesso IAM / RBAC / RLS

Alinhada aos scripts [01_rbac_and_authorized_views.sql](file:///c:/Users/adeil/.gemini/antigravity/scratch/bi-capstone-project/sql/04_security_iam/01_rbac_and_authorized_views.sql) e [02_row_level_security.sql](file:///c:/Users/adeil/.gemini/antigravity/scratch/bi-capstone-project/sql/04_security_iam/02_row_level_security.sql):

| Perfil / Grupo IAM | Páginas Visíveis | Fontes BigQuery Liberadas | Escopo RLS (`fact_sales`) | Acesso a PII (`first_name`, `last_name`, `birth_date`) |
| :--- | :--- | :--- | :--- | :--- |
| **Executive** (`bi-executives@example.com`) | Pág. 1 (Executive Overview), Pág. 2/3 (visão agregada), Pág. 5 (resumo) | `vw_executive_overview`, `mart_category_discount`, `mart_store_monthly` | `rls_full_access` (`TRUE` — todas as lojas/categorias) | **Nenhum (Zero PII)** |
| **Manager — Regional Store** (`mgr-region-{north,south,east,west}@example.com`) | Pág. 3 (Store & Regional Comparison) e drill-down de produtos da própria região | `fact_sales` (+ `dim_date`, `dim_store`, `dim_product`) | `rls_region_north` / `south` / `east` / `west` (`region = '<Região>'`) | **Nenhum (Zero PII)** |
| **Manager — Product Category** (`mgr-cat-{electronics,fashion,groceries}@example.com`) | Pág. 2 (Product & Category Performance) e resumo de lojas da própria categoria | `fact_sales` (+ `dim_date`, `dim_store`, `dim_product`) | `rls_category_electronics` / `fashion` / `groceries` (`category = '<Categoria>'`) | **Nenhum (Zero PII)** |
| **Analyst** (`bi-analysts@example.com`) | Todas as 5 páginas (incl. Pág. 4 Customer e Pág. 5 DQ/Governance) | `vw_analyst_customer_masked`, `fact_sales`, `mart_customer_rfm_clv`, `dq_audit_summary` | `rls_full_access` (`TRUE` — visão completa não-PII) | **Mascarado** (`first_name_masked`, `last_name_masked`; sem `birth_date`) |
| **Data Steward / Privacy Officer** *(exceção restrita)* | Governança / auditoria de conformidade | `dim_customer` com Policy Tag `pii_restricted` | N/A | **Acesso completo** (`roles/datacatalog.categoryFineGrainedReader`) |

> **Observação de Implementação RLS:** Caso o dashboard utilize **Service Account compartilhada** no Looker Studio/Power BI, configure **RLS dinâmica na própria camada semântica da ferramenta** (ex.: `USERPRINCIPALNAME()` em Power BI ou *Filter by Email* em Looker Studio) espelhando exatamente as regras de `region` e `category` definidas em `02_row_level_security.sql`. Para segurança máxima em produção, prefira **autenticação OAuth do usuário final** delegando o filtro nativamente ao BigQuery.

---

## 7. Checklist de Homologação (Part 3 Sign-Off)

- [ ] Moeda oficial confirmada com o CRO e formatada consistentemente em todas as 5 páginas.
- [ ] Todas as 7 perguntas críticas do SRD respondidas e mapeadas nos visuais.
- [ ] Regras anti-armadilha validadas (`East` normalizado por loja, `2023/2025` parciais sem YoY cheio, `first_purchase_date` no tenure, `customer_id` como chave única).
- [ ] Latência medida `< 5s` em todas as trocas de página e filtros.
- [ ] Reconciliação de `5.000` transações, receita e lucro 100% idênticos entre `bi_raw` e o dashboard.
- [ ] Testes de RBAC/RLS executados com usuários de prova dos 4 perfis (`Executive`, `Regional Manager`, `Category Manager`, `Analyst`).
