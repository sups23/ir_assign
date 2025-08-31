#!/bin/bash

echo "Starting Coventry Publications Classification System..."

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Python 3 could not be found. Please install Python 3 and try again."
    exit 1
fi

# Ensure virtual environment is set up
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate the virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install required packages
echo "Installing required packages..."
pip install -r ./classification/requirements.txt

# Check if streamlit is installed in the virtual environment
if ! command -v streamlit &> /dev/null; then
    echo "Streamlit command not found. Installing directly..."
    pip install streamlit
fi

# Run the Classification Streamlit app
echo "Launching Classification System..."
python -m streamlit run ./classification/classification_gui.py
