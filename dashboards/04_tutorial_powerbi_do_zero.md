# Tutorial Completo: Criando o Dashboard Idêntico na Mão no Power BI Desktop

Este guia passo a passo (para iniciantes) ensina a montar **do zero, clique por clique**, exatamente o mesmo dashboard do projeto (**5 páginas**, **Dark Mode estilo Accenture**, **Star Schema**, **20 medidas DAX**, **ordem correta dos descontos**, **% na rosca**, **meses completos** e **segurança RLS**).

> **Arquivos que você vai usar:**
> - Dados principais: `data/raw/retail_sales_dataset.xlsx` (4 abas: `Customers`, `Products`, `Stores`, `Transactions`)
> - Dados de ML *(opcional, página 5)*: `data/gold_ml/*.csv`
> - Tema Dark Mode pronto: `dashboards/accenture_theme.json`

---

## Parte 1 — Importar os Dados (5 minutos)

1. Abra o **Power BI Desktop**.
2. Na aba superior **Home**, clique em **Get data → Excel workbook**.
3. Escolha o arquivo `data\raw\retail_sales_dataset.xlsx` e clique em **Open**.
4. Na janela *Navigator*, marque as **4 caixas**:
   - `Customers`
   - `Products`
   - `Stores`
   - `Transactions`
5. Clique em **Transform data** (só para conferir) ou **Load**:
   - Confira se todas as tabelas vieram com os nomes de colunas certos (e **não** `Column1, Column2...`). Se alguma vier sem cabeçalho (ex.: `Stores`), selecione-a no Power Query → **Home → Use First Row as Headers**.
   - Se aparecer alguma coluna vazia extra (ex.: `Column9`, `Column10` em `Transactions`) ou tabela estranha, remova ali mesmo antes de clicar em **Close & Apply**.
6. *(Opcional para ML)* Clique em **Home → Get data → Text/CSV** e carregue um por um:
   - `data\gold_ml\pred_sales_forecast.csv`
   - `data\gold_ml\pred_customer_segments.csv`
   - `data\gold_ml\pred_discount_breakeven.csv`

---

## Parte 2 — Aplicar o Tema Dark Mode (10 segundos)

1. Vá na aba superior **View**.
2. Clique na setinha de **Themes → Browse for themes**.
3. Selecione `dashboards\accenture_theme.json`.
   - Isso aplica automaticamente: fundo `#0B0B10`, cartões `#14141D`, bordas `#2A2A3E`, roxo `#B44CFF`, verde `#2DD4BF`, títulos `#F3F4F6`, subtítulos desligados (`subTitle: false`) e fontes enxutas.

---

## Parte 3 — Criar a Tabela Calendário e o Star Schema (5 minutos)

### 3.1 Criar a tabela `dim_date`
1. Vá em **Modeling → New table** *(atenção: **não** use o `DAX Query View` aqui — lá não aceita `dim_date =`)*.
2. **Apague** o `Table =` que o Power BI coloca sozinho, cole exatamente este código DAX (com **vírgula `,`**) e pressione **Enter**:

```dax
dim_date =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2023, 1, 1 ), DATE ( 2025, 12, 31 ) ),
    "Year", YEAR ( [Date] ),
    "Quarter", "Q" & QUARTER ( [Date] ),
    "YearQuarter", YEAR ( [Date] ) & "-Q" & QUARTER ( [Date] ),
    "MonthNum", MONTH ( [Date] ),
    "MonthName", FORMAT ( [Date], "MMM" ),
    "YearMonth", FORMAT ( [Date], "YYYY-MM" ),
    "IsFullMonth", IF ( FORMAT ( [Date], "YYYY-MM" ) IN { "2023-09", "2025-09" }, FALSE (), TRUE () )
)
```

3. Com a tabela `dim_date` selecionada, clique em **Table tools → Mark as date table → Date**.

### 3.2 Criar os relacionamentos (Model View)
1. Clique no ícone **Model view** (3º ícone na barra esquerda).
2. O Power BI costuma criar parte das ligações automaticamente (ex.: `Customers` e `Products`). Confira e arraste a coluna da dimensão até a coluna de mesmo nome em `Transactions` até completar estas **4 ligações `1:*` (Um para Muitos, direção única)**:
   - `Customers[CustomerID]` → `Transactions[CustomerID]`
   - `Products[ProductID]` → `Transactions[ProductID]`
   - `Stores[StoreID]` → `Transactions[StoreID]` *(se `Stores` estiver com `Column1..4`, volte ao Power Query e clique em **Use First Row as Headers**)*
   - `dim_date[Date]` → `Transactions[Date]`
3. Clique em **Manage relationships** para confirmar que todas estão **Active** e `Single`.

---

## Parte 4 — Criar Colunas Calculadas (5 minutos)

Clique no ícone **Table view** (2º ícone na barra esquerda).

> **2 regras para não dar erro:**
> 1. **Selecione primeiro a tabela certa** no painel **Data** (à direita) antes de clicar em **New column**.
> 2. **Apague o `Column =`** que o Power BI coloca sozinho na barra de fórmulas antes de colar.

### Na tabela `Customers` → **New column** (nesta ordem exata!)
1. `Age`:
```dax
Age = DATEDIFF ( Customers[BirthDate], DATE ( 2025, 9, 9 ), YEAR )
```
2. `AgeBand`:
```dax
AgeBand =
SWITCH (
    TRUE (),
    Customers[Age] < 25, "18-24",
    Customers[Age] < 35, "25-34",
    Customers[Age] < 45, "35-44",
    Customers[Age] < 55, "45-54",
    Customers[Age] < 65, "55-64",
    "65+"
)
```
3. `FirstPurchaseDate` *(precisa ser criada **antes** de `CustomerTenureDays`)*:
```dax
FirstPurchaseDate =
CALCULATE ( MIN ( Transactions[Date] ), RELATEDTABLE ( Transactions ) )
```
4. `CustomerTenureDays`:
```dax
CustomerTenureDays =
DATEDIFF ( Customers[FirstPurchaseDate], DATE ( 2025, 9, 9 ), DAY )
```

### Na tabela `Transactions` → **New column** (5 vezes)
```dax
DiscountTier = FORMAT ( Transactions[Discount], "0%" )
```
```dax
DiscountSort = ROUND ( Transactions[Discount] * 100, 0 )
```
> **Pulo do gato (evita ordem `0%, 10%, 15%, 5%`):** clique na coluna `DiscountTier` → aba **Column tools → Sort by column → `DiscountSort`**. Depois, clique com o botão direito em `DiscountSort` → **Hide**.

```dax
IsPreJoinPurchase = Transactions[Date] < RELATED ( Customers[JoinDate] )
```
```dax
NetSalesLine =
Transactions[Quantity] * RELATED ( Products[UnitPrice] ) * ( 1 - Transactions[Discount] )
```
```dax
ProfitLine =
Transactions[NetSalesLine] - ( Transactions[Quantity] * RELATED ( Products[CostPrice] ) )
```

---

## Parte 5 — Criar a Tabela `_Measures` e Todas as 20 Medidas em Bloco (2 minutos)

Em vez de criar uma medida por vez, use o **DAX Query View** para colar todas de uma vez.

### 5.1 Criar a pasta `_Measures`
1. Clique em **Home → Enter data**.
2. Em *Name*, digite **`_Measures`** e clique em **Load**.
   - **Não remova a `Column1` no Power Query** (senão a tabela some por ficar sem colunas). Se isso acontecer por acidente, abra **Transform data**, apague o passo `Removed Columns` em *Applied steps*, clique com o botão direito em `_Measures` → marque **`Enable load`** e clique em **Close & Apply**.

### 5.2 Colar as 20 medidas de uma vez (DAX Query View)
1. Clique no ícone **`DAX`** na barra esquerda (4º ícone — **DAX Query View**).
2. Apague o que estiver lá, cole **este bloco inteiro** e clique em **Run**:

```dax
DEFINE
    MEASURE '_Measures'[Gross Revenue] = SUMX ( Transactions, Transactions[Quantity] * RELATED ( Products[UnitPrice] ) )
    MEASURE '_Measures'[Net Revenue] = SUM ( Transactions[NetSalesLine] )
    MEASURE '_Measures'[Total Cost] = SUMX ( Transactions, Transactions[Quantity] * RELATED ( Products[CostPrice] ) )
    MEASURE '_Measures'[Total Profit] = SUM ( Transactions[ProfitLine] )
    MEASURE '_Measures'[Total Discounts] = [Gross Revenue] - [Net Revenue]
    MEASURE '_Measures'[Profit Margin %] = DIVIDE ( [Total Profit], [Net Revenue] )
    MEASURE '_Measures'[Total Transactions] = COUNTROWS ( Transactions )
    MEASURE '_Measures'[Total Units] = SUM ( Transactions[Quantity] )
    MEASURE '_Measures'[AOV] = DIVIDE ( [Net Revenue], [Total Transactions] )
    MEASURE '_Measures'[Profit per Unit] = DIVIDE ( [Total Profit], [Total Units] )
    MEASURE '_Measures'[Active Customers] = DISTINCTCOUNT ( Transactions[CustomerID] )
    MEASURE '_Measures'[Avg Observed CLV] = DIVIDE ( [Net Revenue], [Active Customers] )
    MEASURE '_Measures'[Avg Revenue per Store] = DIVIDE ( [Net Revenue], DISTINCTCOUNT ( Stores[StoreID] ) )
    MEASURE '_Measures'[Avg Tenure Days] = AVERAGE ( Customers[CustomerTenureDays] )
    MEASURE '_Measures'[Revenue (Full Months)] = CALCULATE ( [Net Revenue], dim_date[IsFullMonth] = TRUE () )
    MEASURE '_Measures'[Profit (Full Months)] = CALCULATE ( [Total Profit], dim_date[IsFullMonth] = TRUE () )
    MEASURE '_Measures'[Pre-Join Anomaly Count] = CALCULATE ( COUNTROWS ( Transactions ), Transactions[IsPreJoinPurchase] = TRUE () )
    MEASURE '_Measures'[Negative Profit Count] = CALCULATE ( COUNTROWS ( Transactions ), Transactions[ProfitLine] < 0 ) + 0
    MEASURE '_Measures'[Repeat Customer Rate] =
        VAR CustOrders =
            ADDCOLUMNS ( VALUES ( Customers[CustomerID] ), "Orders", [Total Transactions] )
        RETURN
            DIVIDE ( COUNTROWS ( FILTER ( CustOrders, [Orders] > 1 ) ), COUNTROWS ( CustOrders ) )
    MEASURE '_Measures'[YoY Comparable %] =
        VAR P1 =
            CALCULATE (
                [Net Revenue],
                REMOVEFILTERS ( dim_date ),
                DATESBETWEEN ( dim_date[Date], DATE ( 2023, 10, 1 ), DATE ( 2024, 8, 31 ) )
            )
        VAR P2 =
            CALCULATE (
                [Net Revenue],
                REMOVEFILTERS ( dim_date ),
                DATESBETWEEN ( dim_date[Date], DATE ( 2024, 10, 1 ), DATE ( 2025, 8, 31 ) )
            )
        RETURN
            DIVIDE ( P2 - P1, P1 )

EVALUATE
ROW ( "Status", "OK" )
```

3. Quando aparecer `Status: OK` embaixo, aplique as medidas ao modelo:
   - Clique no botão **`Update model with changes`** no topo (se estiver ativo), **ou**
   - Clique no link cinza pequeno **`Update model: Add new measure`** que aparece logo acima de cada linha `MEASURE`.
4. **Depois** que as 20 medidas aparecerem em `_Measures` no painel **Data** (lado direito), você pode ocultar ou excluir a `Column1` (clique com o botão direito em `Column1` no painel **Data** → **Hide** ou **Delete from model**). O ícone de `_Measures` vai virar uma calculadora e subir para o topo!

### 5.3 Formatação rápida das medidas (`Measure tools → Format`)
| Tipo | Medidas | Formato |
| :--- | :--- | :--- |
| **Percentual** | `Profit Margin %`, `YoY Comparable %` | `Percentage` (`0.00%`) |
| **Percentual** | `Repeat Customer Rate` | `Percentage` (`0.0%`) |
| **Moeda / Valor** | `Gross Revenue`, `Net Revenue`, `Total Cost`, `Total Profit`, `Total Discounts`, `AOV`, `Profit per Unit`, `Avg Observed CLV`, `Avg Revenue per Store`, `Revenue (Full Months)`, `Profit (Full Months)` | `#,0.00` |
| **Inteiro** | `Total Transactions`, `Total Units`, `Active Customers`, `Avg Tenure Days`, `Pre-Join Anomaly Count`, `Negative Profit Count` | `#,0` |

> **Nota sobre `YoY Comparable %`:** o `REMOVEFILTERS(dim_date)` garante que `+7.85%` continue visível mesmo clicando em um mês no gráfico!

---

## Parte 6 — Montar as 5 Páginas (Posição & Tamanho Exatos — Canvas `1280 × 720`)

Para cada visual, ajuste em **Format visual → General → Properties → Size / Position**.

### Cabeçalho padrão (em todas as páginas)
1. **Insert → Text box** (`x=0, y=0, w=1280, h=48`, fundo `#0E0E14`, texto branco `15pt Bold`): `> Enterprise Retail BI — [Nome da Página]`
2. **Insert → Text box** (`x=0, y=48, w=1280, h=28`, fundo `#2D004C`, texto `#E7B8FF` `9pt`): frase de *Key Takeaway* da página.

---

### Página 1 — `1. Executive Overview`

**Linha de Slicers (`y=78, h=70` — modo `Dropdown`, `Header = Off`):**
- `Region` (`x=16, w=220`): `Stores[Region]`
- `Category` (`x=248, w=220`): `Products[Category]`
- `Year` (`x=480, w=220`): `dim_date[Year]`
- `Payment Method` (`x=712, w=260`): `Transactions[PaymentMethod]`
- `Customer Age Band` (`x=984, w=280`): `Customers[AgeBand]`

**Linha de 5 KPI Cards (`y=154, h=88`, visual `Card`):**
- Em **Format visual → Callout value**: `Font size = 16`, `Display units = None`
- Em **Format visual → Category label**: `Off` (use o `Title` do visual!)
1. `x=16, w=240` → `Net Revenue` (**14,301,903.15**)
2. `x=268, w=240` → `Total Profit` (**3,826,314.67**)
3. `x=520, w=240` → `Profit Margin %` (**26.75%**)
4. `x=772, w=240` → `AOV` (**2,860.38**)
5. `x=1024, w=240` → `YoY Comparable %` (**+7.85%**)

**Linha do Meio (`y=252, h=228`):**
- **Line chart** (`x=16, w=810`):
  - X-axis: `dim_date[YearMonth]` *(ou hierarquia `YearQuarter` → `YearMonth` → `Date`)*
  - Y-axis: `Revenue (Full Months)` e `Profit (Full Months)`
  - Sort: `YearMonth` Ascending (`... → Sort axis → YearMonth → Ascending`)
- **Donut chart** (`x=838, w=426`):
  - Legend: `Transactions[PaymentMethod]`
  - Values: `Net Revenue`
  - **Format visual:** `Legend = Off`, `Detail labels = On` → `Label contents = Category, percent of total`, `Total value = Off`

**Linha de Baixo (`y=490, h=214`):**
- **Clustered column chart** (`x=16, w=618`):
  - X-axis: `Products[Category]` | Y-axis: `Net Revenue` e `Total Profit`
- **Clustered column chart** (`x=646, w=618`):
  - X-axis: `Transactions[DiscountTier]` | Y-axis: `Profit Margin %`
  - Sort: `DiscountTier` Ascending *(vai aparecer `0% → 5% → 10% → 15%`!)*

---

### Página 2 — `2. Products & Categories`
- **Table** (`x=16, y=92, w=620, h=320`): `ProductID`, `ProductName`, `Category`, `Net Revenue`, `Total Profit`, `Profit Margin %`. *(Para Top 10: no painel Filters do visual, em `ProductName` escolha `Top N → Top 10 → By Total Profit`.)*
- **Clustered bar chart** (`x=648, y=92, w=616, h=320`): Y-axis `Products[SubCategory]`, X-axis `Total Profit` (ordenado decrescente).
- **Clustered column chart** (`x=16, y=424, w=1248, h=280`): X-axis `Products[Category]`, Legend `Transactions[DiscountTier]`, Y-axis `Profit Margin %`.

---

### Página 3 — `3. Stores & Regions`
- **Clustered column chart** (`x=16, y=92, w=618, h=300`): X-axis `Stores[Region]`, Y-axis `Net Revenue` e **`Avg Revenue per Store`** *(mostra visualmente por que `East` tem 2 lojas!)*.
- **Table** (`x=646, y=92, w=618, h=300`): `StoreID`, `StoreName`, `Region`, `Total Transactions`, `Net Revenue`, `Total Profit`, `AOV`.
- **Line chart** (`x=16, y=404, w=1248, h=300`): X-axis `dim_date[YearMonth]`, Legend `Stores[StoreID]`, Y-axis `Revenue (Full Months)`.

---

### Página 4 — `4. Customers & Marketing`
- **4 KPI Cards** (`y=86, h=96`): `Avg Observed CLV` (`w=302`), `Repeat Customer Rate` (`w=302`), `Active Customers` (`w=302`), `Avg Tenure Days` (`w=306`).
- **Clustered column chart** (`x=16, y=190, w=618, h=250`): X-axis `Customers[AgeBand]`, Legend `Customers[Gender]`, Y-axis `Net Revenue`.
- **Clustered column chart** (`x=646, y=190, w=618, h=250`): X-axis `pred_customer_segments[rfm_segment]`, Y-axis *Count (Distinct)* of `customer_id`.
- **Scatter chart** (`x=16, y=452, w=618, h=252`): Values `customer_id`, X-axis `Average of recency_days`, Y-axis `Average of monetary_clv`, Legend `kmeans_cluster`.
- **Table** (`x=646, y=452, w=618, h=252`): `Customers[City]`, `Total Transactions`, `Net Revenue`, `Total Profit`, `AOV` (filtro Top 10 cidades por `Net Revenue`).

---

### Página 5 — `5. ML & Data Quality`
- **3 KPI Cards** (`y=86, h=96`): `Total Transactions` (**5,000**), `Pre-Join Anomaly Count` (**996**), `Negative Profit Count` (**0**).
- **Line chart** (`x=16, y=190, w=1248, h=256`): X-axis `pred_sales_forecast[period_month]`, Y-axis `actual_revenue`, `forecast_revenue`, `ci95_upper`, `ci95_lower`.
- **Table** (`x=16, y=458, w=1248, h=246`): `category`, `discount`, `base_margin_pct`, `net_margin_pct`, `breakeven_lift_pct`, `avg_profit_per_tx`, `observed_transactions`.

---

## Parte 7 — Configurar Segurança RLS (Row-Level Security)

1. Vá em **Modeling → Manage roles → New role**.
2. Crie os perfis e cole a regra DAX na tabela indicada:
   - `Manager_East` → tabela `Stores`: `[Region] = "East"`
   - `Manager_West` → tabela `Stores`: `[Region] = "West"`
   - `Manager_North` → tabela `Stores`: `[Region] = "North"`
   - `Manager_South` → tabela `Stores`: `[Region] = "South"`
   - `Category_Electronics` → tabela `Products`: `[Category] = "Electronics"`
   - `Category_Fashion` → tabela `Products`: `[Category] = "Fashion"`
   - `Category_Groceries` → tabela `Products`: `[Category] = "Groceries"`
3. Clique em **Save**.
4. Para testar ao vivo: **Modeling → View as** → marque um perfil e clique em **OK**.

---

## Parte 8 — Salvar e Apresentar Limpo

1. Para salvar como arquivo único de entrega: **File → Save as → Power BI file (`.pbix`)**.
2. Para apresentar no Desktop sem poluição visual:
   - Recolha os painéis laterais (`>`) e pressione **`Ctrl + F1`** para recolher a barra de menus.
   - Vá em **View → Page view → Fit to page**.
