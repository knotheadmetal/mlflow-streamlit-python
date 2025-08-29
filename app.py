import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import sys

# Add utils to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))

from utils.database import fetch_historical_data, get_available_symbols, fetch_latest_predictions
from utils.data_fetcher import fetch_coingecko_data
from utils.visualization import (
    plot_line_chart, plot_candlestick, plot_predictions, 
    plot_model_comparison, plot_price_volume, plot_returns_distribution
)
from utils.models import ProphetModel, ARIMAModel, LSTMModel

# Page configuration
st.set_page_config(
    page_title="Dashboard de Cotações",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .stMetric > label {
        font-size: 14px !important;
    }
    .stMetric > div {
        font-size: 24px !important;
    }
    .sidebar .sidebar-content {
        background-color: #f8f9fa;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar navigation
st.sidebar.title("📈 Dashboard de Cotações")
st.sidebar.markdown("---")

# Navigation
pages = {
    "🏠 Dashboard Principal": "dashboard",
    "📊 Análise Técnica": "technical_analysis", 
    "🔄 Comparação de Ativos": "asset_comparison",
    "🧪 Experimentos MLflow": "mlflow_experiments",
    "⚙️ Configurações": "settings"
}

selected_page = st.sidebar.selectbox("Navegação", list(pages.keys()))
current_page = pages[selected_page]

# Asset selection
st.sidebar.markdown("### Seleção de Ativo")

# Get available symbols (with fallback)
try:
    available_symbols = get_available_symbols()
    if not available_symbols:
        available_symbols = ['bitcoin', 'ethereum', 'binancecoin', 'cardano', 'solana']
except:
    available_symbols = ['bitcoin', 'ethereum', 'binancecoin', 'cardano', 'solana']

selected_symbol = st.sidebar.selectbox("Escolha um ativo:", available_symbols)

# Date range selection
st.sidebar.markdown("### Período de Análise")
end_date = st.sidebar.date_input("Data final", datetime.now().date())
start_date = st.sidebar.date_input("Data inicial", end_date - timedelta(days=90))

# Refresh data button
if st.sidebar.button("🔄 Atualizar Dados"):
    st.cache_data.clear()
    st.rerun()

# Helper functions
@st.cache_data(ttl=3600)  # Cache for 1 hour
def load_historical_data(symbol, start_date, end_date):
    """Load historical data with caching."""
    try:
        # Try database first
        df = fetch_historical_data(
            symbol, 
            start_date=start_date.strftime('%Y-%m-%d'),
            end_date=end_date.strftime('%Y-%m-%d')
        )
        
        if df.empty:
            # Fallback to API
            days = (end_date - start_date).days + 1
            df = fetch_coingecko_data(symbol, days=days, use_cache=True)
            
        return df
    except Exception as e:
        st.error(f"Erro ao carregar dados: {e}")
        return pd.DataFrame()

@st.cache_data(ttl=3600)
def load_predictions(symbol):
    """Load model predictions with caching."""
    try:
        predictions = {}
        for model_name in ['Prophet', 'ARIMA', 'LSTM']:
            pred_df = fetch_latest_predictions(symbol, model_name, limit=7)
            if not pred_df.empty:
                predictions[model_name] = pred_df
        return predictions
    except Exception as e:
        st.error(f"Erro ao carregar previsões: {e}")
        return {}

def calculate_metrics(df):
    """Calculate key metrics from price data."""
    if df.empty:
        return {}
    
    current_price = df['close_price'].iloc[-1]
    prev_price = df['close_price'].iloc[-2] if len(df) > 1 else current_price
    change_24h = current_price - prev_price
    change_24h_pct = (change_24h / prev_price) * 100 if prev_price != 0 else 0
    
    volume_24h = df['volume'].iloc[-1] if 'volume' in df.columns else 0
    market_cap = df['market_cap'].iloc[-1] if 'market_cap' in df.columns else 0
    
    high_52w = df['close_price'].max()
    low_52w = df['close_price'].min()
    
    return {
        'current_price': current_price,
        'change_24h': change_24h,
        'change_24h_pct': change_24h_pct,
        'volume_24h': volume_24h,
        'market_cap': market_cap,
        'high_52w': high_52w,
        'low_52w': low_52w
    }

# Main content based on selected page
if current_page == "dashboard":
    st.title("🏠 Dashboard Principal")
    st.markdown("---")
    
    # Load data
    df = load_historical_data(selected_symbol, start_date, end_date)
    predictions = load_predictions(selected_symbol)
    
    if not df.empty:
        metrics = calculate_metrics(df)
        
        # Key metrics cards
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "Preço Atual",
                f"${metrics['current_price']:,.2f}",
                f"{metrics['change_24h']:+.2f} ({metrics['change_24h_pct']:+.2f}%)"
            )
        
        with col2:
            volume_display = f"${metrics['volume_24h']:,.0f}" if metrics['volume_24h'] else "N/A"
            st.metric("Volume 24h", volume_display)
        
        with col3:
            market_cap_display = f"${metrics['market_cap']:,.0f}" if metrics['market_cap'] else "N/A"
            st.metric("Market Cap", market_cap_display)
        
        with col4:
            st.metric(
                "Variação 52S",
                f"${metrics['low_52w']:,.2f} - ${metrics['high_52w']:,.2f}"
            )
        
        st.markdown("---")
        
        # Charts section
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("📈 Gráfico de Preços")
            
            chart_type = st.radio(
                "Tipo de gráfico:",
                ["Linha", "Candlestick", "Preço + Volume"],
                horizontal=True
            )
            
            if chart_type == "Linha":
                fig = plot_line_chart(df, "date", "close_price", f"Preço de {selected_symbol.title()}")
            elif chart_type == "Candlestick":
                fig = plot_candlestick(df, f"Candlestick - {selected_symbol.title()}")
            else:
                fig = plot_price_volume(df, f"Preço e Volume - {selected_symbol.title()}")
            
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.subheader("🔮 Painel de Previsões")
            
            if predictions:
                # Show latest predictions from each model
                for model_name, pred_df in predictions.items():
                    if not pred_df.empty:
                        latest_pred = pred_df.iloc[0]
                        pred_price = latest_pred['predicted_price']
                        pred_date = latest_pred['prediction_date']
                        
                        change_pred = pred_price - metrics['current_price']
                        change_pred_pct = (change_pred / metrics['current_price']) * 100
                        
                        st.metric(
                            f"{model_name}",
                            f"${pred_price:.2f}",
                            f"{change_pred:+.2f} ({change_pred_pct:+.2f}%)"
                        )
                
                # Model comparison chart
                if len(predictions) > 1:
                    st.subheader("📊 Comparação de Modelos")
                    fig_comp = plot_model_comparison(predictions, df.tail(30))
                    st.plotly_chart(fig_comp, use_container_width=True)
            else:
                st.info("Nenhuma previsão disponível. Execute o treinamento dos modelos primeiro.")
        
        # Additional insights
        st.markdown("---")
        st.subheader("📊 Análises Adicionais")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Distribuição de Retornos")
            fig_returns = plot_returns_distribution(df)
            st.plotly_chart(fig_returns, use_container_width=True)
        
        with col2:
            st.subheader("Estatísticas Descritivas")
            
            # Calculate statistics
            returns = df['close_price'].pct_change().dropna() * 100
            
            stats_data = {
                "Métrica": [
                    "Retorno Médio Diário (%)",
                    "Volatilidade Diária (%)", 
                    "Retorno Máximo (%)",
                    "Retorno Mínimo (%)",
                    "Sharpe Ratio (aprox.)"
                ],
                "Valor": [
                    f"{returns.mean():.3f}",
                    f"{returns.std():.3f}",
                    f"{returns.max():.3f}",
                    f"{returns.min():.3f}",
                    f"{returns.mean() / returns.std():.3f}" if returns.std() != 0 else "N/A"
                ]
            }
            
            st.dataframe(pd.DataFrame(stats_data), hide_index=True)
    
    else:
        st.error("Não foi possível carregar os dados. Verifique a conexão com a API ou banco de dados.")

elif current_page == "technical_analysis":
    st.title("📊 Análise Técnica")
    st.markdown("---")
    
    # Load data
    df = load_historical_data(selected_symbol, start_date, end_date)
    
    if not df.empty:
        # Calculate technical indicators
        df_ta = df.copy()
        
        # Moving averages
        df_ta['MA7'] = df_ta['close_price'].rolling(window=7).mean()
        df_ta['MA21'] = df_ta['close_price'].rolling(window=21).mean()
        df_ta['MA50'] = df_ta['close_price'].rolling(window=50).mean()
        
        # RSI (simplified)
        delta = df_ta['close_price'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df_ta['RSI'] = 100 - (100 / (1 + rs))
        
        # Bollinger Bands
        df_ta['BB_middle'] = df_ta['close_price'].rolling(window=20).mean()
        bb_std = df_ta['close_price'].rolling(window=20).std()
        df_ta['BB_upper'] = df_ta['BB_middle'] + (bb_std * 2)
        df_ta['BB_lower'] = df_ta['BB_middle'] - (bb_std * 2)
        
        # Display charts
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Médias Móveis")
            
            import plotly.graph_objects as go
            fig = go.Figure()
            
            fig.add_trace(go.Scatter(x=df_ta['date'], y=df_ta['close_price'], 
                                   mode='lines', name='Preço', line=dict(color='blue')))
            fig.add_trace(go.Scatter(x=df_ta['date'], y=df_ta['MA7'], 
                                   mode='lines', name='MA7', line=dict(color='orange')))
            fig.add_trace(go.Scatter(x=df_ta['date'], y=df_ta['MA21'], 
                                   mode='lines', name='MA21', line=dict(color='red')))
            fig.add_trace(go.Scatter(x=df_ta['date'], y=df_ta['MA50'], 
                                   mode='lines', name='MA50', line=dict(color='green')))
            
            fig.update_layout(title="Preço e Médias Móveis", template="plotly_white")
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.subheader("RSI (Relative Strength Index)")
            
            fig_rsi = go.Figure()
            fig_rsi.add_trace(go.Scatter(x=df_ta['date'], y=df_ta['RSI'], 
                                       mode='lines', name='RSI', line=dict(color='purple')))
            fig_rsi.add_hline(y=70, line_dash="dash", line_color="red", annotation_text="Sobrecomprado")
            fig_rsi.add_hline(y=30, line_dash="dash", line_color="green", annotation_text="Sobrevendido")
            
            fig_rsi.update_layout(title="RSI", yaxis_range=[0, 100], template="plotly_white")
            st.plotly_chart(fig_rsi, use_container_width=True)
        
        # Bollinger Bands
        st.subheader("Bandas de Bollinger")
        
        fig_bb = go.Figure()
        fig_bb.add_trace(go.Scatter(x=df_ta['date'], y=df_ta['close_price'], 
                                  mode='lines', name='Preço', line=dict(color='blue')))
        fig_bb.add_trace(go.Scatter(x=df_ta['date'], y=df_ta['BB_upper'], 
                                  mode='lines', name='Banda Superior', line=dict(color='red', dash='dash')))
        fig_bb.add_trace(go.Scatter(x=df_ta['date'], y=df_ta['BB_middle'], 
                                  mode='lines', name='Média (20)', line=dict(color='orange')))
        fig_bb.add_trace(go.Scatter(x=df_ta['date'], y=df_ta['BB_lower'], 
                                  mode='lines', name='Banda Inferior', line=dict(color='green', dash='dash')))
        
        fig_bb.update_layout(title="Bandas de Bollinger", template="plotly_white")
        st.plotly_chart(fig_bb, use_container_width=True)
        
        # Technical analysis summary
        st.subheader("Resumo da Análise Técnica")
        
        latest_data = df_ta.iloc[-1]
        
        # Generate signals
        signals = []
        
        if latest_data['close_price'] > latest_data['MA7']:
            signals.append("✅ Preço acima da MA7 (Bullish)")
        else:
            signals.append("❌ Preço abaixo da MA7 (Bearish)")
            
        if latest_data['RSI'] > 70:
            signals.append("⚠️ RSI indica sobrecomprado")
        elif latest_data['RSI'] < 30:
            signals.append("⚠️ RSI indica sobrevendido")
        else:
            signals.append("✅ RSI em zona neutra")
            
        if latest_data['close_price'] > latest_data['BB_upper']:
            signals.append("⚠️ Preço acima da Banda Superior")
        elif latest_data['close_price'] < latest_data['BB_lower']:
            signals.append("⚠️ Preço abaixo da Banda Inferior")
        else:
            signals.append("✅ Preço dentro das Bandas de Bollinger")
        
        for signal in signals:
            st.write(signal)
    
    else:
        st.error("Não foi possível carregar os dados para análise técnica.")

elif current_page == "asset_comparison":
    st.title("🔄 Comparação de Ativos")
    st.markdown("---")
    
    # Multi-select for assets
    selected_assets = st.multiselect(
        "Selecione os ativos para comparação:",
        available_symbols,
        default=[selected_symbol] if selected_symbol in available_symbols else available_symbols[:3]
    )
    
    if len(selected_assets) >= 2:
        # Load data for all selected assets
        comparison_data = {}
        
        for asset in selected_assets:
            df = load_historical_data(asset, start_date, end_date)
            if not df.empty:
                comparison_data[asset] = df
        
        if comparison_data:
            # Normalize prices for comparison
            normalized_data = {}
            
            for asset, df in comparison_data.items():
                # Normalize to start at 100
                first_price = df['close_price'].iloc[0]
                normalized_prices = (df['close_price'] / first_price) * 100
                normalized_data[asset] = {
                    'date': df['date'],
                    'normalized_price': normalized_prices,
                    'close_price': df['close_price']
                }
            
            # Performance comparison chart
            st.subheader("📈 Comparação de Performance (Normalizada)")
            
            import plotly.graph_objects as go
            fig_comp = go.Figure()
            
            colors = ['blue', 'red', 'green', 'orange', 'purple', 'brown']
            
            for i, (asset, data) in enumerate(normalized_data.items()):
                fig_comp.add_trace(go.Scatter(
                    x=data['date'],
                    y=data['normalized_price'],
                    mode='lines',
                    name=asset.title(),
                    line=dict(color=colors[i % len(colors)])
                ))
            
            fig_comp.update_layout(
                title="Performance Comparativa (Base 100)",
                xaxis_title="Data",
                yaxis_title="Performance (%)",
                template="plotly_white"
            )
            
            st.plotly_chart(fig_comp, use_container_width=True)
            
            # Correlation matrix
            st.subheader("📊 Matriz de Correlação")
            
            # Create correlation matrix
            price_data = {}
            for asset, df in comparison_data.items():
                price_data[asset] = df.set_index('date')['close_price']
            
            corr_df = pd.DataFrame(price_data).corr()
            
            # Display correlation heatmap
            import plotly.express as px
            fig_corr = px.imshow(
                corr_df,
                text_auto=True,
                aspect="auto",
                title="Correlação entre Ativos",
                color_continuous_scale="RdBu"
            )
            
            st.plotly_chart(fig_corr, use_container_width=True)
            
            # Performance metrics table
            st.subheader("📋 Métricas de Performance")
            
            metrics_data = []
            
            for asset, df in comparison_data.items():
                returns = df['close_price'].pct_change().dropna() * 100
                
                total_return = ((df['close_price'].iloc[-1] / df['close_price'].iloc[0]) - 1) * 100
                volatility = returns.std()
                sharpe = returns.mean() / volatility if volatility != 0 else 0
                max_drawdown = ((df['close_price'] / df['close_price'].cummax()) - 1).min() * 100
                
                metrics_data.append({
                    'Ativo': asset.title(),
                    'Retorno Total (%)': f"{total_return:.2f}",
                    'Volatilidade (%)': f"{volatility:.2f}",
                    'Sharpe Ratio': f"{sharpe:.3f}",
                    'Max Drawdown (%)': f"{max_drawdown:.2f}"
                })
            
            st.dataframe(pd.DataFrame(metrics_data), hide_index=True)
        
        else:
            st.warning("Não foi possível carregar dados para os ativos selecionados.")
    
    else:
        st.info("Selecione pelo menos 2 ativos para comparação.")

elif current_page == "mlflow_experiments":
    st.title("🧪 Experimentos MLflow")
    st.markdown("---")
    
    st.info("Esta seção mostrará os experimentos do MLflow quando o sistema estiver configurado.")
    
    # Placeholder for MLflow integration
    st.subheader("📊 Métricas dos Modelos")
    
    # Mock data for demonstration
    mock_experiments = pd.DataFrame({
        'Modelo': ['Prophet', 'ARIMA', 'LSTM'],
        'Símbolo': [selected_symbol] * 3,
        'MAE': [125.45, 156.78, 98.32],
        'RMSE': [189.23, 234.56, 145.67],
        'MAPE (%)': [3.45, 4.12, 2.89],
        'Directional Accuracy (%)': [67.8, 62.3, 71.2],
        'Data Treinamento': ['2024-01-15'] * 3
    })
    
    st.dataframe(mock_experiments, hide_index=True)
    
    # Model performance comparison
    st.subheader("📈 Comparação de Performance")
    
    import plotly.express as px
    
    fig_metrics = px.bar(
        mock_experiments,
        x='Modelo',
        y='MAE',
        title="Comparação de MAE entre Modelos",
        color='Modelo'
    )
    
    st.plotly_chart(fig_metrics, use_container_width=True)
    
    st.markdown("""
    **Como usar o MLflow:**
    1. Execute `mlflow ui` no terminal
    2. Acesse http://localhost:5000
    3. Visualize experimentos e métricas detalhadas
    4. Compare diferentes execuções de treinamento
    """)

elif current_page == "settings":
    st.title("⚙️ Configurações")
    st.markdown("---")
    
    # API Configuration
    st.subheader("🔑 Configuração de APIs")
    
    with st.expander("Configurar APIs"):
        st.text_input("CoinGecko API Key", type="password", help="Chave da API do CoinGecko")
        st.text_input("ExchangeRate API Key", type="password", help="Chave da API do ExchangeRate")
        st.text_input("Supabase URL", help="URL do projeto Supabase")
        st.text_input("Supabase Key", type="password", help="Chave anônima do Supabase")
        
        if st.button("Salvar Configurações"):
            st.success("Configurações salvas! (Funcionalidade será implementada)")
    
    # Model Configuration
    st.subheader("🤖 Configuração dos Modelos")
    
    with st.expander("Parâmetros dos Modelos"):
        st.slider("Horizonte de Previsão (dias)", 1, 30, 7)
        st.slider("Período de Treinamento (dias)", 30, 365, 90)
        
        st.subheader("Prophet")
        st.slider("Changepoint Prior Scale", 0.001, 0.5, 0.05, step=0.001)
        
        st.subheader("ARIMA")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.number_input("p", 0, 10, 5)
        with col2:
            st.number_input("d", 0, 2, 1)
        with col3:
            st.number_input("q", 0, 10, 0)
        
        st.subheader("LSTM")
        st.slider("Look Back", 10, 120, 60)
        st.slider("Epochs", 10, 200, 50)
        st.slider("Batch Size", 8, 128, 32)
        
        if st.button("Aplicar Configurações"):
            st.success("Configurações aplicadas! (Funcionalidade será implementada)")
    
    # Data Management
    st.subheader("💾 Gerenciamento de Dados")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🔄 Atualizar Dados"):
            st.info("Atualizando dados... (Funcionalidade será implementada)")
    
    with col2:
        if st.button("🗑️ Limpar Cache"):
            st.cache_data.clear()
            st.success("Cache limpo!")
    
    # System Information
    st.subheader("ℹ️ Informações do Sistema")
    
    system_info = {
        "Versão do Streamlit": st.__version__,
        "Versão do Python": sys.version.split()[0],
        "Última Atualização": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "Status da API": "🟢 Conectado" if available_symbols else "🔴 Desconectado",
        "Modelos Disponíveis": "Prophet, ARIMA, LSTM"
    }
    
    for key, value in system_info.items():
        st.write(f"**{key}:** {value}")

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #666;'>
        📈 Dashboard de Cotações | Desenvolvido com Streamlit | 
        <a href='https://github.com' target='_blank'>GitHub</a>
    </div>
    """, 
    unsafe_allow_html=True
)


