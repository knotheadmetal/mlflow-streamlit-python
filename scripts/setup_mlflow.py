#!/usr/bin/env python3
"""
MLflow Setup Script
Initializes MLflow tracking server and creates necessary experiments.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import mlflow
import mlflow.tracking
from utils.mlflow_config import setup_mlflow
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def initialize_mlflow():
    """Initialize MLflow tracking and experiments."""
    logger.info("Initializing MLflow...")
    
    try:
        # Setup MLflow manager
        manager = setup_mlflow(
            tracking_uri="sqlite:///mlflow.db",
            experiment_name="Cryptocurrency_Price_Prediction"
        )
        
        logger.info("✅ MLflow tracking server initialized")
        logger.info(f"✅ Experiment created: {manager.experiment_name}")
        logger.info(f"✅ Tracking URI: {manager.tracking_uri}")
        
        # Create additional experiments if needed
        additional_experiments = [
            "Model_Comparison",
            "Hyperparameter_Tuning",
            "Production_Models"
        ]
        
        for exp_name in additional_experiments:
            try:
                mlflow.create_experiment(exp_name)
                logger.info(f"✅ Created experiment: {exp_name}")
            except mlflow.exceptions.MlflowException:
                logger.info(f"ℹ️ Experiment already exists: {exp_name}")
        
        # Test logging functionality
        logger.info("Testing MLflow logging...")
        
        with manager.start_run("setup_test") as run:
            mlflow.log_param("setup_test", True)
            mlflow.log_metric("setup_success", 1.0)
            logger.info(f"✅ Test run created: {run.info.run_id}")
        
        logger.info("MLflow setup completed successfully!")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Error setting up MLflow: {e}")
        return False

def create_mlflow_config():
    """Create MLflow configuration file."""
    config_content = """# MLflow Configuration
# This file contains configuration for MLflow tracking

# Tracking URI - where MLflow stores experiment data
MLFLOW_TRACKING_URI=sqlite:///mlflow.db

# Default experiment name
MLFLOW_DEFAULT_EXPERIMENT=Cryptocurrency_Price_Prediction

# Server configuration (for remote MLflow server)
# MLFLOW_TRACKING_SERVER_HOST=localhost
# MLFLOW_TRACKING_SERVER_PORT=5000

# Authentication (if using remote server with auth)
# MLFLOW_TRACKING_USERNAME=your_username
# MLFLOW_TRACKING_PASSWORD=your_password

# Artifact store (for storing model artifacts)
# MLFLOW_DEFAULT_ARTIFACT_ROOT=./mlruns

# Backend store (for storing experiment metadata)
# MLFLOW_BACKEND_STORE_URI=sqlite:///mlflow.db
"""
    
    config_path = "mlflow.conf"
    
    try:
        with open(config_path, 'w') as f:
            f.write(config_content)
        
        logger.info(f"✅ MLflow configuration file created: {config_path}")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error creating MLflow config: {e}")
        return False

def start_mlflow_server():
    """Instructions for starting MLflow server."""
    logger.info("""
🚀 MLflow Server Setup Instructions:

1. To start the MLflow UI server, run:
   mlflow ui --backend-store-uri sqlite:///mlflow.db --host 0.0.0.0 --port 5000

2. Access the MLflow UI at:
   http://localhost:5000

3. For production deployment, consider:
   - Using a remote database (PostgreSQL, MySQL)
   - Setting up artifact storage (S3, Azure Blob, GCS)
   - Configuring authentication and authorization

4. Environment variables you can set:
   export MLFLOW_TRACKING_URI=sqlite:///mlflow.db
   export MLFLOW_DEFAULT_EXPERIMENT=Cryptocurrency_Price_Prediction

5. To run MLflow server in background:
   nohup mlflow ui --backend-store-uri sqlite:///mlflow.db --host 0.0.0.0 --port 5000 > mlflow.log 2>&1 &
""")

def verify_mlflow_setup():
    """Verify MLflow setup is working correctly."""
    logger.info("Verifying MLflow setup...")
    
    try:
        # Check if tracking URI is accessible
        client = mlflow.tracking.MlflowClient()
        experiments = client.list_experiments()
        
        logger.info(f"✅ Found {len(experiments)} experiments:")
        for exp in experiments:
            logger.info(f"   - {exp.name} (ID: {exp.experiment_id})")
        
        # Check if we can create and log to a run
        with mlflow.start_run(experiment_id=experiments[0].experiment_id) as run:
            mlflow.log_param("verification_test", True)
            mlflow.log_metric("verification_metric", 1.0)
            logger.info(f"✅ Verification run created: {run.info.run_id}")
        
        logger.info("✅ MLflow setup verification completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"❌ MLflow setup verification failed: {e}")
        return False

def main():
    """Main function to setup MLflow."""
    logger.info("Starting MLflow setup process...")
    
    # Initialize MLflow
    if not initialize_mlflow():
        logger.error("Failed to initialize MLflow")
        sys.exit(1)
    
    # Create configuration file
    create_mlflow_config()
    
    # Verify setup
    if not verify_mlflow_setup():
        logger.error("MLflow setup verification failed")
        sys.exit(1)
    
    # Show server instructions
    start_mlflow_server()
    
    logger.info("🎉 MLflow setup completed successfully!")
    logger.info("You can now run model training scripts and view results in MLflow UI")

if __name__ == "__main__":
    main()

