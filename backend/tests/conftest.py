import sys
import os

# Add the backend directory to the python path so tests can locate main and prompts modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
