"""
pytest configuration and shared fixtures.
This file is automatically loaded by pytest.
"""

import sys
from pathlib import Path

import pytest

# Add the src directory to Python path so we can import our modules
PROJECT_ROOT = Path(__file__).parent.parent
SRC_DIR = PROJECT_ROOT / "datalake_importer"
sys.path.insert(0, str(SRC_DIR))

# Add src directory to Python path
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

# Alternative: Add project root to path
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

print(f"Added to sys.path: {SRC_DIR}")  # Debug print
print("Project structure:")
print(f"  PROJECT_ROOT: {PROJECT_ROOT}")
print(f"  SRC_DIR: {SRC_DIR}")
print("  Current sys.path entries related to project:")
for path in sys.path:
    if str(PROJECT_ROOT) in path:
        print(f"    {path}")


@pytest.fixture(scope="session")
def project_root():
    """Fixture providing the project root directory."""
    return PROJECT_ROOT


@pytest.fixture(scope="session")
def src_dir():
    """Fixture providing the source directory path."""
    return SRC_DIR


@pytest.fixture
def sample_numbers():
    """Fixture providing sample numbers for testing."""
    return [0, 1, 2, 3, 5, 8, 13, 21]


# Configure pytest
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line("markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')")
    config.addinivalue_line("markers", "integration: marks tests as integration tests")
    config.addinivalue_line("markers", "unit: marks tests as unit tests")


# pytest.ini alternative (if you prefer configuration file)
# Create a pytest.ini file in project root instead:
"""
[tool:pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts =
    -v
    --tb=short
    --strict-markers
    --disable-warnings
markers =
    slow: marks tests as slow
    integration: marks tests as integration tests
    unit: marks tests as unit tests
"""
