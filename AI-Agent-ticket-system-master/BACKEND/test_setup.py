"""Test script to verify the setup of the AI Agent Ticketing System."""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def check_env_var(name: str, required: bool = True) -> bool:
    """Check if an environment variable is set."""
    value = os.getenv(name)
    if value:
        # Mask sensitive values
        if "KEY" in name or "TOKEN" in name or "PASSWORD" in name.upper():
            display_value = f"{value[:8]}..." if len(value) > 8 else "***"
        else:
            display_value = value
        print(f"  ✅ {name}: {display_value}")
        return True
    else:
        status = "❌" if required else "⚠️"
        print(f"  {status} {name}: Not set")
        return not required

def check_imports() -> bool:
    """Check if all required packages are installed."""
    print("\n📦 Checking Required Packages...")
    required_packages = [
        ("fastapi", "FastAPI"),
        ("uvicorn", "Uvicorn"),
        ("sqlalchemy", "SQLAlchemy"),
        ("asyncpg", "asyncpg"),
        ("langchain", "LangChain"),
        ("langchain_openai", "LangChain OpenAI"),
        ("jira", "Jira"),
        ("pydantic", "Pydantic"),
    ]
    
    all_installed = True
    for package, name in required_packages:
        try:
            __import__(package)
            print(f"  ✅ {name}")
        except ImportError:
            print(f"  ❌ {name} - Not installed")
            all_installed = False
    
    return all_installed

def main():
    """Run all setup checks."""
    print("=" * 60)
    print("🤖 AI Agent Ticketing System - Setup Verification")
    print("=" * 60)
    
    # Check environment variables
    print("\n🔧 Checking Environment Variables...")
    
    print("\nDatabase Configuration:")
    db_ok = check_env_var("DATABASE_URL")
    
    print("\nJira Configuration:")
    jira_ok = all([
        check_env_var("JIRA_SERVER"),
        check_env_var("JIRA_EMAIL"),
        check_env_var("JIRA_API_TOKEN"),
        check_env_var("JIRA_PROJECT_KEY"),
    ])
    
    print("\nOpenAI Configuration:")
    openai_ok = check_env_var("OPENAI_API_KEY")
    
    print("\nApplication Configuration:")
    check_env_var("APP_NAME", required=False)
    check_env_var("APP_VERSION", required=False)
    check_env_var("DEBUG", required=False)
    
    # Check package imports
    packages_ok = check_imports()
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 Summary")
    print("=" * 60)
    
    all_ok = db_ok and jira_ok and openai_ok and packages_ok
    
    if all_ok:
        print("✅ All checks passed! You're ready to run the application.")
        print("\n🚀 To start the server, run:")
        print("   python run.py")
        print("\n📚 Then visit:")
        print("   http://localhost:8000/docs")
        return 0
    else:
        print("❌ Some checks failed. Please review the issues above.")
        print("\n📝 Steps to fix:")
        if not packages_ok:
            print("   1. Install dependencies: pip install -r requirements.txt")
        if not (db_ok and jira_ok and openai_ok):
            print("   2. Configure environment: Copy .env.example to .env and fill in values")
        return 1

if __name__ == "__main__":
    sys.exit(main())
