#!/bin/bash
# Setup cron job for daily data collection

# Add cron job to run daily at 00:01 UTC
CRON_JOB="1 0 * * * cd $(pwd) && python3 scripts/daily_data_collection.py >> data_collection.log 2>&1"

# Check if cron job already exists
if crontab -l 2>/dev/null | grep -q "daily_data_collection.py"; then
    echo "Cron job already exists"
else
    # Add the cron job
    (crontab -l 2>/dev/null; echo "$CRON_JOB") | crontab -
    echo "Cron job added successfully"
    echo "The script will run daily at 00:01 UTC"
fi

# Display current crontab
echo "Current crontab:"
crontab -l

