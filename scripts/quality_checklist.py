#!/usr/bin/env python3
"""
Quality Checklist Script
Comprehensive quality assurance checks for the cryptocurrency prediction project.
"""

import os
import sys
import subprocess
import importlib
import ast
import logging
from typing import Dict, List, Tuple, Any
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class QualityChecker:
    """Comprehensive quality checker for the project."""
    
    def __init__(self, project_dir: str = "."):
        self.project_dir = Path(project_dir).resolve()
        self.results = {}
        self.score = 0
        self.max_score = 0
    
    def run_all_checks(self) -> Dict[str, Any]:
        """Run all quality checks."""
        logger.info("Starting comprehensive quality checks...")
        
        checks = [
            ("Project Structure", self.check_project_structure),
            ("Code Quality", self.check_code_quality),
            ("Dependencies", self.check_dependencies),
            ("Documentation", self.check_documentation),
            ("Configuration", self.check_configuration),
            ("Tests", self.check_tests),
            ("Security", self.check_security),
            ("Performance", self.check_performance),
            ("Deployment", self.check_deployment_readiness)
        ]
        
        for check_name, check_function in checks:
            logger.info(f"Running {check_name} checks...")
            try:
                result = check_function()
                self.results[check_name] = result
                logger.info(f"✅ {check_name} checks completed")
            except Exception as e:
                logger.error(f"❌ {check_name} checks failed: {e}")
                self.results[check_name] = {
                    'passed': False,
                    'score': 0,
                    'max_score': 10,
                    'issues': [f"Check failed: {e}"],
                    'recommendations': ["Fix the underlying issue and re-run checks"]
                }
        
        # Calculate overall score
        total_score = sum(r.get('score', 0) for r in self.results.values())
        total_max_score = sum(r.get('max_score', 0) for r in self.results.values())
        
        overall_result = {
            'overall_score': total_score,
            'max_score': total_max_score,
            'percentage': (total_score / total_max_score * 100) if total_max_score > 0 else 0,
            'results': self.results
        }
        
        return overall_result
    
    def check_project_structure(self) -> Dict[str, Any]:
        """Check project structure and organization."""
        issues = []
        recommendations = []
        score = 0
        max_score = 10
        
        # Required files and directories
        required_items = {
            'files': [
                'app.py',
                'requirements.txt',
                'README.md',
                '.env.example',
                '.gitignore'
            ],
            'directories': [
                'utils',
                'scripts',
                'tests',
                'notebooks',
                'data'
            ]
        }
        
        # Check required files
        for file in required_items['files']:
            file_path = self.project_dir / file
            if file_path.exists():
                score += 1
            else:
                issues.append(f"Missing required file: {file}")
                recommendations.append(f"Create {file}")
        
        # Check required directories
        for directory in required_items['directories']:
            dir_path = self.project_dir / directory
            if dir_path.exists() and dir_path.is_dir():
                score += 1
            else:
                issues.append(f"Missing required directory: {directory}")
                recommendations.append(f"Create directory {directory}")
        
        # Check utils module structure
        utils_dir = self.project_dir / 'utils'
        if utils_dir.exists():
            required_utils = [
                'data_fetcher.py',
                'database.py',
                'models.py',
                'visualization.py',
                'mlflow_config.py',
                'alerts.py'
            ]
            
            for util_file in required_utils:
                if (utils_dir / util_file).exists():
                    score += 0.5
                else:
                    issues.append(f"Missing utils module: {util_file}")
        
        return {
            'passed': len(issues) == 0,
            'score': min(score, max_score),
            'max_score': max_score,
            'issues': issues,
            'recommendations': recommendations
        }
    
    def check_code_quality(self) -> Dict[str, Any]:
        """Check code quality using various metrics."""
        issues = []
        recommendations = []
        score = 0
        max_score = 10
        
        # Check Python files for basic quality metrics
        python_files = list(self.project_dir.rglob('*.py'))
        
        if not python_files:
            issues.append("No Python files found")
            return {
                'passed': False,
                'score': 0,
                'max_score': max_score,
                'issues': issues,
                'recommendations': ["Add Python files to the project"]
            }
        
        # Check for docstrings
        files_with_docstrings = 0
        files_with_type_hints = 0
        files_with_imports = 0
        
        for py_file in python_files:
            if py_file.name.startswith('__'):
                continue
                
            try:
                with open(py_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                # Parse AST
                tree = ast.parse(content)
                
                # Check for module docstring
                if (tree.body and isinstance(tree.body[0], ast.Expr) and 
                    isinstance(tree.body[0].value, ast.Constant) and 
                    isinstance(tree.body[0].value.value, str)):
                    files_with_docstrings += 1
                
                # Check for type hints
                for node in ast.walk(tree):
                    if isinstance(node, ast.FunctionDef) and node.returns:
                        files_with_type_hints += 1
                        break
                
                # Check for proper imports
                has_imports = any(isinstance(node, (ast.Import, ast.ImportFrom)) for node in tree.body)
                if has_imports:
                    files_with_imports += 1
                    
            except Exception as e:
                issues.append(f"Could not parse {py_file}: {e}")
        
        # Calculate scores
        total_files = len([f for f in python_files if not f.name.startswith('__')])
        
        if total_files > 0:
            docstring_ratio = files_with_docstrings / total_files
            type_hint_ratio = files_with_type_hints / total_files
            import_ratio = files_with_imports / total_files
            
            score += docstring_ratio * 3  # 3 points for docstrings
            score += type_hint_ratio * 3  # 3 points for type hints
            score += import_ratio * 2     # 2 points for proper imports
            score += 2                    # 2 points for having Python files
        
        # Add recommendations based on scores
        if files_with_docstrings < total_files * 0.8:
            recommendations.append("Add docstrings to more functions and modules")
        
        if files_with_type_hints < total_files * 0.5:
            recommendations.append("Add type hints to function signatures")
        
        # Try to run flake8 if available
        try:
            result = subprocess.run(
                ['flake8', '--count', '--statistics', str(self.project_dir)],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                score += 2  # Bonus for clean flake8
            else:
                issues.append("Code style issues found by flake8")
                recommendations.append("Run 'flake8 .' and fix style issues")
                
        except (subprocess.TimeoutExpired, FileNotFoundError):
            recommendations.append("Install flake8 for code style checking")
        
        return {
            'passed': score >= max_score * 0.7,
            'score': min(score, max_score),
            'max_score': max_score,
            'issues': issues,
            'recommendations': recommendations,
            'details': {
                'total_files': total_files,
                'files_with_docstrings': files_with_docstrings,
                'files_with_type_hints': files_with_type_hints
            }
        }
    
    def check_dependencies(self) -> Dict[str, Any]:
        """Check dependency management."""
        issues = []
        recommendations = []
        score = 0
        max_score = 10
        
        # Check requirements.txt
        req_file = self.project_dir / 'requirements.txt'
        if req_file.exists():
            score += 3
            
            try:
                with open(req_file, 'r') as f:
                    requirements = f.read().strip().split('\n')
                
                # Check for version pinning
                pinned_deps = [req for req in requirements if '==' in req or '>=' in req or '<=' in req]
                if len(pinned_deps) >= len(requirements) * 0.8:
                    score += 2
                else:
                    issues.append("Many dependencies are not version-pinned")
                    recommendations.append("Pin dependency versions in requirements.txt")
                
                # Check for essential dependencies
                essential_deps = ['streamlit', 'pandas', 'numpy', 'plotly', 'supabase']
                found_deps = [dep for dep in essential_deps if any(dep in req.lower() for req in requirements)]
                
                score += len(found_deps)  # 1 point per essential dependency
                
                if len(found_deps) < len(essential_deps):
                    missing = set(essential_deps) - set(found_deps)
                    issues.append(f"Missing essential dependencies: {missing}")
                    recommendations.append("Add missing essential dependencies")
                
            except Exception as e:
                issues.append(f"Could not parse requirements.txt: {e}")
        else:
            issues.append("Missing requirements.txt file")
            recommendations.append("Create requirements.txt with project dependencies")
        
        # Check for virtual environment indicators
        venv_indicators = ['.venv', 'venv', 'env', 'Pipfile', 'pyproject.toml']
        has_venv_indicator = any((self.project_dir / indicator).exists() for indicator in venv_indicators)
        
        if has_venv_indicator:
            score += 2
        else:
            recommendations.append("Use virtual environment for dependency isolation")
        
        return {
            'passed': score >= max_score * 0.7,
            'score': min(score, max_score),
            'max_score': max_score,
            'issues': issues,
            'recommendations': recommendations
        }
    
    def check_documentation(self) -> Dict[str, Any]:
        """Check documentation quality."""
        issues = []
        recommendations = []
        score = 0
        max_score = 10
        
        # Check README.md
        readme_file = self.project_dir / 'README.md'
        if readme_file.exists():
            score += 3
            
            try:
                with open(readme_file, 'r', encoding='utf-8') as f:
                    readme_content = f.read()
                
                # Check for essential sections
                essential_sections = [
                    'installation', 'usage', 'configuration', 'deploy',
                    'requirements', 'setup', 'getting started'
                ]
                
                found_sections = sum(1 for section in essential_sections 
                                   if section.lower() in readme_content.lower())
                
                score += min(found_sections, 4)  # Up to 4 points for sections
                
                # Check for code examples
                if '```' in readme_content:
                    score += 1
                else:
                    recommendations.append("Add code examples to README")
                
                # Check length (should be comprehensive)
                if len(readme_content) > 5000:
                    score += 1
                else:
                    recommendations.append("Expand README with more detailed documentation")
                
            except Exception as e:
                issues.append(f"Could not read README.md: {e}")
        else:
            issues.append("Missing README.md file")
            recommendations.append("Create comprehensive README.md")
        
        # Check for additional documentation
        doc_files = list(self.project_dir.rglob('*.md'))
        if len(doc_files) > 1:
            score += 1
        
        return {
            'passed': score >= max_score * 0.6,
            'score': min(score, max_score),
            'max_score': max_score,
            'issues': issues,
            'recommendations': recommendations
        }
    
    def check_configuration(self) -> Dict[str, Any]:
        """Check configuration management."""
        issues = []
        recommendations = []
        score = 0
        max_score = 10
        
        # Check .env.example
        env_example = self.project_dir / '.env.example'
        if env_example.exists():
            score += 3
            
            try:
                with open(env_example, 'r') as f:
                    env_content = f.read()
                
                # Check for essential environment variables
                essential_vars = [
                    'SUPABASE_URL', 'SUPABASE_KEY', 'MLFLOW_TRACKING_URI',
                    'COINGECKO_API_KEY', 'EXCHANGERATE_API_KEY'
                ]
                
                found_vars = sum(1 for var in essential_vars if var in env_content)
                score += min(found_vars, 5)  # Up to 5 points for env vars
                
                if found_vars < len(essential_vars):
                    missing = [var for var in essential_vars if var not in env_content]
                    issues.append(f"Missing environment variables: {missing}")
                    recommendations.append("Add missing environment variables to .env.example")
                
            except Exception as e:
                issues.append(f"Could not read .env.example: {e}")
        else:
            issues.append("Missing .env.example file")
            recommendations.append("Create .env.example with required environment variables")
        
        # Check .gitignore
        gitignore = self.project_dir / '.gitignore'
        if gitignore.exists():
            score += 2
            
            try:
                with open(gitignore, 'r') as f:
                    gitignore_content = f.read()
                
                # Check for essential ignores
                essential_ignores = ['.env', '__pycache__', '*.pyc', '.DS_Store', 'venv', '.venv']
                found_ignores = sum(1 for ignore in essential_ignores if ignore in gitignore_content)
                
                if found_ignores < len(essential_ignores) * 0.8:
                    recommendations.append("Add more comprehensive .gitignore patterns")
                
            except Exception as e:
                issues.append(f"Could not read .gitignore: {e}")
        else:
            issues.append("Missing .gitignore file")
            recommendations.append("Create .gitignore file")
        
        return {
            'passed': score >= max_score * 0.7,
            'score': min(score, max_score),
            'max_score': max_score,
            'issues': issues,
            'recommendations': recommendations
        }
    
    def check_tests(self) -> Dict[str, Any]:
        """Check test coverage and quality."""
        issues = []
        recommendations = []
        score = 0
        max_score = 10
        
        # Check tests directory
        tests_dir = self.project_dir / 'tests'
        if tests_dir.exists():
            score += 2
            
            # Check for test files
            test_files = list(tests_dir.glob('test_*.py'))
            if test_files:
                score += 3
                
                # Check for essential test files
                essential_tests = ['test_data_fetcher.py', 'test_models.py', 'test_database.py']
                found_tests = [test for test in essential_tests 
                             if (tests_dir / test).exists()]
                
                score += len(found_tests)  # 1 point per essential test file
                
                if len(found_tests) < len(essential_tests):
                    missing = set(essential_tests) - set(f.name for f in test_files)
                    issues.append(f"Missing test files: {missing}")
                    recommendations.append("Create missing test files")
                
                # Try to run tests
                try:
                    result = subprocess.run(
                        ['python', '-m', 'pytest', str(tests_dir), '--tb=short'],
                        capture_output=True,
                        text=True,
                        timeout=60,
                        cwd=self.project_dir
                    )
                    
                    if result.returncode == 0:
                        score += 3  # Bonus for passing tests
                    else:
                        issues.append("Some tests are failing")
                        recommendations.append("Fix failing tests")
                        
                except (subprocess.TimeoutExpired, FileNotFoundError):
                    recommendations.append("Install pytest and ensure tests can run")
                
            else:
                issues.append("No test files found in tests directory")
                recommendations.append("Create test files")
        else:
            issues.append("Missing tests directory")
            recommendations.append("Create tests directory with test files")
        
        return {
            'passed': score >= max_score * 0.6,
            'score': min(score, max_score),
            'max_score': max_score,
            'issues': issues,
            'recommendations': recommendations
        }
    
    def check_security(self) -> Dict[str, Any]:
        """Check security best practices."""
        issues = []
        recommendations = []
        score = 0
        max_score = 10
        
        # Check for .env in .gitignore
        gitignore = self.project_dir / '.gitignore'
        if gitignore.exists():
            try:
                with open(gitignore, 'r') as f:
                    gitignore_content = f.read()
                
                if '.env' in gitignore_content:
                    score += 3
                else:
                    issues.append(".env file not in .gitignore")
                    recommendations.append("Add .env to .gitignore")
                    
            except Exception:
                pass
        
        # Check for hardcoded secrets in Python files
        python_files = list(self.project_dir.rglob('*.py'))
        potential_secrets = ['password', 'secret', 'key', 'token', 'api_key']
        
        hardcoded_secrets_found = False
        for py_file in python_files:
            try:
                with open(py_file, 'r', encoding='utf-8') as f:
                    content = f.read().lower()
                
                for secret_term in potential_secrets:
                    if f'{secret_term} = "' in content or f"{secret_term} = '" in content:
                        hardcoded_secrets_found = True
                        break
                        
            except Exception:
                continue
        
        if not hardcoded_secrets_found:
            score += 3
        else:
            issues.append("Potential hardcoded secrets found")
            recommendations.append("Use environment variables for secrets")
        
        # Check for requirements with known vulnerabilities (basic check)
        req_file = self.project_dir / 'requirements.txt'
        if req_file.exists():
            try:
                result = subprocess.run(
                    ['pip-audit', str(req_file)],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                if result.returncode == 0:
                    score += 2
                else:
                    issues.append("Potential security vulnerabilities in dependencies")
                    recommendations.append("Run 'pip-audit' and update vulnerable packages")
                    
            except (subprocess.TimeoutExpired, FileNotFoundError):
                recommendations.append("Install pip-audit for security scanning")
        
        # Check for proper error handling (basic check)
        try_except_count = 0
        for py_file in python_files:
            try:
                with open(py_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                if 'try:' in content and 'except' in content:
                    try_except_count += 1
                    
            except Exception:
                continue
        
        if try_except_count >= len(python_files) * 0.5:
            score += 2
        else:
            recommendations.append("Add more error handling with try-except blocks")
        
        return {
            'passed': score >= max_score * 0.7,
            'score': min(score, max_score),
            'max_score': max_score,
            'issues': issues,
            'recommendations': recommendations
        }
    
    def check_performance(self) -> Dict[str, Any]:
        """Check performance considerations."""
        issues = []
        recommendations = []
        score = 5  # Base score
        max_score = 10
        
        # Check for caching implementation
        python_files = list(self.project_dir.rglob('*.py'))
        has_caching = False
        
        for py_file in python_files:
            try:
                with open(py_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                if 'cache' in content.lower() or '@st.cache' in content or 'lru_cache' in content:
                    has_caching = True
                    break
                    
            except Exception:
                continue
        
        if has_caching:
            score += 2
        else:
            recommendations.append("Implement caching for expensive operations")
        
        # Check for database connection pooling or optimization
        db_files = [f for f in python_files if 'database' in f.name.lower()]
        has_db_optimization = False
        
        for db_file in db_files:
            try:
                with open(db_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                if 'pool' in content.lower() or 'batch' in content.lower():
                    has_db_optimization = True
                    break
                    
            except Exception:
                continue
        
        if has_db_optimization:
            score += 2
        else:
            recommendations.append("Consider database connection pooling and batch operations")
        
        # Check for async operations
        has_async = False
        for py_file in python_files:
            try:
                with open(py_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                if 'async def' in content or 'await' in content:
                    has_async = True
                    break
                    
            except Exception:
                continue
        
        if has_async:
            score += 1
        else:
            recommendations.append("Consider async operations for I/O bound tasks")
        
        return {
            'passed': score >= max_score * 0.6,
            'score': min(score, max_score),
            'max_score': max_score,
            'issues': issues,
            'recommendations': recommendations
        }
    
    def check_deployment_readiness(self) -> Dict[str, Any]:
        """Check deployment readiness."""
        issues = []
        recommendations = []
        score = 0
        max_score = 10
        
        # Check for deployment files
        deployment_files = {
            'Procfile': 2,
            'runtime.txt': 1,
            'Dockerfile': 2,
            'docker-compose.yml': 1,
            'railway.json': 1,
            'vercel.json': 1
        }
        
        for file, points in deployment_files.items():
            if (self.project_dir / file).exists():
                score += points
        
        # Check if app can be imported
        try:
            sys.path.insert(0, str(self.project_dir))
            import app
            score += 2
            sys.path.remove(str(self.project_dir))
        except Exception as e:
            issues.append(f"Cannot import main app: {e}")
            recommendations.append("Fix import errors in main application")
        
        # Check for health check endpoint or similar
        app_file = self.project_dir / 'app.py'
        if app_file.exists():
            try:
                with open(app_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                if 'streamlit' in content.lower():
                    score += 1
                    
            except Exception:
                pass
        
        if score < max_score * 0.5:
            recommendations.append("Create deployment configuration files")
            recommendations.append("Test application startup and basic functionality")
        
        return {
            'passed': score >= max_score * 0.5,
            'score': min(score, max_score),
            'max_score': max_score,
            'issues': issues,
            'recommendations': recommendations
        }
    
    def generate_report(self, results: Dict[str, Any]) -> str:
        """Generate a comprehensive quality report."""
        report = []
        report.append("=" * 80)
        report.append("CRYPTOCURRENCY PREDICTION PROJECT - QUALITY REPORT")
        report.append("=" * 80)
        report.append("")
        
        # Overall score
        overall_score = results['overall_score']
        max_score = results['max_score']
        percentage = results['percentage']
        
        report.append(f"OVERALL QUALITY SCORE: {overall_score}/{max_score} ({percentage:.1f}%)")
        report.append("")
        
        # Grade
        if percentage >= 90:
            grade = "A+ (Excellent)"
        elif percentage >= 80:
            grade = "A (Very Good)"
        elif percentage >= 70:
            grade = "B (Good)"
        elif percentage >= 60:
            grade = "C (Acceptable)"
        else:
            grade = "D (Needs Improvement)"
        
        report.append(f"GRADE: {grade}")
        report.append("")
        
        # Detailed results
        for category, result in results['results'].items():
            report.append(f"{category.upper()}")
            report.append("-" * len(category))
            report.append(f"Score: {result['score']}/{result['max_score']}")
            report.append(f"Status: {'✅ PASSED' if result['passed'] else '❌ FAILED'}")
            
            if result['issues']:
                report.append("Issues:")
                for issue in result['issues']:
                    report.append(f"  • {issue}")
            
            if result['recommendations']:
                report.append("Recommendations:")
                for rec in result['recommendations']:
                    report.append(f"  • {rec}")
            
            report.append("")
        
        # Summary recommendations
        report.append("PRIORITY ACTIONS")
        report.append("-" * 16)
        
        failed_categories = [cat for cat, res in results['results'].items() if not res['passed']]
        if failed_categories:
            report.append("High Priority (Failed Categories):")
            for cat in failed_categories:
                report.append(f"  • Fix issues in {cat}")
        
        low_score_categories = [cat for cat, res in results['results'].items() 
                               if res['score'] < res['max_score'] * 0.8 and res['passed']]
        if low_score_categories:
            report.append("Medium Priority (Low Scores):")
            for cat in low_score_categories:
                report.append(f"  • Improve {cat}")
        
        report.append("")
        report.append("=" * 80)
        
        return "\n".join(report)

def main():
    """Main function to run quality checks."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Quality Checklist for Cryptocurrency Prediction Project")
    parser.add_argument('--project-dir', default='.', help='Project directory path')
    parser.add_argument('--output', help='Output file for report')
    parser.add_argument('--verbose', action='store_true', help='Verbose output')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Run quality checks
    checker = QualityChecker(args.project_dir)
    results = checker.run_all_checks()
    
    # Generate report
    report = checker.generate_report(results)
    
    # Output report
    if args.output:
        with open(args.output, 'w') as f:
            f.write(report)
        logger.info(f"Report saved to {args.output}")
    else:
        print(report)
    
    # Exit with appropriate code
    if results['percentage'] >= 70:
        logger.info("✅ Quality checks passed!")
        sys.exit(0)
    else:
        logger.warning("⚠️ Quality checks need attention")
        sys.exit(1)

if __name__ == "__main__":
    main()

