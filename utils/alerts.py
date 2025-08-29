import pandas as pd
import numpy as np
import smtplib
import logging
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict, Any, Optional
import os
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AlertSystem:
    """System for monitoring price changes and sending alerts."""
    
    def __init__(self):
        self.email_config = {
            'smtp_server': os.getenv('SMTP_SERVER', 'smtp.gmail.com'),
            'smtp_port': int(os.getenv('SMTP_PORT', '587')),
            'email': os.getenv('ALERT_EMAIL'),
            'password': os.getenv('ALERT_EMAIL_PASSWORD'),
            'recipients': os.getenv('ALERT_RECIPIENTS', '').split(',')
        }
        
        # Alert thresholds
        self.thresholds = {
            'price_change_percent': 5.0,  # Alert if price changes more than 5%
            'volume_change_percent': 50.0,  # Alert if volume changes more than 50%
            'prediction_deviation_percent': 10.0,  # Alert if prediction deviates more than 10%
            'consecutive_direction_changes': 3  # Alert after 3 consecutive direction changes
        }
        
        self.alert_history = []
    
    def set_thresholds(self, **kwargs):
        """Update alert thresholds."""
        self.thresholds.update(kwargs)
        logger.info(f"Updated alert thresholds: {self.thresholds}")
    
    def check_price_alerts(self, df: pd.DataFrame, symbol: str) -> List[Dict[str, Any]]:
        """Check for price-based alerts."""
        alerts = []
        
        if df.empty or len(df) < 2:
            return alerts
        
        # Calculate price changes
        current_price = df['close_price'].iloc[-1]
        previous_price = df['close_price'].iloc[-2]
        price_change_pct = ((current_price - previous_price) / previous_price) * 100
        
        # Price change alert
        if abs(price_change_pct) >= self.thresholds['price_change_percent']:
            direction = "aumentou" if price_change_pct > 0 else "diminuiu"
            alerts.append({
                'type': 'price_change',
                'symbol': symbol,
                'severity': 'high' if abs(price_change_pct) >= 10 else 'medium',
                'message': f"{symbol.upper()} {direction} {abs(price_change_pct):.2f}% nas últimas 24h",
                'current_price': current_price,
                'previous_price': previous_price,
                'change_percent': price_change_pct,
                'timestamp': datetime.now()
            })
        
        # Volume change alert (if volume data available)
        if 'volume' in df.columns and not df['volume'].isna().all():
            current_volume = df['volume'].iloc[-1]
            previous_volume = df['volume'].iloc[-2]
            
            if previous_volume > 0:
                volume_change_pct = ((current_volume - previous_volume) / previous_volume) * 100
                
                if abs(volume_change_pct) >= self.thresholds['volume_change_percent']:
                    direction = "aumentou" if volume_change_pct > 0 else "diminuiu"
                    alerts.append({
                        'type': 'volume_change',
                        'symbol': symbol,
                        'severity': 'medium',
                        'message': f"Volume de {symbol.upper()} {direction} {abs(volume_change_pct):.2f}%",
                        'current_volume': current_volume,
                        'previous_volume': previous_volume,
                        'change_percent': volume_change_pct,
                        'timestamp': datetime.now()
                    })
        
        # Consecutive direction changes
        if len(df) >= self.thresholds['consecutive_direction_changes'] + 1:
            recent_changes = df['close_price'].diff().iloc[-(self.thresholds['consecutive_direction_changes']+1):]
            directions = [1 if x > 0 else -1 if x < 0 else 0 for x in recent_changes if not pd.isna(x)]
            
            if len(directions) >= self.thresholds['consecutive_direction_changes']:
                if all(d == directions[0] for d in directions) and directions[0] != 0:
                    trend = "alta" if directions[0] > 0 else "baixa"
                    alerts.append({
                        'type': 'trend_alert',
                        'symbol': symbol,
                        'severity': 'medium',
                        'message': f"{symbol.upper()} em tendência de {trend} por {len(directions)} dias consecutivos",
                        'trend_direction': directions[0],
                        'consecutive_days': len(directions),
                        'timestamp': datetime.now()
                    })
        
        return alerts
    
    def check_prediction_alerts(self, actual_price: float, predicted_price: float, 
                              symbol: str, model_name: str) -> List[Dict[str, Any]]:
        """Check for prediction deviation alerts."""
        alerts = []
        
        if actual_price <= 0 or predicted_price <= 0:
            return alerts
        
        deviation_pct = abs((actual_price - predicted_price) / actual_price) * 100
        
        if deviation_pct >= self.thresholds['prediction_deviation_percent']:
            alerts.append({
                'type': 'prediction_deviation',
                'symbol': symbol,
                'model_name': model_name,
                'severity': 'high' if deviation_pct >= 20 else 'medium',
                'message': f"Previsão do modelo {model_name} para {symbol.upper()} desviou {deviation_pct:.2f}% do preço real",
                'actual_price': actual_price,
                'predicted_price': predicted_price,
                'deviation_percent': deviation_pct,
                'timestamp': datetime.now()
            })
        
        return alerts
    
    def check_technical_alerts(self, df: pd.DataFrame, symbol: str) -> List[Dict[str, Any]]:
        """Check for technical analysis alerts."""
        alerts = []
        
        if df.empty or len(df) < 50:
            return alerts
        
        try:
            # Calculate RSI
            delta = df['close_price'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            current_rsi = rsi.iloc[-1]
            
            # RSI alerts
            if current_rsi >= 70:
                alerts.append({
                    'type': 'technical_overbought',
                    'symbol': symbol,
                    'severity': 'medium',
                    'message': f"{symbol.upper()} pode estar sobrecomprado (RSI: {current_rsi:.1f})",
                    'rsi': current_rsi,
                    'timestamp': datetime.now()
                })
            elif current_rsi <= 30:
                alerts.append({
                    'type': 'technical_oversold',
                    'symbol': symbol,
                    'severity': 'medium',
                    'message': f"{symbol.upper()} pode estar sobrevendido (RSI: {current_rsi:.1f})",
                    'rsi': current_rsi,
                    'timestamp': datetime.now()
                })
            
            # Moving average crossover
            if len(df) >= 50:
                ma_short = df['close_price'].rolling(window=10).mean()
                ma_long = df['close_price'].rolling(window=50).mean()
                
                # Check for golden cross (short MA crosses above long MA)
                if (ma_short.iloc[-1] > ma_long.iloc[-1] and 
                    ma_short.iloc[-2] <= ma_long.iloc[-2]):
                    alerts.append({
                        'type': 'golden_cross',
                        'symbol': symbol,
                        'severity': 'medium',
                        'message': f"Golden Cross detectado para {symbol.upper()} - sinal de alta potencial",
                        'ma_short': ma_short.iloc[-1],
                        'ma_long': ma_long.iloc[-1],
                        'timestamp': datetime.now()
                    })
                
                # Check for death cross (short MA crosses below long MA)
                elif (ma_short.iloc[-1] < ma_long.iloc[-1] and 
                      ma_short.iloc[-2] >= ma_long.iloc[-2]):
                    alerts.append({
                        'type': 'death_cross',
                        'symbol': symbol,
                        'severity': 'medium',
                        'message': f"Death Cross detectado para {symbol.upper()} - sinal de baixa potencial",
                        'ma_short': ma_short.iloc[-1],
                        'ma_long': ma_long.iloc[-1],
                        'timestamp': datetime.now()
                    })
        
        except Exception as e:
            logger.error(f"Error calculating technical alerts for {symbol}: {e}")
        
        return alerts
    
    def send_email_alert(self, alerts: List[Dict[str, Any]]) -> bool:
        """Send email alerts."""
        if not alerts or not self.email_config['email'] or not self.email_config['recipients']:
            return False
        
        try:
            # Create email content
            subject = f"Alerta de Cotações - {len(alerts)} alertas"
            
            html_content = """
            <html>
            <head>
                <style>
                    body { font-family: Arial, sans-serif; }
                    .alert { margin: 10px 0; padding: 10px; border-radius: 5px; }
                    .high { background-color: #ffebee; border-left: 4px solid #f44336; }
                    .medium { background-color: #fff3e0; border-left: 4px solid #ff9800; }
                    .low { background-color: #e8f5e8; border-left: 4px solid #4caf50; }
                    .timestamp { color: #666; font-size: 12px; }
                </style>
            </head>
            <body>
                <h2>Alertas de Cotações</h2>
                <p>Os seguintes alertas foram detectados:</p>
            """
            
            for alert in alerts:
                severity_class = alert.get('severity', 'medium')
                html_content += f"""
                <div class="alert {severity_class}">
                    <strong>{alert['message']}</strong><br>
                    <span class="timestamp">Tipo: {alert['type']} | {alert['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}</span>
                </div>
                """
            
            html_content += """
                <p><em>Este é um alerta automático do sistema de monitoramento de cotações.</em></p>
            </body>
            </html>
            """
            
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.email_config['email']
            msg['To'] = ', '.join(self.email_config['recipients'])
            
            # Add HTML content
            html_part = MIMEText(html_content, 'html')
            msg.attach(html_part)
            
            # Send email
            with smtplib.SMTP(self.email_config['smtp_server'], self.email_config['smtp_port']) as server:
                server.starttls()
                server.login(self.email_config['email'], self.email_config['password'])
                server.send_message(msg)
            
            logger.info(f"Email alert sent successfully to {len(self.email_config['recipients'])} recipients")
            return True
            
        except Exception as e:
            logger.error(f"Error sending email alert: {e}")
            return False
    
    def log_alert(self, alert: Dict[str, Any]):
        """Log alert to history."""
        self.alert_history.append(alert)
        
        # Keep only last 1000 alerts
        if len(self.alert_history) > 1000:
            self.alert_history = self.alert_history[-1000:]
    
    def get_alert_history(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Get alert history for the last N hours."""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        return [
            alert for alert in self.alert_history 
            if alert['timestamp'] >= cutoff_time
        ]
    
    def process_alerts(self, df: pd.DataFrame, symbol: str, 
                      predictions: Dict[str, float] = None) -> List[Dict[str, Any]]:
        """Process all types of alerts for a symbol."""
        all_alerts = []
        
        # Price alerts
        price_alerts = self.check_price_alerts(df, symbol)
        all_alerts.extend(price_alerts)
        
        # Technical alerts
        technical_alerts = self.check_technical_alerts(df, symbol)
        all_alerts.extend(technical_alerts)
        
        # Prediction alerts
        if predictions and not df.empty:
            current_price = df['close_price'].iloc[-1]
            for model_name, predicted_price in predictions.items():
                pred_alerts = self.check_prediction_alerts(
                    current_price, predicted_price, symbol, model_name
                )
                all_alerts.extend(pred_alerts)
        
        # Log all alerts
        for alert in all_alerts:
            self.log_alert(alert)
        
        # Send email if there are high severity alerts
        high_severity_alerts = [a for a in all_alerts if a.get('severity') == 'high']
        if high_severity_alerts:
            self.send_email_alert(high_severity_alerts)
        
        return all_alerts

# Global alert system instance
alert_system = AlertSystem()

def setup_alerts(email: str = None, password: str = None, recipients: List[str] = None, **thresholds):
    """Setup alert system with custom configuration."""
    global alert_system
    
    if email:
        alert_system.email_config['email'] = email
    if password:
        alert_system.email_config['password'] = password
    if recipients:
        alert_system.email_config['recipients'] = recipients
    
    if thresholds:
        alert_system.set_thresholds(**thresholds)
    
    return alert_system

if __name__ == "__main__":
    # Test alert system
    print("Testing alert system...")
    
    # Create test data
    dates = pd.date_range(start='2023-01-01', periods=100, freq='D')
    prices = 100 + np.cumsum(np.random.randn(100) * 2)  # More volatile for testing
    volumes = np.random.randint(1000, 10000, 100)
    
    test_df = pd.DataFrame({
        'date': dates,
        'close_price': prices,
        'volume': volumes
    })
    
    # Test alerts
    alerts = alert_system.process_alerts(test_df, 'bitcoin')
    
    print(f"Generated {len(alerts)} test alerts:")
    for alert in alerts:
        print(f"- {alert['type']}: {alert['message']}")
    
    print("Alert system test completed!")

