"""
Provides youtube api-related code
"""
import json
import time
import hashlib

from threading import Lock
from cachetools import cached, TTLCache

from youtube_api.youtube_api import YouTubeDataAPI


class Youtube(object):
    """
    Class for accessing Youtube API.
    """
   
    def __init__(self, apiKey):
        self.apiClient = YouTubeDataAPI(apiKey)
        self.apiMutex = Lock()
        pass


    def put_delay(self, delayTime=1):
        self.apiMutex.acquire()
        time.sleep(delayTime)
        self.apiMutex.release()
        
    
    @cached(cache=TTLCache(maxsize=1024, ttl=3600*24))
    def get_channel_info(self, channelId):
        # https://developers.google.com/youtube/v3/docs/channels/list
        self.put_delay()
        response = self.apiClient.get_channel_metadata(channelId)
        result = {
            'id': response['channel_id'],
            'username': response['title'],
            'name': response['title'],
            'description': response['description'],
            'profileImage': response['channel_thumbnail'],
            'url': f"https://www.youtube.com/channel/{response['channel_id']}",
        }
        return result
        
    
    @cached(cache=TTLCache(maxsize=1024, ttl=3600*24))
    def get_video_info(self, videoId):
        # https://developers.google.com/youtube/v3/docs/channels/list 
        self.put_delay()
        response = self.apiClient.get_video_metadata(videoId)
        if response['video_like_count'] is None:
            response['video_like_count'] = 0
        if response['video_comment_count'] is None:
            response['video_comment_count'] = 0
        result = {
            'id': response['video_id'],
            'url': f"https://www.youtube.com/watch?v={response['video_id']}",
            'title': f"{response['video_title']}\n{response['video_description']}",
            'likes': int(response['video_like_count']),
            'comment': int(response['video_comment_count']),
            'shares': 0,
            'images': [{
                'id': hashlib.sha1(response['video_thumbnail'].encode('utf-8')).hexdigest()[:16],
                'url': response['video_thumbnail'],
            }],
            'users': [self.get_channel_info(response['channel_id'])],
            'publishedAt': int(response['video_publish_date'] * 1000),
        }
        if 'video_location' in response:
            result['location_lat'] = response['video_location'][0]
            result['location_lon'] = response['video_location'][1]
        return result



    def search_people(self, keywords, limit=5):
        response = self.apiClient.search(
            q=keywords,
            max_results=limit,
            search_type='channel',
        )
        results = []
        for rec in response:
            results.append({
                'id': rec['channel_id'],
                'username': rec['channel_title'],
                'name': rec['channel_title'],
                'description': rec['video_description'],
                'profileImage': rec['video_thumbnail'],
                'url': f"https://www.youtube.com/channel/{rec['channel_id']}",
            })
            print(f"[search_people] {len(results)} results collected.")
        return results
   

    
    def get_post_for_people(self, profileId, limit=50, results=[]):
        # https://developers.google.com/youtube/v3/docs/search/list
        self.put_delay()
        response = self.apiClient.search(
            q=['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j', 'k', 'l', 'm', 'n', 'o', 'p', 'q', 'r', 's', 't', 'u', 'v', 'w', 'x', 'y', 'z', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z', '0', '1', '2', '3', '4', '5', '6', '7', '8', '9',],
            channel_id=profileId,
            max_results=limit,
            order_by='date',
        )
        for rec in response:
            results.append(self.get_video_info(rec['video_id']))
            print(f"[get_post_for_people] {len(results)} results collected.")
        return results

    

    def get_post_for_location(self, center, radius=1.5, limit=50, results=[]):
        # https://developers.google.com/youtube/v3/docs/search/list
        self.put_delay()
        response = self.apiClient.search(
            q=['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j', 'k', 'l', 'm', 'n', 'o', 'p', 'q', 'r', 's', 't', 'u', 'v', 'w', 'x', 'y', 'z', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z', '0', '1', '2', '3', '4', '5', '6', '7', '8', '9',],
            location=center,
            location_radius=f"{radius}km",
            max_results=limit,
            order_by='date',
        )
        for rec in response:            
            results.append(self.get_video_info(rec['video_id']))
            print(f"[get_post_for_location] {len(results)} results collected.")
        return results
        

    
    def search_post(self, keywords, period="24h", limit=50, results=[]):
        # https://developers.google.com/youtube/v3/docs/search/list
        self.put_delay()
        response = self.apiClient.search(
            q=keywords,
            max_results=limit,
            order_by='date',
        )
        for rec in response:
            results.append(self.get_video_info(rec['video_id']))
            print(f"[search_post] {len(results)} results collected.")
        return results

        


  