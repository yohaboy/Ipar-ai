#!/usr/bin/env python3
"""
Simple validation script to check if new files are syntactically correct.
"""
import sys
from pathlib import Path
import ast

def check_python_syntax(file_path):
    """Check if a Python file has valid syntax."""
    try:
        with open(file_path, 'r') as f:
            code = f.compile()
            ast.parse(code)
        return True, None
    except SyntaxError as e:
        return False, str(e)
    except Exception as e:
        return False, str(e)

def main():
    """Check all new service files."""
    print("="*60)
    print("SYNTAX VALIDATION - Intelligent Agent System")
    print("="*60)
    
    backend_dir = Path(__file__).parent / "backend"
    
    files_to_check = [
        backend_dir / "app/services/agent_decision_engine.py",
        backend_dir / "app/services/agent_conversation_manager.py",
        backend_dir / "app/services/agent_offline_catchup.py",
        backend_dir / "app/api/chats.py",
        backend_dir / "app/api/agents.py",
    ]
    
    results = []
    
    for file_path in files_to_check:
        file_name = file_path.name
        
        if not file_path.exists():
            print(f"❌ MISSING | {file_name}")
            results.append(False)
            continue
        
        valid, error = check_python_syntax(file_path)
        
        if valid:
            print(f"✓ VALID   | {file_name}")
            results.append(True)
        else:
            print(f"❌ ERROR   | {file_name}")
            print(f"           {error}")
            results.append(False)
    
    print("\n" + "="*60)
    passed = sum(results)
    total = len(results)
    
    print(f"Results: {passed}/{total} files valid")
    
    if passed == total:
        print("✓ All files have valid Python syntax!")
    else:
        print(f"❌ {total - passed} file(s) have syntax errors")
    
    print("="*60)
    
    # Check documentation files
    print("\n📄 Documentation Files:")
    docs = [
        Path(__file__).parent / "INTELLIGENT_AGENT_ARCHITECTURE.md",
        Path(__file__).parent / "IMPLEMENTATION_SUMMARY.md",
    ]
    
    for doc in docs:
        if doc.exists():
            size_kb = doc.stat().st_size / 1024
            print(f"  ✓ {doc.name} ({size_kb:.1f} KB)")
        else:
            print(f"  ❌ {doc.name} (missing)")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
