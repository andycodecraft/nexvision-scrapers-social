"""
Provides tiktok api-related code
"""
import hashlib
import json
import logging
import os
import pickle
import random
import re
import time
import traceback
import urllib
import datetime

from lxml import etree
import requests
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.command import Command

from .selenium_wrap import SeleniumDriver

logger = logging.getLogger(__name__)

tcaptcha_api_key = os.environ['TCAPTCHA_API_KEY']
# tcaptcha_api_key = "5053e1721ce8ea1e8b63ed739585b0f0"


MAX_RESULTS_PER_KEYWORD = 100
MAX_RESULTS_PER_ACCOUNT = 100
DOWNLOAD_PATH = '/mnt/media'


def default_evade():
    """
    A catch-all method to try and evade suspension from Tiktok.
    Currenly, just delays the request by a random (bounded) time
    """
    time.sleep(random.randint(15, 25))  # sleep a random duration to try and evade suspention


def get_number_from_text(text):
    res = re.search("[0-9.,]+[KM]?", text).group(0)
    res = res.replace(",", "")
    if res.endswith("K"):
        res = int(float(res[:-1]) * 1000)
    elif res.endswith("M"):
        res = int(float(res[:-1]) * 1000000)
    else:
        res = int(res)
    return res


def download_image(url):
    response = requests.get(url)
    if response.status_code == 200:
        filename = 'tiktok/' + hashlib.sha1(url.encode('utf-8')).hexdigest()[:16]
        with open(os.path.join(DOWNLOAD_PATH, filename), 'wb') as file:
            file.write(response.content)
        logger.info(f"Image downloaded and saved as {filename}")
        return f"https://social.nexvisionlab.com/media/crawler/{filename}"
    else:
        logger.error(f"Failed to download image. Status code: {response.status_code}")
    return url


class Tiktok(object):
    """
    Class for accessing Tiktok API.
    """

    def __init__(self, username, password, debug=False):

        # logger initialization
        logging.basicConfig(level=logging.DEBUG if debug else logging.INFO)
        self.logger = logger

        self.driver = SeleniumDriver()

        while True:
            try:
                self.driver.get('https://www.tiktok.com/login/phone-or-email/email')
                default_evade()
                time.sleep(5)
                current_url = self.driver.current_url
                self.logger.info(f"[Init] Current URL: {current_url}")
                if 'foryou' in current_url:
                    self.logger.info("[Init] Already logged in.")
                    break
                self.driver.fill_element('//input[@name="username"]', username, timeout=3)
                self.driver.fill_element('//input[@type="password"]', password, timeout=3)
                self.driver.click_element('//button[@type="submit"]', timeout=3)
                time.sleep(5)

                timeout = 600
                while timeout > 0:
                    if 'foryou' in self.driver.current_url:
                        self.logger.info("[Init] Login successful.")
                        break
                    time.sleep(5)
                    timeout -= 5
                if 'Maximum number of attempts reached. Try again later.' in self.driver.page_source:
                    self.logger.error("[Init] Maximum number of attempts reached. Try again later.")
                    time.sleep(600)
                while self.driver.check_element_if_located('//div[@id="captcha_container"]/*'):
                    self.logger.error(f"[Init] Showing captcha ...")
                    time.sleep(30)
                default_evade()
            except Exception as ex:
                self.logger.error(f"[Init] Error: {ex}")
                break
        self.logger.info("[Init] Tiktok API initialized.")

    def check_status(self):
        self.driver.execute_script("return 1;")

    def search_people(self, keywords, limit=5):

        search_url = f"https://www.tiktok.com/search/user?q={urllib.parse.quote_plus(keywords)}"

        results = []

        # load search page
        logger.info(f"[search_people] search request: {search_url}")
        self.driver.get(search_url)
        self.driver.wait_for_complete_load()
        time.sleep(8)

        # Collect items
        dom = etree.HTML(self.driver.page_source)
        for element in dom.xpath('//div[@data-e2e="search-user-container"]'):

            try:
                item = {
                    "id": element.xpath('.//p[@data-e2e="search-user-unique-id"]/text()')[0],
                    "username": element.xpath('.//p[@data-e2e="search-user-unique-id"]/text()')[0],
                    "name": element.xpath('.//p[@data-e2e="search-user-unique-id"]/text()')[0],
                    "description": "",
                    "profileImage": element.xpath('.//img[contains(@class, "-ImgAvatar")]/@src')[0],
                    "url": 'https://www.tiktok.com/@' + element.xpath('.//p[@data-e2e="search-user-unique-id"]/text()')[0],
                }

                results.append(item)

                logger.info(f"[search_people] {len(results)} users grabbed.")

            except Exception as ex:
                traceback.print_exc()
                print(f"[search_people] Cannot process item.")

        return results


    def get_post_for_people(self, profileId, period="24h", limit=50):

        logger.info(f"[get_post_for_people] starting... {profileId}")
        start_dt = datetime.datetime.today()
        if period == "24h":
            start_dt -= datetime.timedelta(days=1)
        elif period == "week":
            start_dt -= datetime.timedelta(weeks=1)
        elif period == "month":
            start_dt -= datetime.timedelta(days=30)
        elif period == "year":
            start_dt -= datetime.timedelta(days=365)
        end_dt = datetime.datetime.today() + datetime.timedelta(days=1)

        search_url = f"https://www.tiktok.com/@{profileId}"
        results = []

        # load search page
        logger.info(f"[get_post_for_people] search request: {search_url}")
        self.driver.get(search_url)
        default_evade()

        # scroll down
        result_cnt = 1
        while result_cnt < len(self.driver.find_elements(By.XPATH, '//div[@data-e2e="user-post-item-list"]//div[contains(@class, "DivItemContainerV2")]')):
            self.driver.move_to_element(f'//div[@data-e2e="user-post-item-list"]//div[contains(@class, "DivItemContainerV2")][{result_cnt}]')
            logger.info(f"[get_post_for_people] scrolling down ... {result_cnt}")
            if len(results) > MAX_RESULTS_PER_ACCOUNT: break
            result_cnt += 3
            time.sleep(5)
        default_evade()

        # Collect items
        results_ids = [item['id'] for item in results]

        new_items = 0
        dom = etree.HTML(self.driver.page_source)
        for element in dom.xpath('//div[@data-e2e="user-post-item-list"]//div[contains(@class, "DivItemContainerV2")]'):

            # Get Item ID and URL
            try:
                item_url = element.xpath('.//div[@data-e2e="user-post-item-desc"]/a/@href')[0]
                item_id = item_url.split('/')[-1]
            except Exception as ex:
                traceback.print_exc()
                print(f"[get_post_for_people] Cannot get item ID")
                continue

            if item_id in results_ids: continue

            try:
                item = {
                    "id": item_id,
                    "url": item_url,
                    "title": "",
                    "likes": 0,
                    "comment": 0,
                    "images": [],
                    "users": [],
                }

                item["title"] = ' '.join(element.xpath('.//a[contains(@class, "AMetaCaptionLine")]/@title'))
                item["likes"] = get_number_from_text(' '.join(element.xpath('.//strong[@data-e2e="video-views"]/text()')))
                item["comment"] = 0

                # Get Published At
                item_date = datetime.datetime.now()
                # if item_date < start_dt: break
                item["publishedAt"] = int(item_date.replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)

                # Add user
                item["users"].append({
                    "id": profileId,
                    "username": profileId,
                    "name": profileId,
                    "description": "",
                    "profileImage": download_image(dom.xpath('//img[contains(@class, "-ImgAvatar")]/@src')[0]),
                    "url": 'https://www.tiktok.com/@' + profileId,
                })

                # Add images
                image_urls = set()
                for image_url_set in element.xpath('.//picture/source/@srcset') + element.xpath('.//picture/img/@srcset'):
                    for image_url in image_url_set.split():
                        try:
                            if image_url not in image_urls: image_urls.add(image_url)
                            else: continue
                            item["images"].append({
                                "id": hashlib.sha1(image_url.encode('utf-8')).hexdigest()[:16],
                                "url": download_image(image_url),
                            })
                        except Exception as e:
                            logger.error(f"An error occurred in image download: {str(e)}")

                results.append(item)

                results_ids.append(item_id)
                new_items += 1

                logger.info(f"[get_post_for_people] {len(results)} items grabbed. {item_id}")

            except Exception as ex:
                traceback.print_exc()
                print(f"[get_post_for_people] Cannot process item: {item_url}")

        return results


    def search_post(self, keywords, period="24h", limit=50):

        logger.info(f"[search_post] starting... {keywords}, {period}")
        start_dt = datetime.datetime.today()
        if period == "24h":
            start_dt -= datetime.timedelta(days=1)
        elif period == "week":
            start_dt -= datetime.timedelta(weeks=1)
        elif period == "month":
            start_dt -= datetime.timedelta(days=30)
        elif period == "year":
            start_dt -= datetime.timedelta(days=365)
        end_dt = datetime.datetime.today() + datetime.timedelta(days=1)

        search_url = f"https://www.tiktok.com/search/video?q={urllib.parse.quote_plus(keywords)}"
        results = []

        # load search page
        logger.info(f"[search_post] search request: {search_url}")
        self.driver.get(search_url)
        default_evade()

        # scroll down
        result_cnt = 1
        while result_cnt < len(self.driver.find_elements(By.XPATH, '//div[@data-e2e="search_video-item-list"]//div[contains(@class, "DivItemContainerForSearch")]')):
            self.driver.move_to_element(f'//div[@data-e2e="search_video-item-list"]//div[contains(@class, "DivItemContainerForSearch")][{result_cnt}]')
            logger.info(f"[search_post] scrolling down ... {result_cnt}")
            if len(results) > MAX_RESULTS_PER_KEYWORD: break
            result_cnt += 3
            time.sleep(5)
        default_evade()

        # Collect items
        results_ids = [item['id'] for item in results]

        for i in range(len(self.driver.find_elements(By.XPATH, '//div[@data-e2e="search_video-item-list"]//div[contains(@class, "DivItemContainerForSearch")]'))):
            if i % 3 == 1: self.driver.move_to_element(f'//div[@data-e2e="search_video-item-list"]//div[contains(@class, "DivItemContainerForSearch")][{i}]')

        new_items = 0
        dom = etree.HTML(self.driver.page_source)
        for element in dom.xpath('//div[@data-e2e="search_video-item-list"]//div[contains(@class, "DivItemContainerForSearch")]'):

            # Get Item ID and URL
            try:
                item_url = element.xpath('.//div[@data-e2e="search_video-item"]/div/div/a/@href')[0]
                item_id = item_url.split('/')[-1]
            except Exception as ex:
                traceback.print_exc()
                print(f"[search_post] Cannot get item ID")
                continue

            if item_id in results_ids: continue

            try:
                item = {
                    "id": item_id,
                    "url": item_url,
                    "title": "",
                    "likes": 0,
                    "comment": 0,
                    "images": [],
                    "users": [],
                }

                item["title"] = ' '.join(element.xpath('.//div[@data-e2e="search-card-video-caption"]/div//text()'))
                item["likes"] = get_number_from_text(' '.join(element.xpath('.//div[@data-e2e="search-card-like-container"]/strong/text()')))
                item["comment"] = 0

                # Get Published At
                date_str = element.xpath('.//div[contains(@class, "-DivTimeTag")]/text()')[0].strip()
                try:
                    if date_str.endswith('d ago'): item_date = datetime.datetime.now() - datetime.timedelta(days=int(date_str[:-5]))
                    elif date_str.endswith('w ago'): item_date = datetime.datetime.now() - datetime.timedelta(days=int(date_str[:-5])*7)
                    else: item_date = datetime.datetime.strptime(date_str, "%Y-%m-%d")
                except ValueError:
                    date_str = f"{datetime.datetime.now().year}-{date_str}"
                    item_date = datetime.datetime.strptime(date_str, "%Y-%m-%d")
                # if item_date < start_dt: break
                item["publishedAt"] = int(item_date.replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)

                # Add user
                item["users"].append({
                    "id": element.xpath('.//p[@data-e2e="search-card-user-unique-id"]/text()')[0],
                    "username": element.xpath('.//p[@data-e2e="search-card-user-unique-id"]/text()')[0],
                    "name": element.xpath('.//p[@data-e2e="search-card-user-unique-id"]/text()')[0],
                    "description": "",
                    "profileImage": download_image(element.xpath('.//img[contains(@class, "-ImgAvatar")]/@src')[0]),
                    "url": 'https://www.tiktok.com/@' + element.xpath('.//p[@data-e2e="search-card-user-unique-id"]/text()')[0],
                })

                # Add images
                image_urls = set()
                for image_url_set in element.xpath('.//picture/source/@srcset') + element.xpath('.//picture/img/@srcset'):
                    for image_url in image_url_set.split():
                        try:
                            if image_url not in image_urls: image_urls.add(image_url)
                            else: continue
                            item["images"].append({
                                "id": hashlib.sha1(image_url.encode('utf-8')).hexdigest()[:16],
                                "url": download_image(image_url),
                            })
                        except Exception as e:
                            logger.error(f"An error occurred in image download: {str(e)}")

                results.append(item)

                results_ids.append(item_id)
                new_items += 1

                logger.info(f"[search_post] {len(results)} items grabbed. {item_id}")

            except Exception as ex:
                traceback.print_exc()
                print(f"[search_post] Cannot process item: {item_url}")

        return results
