# Plano Quantitativo de Machine Learning e Análise Preditiva (`bi-capstone-project`)

> **Veredito executivo (data-first):** Os testes estatísticos em `data/raw/retail_sales_dataset.xlsx` (4 abas, 5.000 transações, 200 clientes, 50 produtos, 5 lojas, `2023-09-10` a `2025-09-09`) confirmam que **o dataset é sintético e gerado majoritariamente por amostragem independente e uniforme (ruído branco estacionário)**. Portanto, este plano prioriza **honestidade estatística, baselines simples, prototipagem modular pronta para dados reais e governança de risco** — evitando prometer poder preditivo irreal onde não há sinal latente.

---

## 1. Diagnóstico Estatístico do Dataset

### 1.1 Visão Geral e Integridade
| Métrica | Valor observado | Observação |
|---|---|---|
| Período das transações | `2023-09-10` a `2025-09-09` (731 dias) | 729 datas únicas; meses `2023-09` (145 tx) e `2025-09` (49 tx) são **parciais** |
| Nulos / Duplicatas | `0` nulos; `0` duplicatas | Dados limpos em todas as 4 abas |
| Anomalia temporal real | **996 transações (19,92%)** com `Date < JoinDate` | Evidência direta de geração independente entre `Transactions` e `Customers` |
| Receita Bruta / Descontos | `$15.475.171,72` / `$1.173.268,57` (7,58%) | Receita líquida: **`$14.301.903,15`** |
| Lucro Líquido / Margem | **`$3.826.314,67`** / **`26,75%`** | AOV: `$2.860,38` (mediana `$2.156,12`) |
| Transações com lucro negativo | **`0` (0,00%)** | Menor margem bruta unitária do catálogo é `20,38%` (> desconto máx. de `15%`) |
| Atividade de entidades | 200/200 clientes, 50/50 produtos, 5/5 lojas | **100%** dos clientes têm `>= 12` compras (min 12, max 36) |

### 1.2 Testes de Uniformidade e Independência (Qui-Quadrado)
| Dimensão / Relação | Teste | Estatística | p-valor | Conclusão |
|---|---|---:|---:|---|
| `StoreID` (5 lojas) | Chi² aderência uniforme | 2,78 | 0,5960 | **Uniforme** (~1.000 tx/loja; min 953, max 1.014) |
| `Region` (norm. por nº lojas) | Chi² proporcional | 1,21 | 0,7511 | **Uniforme** (`East` tem 2 lojas: 981 tx/loja vs ~1.013 nas demais) |
| `ProductID` (50 SKUs) | Chi² aderência uniforme | 34,48 | 0,9423 | **Uniforme** (~100 tx/SKU; min 82, max 115) |
| `Category` (3 categorias) | Chi² aderência uniforme | 719,43 | < 0,0001 | **Efeito de catálogo**: Fashion 47,3% (24/50 SKUs), Electronics 36,0% (18/50), Groceries 16,7% (8/50) |
| `CustomerID` (200 clientes) | Chi² aderência uniforme | 165,68 | 0,9591 | **Uniforme** (média 25,0 tx/cliente) |
| `Quantity` (1 a 5) | Chi² aderência uniforme | 0,79 | 0,9393 | **Uniforme** (média ~2,99 unid./tx) |
| `DayOfWeek` (Seg–Dom) | Chi² aderência uniforme | 0,92 | 0,9885 | **Sem efeito de fim de semana** |
| `Discount` (0/5/10/15%) | Chi² aderência uniforme | 8,01 | 0,0458 | Quase uniforme (leve excesso marginal em 15%: 1.324 vs 1.250 esperado) |
| `PaymentMethod` (4 meios) | Chi² aderência uniforme | 8,86 | 0,0312 | Quase uniforme (variação amostral leve) |
| `Category × Discount` | Chi² independência | 3,08 | 0,7989 | **Independentes** |
| `StoreID × Category` | Chi² independência | 7,70 | 0,4637 | **Independentes** |
| `StoreID × Discount` | Chi² independência | 15,85 | 0,1982 | **Independentes** |
| `Discount × Quantity` | Chi² independência | 9,05 | 0,6991 | **Independentes (sem elasticidade-volume)** |
| `Gender × Category` | Chi² independência | 3,00 | 0,2227 | **Independentes** |

### 1.3 Série Temporal: Sazonalidade, Tendência e Autocorrelação
- **Meses completos (`2023-10` a `2025-08`, n=23):** volume médio `209,0 ± 11,8` tx/mês (`CV = 5,64%`, Chi² = 14,62, `p = 0,8780`). Receita mensal média `$598.910,89 ± $51.264,38` (`CV = 8,56%`).
- **Sazonalidade inexistente:**
  - Receita diária por mês calendário: Kruskal `H = 11,72` (`p = 0,3848`), ANOVA `F = 1,20` (`p = 0,2813`).
  - Receita diária por dia da semana: Kruskal `H = 1,16` (`p = 0,9788`).
  - Contagem diária de transações por mês: Kruskal `H = 4,37` (`p = 0,9579`).
- **Processo de Poisson estacionário:** `tx_count` diário tem média `6,840`, variância `6,573`, razão variância/média = **`0,961`** (teórico Poisson = `1,0`).
- **Autocorrelação nula (ruído branco):**
  - Receita diária: `acf(1) = -0,040`, `acf(7) = -0,004`, `acf(30) = +0,058`.
  - Ljung-Box (receita diária): `LB(7) p = 0,9583`, `LB(14) p = 0,9764`, `LB(30) p = 0,8482`.
  - Tendência linear diária: `+2,57/dia`, `R² = 0,00325`, `p = 0,1236` (não significativa). Mensal: `R² = 0,1215`, `p = 0,1031`.

### 1.4 Desconto, Quantidade e Erosão Mecânica de Lucro
| Desconto | Transações | Qtd. média | Receita total | Lucro total | Lucro médio/tx | Margem líq. | Tx lucro < 0 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| **0%** | 1.243 | 3,002 | $3.846.472,43 | **$1.237.899,91** | **$995,90** | **32,2%** | 0 |
| **5%** | 1.250 | 2,976 | $3.651.418,60 | $1.047.338,63 | $837,87 | 28,7% | 0 |
| **10%** | 1.183 | 2,993 | $3.360.176,42 | $833.282,57 | $704,38 | 24,8% | 0 |
| **15%** | 1.324 | 2,988 | $3.443.835,69 | $707.793,55 | **$534,59** | **20,6%** | 0 |

- **Correlações globais com `Discount`:**
  - `Discount vs Quantity`: Pearson `r = -0,0021` (`p = 0,8828`), Spearman `ρ = -0,0020` (`p = 0,8876`). Por categoria: Electronics (`r = -0,021`, `p = 0,368`), Fashion (`r = +0,022`, `p = 0,281`), Groceries (`r = -0,032`, `p = 0,361`).
  - `Discount vs Profit`: Pearson `r = -0,2414` (`p = 3,4e-67`).
  - `Discount vs NetMarginPct`: Pearson `r = -0,3987` (`p = 3,9e-190`).
- **Sinal real vs artefato:** A queda de `-46,3%` no lucro médio/tx entre `0%` e `15%` é **100% mecânica (identidade contábil)**, porque o desconto não gera aumento compensatório de volume neste dataset.

### 1.5 Comportamento de Clientes (RFM)
- `Recency`: média `31,34d`, std `30,17d`, máx `179d` — compatível com Exponencial teórica (`29,2d`, `KS = 0,0546`, `p = 0,5713`).
- `Inter-purchase time` (`n=4.800`): média `27,95d`, mediana `20,0d`, std `27,42d` (`KS` vs Exponencial `p = 0,0516`).
- `Frequency`: média `25,00`, variância `20,71` (subdispersa, `var/mean = 0,83`, `KS p = 0,0039` vs Poisson(25)).
- `Monetary` (`observed_clv`): média `$71.509,52`, std `$15.592,00`. Correlação forte com `Frequency` (`r = 0,781`, `p = 2,1e-42`) e moderada com `AOV` (`r = 0,529`).
- **Demografia sem sinal preditivo:** CLV não varia por `Gender` (Kruskal `p = 0,9225`) nem por `Age` (`r = -0,031`, `p = 0,6645`). `City` tem **200 valores únicos para 200 clientes** (impossível usar como feature categórica sem overfitting).

### 1.6 Mapa Rápido: Onde há Sinal Real vs Ruído
| Tema | Natureza no dataset | Pode prometer ganho preditivo forte? |
|---|---|---|
| Mix de categorias | **Sinal estrutural real** (catálogo 24/18/8 SKUs) | Apenas descritivo/planejamento de sortimento |
| Impacto contábil do desconto na margem | **Sinal determinístico exato** (margem unitária − desconto) | Sim para **simulação financeira**; **não** para elasticidade causal |
| `Date < JoinDate` (19,92%) | **Anomalia real de integridade** | Sim — alerta de qualidade de dados |
| Série temporal diária/mensal | **Ruído branco estacionário** | **Não** — Prophet/ARIMA não batem baseline simples |
| Segmentos K-Means sobre RFM | **Efeito mecânico `r(F,M)=0,781`** | Operacional (priorização), não "personas latentes" |
| Demografia → CLV | **Ruído puro** | **Não** |

---

## 2. Modelos Recomendados (Pragmáticos e Prontos para Produção)

### 2.1 Previsão de Demanda e Receita (*Time-Series Forecasting*)
- **Abordagem recomendada agora:**
  - **Baseline primário:** Média móvel de 3 meses (`WAPE 6,7%`) ou média histórica global (`WAPE 7,5%`) no nível **mensal** (sempre excluindo meses parciais `2023-09` e `2025-09` do treino/avaliação) + **bandas de confiança bootstrap/Poisson** (`±1,96σ`).
  - **Comparativo obrigatório (challenger):** `ETS/SARIMA` e `Prophet` (ou `XGBoost` com lags) avaliados via *rolling-origin cross-validation*. **Regra de promoção:** só substituir o baseline se reduzir o `WAPE` em pelo menos `10%` relativos de forma consistente.
- **Baselines já medidos (holdout):**
  - *Diário (últimos 60 dias):* **Global Mean (`WAPE 40,6%`, MAE `$7.496`)** venceu DOW Mean (`41,3%`), MA-30d (`47,4%`) e Seasonal Naive lag-7 (`59,4%`).
  - *Mensal (últimos 6 meses cheios):* **3m Moving Avg (`WAPE 6,7%`, MAPE `6,3%`)** e **Global Mean (`WAPE 7,5%`, MAPE `7,1%`)** venceram amplamente Last-Month Naive (`18,5%`).
- **Recomendação de granularidade:** Reportar previsões no nível **mensal total** e **mensal por loja/categoria** (com intervalo de confiança largo). Evitar prometer precisão diária por SKU (média de apenas `~0,14` venda/SKU/dia).

### 2.2 Segmentação Não Supervisionada (K-Means sobre RFM) e Propensão/Churn
- **Protótipo testado (RFM padronizado com `StandardScaler`):**
  - `k=2`: silhouette = `0,3350`
  - **`k=3`: silhouette = `0,3561` (ótimo estatístico, tamanhos `[74, 85, 41]`)**
  - `k=4`: silhouette = `0,3278` | `k=5`: silhouette = `0,3174`
  - *Benchmark sintético aleatório:* `k=3` obteve silhouette = `0,2599`. A vantagem observada (`+0,096`) reflete majoritariamente a covariância matemática entre `Frequency` e `Monetary` (`r = 0,781`).
- **Uso recomendado:** Manter **RFM rule-based** (`mart_customer_rfm_clv`, já implementado na Gold) como fonte interpretável para Marketing, e usar **K-Means (`k=3` ou `k=4`) apenas como validação complementar** de grupos de alto/médio/baixo engajamento.
- **Churn / Propensão de recompra:** Com **100% dos clientes recorrentes** (`freq >= 12`) e tempo entre compras aproximadamente Exponencial (`μ ≈ 28d`), não há população real de *churn* binário. Em vez de um classificador supervisionado forçado (que geraria overfitting severo com `n=200`), usar **probabilidade de inatividade** simples baseada em `P(T > recency_days) = exp(-recency_days / 28)` como *flag* de risco de retenção (`alert` quando `recency_days > 60` ou `> 90` dias).

### 2.3 Estimativa de CLV (*Customer Lifetime Value*)
- **Abordagem recomendada:**
  - **Curto prazo (este dataset):** Usar **CLV paramétrico simples (Poisson/Exponencial)** ou **Gamma-Gamma** para valor monetário esperado × taxa de compra histórica (`λ_i = freq_i / tenure_i`), com encolhimento (*Empirical Bayes shrinkage*) em direção à média global (`25 tx / 2 anos`).
  - **Nota sobre BG/NBD:** Como `var(freq)/mean(freq) = 0,83 < 1` (subdispersão em relação a Poisson) e `dropout ≈ 0%`, os parâmetros de heterogeneidade (`r`, `a`, `b`) do BG/NBD tendem a degenerar. Documentar o pipeline BG/NBD + Gamma-Gamma para **dados reais futuros**, mas **não** reportar projeções de longo prazo como se fossem calibradas neste dataset.
  - **Evitar regressão demográfica (`Age`/`Gender`/`City` → CLV):** `R² ≈ 0` comprovado.

### 2.4 Análise de Elasticidade e Otimização de Desconto
- **Diagnóstico atual:** Como `r(Discount, Quantity) = -0,0021 (p = 0,88)`, a **elasticidade estimada estatisticamente é zero**. Em um modelo puramente empírico sobre estes dados, **o desconto ótimo que maximiza lucro é `0%` em todas as 3 categorias** (`Electronics`, `Fashion`, `Groceries`).
- **O que construir de útil e acionável:**
  1. **Análise de *Break-Even Lift* (simulador determinístico):** Para cada SKU/categoria, calcular exatamente quanto aumento mínimo de volume (`% lift`) um desconto `d ∈ {5%, 10%, 15%}` exigiria para empatar o lucro de `0%`:
     $$\text{Lift mínimo} = \frac{d}{m_0 - d}$$
     onde $m_0 = (\text{UnitPrice} - \text{CostPrice}) / \text{UnitPrice}$ é a margem bruta unitária.
     - Exemplo médio do portfólio ($m_0 = 33,6\%$): `5%` exige **+17,5% volume**; `10%` exige **+42,4%**; `15%` exige **+80,6%**.
     - Pior caso do catálogo ($m_0 = 20,4\%$): `15%` exige **+277,8% de volume** só para empatar o lucro!
  2. **Recomendação de negócio:** Para estimar elasticidade real no futuro, executar **teste A/B controlado (price/discount experiment)** por loja/semana antes de treinar modelos de *uplift* ou otimização dinâmica.

### 2.5 Detecção de Anomalias em Transações e Receita
- **Três camadas complementares:**
  1. **Regras determinísticas de integridade (prioridade máxima):** `is_pre_join_purchase` (996 tx), `profit < 0` (0 tx hoje, mas guardrail crítico), `discount > unit_margin_pct`, `quantity <= 0`.
  2. **Z-score / IQR em série diária e mensal por loja:** No dataset atual, IQR diário (`[-$6.697, $44.907]`) sinaliza **5 dias extremos (0,68%)** — todos por picos de contagem de compras (`9–15 tx/dia`), consistentes com a cauda da distribuição de Poisson.
  3. **Isolation Forest multivariado (`Quantity`, `Discount`, `UnitPrice`, `TotalSales`, `Profit`):** Com `contamination=2%`, sinalizou `98` transações de altíssimo valor (média `$8.675` vs `$2.744` normal, `0%` lucro negativo). Deve ser apresentado como **fila de auditoria de tickets atípicos**, nunca como "detector de fraude comprovada" sem rótulos reais.

---

## 3. Métricas de Avaliação e Gestão de Riscos

### 3.1 Matriz de Métricas
| Frente | Métricas principais | Estratégia de validação | Benchmark atual (baseline) |
|---|---|---|---|
| Forecasting mensal | `WAPE`, `MAPE`, `RMSE`, cobertura do IC 95% | *Rolling-origin CV* (janela expansiva, excluindo meses parciais) | `WAPE = 6,7%` (MA-3m) |
| Forecasting diário | `WAPE`, `MAE`, `RMSE` (evitar `MAPE` se houver dias zero) | Holdout temporal (últimos 60 dias) | `WAPE = 40,6%` (Global Mean) |
| K-Means RFM | `Silhouette`, `Davies-Bouldin`, estabilidade ARI (seed/bootstrap) | Comparação vs benchmark sintético nulo | `Silhouette = 0,3561` (`k=3`) |
| CLV / Recompra | `MAE` / `RMSE` em holdout temporal (12m treino → 12m teste) | *Calibration/holdout split* por cliente | Shrinkage sobre média global |
| Elasticidade / Desconto | `p-valor` de `β_discount`, *break-even lift* vs *lift* observado | Experimento A/B futuro por loja/semana | `r = -0,0021` (não sig.) |
| Anomalias | Taxa de revisão manual (`%`), *precision@k* quando houver rótulos | Monitoramento de drift (PSI) + regras de negócio | 996 `pre-join` + 5 dias IQR |

### 3.2 Principais Riscos e Mitigações
1. **Overfitting em séries estacionárias:** Prophet/ARIMA/XGBoost vão memorizar ruído mensal (com apenas `n=23` meses cheios!). **Mitigação:** exigir *rolling-origin CV* e comparação direta contra `Global Mean` / `MA-3m`.
2. **Falsa causalidade de descontos:** Apresentar queda de lucro sem checar volume ou confusão de mix induz decisões erradas. **Mitigação:** exibir o simulador de *break-even lift* ao lado da tabela histórica e exigir teste A/B para calibrar elasticidade real.
3. **Alucinação de personas e churn:** Com `200` clientes homogêneos e `100%` ativos, forçar modelos complexos gera clusters instáveis. **Mitigação:** usar *shrinkage*, `k` pequeno e linguagem transparente ("faixas operacionais", não "personas latentes").
4. **Vazamento de dados (*data leakage*) e `City` de alta cardinalidade:** Excluir `TransactionID`, `FirstName/LastName` (PII) e `City` (200 valores únicos) de qualquer feature set preditivo.
5. **Meses parciais na série temporal:** `2023-09` e `2025-09` distorcem MoM/YoY e tendências. **Mitigação:** filtrar sempre para meses completos (`2023-10` a `2025-08`) no treino e avaliação.

---

## 4. Integração na Camada Gold (`bi_analytics`) e no Dashboard

Para manter latência `< 5s`, zero PII nos modelos e compatibilidade com as views/RBAC existentes em `sql/04_security_iam/`, recomenda-se materializar **4 novas tabelas preditivas** em `bi_analytics` (atualizadas por job Python/BigQuery ML diário ou semanal):

```mermaid
flowchart LR
    F["fact_sales / dim_customer / dim_product"] --> P["Pipeline Python / BQML (batch)"]
    P --> T1["pred_sales_forecast"]
    P --> T2["pred_customer_segments"]
    P --> T3["pred_discount_breakeven"]
    P --> T4["pred_anomaly_flags"]
    T1 & T2 & T3 & T4 --> D["Dashboard: Nova Aba 'Predictive & Alerts'"]
```

### 4.1 Contrato das Tabelas em `bi_analytics`
1. **`bi_analytics.pred_sales_forecast`**
   - *Grão:* `forecast_month × scope_type ('TOTAL' | 'STORE' | 'CATEGORY') × scope_id`
   - *Colunas-chave:* `forecast_revenue`, `lower_95`, `upper_95`, `model_name` (`global_mean`, `ma_3m`, `prophet`, etc.), `cv_wape`, `trained_at`.
2. **`bi_analytics.pred_customer_segments`** *(sem PII — junta com `mart_customer_rfm_clv` por `customer_id`)*
   - *Grão:* `customer_id`
   - *Colunas-chave:* `kmeans_cluster` (`0..2`), `kmeans_label`, `inactivity_prob` (`1 - exp(-recency/28)`), `estimated_clv_12m` (com *shrinkage*), `risk_flag` (`Low | Watch | High`).
3. **`bi_analytics.pred_discount_breakeven`**
   - *Grão:* `category × product_id × discount_tier (0%, 5%, 10%, 15%)`
   - *Colunas-chave:* `unit_margin_pct`, `net_margin_at_discount`, `required_volume_lift_pct`, `observed_volume_lift_pct`, `estimated_elasticity_status` (`Insignificant / No Signal`).
4. **`bi_analytics.pred_anomaly_flags`**
   - *Grão:* `entity_type ('TRANSACTION' | 'DAILY_STORE') × entity_id`
   - *Colunas-chave:* `anomaly_source` (`rule_pre_join | rule_neg_profit | iqr_daily | isolation_forest`), `anomaly_score`, `severity`, `flagged_reason`, `detected_at`.

### 4.2 Onde exibir no Dashboard (alinhado a `dashboards/README.md`)
- **Nova página — *6. Predictive Analytics & Discount Lab*:**
  - Gráfico de linha histórica (`2023-10` a `2025-08`) + projeção 3 meses com **faixa de confiança 95%** e *badge* exibindo o `WAPE` real do baseline vencedor (`6,7%`).
  - **Simulador de *Break-Even* de Desconto:** matriz por categoria/SKU comparando `required_volume_lift_pct` vs *lift* observado (`≈ 0%`), deixando explícita a erosão de margem de `$1,17M`.
- **Aba *4. Customer Demographics & Behavior*:** adicionar filtros por `kmeans_cluster` e `risk_flag` (`inactivity_prob`), mantendo métricas livres de PII.
- **Aba *5. Data Quality & Governance*:** conectar `pred_anomaly_flags` para monitorar `is_pre_join_purchase` (996 tx), os 5 dias de pico IQR e a fila de auditoria do `IsolationForest` (98 tx de alto valor).
- **Segurança & Governança:** aplicar as mesmas políticas de **RLS por `region`/`store_id` ou `category`** e **RBAC** definidas em `sql/04_security_iam/` sobre `pred_sales_forecast` e `pred_anomaly_flags`; manter `pred_customer_segments` 100% pseudonimizada (apenas `customer_id`).

---

## 5. Roadmap de Execução Recomendado
1. **Sprint 1 (Imediato — Zero Risco):** Implementar `pred_discount_breakeven` + regras de integridade em `pred_anomaly_flags` + baseline mensal (`MA-3m`) em `pred_sales_forecast`.
2. **Sprint 2 (Prototipagem Validada):** Rodar `K-Means (k=3)` + `inactivity_prob` + *shrinkage CLV* em `pred_customer_segments` e comparar `Prophet/ETS` vs baseline via *rolling-origin CV*.
3. **Sprint 3 (Dados Reais / Experimentação):** Estruturar teste A/B de descontos (para medir elasticidade real) e reavaliar modelos avançados (BG/NBD, *churn* supervisionado e séries com sazonalidade) assim que o pipeline receber dados transacionais de produção.
