import sys
import time
import json
import requests

# api_url = "http://207.126.93.228:18100/search_post"
api_url = "http://proxy-balancer/instagram/search_post"

# python grab_keyword.py "covid" "month" "out.json"

l_keyword = sys.argv[1]
l_period = sys.argv[2]
l_outpath = sys.argv[3]

# remove quote
l_keyword = l_keyword.replace('"', '')

results = []
for i in range(10):
    try:
        response = requests.get(api_url, params={
            'q': l_keyword,
            'period': l_period,
        })
        results = response.json()
        # print("content", len(results), json.dumps(results))
        break
    except Exception as ex:
        print("Error:", ex)
        time.sleep(60)
        print("retrying...")

with open(l_outpath, 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=4)
