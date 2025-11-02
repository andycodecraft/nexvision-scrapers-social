FROM openjdk:8

RUN apt-get update && \
    apt-get install -y python3 python3-pip git maven sqlite3
RUN ln -s /usr/bin/python3 /usr/bin/python

# Set the environment variables for Python3.8
ENV PYTHONUNBUFFERED 1

RUN mkdir /stream_manager
# ADD conf /stream_manager/conf

ADD mklab-stream-manager /mklab-stream-manager
ADD python-script /python-script

# upgrade pip and install dependency
RUN python -m pip install --upgrade pip
RUN pip install -r /python-script/linkedin/requirements.txt
RUN pip install -r /python-script/facebook/requirements.txt
RUN pip install -r /python-script/instagram/requirements.txt
RUN pip install -r /python-script/twitter/requirements.txt
RUN pip install -r /python-script/tiktok/requirements.txt
RUN pip install -r /python-script/amazon/requirements.txt
RUN pip install -r /python-script/telegram/requirements.txt
RUN pip install -r /python-script/hate-speech-detector/requirements.txt
RUN pip install -r /python-script/sentiment-analyzer/requirements.txt

RUN cd /mklab-stream-manager	&& \
    #   mvn deploy:deploy-file -Dfile=./src/main/resources/telegramapi-66.2.jar -DgroupId=org.telegram -DartifactId=telegramapi -Dversion=66.2 -Dpackaging=jar -Durl=file:./maven-repository/ -DrepositoryId=maven-repository -DupdateReleaseInfo=true && \
	  mvn clean package && \
    cd /

RUN cp mklab-stream-manager/target/mklab-stream-manager-0.3-SNAPSHOT-with-dependencies.jar /stream_manager/mklab-stream-manager.jar

RUN cp -r mklab-stream-manager/src/main/resources/profiles.sm /stream_manager && \
    cp mklab-stream-manager/english.all.3class.distsim.crf.ser.gz /stream_manager

WORKDIR /stream_manager

ENTRYPOINT /python-script/init-python-scripts.sh && java -DMONGO_USER=$MONGO_USER -DMONGO_PASSWORD=$MONGO_PASSWORD -jar mklab-stream-manager.jar

CMD ["conf/streams.conf.xml"]
