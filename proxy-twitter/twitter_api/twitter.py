"""
Provides twitter api-related code
"""
import hashlib
import logging
import os
import random
import re
import time
import traceback
import urllib
import datetime

from lxml import etree
from .selenium_wrap import SeleniumDriver

logger = logging.getLogger(__name__)

tcaptcha_api_key = os.environ['TCAPTCHA_API_KEY']
# tcaptcha_api_key = "5053e1721ce8ea1e8b63ed739585b0f0"


MAX_RESULTS_PER_KEYWORD = 100
MAX_RESULTS_PER_ACCOUNT = 100


def default_evade():
    """
    A catch-all method to try and evade suspension from Twitter.
    Currenly, just delays the request by a random (bounded) time
    """
    time.sleep(random.randint(5, 15))  # sleep a random duration to try and evade suspention


class Twitter(object):
    """
    Class for accessing Twitter API.
    """

    def __init__(self, username, password, debug=False):

        # logger initialization
        logging.basicConfig(
            level=logging.DEBUG if debug else logging.INFO,
            # filename="twitter-scraper.log",
            # filemode='a',
            # format='%(asctime)s,%(msecs)d %(name)s %(levelname)s %(message)s',
            # datefmt='%H:%M:%S',
            )
        self.logger = logger

        self.logger.info(f"Initializing scraper....")

        self.driver = SeleniumDriver()

        while True:
            try:
                self.driver.get("https://x.com/login")
                time.sleep(3)
                print('logging in....')
                print(self.driver.current_url)
                if self.driver.current_url == 'https://x.com/home':
                    print('login success')
                    break
                # self.driver.fill_element('//input[@autocomplete="username"]', username + '\n', timeout=3)
                # self.driver.fill_element('//input[@autocomplete="current-password"]', password + '\n', timeout=3)

                time.sleep(1)

            except Exception as ex:
                print('error occured')
                print(ex)
                break

        # self.client = Client(debug=debug)
        # self.client._set_session_cookies(self.driver.get_cookies())


    def check_status(self):
        self.driver.execute_script("return 1;")

    def safe_xpath(self, element, xpath, default=''):
        """Helper function to safely extract the first element from an XPath query."""
        print(element)
        result = element.xpath(xpath)
        print(result)
        return result[0] if result else default

    def search_people(self, keywords, filter=None, results=[]):

        print('search_url is:')
        search_url = f"https://x.com/search?q={urllib.parse.quote_plus(keywords)}&src=typed_query&f=user"
        print(search_url)
        # load search page
        logger.info(f"[search_people] search request: {search_url}")
        self.driver.get(search_url)
        self.driver.wait_for_complete_load()
        time.sleep(2)

        # Collect items
        dom = etree.HTML(self.driver.page_source)
        for element in dom.xpath('//div[@aria-label="Timeline: Search timeline"]//div[@data-testid="cellInnerDiv"]//button[@data-testid="UserCell"]'):

            try:
                item = {
                    "id": self.safe_xpath(element, './/span[starts-with(text(), "@")]/text()'),
                    "username": self.safe_xpath(element, './/span[starts-with(text(), "@")]/text()'),
                    "name": self.safe_xpath(element, './/a[@role="link"]//span/span[not(starts-with(text(), "@"))]/text()'),
                    "description": "",  # Assuming this will be populated later
                    "profileImage": self.safe_xpath(element, './/div[contains(@data-testid, "UserAvatar-Container-")]//img/@src'),
                    "url": urllib.parse.urljoin('https://x.com/', self.safe_xpath(element, './/div[contains(@data-testid, "UserAvatar-Container-")]//a/@href')),
                }

                results.append(item)

                logger.info(f"[search_people] {len(results)} users grabbed.")

            except Exception as ex:
                traceback.print_exc()
                print(f"[search_people] Cannot process item.")

        return results


    def get_post_for_people(self, publicId, period="month", limit=None, results=[], pageInfo=None):

        logger.info(f"[get_post_for_people] starting... {publicId}, {period}")
        start_dt = datetime.datetime.today()
        if period == "24h":
            start_dt -= datetime.timedelta(days=1)
        elif period == "week":
            start_dt -= datetime.timedelta(weeks=1)
        elif period == "month":
            start_dt -= datetime.timedelta(days=30)
        elif period == "year":
            start_dt -= datetime.timedelta(days=365)

        search_url = f"https://x.com/{publicId}"

        # load search page
        logger.info(f"[get_post_for_people] search request: {search_url}")
        self.driver.get(search_url)
        default_evade()

        # Collect items
        results_ids = [item['id'] for item in results]
        while True:
            self.driver.wait_for_complete_load()
            default_evade()

            new_items = 0
            dom = etree.HTML(self.driver.page_source)
            for element in dom.xpath('//div[contains(@aria-label, "Timeline: ")]//div[@data-testid="cellInnerDiv"]'):

                # Get Item ID and URL
                try:
                    data_user = element.xpath('.//div[@data-testid="User-Name"]')[0]
                    item_url = urllib.parse.urljoin('https://x.com/', data_user.xpath('.//time/../@href')[0])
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

                    stats = element.xpath('.//div[@role="group"]/@aria-label')[0]
                    likes = re.search(r"(\d+) like", stats)
                    if likes:
                        item["likes"] = int(likes.group(1))
                    comment = re.search(r"(\d+) repl", stats)
                    if comment:
                        item["comment"] = int(comment.group(1))

                    item["title"] = ' '.join(element.xpath('.//div[@data-testid="tweetText"]//text()'))

                    # Get Published At
                    item_date = datetime.datetime.strptime(data_user.xpath('.//time/@datetime')[0], "%Y-%m-%dT%H:%M:%S.%fZ")
                    is_pinned = element.xpath('.//div[text()="Pinned"]')
                    if item_date < start_dt:
                        if is_pinned:
                            continue
                        else:
                            break
                    item["publishedAt"] = int(item_date.replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)

                    # Add user
                    avatar_data = element.xpath('.//div[@data-testid="Tweet-User-Avatar"]')[0]
                    item["users"].append({
                        "id": data_user.xpath('.//span[starts-with(text(), "@")]/text()')[0],
                        "username": data_user.xpath('.//span[starts-with(text(), "@")]/text()')[0],
                        "name": data_user.xpath('.//span/span[not(starts-with(text(), "@"))]/text()')[0],
                        "description": "",
                        "profileImage": avatar_data.xpath('.//img/@src')[0],
                        "url": urllib.parse.urljoin('https://x.com/', avatar_data.xpath('.//a[@role="link"]/@href')[0]),
                    })

                    # Add images
                    for image_url in element.xpath('.//div[@data-testid="tweetPhoto"]/img[@alt="Image"]/@src'):
                        item["images"].append({
                            "id": hashlib.sha1(image_url.encode('utf-8')).hexdigest()[:16],
                            "url": image_url,
                        })


                    results.append(item)

                    results_ids.append(item_id)
                    new_items += 1

                    logger.info(f"[get_post_for_people] {len(results)} items grabbed. {item_id}")

                except Exception as ex:
                    traceback.print_exc()
                    print(f"[get_post_for_people] Cannot process item: {item_url}")

            if new_items == 0 or len(results) > MAX_RESULTS_PER_ACCOUNT: break

            # Scroll to bottom
            self.driver.move_to_element('//div[contains(@aria-label, "Timeline: ")]//div[@data-testid="cellInnerDiv"][last()]', timeout=10)

        return results


    def search_post(self, keywords, period="24h", limit=None, results=[]):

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

        search_url = f"https://x.com/search?q={urllib.parse.quote_plus(keywords)}&src=typed_query&f=live"

        # load search page
        logger.info(f"[search_post] search request: {search_url}")
        self.driver.get(search_url)
        default_evade()

        # Collect items
        results_ids = [item['id'] for item in results]
        while True:
            self.driver.wait_for_complete_load()
            default_evade()

            new_items = 0
            dom = etree.HTML(self.driver.page_source)
            for element in dom.xpath('//div[@aria-label="Timeline: Search timeline"]//div[@data-testid="cellInnerDiv"]'):

                # Get Item ID and URL
                try:
                    data_user = element.xpath('.//div[@data-testid="User-Name"]')[0]
                    item_url = urllib.parse.urljoin('https://x.com/', data_user.xpath('.//time/../@href')[0])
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

                    stats = element.xpath('.//div[@role="group"]/@aria-label')[0]
                    likes = re.search(r"(\d+) like", stats)
                    if likes:
                        item["likes"] = int(likes.group(1))
                    comment = re.search(r"(\d+) repl", stats)
                    if comment:
                        item["comment"] = int(comment.group(1))

                    item["title"] = ' '.join(element.xpath('.//div[@data-testid="tweetText"]//text()'))

                    # Get Published At
                    item_date = datetime.datetime.strptime(data_user.xpath('.//time/@datetime')[0], "%Y-%m-%dT%H:%M:%S.%fZ")
                    if item_date < start_dt: break
                    item["publishedAt"] = int(item_date.replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)

                    # Add user
                    avatar_data = element.xpath('.//div[@data-testid="Tweet-User-Avatar"]')[0]
                    item["users"].append({
                        "id": data_user.xpath('.//span[starts-with(text(), "@")]/text()')[0],
                        "username": data_user.xpath('.//span[starts-with(text(), "@")]/text()')[0],
                        "name": data_user.xpath('.//span/span[not(starts-with(text(), "@"))]/text()')[0],
                        "description": "",
                        "profileImage": avatar_data.xpath('.//img/@src')[0],
                        "url": urllib.parse.urljoin('https://twitter.com/', avatar_data.xpath('.//a[@role="link"]/@href')[0]),
                    })

                    # Add images
                    for image_url in element.xpath('.//div[@data-testid="tweetPhoto"]/img[@alt="Image"]/@src'):
                        item["images"].append({
                            "id": hashlib.sha1(image_url.encode('utf-8')).hexdigest()[:16],
                            "url": image_url,
                        })


                    results.append(item)

                    results_ids.append(item_id)
                    new_items += 1

                    logger.info(f"[search_post] {len(results)} items grabbed. {item_id}")

                except Exception as ex:
                    traceback.print_exc()
                    print(f"[search_post] Cannot process item: {item_url}")

            if new_items == 0 or len(results) > MAX_RESULTS_PER_KEYWORD: break

            # Scroll to bottom
            self.driver.move_to_element('//div[@aria-label="Timeline: Search timeline"]//div[@data-testid="cellInnerDiv"][last()]', timeout=10)

        return results
