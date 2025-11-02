"""
Provides amazon api-related code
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
import dateparser
from lxml import etree
import requests
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.command import Command

from .selenium_wrap import SeleniumDriver

logger = logging.getLogger(__name__)

tcaptcha_api_key = os.environ['TCAPTCHA_API_KEY']
# tcaptcha_api_key = "5053e1721ce8ea1e8b63ed739585b0f0"


MAX_ITEMS_PER_KEYWORD = 30
MAX_PAGES_PER_ITEM = 5
DOWNLOAD_PATH = '/mnt/media'


def default_evade():
    """
    A catch-all method to try and evade suspension from Amazon.
    Currenly, just delays the request by a random (bounded) time
    """
    time.sleep(random.randint(10, 20))  # sleep a random duration to try and evade suspention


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


class Amazon(object):
    """
    Class for accessing Amazon API.
    """

    def __init__(self, debug=False):

        # logger initialization
        logging.basicConfig(level=logging.DEBUG if debug else logging.INFO)
        self.logger = logger

        self.driver = SeleniumDriver()

        self.driver.get("https://www.amazon.com/")
        default_evade()


    def check_status(self):
        self.driver.execute_script("return 1;")


    def handle_error_page(self):

        for _ in range(10):

            if 'Sorry! Something went wrong on our end' in self.driver.page_source:
                logger.error("Error Screen: Something went wrong on our end")
                time.sleep(3)
                self.driver.refresh()
                self.driver.wait_for_complete_load()
                default_evade()

            if not self.driver.check_element_if_located('//div[@id="a-page"]'):
                logger.error("Error Screen: No idea")
                time.sleep(3)
                self.driver.refresh()
                self.driver.wait_for_complete_load()
                default_evade()

            break


    def search_people(self, keywords, limit=5):

        raise Exception("Not implemented")


    def get_post_for_people(self, profileId, period="24h", limit=50):

        raise Exception("Not implemented")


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

        search_url = f"https://www.amazon.com/s?k={urllib.parse.quote_plus(keywords)}"
        results = []

        # load search page
        logger.info(f"[search_post] search request: {search_url}")
        self.driver.get(search_url)
        self.driver.wait_for_complete_load()
        default_evade()
        self.handle_error_page()

        # Collect items
        dom = etree.HTML(self.driver.page_source)
        item_ids = dom.xpath('//div[@data-component-type="s-search-result"]/@data-asin')

        # Collect reviews
        for item_id in item_ids[:MAX_ITEMS_PER_KEYWORD]:
            for page in range(MAX_PAGES_PER_ITEM):
                item_url = f"https://www.amazon.com/product-reviews/{item_id}/?reviewerType=all_reviews&sortBy=recent&pageNumber={page+1}"
                logger.info(f"[search_post] item request: {item_url}")
                self.driver.get(item_url)
                self.driver.wait_for_complete_load()
                default_evade()
                self.handle_error_page()

                # Parse item page
                dom = etree.HTML(self.driver.page_source)

                new_review_cnt = 0
                datetime_exceeded = False

                for element in dom.xpath('//div[@data-hook="review"]'):

                    try:
                        review_id = element.attrib['id']
                        review_url = f"https://www.amazon.com/gp/customer-reviews/{review_id}"
                    except Exception as ex:
                        traceback.print_exc()
                        logger.error(f"[search_post] Cannot get review ID")
                        continue

                    try:
                        review = {
                            'id': review_id,
                            'url': review_url,
                            'title': '',
                            'likes': 0,
                            'comments': 0,
                            'images': [],
                            'users': [],
                        }

                        review['title'] = ' '.join(element.xpath('.//a[@data-hook="review-title"]/span/text()') + element.xpath('.//span[@data-hook="review-body"]/span/text()'))
                        stars_text = element.xpath('.//i[@data-hook="review-star-rating"]/span/text()')[0]
                        review['stars'] = int(float(stars_text.split()[0]))

                        # Get published at
                        published_at_text = element.xpath('.//span[@data-hook="review-date"]/text()')[0]
                        review_date = dateparser.parse(published_at_text.split(' on ')[-1])
                        if review_date < start_dt:
                            datetime_exceeded = True
                            break
                        review['publishedAt'] = int(review_date.replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)

                        # Add user
                        user_url = element.xpath('.//div[@data-hook="genome-widget"]/a/@href')[0]
                        user_url = user_url.split('/ref=')[0]
                        review['users'].append({
                            'id': user_url.split('/')[-1],
                            'username': element.xpath('.//div[@data-hook="genome-widget"]/a[@href]//span[@class="a-profile-name"]/text()')[0].strip(),
                            'name': element.xpath('.//div[@data-hook="genome-widget"]/a[@href]//span[@class="a-profile-name"]/text()')[0].strip(),
                            'description': 'Amazon User',
                            'profileImage': element.xpath('.//div[@data-hook="genome-widget"]/a[@href]//div[@class="a-profile-avatar"]/img/@data-src')[0],
                            'url': urllib.parse.urljoin(item_url, user_url),
                        })

                        # Add images
                        for image_url in element.xpath('.//div[@class="review-image-tile-section"]//img/@src'):
                            image_url = image_url.replace('_SY88.jpg', '_SL1600_.jpg')
                            image_id = image_url.split('/')[-1].split('.')[0]
                            review['images'].append({
                                'id': image_id,
                                'url': image_url,
                            })

                        results.append(review)
                        new_review_cnt += 1

                    except Exception as ex:
                        traceback.print_exc()
                        logger.error(f"[search_post] Cannot process review: {review['url']}")

                logger.info(f"[search_post] {len(results)} reviews grabbed. {review['id']}")
                if new_review_cnt == 0 or datetime_exceeded is True: break

        return results
