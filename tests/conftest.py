"""The checkout is what is tested, whatever is installed; and never in Rust by accident."""
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
