#!/bin/bash
DIR="/Users/saku/Desktop/python/network/project"

echo "Launching Tollway NFC System Demo..."

# Launch Mock FTP Server
osascript -e "tell application \"Terminal\"" \
          -e "do script \"cd \\\"$DIR\\\" && echo '--- Mock FTP Server ---' && python mock_ftp_server.py\"" \
          -e "end tell"
sleep 1

# Launch 7-Eleven Registration
osascript -e "tell application \"Terminal\"" \
          -e "do script \"cd \\\"$DIR\\\" && echo '--- 7-Eleven Terminal ---' && python assignment3_7eleven.py\"" \
          -e "end tell"
sleep 1

# Launch Entry Gate
osascript -e "tell application \"Terminal\"" \
          -e "do script \"cd \\\"$DIR\\\" && echo '--- Entry Gate ---' && python assignment1_entry.py\"" \
          -e "end tell"
sleep 1

# Launch Exit Gate
osascript -e "tell application \"Terminal\"" \
          -e "do script \"cd \\\"$DIR\\\" && echo '--- Exit Gate ---' && python assignment2_exit.py\"" \
          -e "end tell"

echo "All components launched in new Terminal windows!"
