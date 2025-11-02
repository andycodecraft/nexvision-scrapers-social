import asyncio
import json
import sys
import traceback
from datetime import datetime, timezone, timedelta

import requests
from config import get_client, get_entity_from_message
from telethon.tl import types

# python grab_keyword.py "marketplace" 24 "out.json"

l_keyword = sys.argv[1]
l_period = int(sys.argv[2])  # hours
l_outpath = sys.argv[3]

# remove quote
l_keyword = l_keyword.replace('"', '')

async def main():
    # get user labels
    user_labels = {
        user['userid']: user['category_name']
        for user in requests.get('https://nex.nexvisionlab.com/telegramchannel/get_user_labels').json()
    }
    results = []
    client = await get_client()
    if l_keyword:
        async for message in client.iter_messages(None, search=l_keyword):
            try:
                # check if period is over
                if datetime.now(timezone.utc) - message.date > timedelta(hours=l_period):
                    break
                # get user
                result = await get_entity_from_message(client, message)
                result['category'] = user_labels.get(result['users'][0]['id'], None)
                if result:
                    results.append(result)
            except:
                print(traceback.format_exc(), flush=True)
    with open(l_outpath, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=4)


loop = asyncio.get_event_loop()
loop.run_until_complete(main())
