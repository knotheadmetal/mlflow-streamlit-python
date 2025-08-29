import mlflow
import mlflow.keras
import mlflow.sklearn
import mlflow.pyfunc
import os
import logging
from datetime import datetime
from typing import Dict, Any, Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MLflowManager:
    """Manager class for MLflow operations."""
    
    def __init__(self, tracking_uri: str = "sqlite:///mlflow.db", experiment_name: str = "Cryptocurrency_Price_Prediction"):
        self.tracking_uri = tracking_uri
        self.experiment_name = experiment_name
        self.experiment_id = None
        self.setup_mlflow()
    
    def setup_mlflow(self):
        """Setup MLflow tracking and experiment."""
        try:
            # Set tracking URI
            mlflow.set_tracking_uri(self.tracking_uri)
            logger.info(f"MLflow tracking URI set to: {self.tracking_uri}")
            
            # Create or get experiment
            try:
                self.experiment_id = mlflow.create_experiment(self.experiment_name)
                logger.info(f"Created new experiment: {self.experiment_name}")
            except mlflow.exceptions.MlflowException:
                experiment = mlflow.get_experiment_by_name(self.experiment_name)
                self.experiment_id = experiment.experiment_id
                logger.info(f"Using existing experiment: {self.experiment_name}")
            
            # Set active experiment
            mlflow.set_experiment(self.experiment_name)
            
        except Exception as e:
            logger.error(f"Error setting up MLflow: {e}")
            raise
    
    def start_run(self, run_name: str, tags: Dict[str, str] = None) -> mlflow.ActiveRun:
        """Start a new MLflow run."""
        tags = tags or {}
        tags.update({
            "timestamp": datetime.now().isoformat(),
            "version": "1.0"
        })
        
        return mlflow.start_run(run_name=run_name, tags=tags)
    
    def log_model_metrics(self, metrics: Dict[str, float], step: Optional[int] = None):
        """Log model performance metrics."""
        for metric_name, metric_value in metrics.items():
            if metric_value is not None and not pd.isna(metric_value):
                mlflow.log_metric(metric_name, metric_value, step=step)
    
    def log_model_params(self, params: Dict[str, Any]):
        """Log model parameters."""
        for param_name, param_value in params.items():
            mlflow.log_param(param_name, str(param_value))
    
    def log_model_artifact(self, model, artifact_path: str, model_type: str = "sklearn"):
        """Log model as artifact."""
        try:
            if model_type == "keras":
                mlflow.keras.log_model(model, artifact_path)
            elif model_type == "sklearn":
                mlflow.sklearn.log_model(model, artifact_path)
            else:
                mlflow.log_artifact(artifact_path)
            
            logger.info(f"Model logged as artifact: {artifact_path}")
            
        except Exception as e:
            logger.error(f"Error logging model artifact: {e}")
    
    def log_dataset_info(self, dataset_info: Dict[str, Any]):
        """Log dataset information."""
        for key, value in dataset_info.items():
            mlflow.log_param(f"dataset_{key}", str(value))
    
    def get_best_model(self, metric_name: str = "mae", ascending: bool = True) -> Optional[Dict]:
        """Get the best model based on a specific metric."""
        try:
            experiment = mlflow.get_experiment_by_name(self.experiment_name)
            runs = mlflow.search_runs(
                experiment_ids=[experiment.experiment_id],
                order_by=[f"metrics.{metric_name} {'ASC' if ascending else 'DESC'}"]
            )
            
            if not runs.empty:
                best_run = runs.iloc[0]
                return {
                    'run_id': best_run['run_id'],
                    'metrics': {col.replace('metrics.', ''): best_run[col] 
                              for col in best_run.index if col.startswith('metrics.')},
                    'params': {col.replace('params.', ''): best_run[col] 
                             for col in best_run.index if col.startswith('params.')},
                    'tags': {col.replace('tags.', ''): best_run[col] 
                           for col in best_run.index if col.startswith('tags.')}
                }
            else:
                logger.warning("No runs found in experiment")
                return None
                
        except Exception as e:
            logger.error(f"Error getting best model: {e}")
            return None
    
    def compare_models(self, metric_names: list = None) -> pd.DataFrame:
        """Compare all models in the experiment."""
        if metric_names is None:
            metric_names = ['mae', 'rmse', 'mape', 'directional_accuracy']
        
        try:
            experiment = mlflow.get_experiment_by_name(self.experiment_name)
            runs = mlflow.search_runs(experiment_ids=[experiment.experiment_id])
            
            if runs.empty:
                logger.warning("No runs found for comparison")
                return pd.DataFrame()
            
            # Extract relevant columns
            comparison_data = []
            
            for _, run in runs.iterrows():
                run_data = {
                    'run_id': run['run_id'],
                    'run_name': run.get('tags.mlflow.runName', 'Unknown'),
                    'model_type': run.get('params.model_type', 'Unknown'),
                    'symbol': run.get('params.symbol', 'Unknown'),
                    'start_time': run['start_time'],
                    'status': run['status']
                }
                
                # Add metrics
                for metric in metric_names:
                    metric_col = f'metrics.{metric}'
                    run_data[metric] = run.get(metric_col, None)
                
                comparison_data.append(run_data)
            
            comparison_df = pd.DataFrame(comparison_data)
            logger.info(f"Compared {len(comparison_df)} model runs")
            
            return comparison_df
            
        except Exception as e:
            logger.error(f"Error comparing models: {e}")
            return pd.DataFrame()
    
    def cleanup_old_runs(self, keep_last_n: int = 50):
        """Clean up old MLflow runs, keeping only the most recent ones."""
        try:
            experiment = mlflow.get_experiment_by_name(self.experiment_name)
            runs = mlflow.search_runs(
                experiment_ids=[experiment.experiment_id],
                order_by=["start_time DESC"]
            )
            
            if len(runs) > keep_last_n:
                runs_to_delete = runs.iloc[keep_last_n:]
                
                for _, run in runs_to_delete.iterrows():
                    mlflow.delete_run(run['run_id'])
                
                logger.info(f"Deleted {len(runs_to_delete)} old runs")
            else:
                logger.info(f"No cleanup needed. Total runs: {len(runs)}")
                
        except Exception as e:
            logger.error(f"Error cleaning up old runs: {e}")

# Global MLflow manager instance
mlflow_manager = MLflowManager()

# Convenience functions
def setup_mlflow(tracking_uri: str = None, experiment_name: str = None):
    """Setup MLflow with custom parameters."""
    global mlflow_manager
    
    if tracking_uri or experiment_name:
        mlflow_manager = MLflowManager(
            tracking_uri=tracking_uri or "sqlite:///mlflow.db",
            experiment_name=experiment_name or "Cryptocurrency_Price_Prediction"
        )
    
    return mlflow_manager

def log_training_run(model_name: str, symbol: str, metrics: Dict[str, float], 
                    params: Dict[str, Any], model_artifact_path: str = None):
    """Log a complete training run."""
    run_name = f"{model_name}_{symbol}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    with mlflow_manager.start_run(run_name=run_name) as run:
        # Log parameters
        mlflow_manager.log_model_params({
            'model_type': model_name,
            'symbol': symbol,
            **params
        })
        
        # Log metrics
        mlflow_manager.log_model_metrics(metrics)
        
        # Log model artifact if provided
        if model_artifact_path and os.path.exists(model_artifact_path):
            mlflow.log_artifact(model_artifact_path)
        
        logger.info(f"Logged training run: {run_name}")
        return run.info.run_id

if __name__ == "__main__":
    # Test MLflow setup
    print("Testing MLflow configuration...")
    
    try:
        manager = setup_mlflow()
        print("✅ MLflow setup successful")
        
        # Test logging
        with manager.start_run("test_run") as run:
            mlflow.log_param("test_param", "test_value")
            mlflow.log_metric("test_metric", 0.95)
            print("✅ Test logging successful")
        
        # Test comparison
        comparison = manager.compare_models()
        print(f"✅ Found {len(comparison)} runs in experiment")
        
        print("MLflow configuration test completed successfully!")
        
    except Exception as e:
        print(f"❌ MLflow configuration test failed: {e}")

