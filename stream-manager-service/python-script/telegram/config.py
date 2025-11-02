import os
import time
import traceback

from urllib.parse import urljoin
from telethon import TelegramClient
from telethon.tl import types

api_id = 1497808
api_hash = "8fc205a5f024937ef54f963624d2e713"
phone = "+6586692239"

state_path = "/stream_manager/conf/telegramapi"
code_path = "/stream_manager/conf/telegram_verf.txt"
photo_dir = "/stream_manager/telegram-resources/photo"
media_dir = "/stream_manager/telegram-resources/media"

def convert_media_path_to_url(media_path):
    return media_path.replace("/stream_manager/", "https://social.nexvisionlab.com/media/")

async def get_client():
    # initialize and connect client
    client = TelegramClient(state_path, api_id, api_hash)
    await client.connect()
    if not await client.is_user_authorized():  # if not authorized yet
        # clean code file if exists
        if os.path.exists(code_path):
            os.remove(code_path)
        # send verification code
        await client.send_code_request(phone)
        
        while not await client.is_user_authorized():
            # wait for verification code
            while not os.path.exists(code_path):
                time.sleep(3)
                print("Waiting for verification code of telegram login ...", flush=True)
            # do login
            with open(code_path, 'r') as file:
                code = file.read().strip()
                try:
                    await client.sign_in(phone, code)
                except:
                    print(traceback.format_exc(), flush=True)
                    os.remove(code_path)
    return client


async def get_sender_info(client, sender):
    sender_id = sender.username or 'sid-' + str(sender.id)
    # download photo
    photo_path = os.path.join(photo_dir, f"{sender_id}.jpg")
    if not os.path.exists(photo_path):
        await client.download_profile_photo(sender, photo_path)
    if isinstance(sender, types.User):
        return {
            "id": str(sender.id),
            "username": sender.username,
            "name": f"{sender.first_name or ''} {sender.last_name or ''}".strip() or sender.username,
            "description": "User",
            "profileImage": convert_media_path_to_url(photo_path),
            "url": urljoin("https://t.me/", sender_id),
        }
    elif isinstance(sender, types.Channel):
        return {
            "id": str(sender.id),
            "username": sender.username,
            "name": sender.title,
            "description": "Channel",
            "profileImage": convert_media_path_to_url(photo_path),
            "url": urljoin("https://t.me/", sender_id),
        }
    else:
        raise Exception("Unknown sender: %s" % sender)


async def get_message_photo(client, message):
    media_path = os.path.join(media_dir, f"{message.photo.id}.jpg")
    if not os.path.exists(media_path):
        await client.download_media(message, media_path)
    return {
        "id": str(message.photo.id),
        "url": convert_media_path_to_url(media_path),
    }


async def get_entity_from_message(client, message):
    if isinstance(message.sender, types.User) and message.sender.deleted:  # if sender is deleted user
        return None
    result = {
        "id": f"{message.chat.id}-{message.id}",
        "title": message.text,
        "publishedAt": int(time.mktime(message.date.timetuple()) * 1000),
    }
    # get url
    if isinstance(message.chat, types.Chat):
        result["url"] = f"http://t.me/cid-{message.chat.id}/{message.id}"
    else:
        result["url"] = f"http://t.me/{message.chat.username or 'cid-' + str(message.chat.id)}/{message.id}"
    # get users
    result["users"] = [await get_sender_info(client, message.sender)]
    # get images
    if message.photo:
        result["images"] = [await get_message_photo(client, message)]
    else:
        result["images"] = []
    return result
