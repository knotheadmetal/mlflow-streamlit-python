#!/usr/bin/env python3
"""
Alert Monitoring Script
Monitors cryptocurrency prices and sends alerts for significant changes.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import time
from datetime import datetime, timedelta
import logging
from typing import List, Dict

from utils.alerts import alert_system, setup_alerts
from utils.database import fetch_historical_data, get_available_symbols, fetch_latest_predictions
from utils.data_fetcher import fetch_coingecko_data

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('alert_monitoring.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Configuration
MONITORING_SYMBOLS = [
    'bitcoin', 'ethereum', 'binancecoin', 'cardano', 'solana',
    'polkadot', 'dogecoin', 'avalanche-2', 'chainlink', 'polygon'
]

MONITORING_INTERVAL = 300  # 5 minutes
ALERT_COOLDOWN = 3600     # 1 hour cooldown between similar alerts

class AlertMonitor:
    """Monitor for cryptocurrency price alerts."""
    
    def __init__(self):
        self.last_alerts = {}  # Track last alert times to avoid spam
        self.monitoring_active = False
        
        # Setup alert system
        setup_alerts(
            price_change_percent=5.0,
            volume_change_percent=50.0,
            prediction_deviation_percent=10.0
        )
    
    def should_send_alert(self, alert: Dict, symbol: str) -> bool:
        """Check if enough time has passed since last similar alert."""
        alert_key = f"{symbol}_{alert['type']}"
        last_alert_time = self.last_alerts.get(alert_key)
        
        if last_alert_time is None:
            return True
        
        time_since_last = datetime.now() - last_alert_time
        return time_since_last.total_seconds() >= ALERT_COOLDOWN
    
    def get_latest_data(self, symbol: str, days: int = 7) -> pd.DataFrame:
        """Get latest data for a symbol."""
        try:
            # Try database first
            end_date = datetime.now().date()
            start_date = end_date - timedelta(days=days)
            
            df = fetch_historical_data(
                symbol,
                start_date=start_date.strftime('%Y-%m-%d'),
                end_date=end_date.strftime('%Y-%m-%d')
            )
            
            if df.empty or len(df) < 2:
                # Fallback to API
                logger.info(f"Fetching fresh data for {symbol} from API...")
                df = fetch_coingecko_data(symbol, days=days, use_cache=False)
            
            return df
            
        except Exception as e:
            logger.error(f"Error getting data for {symbol}: {e}")
            return pd.DataFrame()
    
    def get_latest_predictions(self, symbol: str) -> Dict[str, float]:
        """Get latest predictions for a symbol."""
        try:
            predictions = {}
            
            for model_name in ['Prophet', 'ARIMA', 'LSTM']:
                pred_df = fetch_latest_predictions(symbol, model_name, limit=1)
                if not pred_df.empty:
                    predictions[model_name] = pred_df.iloc[0]['predicted_price']
            
            return predictions
            
        except Exception as e:
            logger.error(f"Error getting predictions for {symbol}: {e}")
            return {}
    
    def monitor_symbol(self, symbol: str) -> List[Dict]:
        """Monitor a single symbol for alerts."""
        logger.info(f"Monitoring {symbol}...")
        
        # Get latest data
        df = self.get_latest_data(symbol)
        if df.empty:
            logger.warning(f"No data available for {symbol}")
            return []
        
        # Get predictions
        predictions = self.get_latest_predictions(symbol)
        
        # Process alerts
        alerts = alert_system.process_alerts(df, symbol, predictions)
        
        # Filter alerts based on cooldown
        filtered_alerts = []
        for alert in alerts:
            if self.should_send_alert(alert, symbol):
                filtered_alerts.append(alert)
                # Update last alert time
                alert_key = f"{symbol}_{alert['type']}"
                self.last_alerts[alert_key] = datetime.now()
            else:
                logger.debug(f"Skipping alert due to cooldown: {alert['type']} for {symbol}")
        
        if filtered_alerts:
            logger.info(f"Generated {len(filtered_alerts)} alerts for {symbol}")
            for alert in filtered_alerts:
                logger.info(f"  - {alert['type']}: {alert['message']}")
        
        return filtered_alerts
    
    def monitor_all_symbols(self) -> Dict[str, List[Dict]]:
        """Monitor all configured symbols."""
        all_alerts = {}
        
        for symbol in MONITORING_SYMBOLS:
            try:
                alerts = self.monitor_symbol(symbol)
                if alerts:
                    all_alerts[symbol] = alerts
                
                # Small delay between symbols to avoid rate limiting
                time.sleep(1)
                
            except Exception as e:
                logger.error(f"Error monitoring {symbol}: {e}")
                continue
        
        return all_alerts
    
    def generate_alert_summary(self, all_alerts: Dict[str, List[Dict]]) -> str:
        """Generate a summary of all alerts."""
        if not all_alerts:
            return "Nenhum alerta detectado."
        
        summary = f"Resumo de Alertas - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        summary += "=" * 50 + "\n\n"
        
        total_alerts = sum(len(alerts) for alerts in all_alerts.values())
        summary += f"Total de alertas: {total_alerts}\n"
        summary += f"Símbolos com alertas: {len(all_alerts)}\n\n"
        
        for symbol, alerts in all_alerts.items():
            summary += f"{symbol.upper()}:\n"
            for alert in alerts:
                severity_icon = "🔴" if alert['severity'] == 'high' else "🟡" if alert['severity'] == 'medium' else "🟢"
                summary += f"  {severity_icon} {alert['message']}\n"
            summary += "\n"
        
        return summary
    
    def run_monitoring_cycle(self):
        """Run one complete monitoring cycle."""
        logger.info("Starting monitoring cycle...")
        start_time = datetime.now()
        
        # Monitor all symbols
        all_alerts = self.monitor_all_symbols()
        
        # Generate summary
        summary = self.generate_alert_summary(all_alerts)
        logger.info(f"\n{summary}")
        
        # Log cycle completion
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        logger.info(f"Monitoring cycle completed in {duration:.2f} seconds")
        
        return all_alerts
    
    def start_continuous_monitoring(self):
        """Start continuous monitoring loop."""
        logger.info(f"Starting continuous monitoring (interval: {MONITORING_INTERVAL}s)...")
        self.monitoring_active = True
        
        try:
            while self.monitoring_active:
                self.run_monitoring_cycle()
                
                logger.info(f"Waiting {MONITORING_INTERVAL} seconds until next cycle...")
                time.sleep(MONITORING_INTERVAL)
                
        except KeyboardInterrupt:
            logger.info("Monitoring stopped by user")
        except Exception as e:
            logger.error(f"Error in monitoring loop: {e}")
        finally:
            self.monitoring_active = False
            logger.info("Monitoring stopped")
    
    def stop_monitoring(self):
        """Stop continuous monitoring."""
        self.monitoring_active = False

def main():
    """Main function to run alert monitoring."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Cryptocurrency Alert Monitoring")
    parser.add_argument('--mode', choices=['once', 'continuous'], default='once',
                       help='Run monitoring once or continuously')
    parser.add_argument('--symbols', nargs='+', default=MONITORING_SYMBOLS,
                       help='Symbols to monitor')
    parser.add_argument('--interval', type=int, default=MONITORING_INTERVAL,
                       help='Monitoring interval in seconds (for continuous mode)')
    
    args = parser.parse_args()
    
    # Update configuration
    global MONITORING_SYMBOLS, MONITORING_INTERVAL
    MONITORING_SYMBOLS = args.symbols
    MONITORING_INTERVAL = args.interval
    
    # Create monitor
    monitor = AlertMonitor()
    
    logger.info(f"Alert monitoring starting...")
    logger.info(f"Mode: {args.mode}")
    logger.info(f"Symbols: {', '.join(MONITORING_SYMBOLS)}")
    logger.info(f"Interval: {MONITORING_INTERVAL}s")
    
    if args.mode == 'once':
        # Run once
        alerts = monitor.run_monitoring_cycle()
        
        if alerts:
            print(f"\n🚨 {sum(len(a) for a in alerts.values())} alertas detectados!")
        else:
            print("\n✅ Nenhum alerta detectado.")
    
    else:
        # Run continuously
        try:
            monitor.start_continuous_monitoring()
        except KeyboardInterrupt:
            print("\n⏹️ Monitoramento interrompido pelo usuário")

if __name__ == "__main__":
    main()

