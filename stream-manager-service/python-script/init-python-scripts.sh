#!/bin/bash

# unlock telegram session on startup
echo ".dump" | sqlite3 /stream_manager/conf/telegramapi.session | sqlite3 /stream_manager/conf/telegramapi.session.bak
mv /stream_manager/conf/telegramapi.session.bak /stream_manager/conf/telegramapi.session

# run hate speech detector
run_hate_speech_detector(){
  while true;
  do
    cd /python-script/hate-speech-detector/ && nohup uvicorn server:app --port 18001 --limit-max-requests 1000 </dev/null >/dev/null 2>&1
  done
}
run_hate_speech_detector &

# run sentiment analyzer
run_sentiment_analyzer(){
  while true;
  do
    cd /python-script/sentiment-analyzer/ && nohup uvicorn server:app --port 18002 --limit-max-requests 1000 </dev/null >/dev/null 2>&1
  done
}
run_sentiment_analyzer &

# run toxic speech detector
run_toxic_speech_detector(){
  while true;
  do
    cd /python-script/toxic-speech-detector/ && nohup uvicorn server:app --port 18003 --limit-max-requests 1000 </dev/null >/dev/null 2>&1
  done
}
run_toxic_speech_detector &
