#!/usr/bin/env python3
"""
Run script for the Trusted News Service.

This script starts the FastAPI server with proper environment configuration.
"""

import sys
from pathlib import Path

# Add the src directory to the Python path
project_root = Path(__file__).parent.parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))


def main():
    """Main entry point."""
    try:
        import uvicorn

        # Load the app module and initialize models
        print("Loading application and models...")
        from serving.app import load_models

        load_models()
        print("✓ Models loaded successfully")

        print("🚀 Starting Trusted News Service...")
        print("📊 With alerting system enabled")
        print("🌐 Server will be available at: http://localhost:8000")
        print("📋 API docs at: http://localhost:8000/docs")

        uvicorn.run("serving.app:app", host="0.0.0.0", port=8000, log_level="info")

    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Make sure you're running from the project root")
        print("and all dependencies are installed.")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n👋 Server stopped by user")
    except Exception as e:
        print(f"❌ Error starting server: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
