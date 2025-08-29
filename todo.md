# TODO

Fase 1 — Configuração inicial do projeto e estrutura de diretórios
- [x] Criar estrutura de diretórios
- [x] Criar arquivos base: app.py, requirements.txt, README.md, .env.example, .gitignore
- [x] Criar pacote utils com módulos iniciais
- [x] Criar scripts/setup_database.py
- [x] Criar notebooks placeholders
- [x] Criar testes placeholders

Fase 2 — Coleta de dados e integração com Supabase
- [x] Implementar retries, rate limiting e cache em data_fetcher
- [x] Salvar dados brutos e processados em data/
- [x] Script de coleta diária (cron)
- [x] Inserção no Supabase com tratamento de erros

Fase 3 — Modelos de previsão (Prophet, ARIMA, LSTM)
- [x] Corrigir e consolidar classes de modelos
- [x] Treinamento automatizado e salvamento de artefatos
- [x] Métricas (MAE, RMSE, MAPE, Directional Accuracy)

Fase 4 — Interface Streamlit e visualizações
- [x] Dashboard principal (cards, seletor de ativos, gráfico histórico, painel de previsões)
- [x] Páginas secundárias (Análise Técnica, Comparação, Experimentos MLflow, Configurações)

Fase 5 — MLflow e alertas
- [x] Configurar tracking com MLflow (sqlite)
- [x] Sistema de alertas por variações diárias

Fase 6 — Documentação e automação
- [x] README completo com instruções de deploy (Heroku, Railway, Supabase Edge)
- [x] Scripts de automação de deploy

Fase 7 — Testes e checklist de qualidade
- [x] Testes unitários do data_fetcher, models, database
- [x] Script de checklist de qualidade automatizado

Fase 8 — Validação e entrega
- [x] Verificação final, execução local e relatório ao usuário


