# 📊 Control Desk Analytics — Pipeline ETL & Dashboard Executivo de ITSM

Projeto de **Engenharia de Dados e Analytics** desenvolvido em Python para extrair, limpar, transformar e visualizar dados operacionais de chamados de TI (ITSM) oriundos do **IBM Control Desk**.

<img width="1911" height="951" alt="image" src="https://github.com/user-attachments/assets/ac37bd34-131e-4965-a074-a56cff825e0b" />


## 🎯 Objetivo do Projeto
Transformar exportações brutas e complexas do Control Desk (com mais de 170 colunas, variações de encoding, separadores e formatos de data mistos) em uma base analítica limpa e confiável para acompanhamento executivo de **volume, SLA, produtividade, sazonalidade e gargalos operacionais**.

---

## 🏗️ Arquitetura e Fluxo de Dados

```text
[CSV Bruto Control Desk]  --->  [Extract]  --->  [Transform]  --->  [Load]  --->  [Streamlit + Plotly]
   (data/raw/*.csv)            (Schema &        (Limpeza, SLA,    (data/processed/   (Dashboard Web
                               Encoding)         Tempo & Datas)    chamados_tratados)   Interativo)
```

### Estrutura do Repositório
```text
etl-controldesk-analytics/
├── app/
│   └── dashboard.py          # Aplicação web interativa com Streamlit e Plotly
├── data/
│   ├── raw/                  # Diretório para dados brutos (ignorado no Git por segurança)
│   └── processed/            # Diretório de saída dos dados tratados
├── src/
│   ├── extract.py            # Extração resiliente (detecção de separador, encoding e metadados)
│   ├── transform.py          # Limpeza, deduplicação, cálculo de TMA/SLA e feature engineering
│   ├── load.py               # Persistência da camada tratada em CSV UTF-8
│   └── pipeline.py           # Orquestrador do fluxo ETL com logs estruturados
├── tests/
│   └── test_transform.py     # Testes automatizados de qualidade de dados com Pytest
├── requirements.txt          # Dependências do projeto
└── README.md                 # Documentação do projeto
```

---

## ⚙️ Principais Funcionalidades Técnicas

* **Extração Resiliente (`extract.py`):** Suporte automático a diferentes formatos de exportação do Control Desk (delimitadores `,` ou `;`, encodings `UTF-8`/`CP1252` e remoção automática de linhas de metadados).
* **Qualidade e Limpeza de Dados (`transform.py`):**
  * Remoção de chamados duplicados (`ticketid`) e registros marcados como expurgo.
  * Parsing híbrido de datas em **Português** (`2 de jan de 2025 07:11`) e **Inglês** (`Sep 1, 2025 7:04 AM`).
  * Tratamento de anomalias (tempos de resolução negativos convertidos para nulo para não distorcer médias).
  * Extração da categoria macro de serviço a partir da árvore hierárquica de descrição.
* **Dashboard Executivo (`dashboard.py`):**
  * KPIs de volume total, encerrados, backlog, média (TMA) e mediana de resolução.
  * Análise de distribuição por grupo solucionador vs. gargalos de atendimento.
  * Ranking de produtividade por executor e maiores solicitantes.
  * Curva temporal por dia da semana e horário de pico, acompanhada de **geração automática de insights executivos**.

---

## 🚀 Como Executar Localmente

1. **Clone o repositório:**
   ```bash
   git clone https://github.com
   cd etl-controldesk-analytics
   ```

2. **Crie e ative o ambiente virtual:**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

3. **Instale as dependências:**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Execute o Pipeline ETL** *(coloque um arquivo CSV do Control Desk em `data/raw/`)*:
   ```powershell
   python src/pipeline.py
   ```

5. **Inicie o Dashboard:**
   ```powershell
   streamlit run app/dashboard.py
   ```

6. **Execute os testes de qualidade de dados:**
   ```powershell
   pytest
   ```
