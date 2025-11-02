#!/bin/bash

# start the temporary container
docker run -d -p 27018:27017 -v /work/storage2/social-volume/mongo_data_dir:/data/db --name tmpMongoDB mongo:3.2.11

# do the user creation
sleep 5
chmod 777 -R /work/storage2/social-volume/mongo_data_dir
docker run -it --link tmpMongoDB --rm mongo:3.2.11 sh -c 'mongo admin --host tmpMongoDB --eval "db.createUser({ user: \"admin\", pwd: \"88npakaWWY94z4WkCPeDRAVpc33kXaHC\", roles: [ { role: \"dbOwner\", db: \"Demo\" } ] });  db.createUser({ user: \"global\", pwd: \"ZM9nJLbfmtPza4L9vCSf4NhTPgjJ5HAk\", roles: [ { role: \"root\", db: \"admin\" } ] });"'
    
# stop the server
docker stop tmpMongoDB

# clean up old container
docker rm tmpMongoDB
