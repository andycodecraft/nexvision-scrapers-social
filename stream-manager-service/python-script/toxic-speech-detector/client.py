import sys
import time

import requests


def main(tweet_text):
    
    try:
        response = requests.get('http://127.0.0.1:18003', params={'q': tweet_text})
    except:
        time.sleep(15)
        response = requests.get('http://127.0.0.1:18003', params={'q': tweet_text})
    print(response.text)
    
main(sys.argv[1])
