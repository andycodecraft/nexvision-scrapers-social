import sys
import time
import json
import requests

# api_url = "http://207.126.93.228:18100/get_post_for_user"
api_url = "http://proxy-balancer/youtube/get_post_for_user"

# python grab_account.py "UCDmd3u3bTpjwX4N2Pn0j3qQ" "out1.json"

l_account = sys.argv[1]
l_outpath = sys.argv[2]

# remove quote
l_account = l_account.replace('"', '')

results = []
for i in range(10):
    try:
        response = requests.get(api_url, params={
            'id': l_account,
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
