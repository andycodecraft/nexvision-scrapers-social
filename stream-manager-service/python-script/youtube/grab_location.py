import sys
import time
import json
import requests

# api_url = "http://207.126.93.228:18100/get_post_for_location"
api_url = "http://proxy-balancer/youtube/get_post_for_location"

# python grab_location.py 41.445063899999994 2.1134035 50 "out1.json"

l_center_lat = sys.argv[1]
l_center_lon = sys.argv[2]
l_radius = sys.argv[3]
l_outpath = sys.argv[4]

results = []
for i in range(10):
    try:
        response = requests.get(api_url, params={
            'center_lat': l_center_lat,
            'center_lon': l_center_lon,
            'radius': l_radius,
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
