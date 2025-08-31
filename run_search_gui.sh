#!/bin/bash

echo "Starting Coventry Publications Search & Classification System..."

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
pip install -r ./coventry-web-crawler/requirements.txt

# Check if streamlit is installed in the virtual environment
if ! command -v streamlit &> /dev/null; then
    echo "Streamlit command not found. Installing directly..."
    pip install streamlit
fi

# Provide choice for which GUI to run
echo "Which GUI would you like to run?"
echo "1) Search GUI"
echo "2) Classification GUI"
read -p "Enter your choice (1 or 2): " choice

# Run the selected Streamlit app
echo "Launching Streamlit application..."
if [ "$choice" = "1" ]; then
    python -m streamlit run ./coventry-web-crawler/search_gui.py
elif [ "$choice" = "2" ]; then
    python -m streamlit run ./coventry-web-crawler/classification_gui.py
else
    echo "Invalid choice. Please run the script again and select 1 or 2."
    exit 1
fi
