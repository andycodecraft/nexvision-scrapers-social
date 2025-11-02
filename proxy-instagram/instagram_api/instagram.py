"""
Provides instagram api-related code
"""
import base64
import datetime
import hashlib
import json
import logging
import os
import pickle
import random
import re
import sys
import time
import traceback
import urllib
from urllib.parse import quote
import urllib.parse as urlparse
from selenium.webdriver.common.keys import Keys
from instagram_api.selenium_wrap import SeleniumDriver


ITEM_LIMIT_FOR_SINGLE_HASHTAG = 10 # 15
ITEM_LIMIT_FOR_SINGLE_USER = 50 # 100
ITEM_LIMIT_FOR_SINGLE_LOCATION = 50 # 100

logging.basicConfig(
    level=logging.INFO,
    # filename="instagram-scraper.log",
    # filemode='a',
    # format='%(asctime)s,%(msecs)d %(name)s %(levelname)s %(message)s',
    # datefmt='%H:%M:%S',
)
logger = logging.getLogger(__name__)


def default_evade(min_time=10, max_time=30):
    """
    A catch-all method to try and evade suspension from Instagram.
    Currenly, just delays the request by a random (bounded) time
    """
    time.sleep(random.randint(min_time, max_time))  # sleep a random duration to try and evade suspention


class Instagram(object):
    """
    Class for accessing Instagram API.
    """

    def __init__(self, username, password, debug=False):

        # logger initialization
        logging.basicConfig(level=logging.DEBUG if debug else logging.INFO)
        self.logger = logger
        self.username = username
        self.password = password

        self.logger.info("Initializing scraper.....")

        self.driver = SeleniumDriver()
        self.do_login()

    def make_api_call(self, variables, doc_id):
        base_data = f'av=&__d=www&__user=0&__a=1&__req=&__hs=&dpr=&__ccg=&__rev=&__s=&__hsi=&__dyn=&__csr=&__comet_req=&fb_dtsg=&jazoest=&lsd=&__spin_r=&__spin_b=trunk&__spin_t=&__crn=&fb_api_caller_class=&fb_api_req_friendly_name=&variables={variables}&server_timestamps=true&doc_id={doc_id}'
        res = self.driver.execute_script(f'''                    
            const xhr = new XMLHttpRequest();
            const csrf_token = document.cookie.split('csrftoken=')[1].split(';')[0];
            const url = 'https://www.instagram.com/graphql/query';
            const data = '{base_data}';
            xhr.open('POST', url, false);
            xhr.withCredentials = true;
            xhr.setRequestHeader('x-csrftoken', csrf_token);
            xhr.setRequestHeader('Content-Type', 'application/x-www-form-urlencoded');
            xhr.send(data);
            return xhr.responseText;
        ''')
        print(res)
        data = json.loads(res)
        return data

    def do_login(self):
        self.logger.info("Logging In.....")
        self.driver.get("https://www.instagram.com/accounts/login/")

        while True:
            try:
                time.sleep(15)
                current_url = self.driver.current_url
                if current_url == "https://www.instagram.com/":
                    self.logger.info("Already logged in")
                    break
                if self.driver.check_element_if_located("//input[@name='username']"):
                    username_box = self.driver.find_element_by_xpath(
                        "//input[@name='username']")
                    username_box.clear()
                    username_box.send_keys(self.username)
                    default_evade()
                    password_box = self.driver.find_element_by_xpath(
                        "//input[@name='password']")
                    password_box.clear()
                    password_box.send_keys(self.password)
                    password_box.send_keys(Keys.ENTER)
                    default_evade()

                    if "We couldn't connect to Instagram. Make sure you're connected to the internet and try again." in self.driver.find_element_by_xpath('//*').get_attribute('innerHTML'):
                        self.logger.error("Cannot Login...")
                        time.sleep(3600)

                elif self.driver.check_element_if_located("//button[starts-with(./span/text(), 'Continue as ')]"):
                    self.driver.click_element("//button[starts-with(./span/text(), 'Continue as ')]", timeout=10)
                    time.sleep(5)

                else:
                    break
                # try:
                #     sitekey_box = self.driver.find_element_by_xpath("//input[@name='captchaSiteKey']")
                #     sitekey = sitekey_box.get_attribute("value")
                #     self._bypass_challenge(sitekey)
                # except Exception as ex:
                #     pass
            except Exception as ex:
                print(ex)

        self.logger.info("Login finished.....")
        time.sleep(3)

    def check_status(self):
        self.driver.execute_script("return 1;")

    def search_user(self, keywords, results=[]):

        # get users
        url = f"https://www.instagram.com/web/search/topsearch/?context=blended&query={keywords}"
        self.driver.get(url)
        response = json.loads(self.driver.find_element_by_tag_name("pre").text)

        if response.get('require_login', None) == True:
            self.do_login()
            url = f"https://www.instagram.com/web/search/topsearch/?context=blended&query={keywords}"
            self.driver.get(url)
            response = json.loads(self.driver.find_element_by_tag_name("pre").text)

        users = response['users']

        # build response
        res = []
        for user in users:
            res.append({
                'id': user['user']['pk'],
                'username': user['user']['username'],
                'full_name': user['user']['full_name'],
                'profile_picture': user['user']['profile_pic_url']
            })

        return res

    def search_location(self, keywords, results=[]):

        # get users
        url = f"https://www.instagram.com/web/search/topsearch/?context=blended&query={keywords}"
        self.driver.get(url)
        response = json.loads(self.driver.find_element_by_tag_name("pre").text)
        places = response['places']

        # build response
        res = []
        for place in places:
            res.append({
                'id': place['place']['location']['pk'],
                'name': place['place']['location']['name'],
                'image': 'https://social.nexvisionlab.com/static/hasource/imgs/nolocation.png'
            })

        return res


    def get_post_for_user(self, userid, results=[]):
        self.logger.info(f"start grabbing item for user {userid}")
        # user_data = self.make_api_call(f'%7B%22id%22%3A%22{userid}%22%2C%22render_surface%22%3A%22PROFILE%22%7D', '9302604453198918')
        # username = user_data['data']['user']['username']
        # self.logger.info(f"Got username {username} for user {userid}, Fetching posts...")
        username = userid
        next_key = None
        has_more = True
        items_for_user = []
        prev_ids = [post['id'] for post in results]
        while has_more:
            if not next_key:
                variables = f'%7B%22data%22%3A%7B%22count%22%3A12%2C%22include_reel_media_seen_timestamp%22%3Atrue%2C%22include_relationship_info%22%3Atrue%2C%22latest_besties_reel_media%22%3Atrue%2C%22latest_reel_media%22%3Atrue%7D%2C%22username%22%3A%22{username}%22%2C%22__relay_internal__pv__PolarisIsLoggedInrelayprovider%22%3Atrue%2C%22__relay_internal__pv__PolarisShareSheetV3relayprovider%22%3Atrue%7D'
                doc_id = '9457449154339084'
            else:
                variables = f'%7B%22after%22%3A%22{next_key}%22%2C%22before%22%3Anull%2C%22data%22%3A%7B%22count%22%3A12%2C%22include_reel_media_seen_timestamp%22%3Atrue%2C%22include_relationship_info%22%3Atrue%2C%22latest_besties_reel_media%22%3Atrue%2C%22latest_reel_media%22%3Atrue%7D%2C%22first%22%3A12%2C%22last%22%3Anull%2C%22username%22%3A%22{username}%22%2C%22__relay_internal__pv__PolarisIsLoggedInrelayprovider%22%3Atrue%2C%22__relay_internal__pv__PolarisShareSheetV3relayprovider%22%3Atrue%7D'
                doc_id = '9456479251133434'
            page_data = self.make_api_call(variables, doc_id)
            data = page_data['data']['xdt_api__v1__feed__user_timeline_graphql_connection']
            for post in data['edges']:
                post = post['node']
                post_id = post['code']
                if post_id in prev_ids:
                    self.logger.info(f"Item already grabbed --> {post_id}")
                    continue
                prev_ids.append(post_id)
                caption = post.get('caption')
                title = caption.get('text') if caption else ''
                item = {
                    "id": post_id,
                    "url": f"https://www.instagram.com/p/{post_id}/",
                    "title": title,
                    "likes": post['like_count'],
                    "comment": post['comment_count'],
                    "shares": 0,
                    "images": [],
                    "users": [],
                    "publishedAt": post['taken_at'] * 1000,
                }
                if post.get('image_versions2'):
                    image_url = post['image_versions2']['candidates'][0]['url']
                    item['images'].append({
                        "id": hashlib.sha1(image_url.encode('utf-8')).hexdigest()[:16],
                        "url": image_url,
                    })
                if post.get('carousel_media'):
                    for image in post['carousel_media']:
                        image_url = image['image_versions2']['candidates'][0]['url']
                        item['images'].append({
                            "id": hashlib.sha1(image_url.encode('utf-8')).hexdigest()[:16],
                            "url": image_url,
                        })
                user_detail = post['user']
                username_id = user_detail['username']
                item['users'].append({
                    "id": user_detail['id'],
                    "username": username_id,
                    "name": user_detail['full_name'],
                    "description": 'Instagram User',
                    "profileImage": user_detail['profile_pic_url'],
                    "url": f"https://www.instagram.com/{username_id}/",
                })
                items_for_user.append(item)
            self.logger.info(f"Got {len(items_for_user)} posts for user {userid}:{username}")
            page_info = data['page_info']
            has_more = page_info['has_next_page']
            next_key = page_info['end_cursor'] if has_more else None
            default_evade()
            if len(items_for_user) >= ITEM_LIMIT_FOR_SINGLE_USER:
                break
        results += items_for_user
        return results


    def get_post_for_location(self, locationId, results=[]):

        end_cursor = ''
        items_for_location = []
        self.logger.info(f"start grabbing item for location {locationId}")

        while True:

            time.sleep(60)

            top_posts = []

            params = f"""{{"id":"{locationId}","first":50,"after":"{end_cursor}"}}"""
            params = {
                "query_hash": "36bd0f2bf5911908de389b8ceaa3be6d",
                "variables": params
            }
            url = f"""https://www.instagram.com/graphql/query/?{urlparse.urlencode(params)}"""
            default_evade()
            self.driver.get(url)
            response = json.loads(
                self.driver.find_element_by_tag_name("pre").text)

            if response['status'] == "fail":  # error case
                self.logger.error(f"breaking because of error response {url}")
                break

            top_posts += response['data']['location']['edge_location_to_media']['edges']

            for post in top_posts:

                # get post detail
                params = f"""{{"shortcode":"{post['node']['shortcode']}","child_comment_count":3,"fetch_comment_count":40,"parent_comment_count":24,"has_threaded_comments":true}}"""

                item_exist = False
                for i in range(len(results)):
                    if results[i]['id'] == post['node']['shortcode']:
                        item_exist = True
                        break
                if item_exist:
                    self.logger.info(
                        f"item already grabbed1. {post['node']['shortcode']}")
                    continue

                params = {
                    "query_hash": "80d30106288209e3a17722b5f58010f7",
                    "variables": params
                }
                url = f"""https://www.instagram.com/graphql/query/?{urlparse.urlencode(params)}"""
                default_evade()
                self.driver.get(url)
                response2 = json.loads(
                    self.driver.find_element_by_tag_name("pre").text)

                # create item
                item = {
                    "id": post['node']['shortcode'],
                    "url": f"https://www.instagram.com/p/{post['node']['shortcode']}/",
                    "title": "",
                    "likes": 0,
                    "comment": 0,
                    "shares": 0,
                    "images": [],
                    "users": [],
                }
                item['tags'] = [f"Instagram:{locationId}"]

                try:
                    item["title"] = response2['data']['shortcode_media']['edge_media_to_caption']['edges'][0]['node']['text']
                except:
                    self.logger.error(f"Cannot get title for item. {url}")
                try:
                    item["publishedAt"] = int(
                        response2['data']['shortcode_media']['taken_at_timestamp']) * 1000
                except:
                    self.logger.error(f"Cannot get timestamp for item. {url}")
                    continue

                # add images
                image_url = response2['data']['shortcode_media']['display_url']
                item['images'].append({
                    "id": hashlib.sha1(image_url.encode('utf-8')).hexdigest()[:16],
                    "url": image_url,
                })

                # add users
                user_detail = response2['data']['shortcode_media']['owner']
                item['users'].append({
                    "id": user_detail['id'],
                    "username": user_detail['username'],
                    "name": user_detail['full_name'],
                    "description": 'Instagram User',
                    "profileImage": user_detail['profile_pic_url'],
                    "url": f"https://www.instagram.com/{user_detail['username']}/",
                })

                items_for_location.append(item)

                self.logger.info(
                    f"{len(items_for_location)} items grabbed for location {locationId}")
                if len(items_for_location) > ITEM_LIMIT_FOR_SINGLE_LOCATION:
                    break

            if len(items_for_location) > ITEM_LIMIT_FOR_SINGLE_LOCATION:
                break
            if response['data']['location']['edge_location_to_media']['page_info']['has_next_page'] == False:
                break
            end_cursor = response['data']['location']['edge_location_to_media']['page_info']['end_cursor']

        results += items_for_location

        return results


    def search_post(self, keywords, period="24h", search_type="posts", results=[]):

        locationId = None
        locationName = None
        if len(keywords.split(':')) > 1:
            locationId = keywords.split(':')[1]
            locationName = keywords.split(':')[2]
            keywords = keywords.split(':')[0]
            return self.get_post_for_location(locationId, results=[])

        self.logger.info(f"start grabbing item for keyword {keywords}")

        keywords = keywords.replace(' ', '')
        keywords_encoded = quote(f'#{keywords}')
        url = f"https://www.instagram.com/web/search/topsearch/?context=blended&query={keywords_encoded}"
        self.driver.get(url)
        default_evade()
        response = json.loads(self.driver.find_element_by_tag_name("pre").text)
        hashtags = response['hashtags']
        prev_ids = [post['id'] for post in results]
        for hashtag in hashtags:
            hashtag_name = hashtag['hashtag']['name']
            self.logger.info(f"start grabbing item for hashtag {hashtag_name}")
            default_evade()
            keyword_encoded = quote(f'#{hashtag_name}')
            url = f"https://www.instagram.com/api/v1/fbsearch/web/top_serp/?enable_metadata=true&query={keyword_encoded}"
            items_for_hashtag = []
            has_more = True

            while has_more:
                self.logger.info(f"Fetching posts for {url}...")
                res = self.driver.execute_script(f'''
                    const xhr = new XMLHttpRequest();
                    const url = '{url}';
                    xhr.open('GET', url, false);
                    xhr.withCredentials = true;
                    xhr.setRequestHeader('x-requested-with', 'XMLHttpRequest');
                    xhr.setRequestHeader('x-ig-app-id', '936619743392459');
                    xhr.send();
                    return xhr.responseText;
                ''')
                data = json.loads(res)['media_grid']
                sections = data['sections']
                for section in sections:
                    rows = section['layout_content']['medias']
                    for row in rows:
                        post = row['media']
                        post_id = post['code']
                        if post_id in prev_ids:
                            continue
                        prev_ids.append(post_id)
                        caption = post.get('caption')
                        title = caption.get('text') if caption else ''
                        item = {
                            "id": post_id,
                            "url": f"https://www.instagram.com/p/{post_id}/",
                            "title": title,
                            "likes": post['like_count'],
                            "comment": post['comment_count'],
                            "shares": 0,
                            "images": [],
                            "users": [],
                            "publishedAt": post['taken_at'] * 1000,
                        }
                        if post.get('image_versions2'):
                            image_url = post['image_versions2']['candidates'][0]['url']
                            item['images'].append({
                                "id": hashlib.sha1(image_url.encode('utf-8')).hexdigest()[:16],
                                "url": image_url,
                            })
                        if post.get('carousel_media'):
                            for image in post['carousel_media']:
                                image_url = image['image_versions2']['candidates'][0]['url']
                                item['images'].append({
                                    "id": hashlib.sha1(image_url.encode('utf-8')).hexdigest()[:16],
                                    "url": image_url,
                                })
                        user_detail = post['user']
                        username_id = user_detail['username']
                        item['users'].append({
                            "id": user_detail['id'],
                            "username": username_id,
                            "name": user_detail['full_name'],
                            "description": 'Instagram User',
                            "profileImage": user_detail['profile_pic_url'],
                            "url": f"https://www.instagram.com/{username_id}/",
                        })
                        items_for_hashtag.append(item)
                if len(items_for_hashtag) >= ITEM_LIMIT_FOR_SINGLE_HASHTAG:
                    break
                if not data['has_more']:
                    break
                default_evade()
                url = f"https://www.instagram.com/api/v1/fbsearch/web/top_serp/?enable_metadata=true&query={keyword_encoded}&rank_token={data['rank_token']}&next_max_id={data['next_max_id']}"

            results += items_for_hashtag
        return results
