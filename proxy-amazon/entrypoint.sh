#!/bin/bash

cd /work

# Start selenium driver
nohup /opt/bin/entry_point.sh </dev/null >/dev/null 2>&1 &
# /opt/bin/entry_point.sh &

# Remove chrome lock file if exists
rm -f /mnt/user-data-dir/SingletonLock

# Put delay for selenium up
sleep 5

# Start server
echo "Starting server"
python3 manage.py runserver 0.0.0.0:80 --noreload &

sleep 60
while $(curl --output /dev/null --silent --fail http://localhost/status); do
    sleep 60
done
