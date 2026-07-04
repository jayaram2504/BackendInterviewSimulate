# test_imports.py
import sys
import os

# Add project root to path
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

try:
    print("Attempting to import backend.main...")
    import backend.main
    print("Successfully imported backend.main!")
except Exception as e:
    print(f"Error importing backend.main: {e}")
    import traceback
    traceback.print_exc()

try:
    print("\nAttempting to import frontend.app...")
    import frontend.app
    print("Successfully imported frontend.app!")
except Exception as e:
    print(f"Error importing frontend.app: {e}")
    import traceback
    traceback.print_exc()
