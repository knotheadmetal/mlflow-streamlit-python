# 📈 Dashboard de Cotações - Análise e Previsão de Criptomoedas

## 🎯 Visão Geral 

Este projeto Python completo e profissional oferece análise e previsão de cotações de moedas FIAT e criptomoedas utilizando uma stack moderna de tecnologias. O sistema coleta dados em tempo real, aplica modelos de Machine Learning para previsão e apresenta os resultados em uma interface interativa desenvolvida com Streamlit.

### ✨ Principais Funcionalidades

- **📊 Dashboard Interativo**: Interface moderna com Streamlit
- **🤖 Modelos de ML**: Prophet, ARIMA e LSTM para previsões
- **📈 Visualizações Avançadas**: Gráficos interativos com Plotly
- **🔄 Coleta Automática**: Integração com APIs CoinGecko e ExchangeRate
- **💾 Armazenamento**: Banco de dados Supabase (PostgreSQL)
- **🧪 Tracking de Experimentos**: MLflow para versionamento de modelos
- **🚨 Sistema de Alertas**: Notificações para variações significativas
- **📊 Análise Técnica**: Indicadores RSI, Médias Móveis, Bandas de Bollinger

## 🏗️ Arquitetura do Sistema

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   APIs Externas │    │   Streamlit UI  │    │    Supabase     │
│                 │    │                 │    │                 │
│ • CoinGecko     │◄──►│ • Dashboard     │◄──►│ • Cotações      │
│ • ExchangeRate  │    │ • Análise       │    │ • Previsões     │
│                 │    │ • Configurações │    │ • Histórico     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ Coleta de Dados │    │ Modelos de ML   │    │     MLflow      │
│                 │    │                 │    │                 │
│ • Cache         │    │ • Prophet       │    │ • Experimentos  │
│ • Rate Limiting │    │ • ARIMA         │    │ • Métricas      │
│ • Retry Logic   │    │ • LSTM          │    │ • Artefatos     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 🚀 Instalação e Configuração

### Pré-requisitos

- Python 3.11+
- Conta no Supabase
- Chaves de API (CoinGecko, ExchangeRate - opcionais)

### 1. Clone e Configuração Inicial

```bash
# Clone o repositório
git clone <URL_DO_REPOSITORIO>
cd app-cotacoes

# Crie e ative um ambiente virtual
python -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate   # Windows

# Instale as dependências
pip install -r requirements.txt
```

### 2. Configuração das Variáveis de Ambiente

Crie um arquivo `.env` na raiz do projeto:

```bash
cp .env.example .env
```

Edite o arquivo `.env` com suas credenciais:

```env
# Supabase (Obrigatório)
SUPABASE_URL=https://seu-projeto.supabase.co
SUPABASE_KEY=sua_chave_anonima_supabase

# APIs de Dados (Opcionais - melhoram rate limits)
COINGECKO_API_KEY=sua_chave_coingecko
EXCHANGERATE_API_KEY=sua_chave_exchangerate

# MLflow
MLFLOW_TRACKING_URI=sqlite:///mlflow.db

# Alertas por Email (Opcional)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
ALERT_EMAIL=seu_email@gmail.com
ALERT_EMAIL_PASSWORD=sua_senha_app
ALERT_RECIPIENTS=destinatario1@email.com,destinatario2@email.com
```

### 3. Configuração do Banco de Dados

Execute o script de configuração do Supabase:

```bash
python scripts/setup_database.py
```

**Importante**: Execute os comandos SQL gerados no SQL Editor do seu projeto Supabase.

### 4. Configuração do MLflow

```bash
python scripts/setup_mlflow.py
```

### 5. Primeira Execução

```bash
# Colete dados iniciais
python scripts/daily_data_collection.py

# Treine os modelos
python scripts/train_models.py

# Execute a aplicação
streamlit run app.py
```

## 📊 Como Usar

### Dashboard Principal

1. **Acesse**: `http://localhost:8501`
2. **Selecione um ativo** na barra lateral
3. **Escolha o período** de análise
4. **Visualize**:
   - Métricas em tempo real
   - Gráficos interativos
   - Previsões dos modelos
   - Análises estatísticas

### Páginas Disponíveis

- **🏠 Dashboard Principal**: Visão geral e métricas principais
- **📊 Análise Técnica**: RSI, Médias Móveis, Bandas de Bollinger
- **🔄 Comparação de Ativos**: Performance comparativa entre moedas
- **🧪 Experimentos MLflow**: Métricas e comparação de modelos
- **⚙️ Configurações**: Parâmetros e configurações do sistema

### MLflow UI

Para visualizar experimentos e métricas detalhadas:

```bash
mlflow ui --host 0.0.0.0 --port 5000
```

Acesse: `http://localhost:5000`

## 🤖 Modelos de Machine Learning

### Prophet (Meta)
- **Uso**: Séries temporais com sazonalidade
- **Vantagens**: Robusto a dados faltantes, interpreta tendências
- **Configuração**: Sazonalidade diária, semanal e anual

### ARIMA
- **Uso**: Análise estatística clássica
- **Vantagens**: Interpretável, rápido
- **Configuração**: Auto-ARIMA para seleção de parâmetros

### LSTM (Deep Learning)
- **Uso**: Padrões complexos em sequências
- **Vantagens**: Captura dependências de longo prazo
- **Configuração**: 2 camadas LSTM + Dropout

### Métricas de Avaliação

- **MAE**: Mean Absolute Error
- **RMSE**: Root Mean Square Error  
- **MAPE**: Mean Absolute Percentage Error
- **Directional Accuracy**: Precisão na direção da previsão

## 🔄 Automação e Scripts

### Coleta Diária de Dados

```bash
# Execução manual
python scripts/daily_data_collection.py

# Configurar cron job (Linux/macOS)
./scripts/setup_cron.sh
```

### Monitoramento de Alertas

```bash
# Execução única
python scripts/monitor_alerts.py --mode once

# Monitoramento contínuo
python scripts/monitor_alerts.py --mode continuous --interval 300
```

### Treinamento de Modelos

```bash
# Treinamento completo
python scripts/train_models.py

# Treinamento específico (implementar)
python scripts/train_models.py --symbol bitcoin --model Prophet
```

## 🚨 Sistema de Alertas

### Tipos de Alertas

1. **Variação de Preço**: Mudanças > 5% em 24h
2. **Volume Anômalo**: Variações > 50% no volume
3. **Desvio de Previsão**: Diferença > 10% entre previsão e realidade
4. **Indicadores Técnicos**: RSI sobrecomprado/sobrevendido
5. **Cruzamentos**: Golden Cross / Death Cross

### Configuração de Email

Configure as variáveis de ambiente para receber alertas por email:

```env
ALERT_EMAIL=seu_email@gmail.com
ALERT_EMAIL_PASSWORD=sua_senha_de_app
ALERT_RECIPIENTS=destinatario@email.com
```

## 🌐 Deploy em Produção

### Heroku

1. **Prepare os arquivos**:

```bash
# Procfile
echo "web: streamlit run app.py --server.port=\$PORT --server.address=0.0.0.0" > Procfile

# runtime.txt
echo "python-3.11.0" > runtime.txt
```

2. **Deploy**:

```bash
heroku create seu-app-cotacoes
heroku config:set SUPABASE_URL=sua_url
heroku config:set SUPABASE_KEY=sua_chave
git push heroku main
```

### Railway

1. **Conecte o repositório** no Railway
2. **Configure as variáveis de ambiente**
3. **Deploy automático** a cada push

### Render

1. **Crie um Web Service**
2. **Build Command**: `pip install -r requirements.txt`
3. **Start Command**: `streamlit run app.py --server.port=$PORT --server.address=0.0.0.0`

### Docker (Opcional)

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8501

CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

## 🧪 Testes

Execute os testes unitários:

```bash
# Todos os testes
pytest tests/

# Testes específicos
pytest tests/test_data_fetcher.py
pytest tests/test_models.py
pytest tests/test_database.py
```

## 📈 Monitoramento e Logs

### Logs do Sistema

- `data_collection.log`: Coleta de dados
- `model_training.log`: Treinamento de modelos
- `alert_monitoring.log`: Sistema de alertas
- `mlflow.log`: Servidor MLflow

### Métricas de Performance

Monitore através do MLflow:
- Tempo de treinamento
- Acurácia dos modelos
- Uso de recursos
- Frequência de alertas

## 🔧 Troubleshooting

### Problemas Comuns

**1. Erro de conexão com Supabase**
```bash
# Verifique as credenciais
python -c "from utils.database import get_supabase_client; print(get_supabase_client())"
```

**2. APIs não funcionando**
```bash
# Teste as APIs
python -c "from utils.data_fetcher import fetch_coingecko_data; print(fetch_coingecko_data('bitcoin', 1))"
```

**3. MLflow não inicia**
```bash
# Reconfigure o MLflow
python scripts/setup_mlflow.py
```

**4. Modelos não treinam**
```bash
# Verifique os dados
python -c "from utils.database import fetch_historical_data; print(fetch_historical_data('bitcoin'))"
```

### Logs de Debug

Ative logs detalhados:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 🤝 Contribuição

### Estrutura do Código

```
app-cotacoes/
├── app.py                 # Aplicação Streamlit principal
├── utils/                 # Módulos utilitários
│   ├── data_fetcher.py   # Coleta de dados das APIs
│   ├── database.py       # Operações com Supabase
│   ├── models.py         # Modelos de ML
│   ├── visualization.py  # Gráficos e visualizações
│   ├── mlflow_config.py  # Configuração MLflow
│   └── alerts.py         # Sistema de alertas
├── scripts/              # Scripts de automação
├── notebooks/            # Jupyter notebooks para análise
├── tests/                # Testes unitários
└── data/                 # Dados locais (cache)
```

### Guidelines

1. **Código**: Siga PEP 8
2. **Commits**: Use Conventional Commits
3. **Testes**: Mantenha cobertura > 80%
4. **Documentação**: Docstrings em todas as funções

## 📋 Roadmap

### Próximas Funcionalidades

- [ ] **Mais Indicadores Técnicos**: MACD, Stochastic, Williams %R
- [ ] **Análise de Sentimento**: Integração com APIs de notícias
- [ ] **Portfolio Tracking**: Acompanhamento de carteiras
- [ ] **Backtesting**: Teste de estratégias históricas
- [ ] **API REST**: Endpoints para integração externa
- [ ] **Mobile App**: Aplicativo React Native
- [ ] **Websockets**: Dados em tempo real
- [ ] **Mais Exchanges**: Binance, Coinbase, Kraken

### Melhorias Técnicas

- [ ] **Cache Redis**: Cache distribuído
- [ ] **Kubernetes**: Deploy em containers
- [ ] **CI/CD**: GitHub Actions
- [ ] **Monitoring**: Prometheus + Grafana
- [ ] **Load Balancing**: Nginx
- [ ] **Database Sharding**: Escalabilidade

## 📄 Licença

Este projeto está licenciado sob a MIT License - veja o arquivo [LICENSE](LICENSE) para detalhes.

## 🙏 Agradecimentos

- **CoinGecko**: API de dados de criptomoedas
- **ExchangeRate-API**: API de taxas de câmbio
- **Supabase**: Banco de dados e backend
- **Streamlit**: Framework de interface
- **MLflow**: Tracking de experimentos
- **Plotly**: Visualizações interativas

## 📞 Suporte

Para suporte e dúvidas:

- **Issues**: [GitHub Issues](https://github.com/seu-usuario/app-cotacoes/issues)
- **Documentação**: [Wiki do Projeto](https://github.com/seu-usuario/app-cotacoes/wiki)
- **Email**: seu-email@exemplo.com

---

**⚡ Desenvolvido com Python, Streamlit e muito ☕**


