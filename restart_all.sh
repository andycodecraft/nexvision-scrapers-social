#!/bin/bash

docker-compose down
chmod 777 -R *

docker-compose up -d --build
docker-compose logs  -f
