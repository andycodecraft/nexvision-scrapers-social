#!/bin/bash

cd /work

# Start server
echo "Starting server"
python manage.py runserver 0.0.0.0:80 --noreload