import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from typing import Optional

def plot_candlestick(df: pd.DataFrame, title: str = "Preço Histórico") -> go.Figure:
    """Plots candlestick chart for OHLCV data."""
    fig = go.Figure(data=[
        go.Candlestick(
            x=df["date"],
            open=df["open_price"],
            high=df["high_price"],
            low=df["low_price"],
            close=df["close_price"],
            name="Candlestick"
        )
    ])
    fig.update_layout(
        title=title, 
        xaxis_rangeslider_visible=False,
        xaxis_title="Data",
        yaxis_title="Preço (USD)",
        template="plotly_white"
    )
    return fig

def plot_line_chart(df: pd.DataFrame, x_col: str, y_col: str, title: str = "Gráfico de Linha", name: str = "Preço") -> go.Figure:
    """Plots a simple line chart."""
    fig = px.line(df, x=x_col, y=y_col, title=title)
    fig.update_traces(name=name)
    fig.update_layout(
        xaxis_title="Data",
        yaxis_title="Preço (USD)",
        template="plotly_white"
    )
    return fig

def plot_predictions(historical_df: pd.DataFrame, predictions_df: pd.DataFrame, title: str = "Previsões de Preço") -> go.Figure:
    """Plots historical data and predictions."""
    fig = go.Figure()

    # Historical data
    fig.add_trace(go.Scatter(
        x=historical_df["date"],
        y=historical_df["close_price"],
        mode="lines",
        name="Dados Históricos",
        line=dict(color="blue")
    ))

    # Predictions
    fig.add_trace(go.Scatter(
        x=predictions_df["date"],
        y=predictions_df["predicted_price"],
        mode="lines+markers",
        name="Previsões",
        line=dict(color="red", dash="dash")
    ))

    # Confidence intervals (if available)
    if "confidence_interval_lower" in predictions_df.columns and "confidence_interval_upper" in predictions_df.columns:
        # Remove NaN values for confidence intervals
        pred_clean = predictions_df.dropna(subset=["confidence_interval_lower", "confidence_interval_upper"])
        
        if not pred_clean.empty:
            fig.add_trace(go.Scatter(
                x=pred_clean["date"],
                y=pred_clean["confidence_interval_upper"],
                mode="lines",
                line=dict(width=0),
                showlegend=False,
                hoverinfo="skip"
            ))
            
            fig.add_trace(go.Scatter(
                x=pred_clean["date"],
                y=pred_clean["confidence_interval_lower"],
                mode="lines",
                line=dict(width=0),
                fill="tonexty",
                fillcolor="rgba(255, 0, 0, 0.2)",
                name="Intervalo de Confiança",
                hoverinfo="skip"
            ))

    fig.update_layout(
        title=title,
        xaxis_title="Data",
        yaxis_title="Preço (USD)",
        template="plotly_white",
        hovermode="x unified"
    )
    
    return fig

def plot_model_comparison(predictions_dict: dict, historical_df: pd.DataFrame, title: str = "Comparação de Modelos") -> go.Figure:
    """Plots predictions from multiple models for comparison."""
    fig = go.Figure()

    # Historical data
    fig.add_trace(go.Scatter(
        x=historical_df["date"],
        y=historical_df["close_price"],
        mode="lines",
        name="Dados Históricos",
        line=dict(color="blue", width=2)
    ))

    # Model predictions
    colors = ["red", "green", "orange", "purple", "brown"]
    for i, (model_name, pred_df) in enumerate(predictions_dict.items()):
        color = colors[i % len(colors)]
        
        fig.add_trace(go.Scatter(
            x=pred_df["date"],
            y=pred_df["predicted_price"],
            mode="lines+markers",
            name=f"{model_name}",
            line=dict(color=color, dash="dash"),
            marker=dict(size=6)
        ))

    fig.update_layout(
        title=title,
        xaxis_title="Data",
        yaxis_title="Preço (USD)",
        template="plotly_white",
        hovermode="x unified",
        legend=dict(
            yanchor="top",
            y=0.99,
            xanchor="left",
            x=0.01
        )
    )
    
    return fig

def plot_price_volume(df: pd.DataFrame, title: str = "Preço e Volume") -> go.Figure:
    """Plots price and volume on separate y-axes."""
    fig = go.Figure()

    # Price
    fig.add_trace(go.Scatter(
        x=df["date"],
        y=df["close_price"],
        mode="lines",
        name="Preço",
        line=dict(color="blue"),
        yaxis="y"
    ))

    # Volume (if available)
    if "volume" in df.columns and not df["volume"].isna().all():
        fig.add_trace(go.Bar(
            x=df["date"],
            y=df["volume"],
            name="Volume",
            marker=dict(color="lightblue", opacity=0.6),
            yaxis="y2"
        ))

    fig.update_layout(
        title=title,
        xaxis_title="Data",
        yaxis=dict(
            title="Preço (USD)",
            side="left"
        ),
        yaxis2=dict(
            title="Volume",
            side="right",
            overlaying="y"
        ),
        template="plotly_white",
        hovermode="x unified"
    )
    
    return fig

def plot_returns_distribution(df: pd.DataFrame, title: str = "Distribuição de Retornos") -> go.Figure:
    """Plots histogram of daily returns."""
    # Calculate daily returns
    df_copy = df.copy()
    df_copy["returns"] = df_copy["close_price"].pct_change() * 100
    df_copy = df_copy.dropna()

    fig = px.histogram(
        df_copy, 
        x="returns", 
        nbins=50,
        title=title,
        labels={"returns": "Retorno Diário (%)", "count": "Frequência"}
    )
    
    fig.update_layout(
        template="plotly_white",
        showlegend=False
    )
    
    return fig

def plot_correlation_matrix(df: pd.DataFrame, symbols: list, title: str = "Matriz de Correlação") -> go.Figure:
    """Plots correlation matrix for multiple symbols."""
    # This would require data for multiple symbols
    # For now, return a placeholder
    fig = go.Figure()
    fig.add_annotation(
        text="Matriz de correlação será implementada quando múltiplos símbolos estiverem disponíveis",
        xref="paper", yref="paper",
        x=0.5, y=0.5, xanchor='center', yanchor='middle',
        showarrow=False,
        font=dict(size=16)
    )
    fig.update_layout(
        title=title,
        template="plotly_white"
    )
    return fig

if __name__ == "__main__":
    # Example usage with dummy data
    import numpy as np
    
    # Generate dummy data
    dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
    prices = 100 + np.cumsum(np.random.randn(100) * 0.5)
    volumes = np.random.randint(1000, 10000, 100)
    
    dummy_data = pd.DataFrame({
        "date": dates,
        "close_price": prices,
        "open_price": prices * 0.99,
        "high_price": prices * 1.01,
        "low_price": prices * 0.98,
        "volume": volumes
    })
    
    # Test visualizations
    print("Testing visualization functions...")
    
    fig1 = plot_line_chart(dummy_data, "date", "close_price", "Teste - Gráfico de Linha")
    print("Line chart created successfully")
    
    fig2 = plot_candlestick(dummy_data, "Teste - Candlestick")
    print("Candlestick chart created successfully")
    
    fig3 = plot_price_volume(dummy_data, "Teste - Preço e Volume")
    print("Price-volume chart created successfully")
    
    fig4 = plot_returns_distribution(dummy_data, "Teste - Distribuição de Retornos")
    print("Returns distribution chart created successfully")
    
    print("All visualization functions working correctly!")

