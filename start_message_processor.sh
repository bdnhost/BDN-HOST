#!/bin/bash

# Start the message processor in the background
echo "Starting message processor..."
nohup python process_incoming_messages.py --interval 15 > logs/message_processor.log 2>&1 &

# Save the process ID
PID=$!
echo $PID > logs/message_processor.pid
echo "Message processor started with PID: $PID"
echo "Logs are being saved to logs/message_processor.log"