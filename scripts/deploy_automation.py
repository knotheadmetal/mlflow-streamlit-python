#!/usr/bin/env python3
"""
Deploy Automation Script
Automates deployment process for different platforms.
"""

import os
import sys
import subprocess
import json
import logging
from typing import Dict, List, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DeployManager:
    """Manager for automated deployment processes."""
    
    def __init__(self, project_dir: str = "."):
        self.project_dir = os.path.abspath(project_dir)
        self.required_files = [
            "app.py",
            "requirements.txt",
            ".env.example"
        ]
    
    def validate_project(self) -> bool:
        """Validate project structure before deployment."""
        logger.info("Validating project structure...")
        
        missing_files = []
        for file in self.required_files:
            file_path = os.path.join(self.project_dir, file)
            if not os.path.exists(file_path):
                missing_files.append(file)
        
        if missing_files:
            logger.error(f"Missing required files: {missing_files}")
            return False
        
        logger.info("✅ Project structure validation passed")
        return True
    
    def create_procfile(self):
        """Create Procfile for Heroku deployment."""
        procfile_content = "web: streamlit run app.py --server.port=$PORT --server.address=0.0.0.0\n"
        
        procfile_path = os.path.join(self.project_dir, "Procfile")
        with open(procfile_path, 'w') as f:
            f.write(procfile_content)
        
        logger.info("✅ Procfile created")
    
    def create_runtime_txt(self):
        """Create runtime.txt for Heroku deployment."""
        runtime_content = "python-3.11.0\n"
        
        runtime_path = os.path.join(self.project_dir, "runtime.txt")
        with open(runtime_path, 'w') as f:
            f.write(runtime_content)
        
        logger.info("✅ runtime.txt created")
    
    def create_dockerfile(self):
        """Create Dockerfile for containerized deployment."""
        dockerfile_content = """FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    gcc \\
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p data/raw data/processed logs

# Expose port
EXPOSE 8501

# Health check
HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health

# Run the application
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
"""
        
        dockerfile_path = os.path.join(self.project_dir, "Dockerfile")
        with open(dockerfile_path, 'w') as f:
            f.write(dockerfile_content)
        
        logger.info("✅ Dockerfile created")
    
    def create_docker_compose(self):
        """Create docker-compose.yml for local development."""
        compose_content = """version: '3.8'

services:
  app:
    build: .
    ports:
      - "8501:8501"
    environment:
      - SUPABASE_URL=${SUPABASE_URL}
      - SUPABASE_KEY=${SUPABASE_KEY}
      - COINGECKO_API_KEY=${COINGECKO_API_KEY}
      - EXCHANGERATE_API_KEY=${EXCHANGERATE_API_KEY}
      - MLFLOW_TRACKING_URI=sqlite:///mlflow.db
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
      - ./mlflow.db:/app/mlflow.db
    restart: unless-stopped
    
  mlflow:
    build: .
    ports:
      - "5000:5000"
    command: mlflow ui --host 0.0.0.0 --port 5000 --backend-store-uri sqlite:///mlflow.db
    volumes:
      - ./mlflow.db:/app/mlflow.db
    restart: unless-stopped
"""
        
        compose_path = os.path.join(self.project_dir, "docker-compose.yml")
        with open(compose_path, 'w') as f:
            f.write(compose_content)
        
        logger.info("✅ docker-compose.yml created")
    
    def create_github_actions(self):
        """Create GitHub Actions workflow."""
        os.makedirs(os.path.join(self.project_dir, ".github", "workflows"), exist_ok=True)
        
        workflow_content = """name: CI/CD Pipeline

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install pytest pytest-cov
    
    - name: Run tests
      run: |
        pytest tests/ --cov=utils --cov-report=xml
    
    - name: Upload coverage to Codecov
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml

  deploy:
    needs: test
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Deploy to Heroku
      uses: akhileshns/heroku-deploy@v3.12.12
      with:
        heroku_api_key: ${{secrets.HEROKU_API_KEY}}
        heroku_app_name: "seu-app-cotacoes"
        heroku_email: "seu-email@exemplo.com"
"""
        
        workflow_path = os.path.join(self.project_dir, ".github", "workflows", "ci-cd.yml")
        with open(workflow_path, 'w') as f:
            f.write(workflow_content)
        
        logger.info("✅ GitHub Actions workflow created")
    
    def create_vercel_config(self):
        """Create Vercel configuration."""
        vercel_config = {
            "builds": [
                {
                    "src": "app.py",
                    "use": "@vercel/python"
                }
            ],
            "routes": [
                {
                    "src": "/(.*)",
                    "dest": "app.py"
                }
            ]
        }
        
        vercel_path = os.path.join(self.project_dir, "vercel.json")
        with open(vercel_path, 'w') as f:
            json.dump(vercel_config, f, indent=2)
        
        logger.info("✅ vercel.json created")
    
    def create_railway_config(self):
        """Create Railway configuration."""
        railway_config = {
            "build": {
                "builder": "NIXPACKS"
            },
            "deploy": {
                "startCommand": "streamlit run app.py --server.port=$PORT --server.address=0.0.0.0",
                "healthcheckPath": "/_stcore/health"
            }
        }
        
        railway_path = os.path.join(self.project_dir, "railway.json")
        with open(railway_path, 'w') as f:
            json.dump(railway_config, f, indent=2)
        
        logger.info("✅ railway.json created")
    
    def run_tests(self) -> bool:
        """Run project tests before deployment."""
        logger.info("Running tests...")
        
        try:
            result = subprocess.run(
                ["python", "-m", "pytest", "tests/", "-v"],
                cwd=self.project_dir,
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                logger.info("✅ All tests passed")
                return True
            else:
                logger.error(f"❌ Tests failed:\n{result.stdout}\n{result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error running tests: {e}")
            return False
    
    def check_dependencies(self) -> bool:
        """Check if all dependencies are properly installed."""
        logger.info("Checking dependencies...")
        
        try:
            result = subprocess.run(
                ["pip", "check"],
                cwd=self.project_dir,
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                logger.info("✅ All dependencies are compatible")
                return True
            else:
                logger.warning(f"⚠️ Dependency issues found:\n{result.stdout}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error checking dependencies: {e}")
            return False
    
    def prepare_for_deployment(self, platform: str = "heroku"):
        """Prepare project for deployment on specified platform."""
        logger.info(f"Preparing project for {platform} deployment...")
        
        # Validate project
        if not self.validate_project():
            return False
        
        # Check dependencies
        self.check_dependencies()
        
        # Create platform-specific files
        if platform.lower() == "heroku":
            self.create_procfile()
            self.create_runtime_txt()
        
        elif platform.lower() == "docker":
            self.create_dockerfile()
            self.create_docker_compose()
        
        elif platform.lower() == "vercel":
            self.create_vercel_config()
        
        elif platform.lower() == "railway":
            self.create_railway_config()
        
        elif platform.lower() == "github":
            self.create_github_actions()
        
        # Create all configs for comprehensive setup
        elif platform.lower() == "all":
            self.create_procfile()
            self.create_runtime_txt()
            self.create_dockerfile()
            self.create_docker_compose()
            self.create_vercel_config()
            self.create_railway_config()
            self.create_github_actions()
        
        logger.info(f"✅ Project prepared for {platform} deployment")
        return True
    
    def generate_deployment_guide(self, platform: str) -> str:
        """Generate deployment guide for specified platform."""
        guides = {
            "heroku": """
🚀 Deploy no Heroku:

1. Instale o Heroku CLI
2. Faça login: heroku login
3. Crie o app: heroku create seu-app-cotacoes
4. Configure variáveis:
   heroku config:set SUPABASE_URL=sua_url
   heroku config:set SUPABASE_KEY=sua_chave
5. Deploy: git push heroku main
6. Acesse: https://seu-app-cotacoes.herokuapp.com
""",
            "railway": """
🚀 Deploy no Railway:

1. Conecte seu repositório no Railway
2. Configure as variáveis de ambiente
3. Deploy automático a cada push
4. Acesse a URL fornecida pelo Railway
""",
            "docker": """
🚀 Deploy com Docker:

1. Build: docker-compose build
2. Run: docker-compose up -d
3. Acesse: http://localhost:8501
4. MLflow: http://localhost:5000
""",
            "vercel": """
🚀 Deploy no Vercel:

1. Instale Vercel CLI: npm i -g vercel
2. Login: vercel login
3. Deploy: vercel --prod
4. Configure variáveis no dashboard
"""
        }
        
        return guides.get(platform.lower(), "Plataforma não suportada")

def main():
    """Main function for deployment automation."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Deployment Automation")
    parser.add_argument('--platform', choices=['heroku', 'railway', 'docker', 'vercel', 'github', 'all'], 
                       default='heroku', help='Target deployment platform')
    parser.add_argument('--project-dir', default='.', help='Project directory path')
    parser.add_argument('--run-tests', action='store_true', help='Run tests before deployment')
    parser.add_argument('--guide', action='store_true', help='Show deployment guide')
    
    args = parser.parse_args()
    
    # Create deploy manager
    deploy_manager = DeployManager(args.project_dir)
    
    # Run tests if requested
    if args.run_tests:
        if not deploy_manager.run_tests():
            logger.error("Tests failed. Aborting deployment preparation.")
            sys.exit(1)
    
    # Prepare for deployment
    success = deploy_manager.prepare_for_deployment(args.platform)
    
    if success:
        logger.info(f"🎉 Project successfully prepared for {args.platform} deployment!")
        
        if args.guide:
            guide = deploy_manager.generate_deployment_guide(args.platform)
            print(guide)
    else:
        logger.error("❌ Deployment preparation failed")
        sys.exit(1)

if __name__ == "__main__":
    main()

