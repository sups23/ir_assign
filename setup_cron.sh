#!/bin/bash

# Make the Python script executable
chmod +x ./coventry-web-crawler/crawl_and_index_cron.py

# Get the absolute path to the script
SCRIPT_PATH=$(realpath ./coventry-web-crawler/crawl_and_index_cron.py)
PYTHON_PATH=$(which python3)

# Create a cron job to run weekly (Sunday at 2 AM)
CRON_JOB="0 2 * * 0 $PYTHON_PATH $SCRIPT_PATH --pages 20"

# Check if cron job already exists
EXISTING_CRON=$(crontab -l 2>/dev/null | grep -F "$SCRIPT_PATH")

if [ -z "$EXISTING_CRON" ]; then
    # Add to crontab
    (crontab -l 2>/dev/null; echo "$CRON_JOB") | crontab -
    echo "Cron job has been set up to run every Sunday at 2 AM"
    echo "Added: $CRON_JOB"
else
    echo "Cron job already exists:"
    echo "$EXISTING_CRON"
fi

echo ""
echo "To view all your cron jobs, run: crontab -l"
echo "To edit your cron jobs, run: crontab -e"
echo ""
echo "You can manually run the crawler script at any time with:"
echo "$PYTHON_PATH $SCRIPT_PATH [--pages NUM] [--url URL]"
