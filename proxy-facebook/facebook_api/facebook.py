"""
Provides facebook api-related code
"""
import base64
import datetime
import hashlib
import json
import logging
import os
import pickle
import random
import operator
import re
import sys
import time
import traceback
import urllib
import urllib.parse as urlparse
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse, unquote_plus

import dateparser
import requests
from facebook_api.selenium_wrap import SeleniumDriver
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

logging.basicConfig(
    level=logging.INFO,
    # filename="facebook-scraper.log",
    # filemode='a',
    # format='%(asctime)s,%(msecs)d %(name)s %(levelname)s %(message)s',
    # datefmt='%H:%M:%S',
    )
logger = logging.getLogger(__name__)

tcaptcha_api_key = os.environ['TCAPTCHA_API_KEY']
# tcaptcha_api_key = "5053e1721ce8ea1e8b63ed739585b0f0"

reaction_limit = 100


def default_evade():
    """
    A catch-all method to try and evade suspension from Facebook.
    Currenly, just delays the request by a random (bounded) time
    """
    time.sleep(random.randint(15, 25))  # sleep a random duration to try and evade suspention


def parse_datetime(text):
    current_year = datetime.now().year
    now_time = int(time.time() * 1000)
    try:
        if 'Just now' in text:
            return now_time
        elif text.endswith('m'):
            return int(time.time() * 1000) - int(text.split('m')[0]) * 60 * 1000
        elif text.endswith('h'):
            return int(time.time() * 1000) - int(text.split('h')[0]) * 60 * 60 * 1000
        elif ' at ' in text:
            text = text.replace(' at ', f' {current_year} ')
            return int(datetime.strptime(text, '%B %d %Y %I:%M %p').timestamp() * 1000)
        elif ', ' in text:
            text = text.replace(', ', ' ')
            return int(datetime.strptime(text, '%B %d %Y').timestamp() * 1000)
        else:
            text += f' {current_year}'
            return int(datetime.strptime(text, '%b %d %Y').timestamp() * 1000)
    except:
        return now_time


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


def get_url_from_text(text):
    url = re.search("(?P<url>https?://[^\s]+)", text).group("url")
    if url.endswith('")'):
        url = url[:-2]
    return url


def if_valid_image(url):
    if not url:
        return False
    # if "https://scontent-lax" in url: # https://scontent-lax3-2.xx.fbcdn.net
    #     return False
    if "https://static.xx.fbcdn.net" in url: # https://static.xx.fbcdn.net
        return False
    return True



class Facebook(object):
    """
    Class for accessing Facebook API.
    """

    def __init__(self, username, password, debug=False):
        # logger.info("This is breaking intential until all API endpoints are fixed")
        # exit(0)

        # logger initialization
        logging.basicConfig(level=logging.DEBUG if debug else logging.INFO)
        self.logger = logger

        self.driver = SeleniumDriver()
        self.wait = WebDriverWait(self.driver, 10)

        self.logger.info(f"Logging in as {username}")
        while True:
            try:
                time.sleep(5)
                self.driver.get("https://www.facebook.com/login")
                default_evade()
                self.logger.info(f"Response URL: {self.driver.current_url}")
                current_url = self.driver.current_url
                if '/home' in current_url:
                    break
                # username_box = self.driver.find_element_by_xpath("//input[@id='email']")
                # username_box.clear()
                # username_box.send_keys(username)
                # default_evade()
                # password_box = self.driver.find_element_by_xpath("//input[@name='pass']")
                # password_box.clear()
                # password_box.send_keys(password)
                # password_box.send_keys(Keys.ENTER)
                # default_evade()

                # try:
                #     sitekey_box = self.driver.find_element_by_xpath("//input[@name='captchaSiteKey']")
                #     sitekey = sitekey_box.get_attribute("value")
                #     self._bypass_challenge(sitekey)
                # except Exception as ex:
                #     print(f"Error2: {ex}")
                #     pass
            except Exception as ex:
                print(f"Error3: {ex}")
                break
        self.logger.info(f"Successfully logged in to Facebook!!!")


    def check_status(self):
        self.driver.execute_script("return 1;")


    def _bypass_challenge(self, sitekey):
        self.logger.info("Bypassing Challenge.....")

        api_key = tcaptcha_api_key
        form = {"method": "userrecaptcha",
                "googlekey": sitekey,
                "key": api_key,
                "pageurl": self.driver.current_url,
                "json": 1}
        response = requests.post('http://2captcha.com/in.php', data=form)
        request_id = response.json()['request']

        url = f"http://2captcha.com/res.php?key={api_key}&action=get&id={request_id}&json=1"

        status = 0
        while not status:
            res = requests.get(url)
            if res.json()['status']==0:
                time.sleep(3)
            else:
                requ = res.json()['request']
                js = f'document.getElementsByName("captchaUserResponseToken")[0].value="{requ}";'
                self.driver.execute_script(js)
                check_form = self.driver.find_element_by_xpath("//form[@id='captcha-challenge']")
                check_form.submit()
                status = 1


    def extract_user_data(self, main):
        profile_url = main.get_attribute('href')
        user_id = None
        if '/profile.php?id=' in profile_url:
            user_id = profile_url.split('=', 1)[1].split('&', 1)[0]
        else:
            user_id = profile_url.split('facebook.com/', 1)[1].split('?', 1)[0]
        fullName = main.get_attribute('aria-label').replace('Profile picture of ', '')
        pfp = main.find_element(By.XPATH, './div').get_attribute('outerHTML')
        if pfp:
            pfp = re.search(r'xlink:href="(.+?)"', pfp).group(1)
        return {
            "id": user_id,
            "username": fullName,
            "name": fullName,
            "description":  '',
            "profileImage": pfp,
            "url": f"https://m.facebook.com/profile.php?id={user_id}",
        }


    def get_user_objects(self):

        logger.info(f"[get_user_objects] starting... {self.driver.current_url}")

        results = []
        for sec in range(100):
            time.sleep(0.1)

            # get user detail
            try:
                self.driver.find_element_by_xpath('//div[@id="m-timeline-cover-section"]//div/i[contains(@class, "profpic")]') # type 1
                try:
                    jsonObj = json.loads(self.driver.find_element_by_xpath('//div[contains(@data-store, "profile_id")]').get_attribute('data-store'))
                    user_id = str(jsonObj["hq-profile-logging"]["profile_id"])
                    fullName = self.driver.find_element_by_xpath('//div[@id="m-timeline-cover-section"]//div[@id="cover-name-root"]/h3').text
                    results.append({
                        "id": user_id,
                        "username": fullName,
                        "name": fullName,
                        "description":  '',
                        "profileImage": get_url_from_text(self.driver.find_element_by_xpath('//div[@id="m-timeline-cover-section"]//div/i[contains(@class, "profpic")]').value_of_css_property("background-image")),
                        "url": f"https://m.facebook.com/profile.php?id={user_id}",
                        "type": "user-1",
                    })
                    break
                except Exception as ex:
                    traceback.print_exc()
                    logger.error(f"[get_user_objects] user url-1: {self.driver.current_url}")
                    logger.error(ex)
            except:
                pass

            try:
                self.driver.find_element_by_xpath('//div[@id="msite-pages-header-contents"]//div[@aria-label="Profile photo"]/img') # type 2
                try:
                    user_id = self.driver.current_url.split("/")[3] # ['https:', '', 'm.facebook.com', 'unicef', '']
                    fullname = self.driver.find_element_by_xpath('//div[@id="msite-pages-header-contents"]//div[@aria-label="Profile photo"]/img/../../following-sibling::div/div/div/div').text
                    results.append({
                        "id": user_id,
                        "username": fullname,
                        "name": fullname,
                        "description":  self.driver.find_element_by_xpath('//div[@id="msite-pages-header-contents"]//div[@aria-label="Profile photo"]/img/../../following-sibling::div/div/following-sibling::div/div/div').text,
                        "profileImage": self.driver.find_element_by_xpath('//div[@id="msite-pages-header-contents"]//div[@aria-label="Profile photo"]/img').get_attribute("src"),
                        "url": f"https://m.facebook.com/{user_id}",
                        "type": "user-2"
                    })
                    break
                except Exception as ex:
                    traceback.print_exc()
                    logger.error(f"[get_user_objects] user url-2: {self.driver.current_url}")
                    logger.error(ex)
            except:
                pass

            if len(results) != 0:
                break

        if len(results) == 0:
            traceback.print_exc()
            logger.error(f"[get_user_objects] Cannot find user... {self.driver.current_url}")

        return results


    def search_people(self, keywords, limit=5):
        logger.info(f"[search_people] starting ... {keywords}")
        results = []
        params = {
            'q': keywords,
        }
        for source in ['pages', 'people']:
            search_url = f"https://m.facebook.com/search/{source}/?{urllib.parse.urlencode(params)}"
            self.driver.get(search_url)
            default_evade()
            count = 0
            last_height = self.driver.execute_script("return document.body.scrollHeight")
            while count < limit:
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                logger.info("[search_people] scrolling down...")
                for _ in range(10):
                    time.sleep(0.5)
                    new_height = self.driver.execute_script("return document.body.scrollHeight")
                    if new_height != last_height:
                        break
                count = len(self.driver.find_elements(By.XPATH, '//div[@role="feed"]/div'))
                if count >= limit:
                    break
                if new_height == last_height:
                    break
                last_height = new_height
            accounts = self.driver.find_elements(By.XPATH, '//div[@role="feed"]/div')
            count = 0
            for account in accounts:
                a_href = account.find_element(By.XPATH, './/a[@role="link"]')
                profile = self.extract_user_data(a_href)
                profile['type'] = source
                results.append(profile)
                count += 1
                if count >= limit:
                    break
            default_evade()
        results = sorted(results, key=lambda k: k['name'])
        return results


    def search_location(self, searchWord, locationWord):
        logger.info(f"[search_location] starting ... {searchWord}, {locationWord}")
        params = {
            'q': searchWord,
        }
        search_url = f"https://www.facebook.com/search/posts/?{urllib.parse.urlencode(params)}"
        # load page
        if self.driver.current_url != search_url:
            self.driver.get(search_url)
        # do search
        while True:
            try: # click Post tab
                self.driver.find_element_by_xpath('//div[@data-visualcompletion="ignore-dynamic" and contains(., "Posts")]').click()
            except Exception as ex:
                logger.error(f"Error1: {ex}")
                self.driver.get(search_url)
                pass
            try: # click Tagged Location tab
                self.driver.find_element_by_xpath('//div[@aria-haspopup="listbox" and (contains(., "Tagged Location") or contains(., "Tagged location"))]').click()
            except Exception as ex:
                logger.error(f"Error2: {ex}")
                self.driver.get(search_url)
                pass
            try: # fill location word
                inputElement = self.driver.find_element_by_xpath('//input[@placeholder="Choose a Location..." or @placeholder="Choose a location..."]')
                # clear input
                while len(inputElement.get_attribute('value')):
                    inputElement.send_keys(Keys.DELETE)
                    inputElement.send_keys(Keys.BACKSPACE)
                # fill input
                inputElement.send_keys(locationWord)
                while True:
                    if len(self.driver.find_elements_by_xpath('//ul[contains(@aria-label, "suggested search")]')):
                        results = []
                        for locationElement in self.driver.find_elements_by_xpath('//ul[contains(@aria-label, "suggested search")]/li'):
                            locationId = locationElement.get_attribute('id')
                            locationImage = locationElement.find_element_by_xpath('.//img').get_attribute('src')
                            locationName = locationElement.find_element_by_xpath('.//span/span').get_attribute('innerHTML').strip()
                            logger.info(f"[search_location] Location searched: {locationId}, {locationName}, {locationImage}")
                            results.append({
                                'id': locationId,
                                'name': locationName,
                                'image': locationImage,
                            })
                        return results
                    if len(self.driver.find_elements_by_xpath("""//span[contains(., "We couldn't find anything for")]""")) > 0:
                        logger.info(f"[search_location] No results.")
                        return []
                    logger.info(f"[search_location] Delaying1 ...")
                    time.sleep(1)
            except Exception as ex:
                traceback.print_exc()
                logger.error(f"Error3: {ex}")
                self.driver.get(search_url)
                pass
            logger.info(f"[search_location] Delaying2 ...")
            time.sleep(1)


    def get_post_for_people(self, profileId, limit=50, results=[]):

        if re.fullmatch('[0-9]{15}', profileId):
            profileUrl = f"https://m.facebook.com/profile.php?id={profileId}"
        else:
            profileUrl = f"https://m.facebook.com/{profileId}"
        logger.info(f"[get_post_for_people] starting... {profileUrl}")

        # open profile page
        self.driver.get(profileUrl)
        default_evade()

        # scroll down
        # Get scroll height
        last_height = self.driver.execute_script("return document.body.scrollHeight")
        while True:
            # Scroll down to bottom
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            logger.info("[get_post_for_people] scrolling down...")
            # check limit
            if len(self.driver.find_elements_by_xpath('//a[@aria-label="Open story"]')) > limit:
                logger.info(f"[get_post_for_people] limit({limit}) reached.")
                break
            # Calculate new scroll height and compare with last scroll height
            for sec in range(60):
                time.sleep(0.5)
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                if new_height != last_height:
                    break
            if new_height == last_height:
                break
            last_height = new_height

        # find story links
        link_objects = self.driver.find_elements_by_xpath('//a[@aria-label="Open story"]')
        link_lists = []
        for link_object in link_objects:
            if link_object.get_attribute("href") not in link_lists:
                link_lists.append(link_object.get_attribute("href"))
        logger.info(f"[get_post_for_people] {len(link_lists)} stories searched...")

        # link_lists = [
        #     "https://m.facebook.com/story.php?story_fbid=10158659846134002&id=68793499001",
        #     "https://m.facebook.com/story.php?story_fbid=10157798986842452&id=38245492451&__xts__%5B0%5D=12.Abpv3NEHSDtx8aFCphvVDHJHFPMT2-ijmH_wldHtuVHksFjzFUgqWKKLFj7zLErRUGEsXuRI6jd2AvkzLy7QzjsMsLQ6EzLTM1JTTCX4PuCWbNNcv8XgOs6MUNnfPfqfrTBb-4sXkKYTi_uyd1f5A5JveIQQJt3PoC9a583nRlSFLavv00S_V9ivQfJSyDir4KivDIS7I_VAwAxNjksvpgUOxsqHc6XZkZRbF8Awes3he5-3-TR3hBzUJMxmjGXoBOtc1boqmQQ1nMVKqo5gFcHe14JnlYIPmC3BRRsgMz0fzGdWvwZuvmNghvpupW32NC0&__tn__=%2As%2As",
        # ]
        # visit stories one by one
        for story_url in link_lists:

            logger.info(f"[get_post_for_people] Getting... {story_url}")
            self.driver.get(story_url)
            default_evade()
            try:
                if '/groups/' in story_url and '/permalink/' in story_url:
                    item_id = story_url.split('/')[6]
                else:
                    parsed = urlparse(story_url)
                    item_id = parse_qs(parsed.query)['story_fbid'][0]
            except Exception as ex:
                traceback.print_exc()
                logger.error(f"[get_post_for_people] Cannot find item id from url. {story_url}")
                continue
            item = {
                "id": item_id,
                "url": story_url,
                "title": "",
                "likes": 0,
                "comment": 0,
                "shares": 0,
                "images": [],
                "users": [],
            }
            try:
                item["title"] = self.driver.find_element_by_xpath('//div[@id="m_story_permalink_view"]//div[@class="story_body_container"]/div[1]').text
            except Exception as ex:
                logger.info(f"[get_post_for_people] Cannot find title... {story_url}")
            try:
                item["shares"] = get_number_from_text(self.driver.find_element_by_xpath('//div[@id="m_story_permalink_view"]//a//span[@data-sigil="feed-ufi-sharers"]').text)
                item["shares_string"] = self.driver.find_element_by_xpath('//div[@id="m_story_permalink_view"]//a//span[@data-sigil="feed-ufi-sharers"]').text
            except Exception as ex:
                logger.info(f"[get_post_for_people] Cannot find shares... {story_url}")
            try:
                item["likes"] = get_number_from_text(self.driver.find_element_by_xpath('//div[contains(@aria-label, "left reactions") or contains(@aria-label, "reacted")]').text)
                item["likes_string"] = self.driver.find_element_by_xpath('//div[contains(@aria-label, "left reactions") or contains(@aria-label, "reacted")]').text
            except Exception as ex:
                logger.info(f"[get_post_for_people] Cannot find likes... {story_url}")

            # get posting date
            try:
                item["publishedAt"] = dateparser.parse(self.driver.find_element_by_xpath('//div[@id="m_story_permalink_view"]//header//abbr').text)
            except Exception as ex:
                traceback.print_exc()
                logger.error(f"[get_post_for_people] Cannot find publishedAt... {story_url}")
                continue
            if item["publishedAt"] is None:
                traceback.print_exc()
                logger.error("[get_post_for_people] Cannot parse item date: {}".format(self.driver.find_element_by_xpath('//div[@id="m_story_permalink_view"]//header//abbr').text))
                continue
            else:
                item["publishedAt"] = int(item["publishedAt"].replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)
            item["publishedAt_string"] = self.driver.find_element_by_xpath('//div[@id="m_story_permalink_view"]//header//abbr').text

            # add images
            image_urls = []
            for image_item in self.driver.find_elements_by_xpath('//div[@id="m_story_permalink_view"]//a[contains(@href, "photos")]//i[contains(@class, "img")]'):
                image_url = get_url_from_text(image_item.value_of_css_property("background-image"))
                if if_valid_image(image_url) == True and image_url not in image_urls:
                    image_urls.append(image_url)
                    item["images"].append({
                        "id": hashlib.sha1(image_url.encode('utf-8')).hexdigest()[:16],
                        "url": image_url,
                        "type": "image-1",
                    })
            for image_item in self.driver.find_elements_by_xpath('//div[@id="m_story_permalink_view"]//i[contains(@class, "img")]'):
                image_url = get_url_from_text(image_item.value_of_css_property("background-image"))
                if if_valid_image(image_url) == True and image_url not in image_urls and "https://scontent-" not in image_url:
                    image_urls.append(image_url)
                    item["images"].append({
                        "id": hashlib.sha1(image_url.encode('utf-8')).hexdigest()[:16],
                        "url": image_url,
                        "type": "image-2",
                    })
            if len(item["images"]) == 0 and item["title"] == "":
                traceback.print_exc()
                logger.error(f"[get_post_for_people] Both of image and title are empty... {item['url']}")
                continue

            # add users
            self.driver.find_element_by_xpath('//div[@id="m_story_permalink_view"]//header//strong//a').click()
            default_evade()
            item["users"] = self.get_user_objects()

            # add reaction users
            self.driver.get(story_url)
            default_evade()
            item["reactions"] = []
            if self.driver.click_element('//div[contains(@aria-label, "left reactions") or contains(@aria-label, "reacted")]', timeout=3) is True:
                reactionCount = 0
                while True:
                    self.driver.click_element('//div[@id="reaction_profile_pager"]/a', timeout=3)
                    time.sleep(3)
                    reactionCount0 = reactionCount
                    reactionCount = len(self.driver.find_elements_by_xpath('//div[@id="reaction_profile_browser"]/div'))
                    logger.info(f"[get_post_for_people] See more ractions ... {reactionCount}")
                    # check reaction_limit
                    if reactionCount > reaction_limit:
                        logger.info(f"[get_post_for_people] reaction_limit({reaction_limit}) reached.")
                        break
                    # check if has new ones
                    if reactionCount0 >= reactionCount:
                        logger.info(f"[get_post_for_people] no more reactions. {reactionCount}")
                        break
                # collect reactions
                for reactionElement in self.driver.find_elements_by_xpath('//div[@id="reaction_profile_browser"]/div'):
                    try:
                        rProfileUrl = reactionElement.find_element_by_xpath('.//a').get_attribute('href').strip()
                        rProfileUrl = rProfileUrl.replace('?fref=pb', '').replace('&fref=pb', '').replace('fref=pb&', '')
                        if rProfileUrl.endswith('/'):
                            rProfileUrl = rProfileUrl[:-1]
                        rProfileName = reactionElement.find_element_by_xpath('.//span/strong').text
                        rProfileImage = reactionElement.find_element_by_xpath('.//a/i').value_of_css_property('background-image')
                        if rProfileImage.startswith('url("') and rProfileImage.endswith('")'):
                            rProfileImage = rProfileImage[5:-2]
                        else:
                            raise Exception(f'Invalid Background Image. {rProfileImage}')

                        # clean profile url
                        u = urlparse(rProfileUrl)
                        query = parse_qs(u.query, keep_blank_values=True)
                        query.pop('eav', None)
                        query.pop('paipv', None)
                        u = u._replace(query=urlencode(query, True))
                        rProfileUrl = urlunparse(u)
                        if rProfileUrl.startswith('https://m.facebook.com/') and len(rProfileUrl.split('/')) == 4 and ('?' not in rProfileUrl): # https://m.facebook.com/danecusto?fref=pb
                            rProfileId = rProfileUrl.split('/')[-1]
                            item["reactions"].append({
                                "id": rProfileId,
                                "username": rProfileName,
                                "name": rProfileName,
                                "description":  '',
                                "profileImage": rProfileImage,
                                "url": f"https://m.facebook.com/{rProfileId}",
                                "type": "user-2"
                            })
                        elif rProfileUrl.startswith('https://m.facebook.com/profile.php?id=') and ('&' not in rProfileUrl): # https://m.facebook.com/profile.php?id=100004204605047&fref=pb
                            rProfileId = rProfileUrl[38:]
                            item["reactions"].append({
                                "id": rProfileId,
                                "username": rProfileName,
                                "name": rProfileName,
                                "description":  '',
                                "profileImage": rProfileImage,
                                "url": f"https://m.facebook.com/profile.php?id={rProfileId}",
                                "type": "user-1",
                            })
                        else:
                            raise Exception(f'Invalid Profile Url. {rProfileUrl}')

                    except Exception as ex:
                        traceback.print_exc()
                        logger.error(f"[get_post_for_people] Error while getting reaction: {ex}")

            results.append(item)
            logger.info(f"[get_post_for_people] {len(results)} items grabbed. {item_id}")

        return results


    def search_post(self, keywords, period="24h", limit=50, results=[]):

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

        locationId = None
        locationName = None
        if len(keywords.split(':')) > 1:
            locationId = keywords.split(':')[1]
            locationName = keywords.split(':')[2]
            keywords = keywords.split(':')[0]
            search_filter = f"""{{\"rp_author:0\":\"{{\\\"name\\\":\\\"merged_public_posts\\\",\\\"args\\\":\\\"\\\"}}\",\"recent_posts:0\":\"{{\\\"name\\\":\\\"recent_posts\\\",\\\"args\\\":\\\"\\\"}}\",\"rp_location:0\":\"{{\\\"name\\\":\\\"location\\\",\\\"args\\\":\\\"{locationId}\\\"}}\"}}"""
        else:
            search_filter = f"""{{\"rp_author:0\":\"{{\\\"name\\\":\\\"merged_public_posts\\\",\\\"args\\\":\\\"\\\"}}\",\"recent_posts:0\":\"{{\\\"name\\\":\\\"recent_posts\\\",\\\"args\\\":\\\"\\\"}}\"}}"""
        encoded_filter = base64.b64encode(search_filter.encode("utf-8")).decode("utf-8")
        params = {
            'q': keywords,
            'epa': 'FILTERS',
        }
        search_url = f"https://m.facebook.com/search/posts/?{urllib.parse.urlencode(params)}&filters={encoded_filter}"

        # load search page
        logger.info(f"[search_post] search request: {search_url}")
        self.driver.get(search_url)
        default_evade()

        # scroll down
        # Get scroll height
        last_height = self.driver.execute_script("return document.body.scrollHeight")
        while True:
            # Scroll down to bottom
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            nbr = len(self.driver.find_elements(By.XPATH, '//div[@role="feed"]/div'))
            logger.info(f"[search_post] scrolling down... {nbr}")
            # check limit
            if nbr >= limit:
                logger.info(f"[search_post] limit({limit}) reached.")
                break
            # Calculate new scroll height and compare with last scroll height
            for _ in range(60):
                time.sleep(0.5)
                new_height = self.driver.execute_script("return document.body.scrollHeight")
                if new_height != last_height:
                    break
            if new_height == last_height:
                break
            last_height = new_height

        self.driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(3)
        link_objects = self.driver.find_elements(By.XPATH, '//div[@role="feed"]/div//span[@data-ad-rendering-role="share_button"]')[:limit]
        link_lists = []
        for link_object in link_objects:
            self.driver.execute_script("arguments[0].scrollIntoView();", link_object)
            time.sleep(1)
            self.driver.execute_script("window.scrollBy(0, -250);")
            link_object.click()
            share_url = self.wait.until(EC.presence_of_element_located((By.XPATH, '//a[contains(@href, "wa.me")]')))
            url = unquote_plus(parse_qs(urlparse(parse_qs(urlparse(share_url.get_attribute('href')).query)['u'][0]).query)['text'][0])
            link_lists.append(url)
            self.driver.find_element(By.XPATH, '//div[@aria-label="Close"]').click()
            time.sleep(1)
            logger.info(f"[search_post] Found URL: {url}")
        logger.info(f"[search_post] {len(link_lists)} stories searched...")

        # visit stories one by one
        for story_url in link_lists:
            logger.info(f"[search_post] Getting... {story_url}")
            self.driver.get(story_url)
            default_evade()
            current_url = self.driver.current_url
            try:
                if '/permalink.php' in current_url:
                    item_id = parse_qs(urlparse(current_url).query)['story_fbid'][0]
                # if '/groups/' in story_url and '/permalink/' in story_url:
                #     item_id = story_url.split('/')[6]
                # else:
                #     parsed = urlparse(story_url)
                #     item_id = parse_qs(parsed.query)['story_fbid'][0]
                logger.info(f"[search_post] item_id: {item_id}")
            except Exception as ex:
                traceback.print_exc()
                logger.error(f"[search_post] Cannot find item id from url. {story_url}")
                continue
            item = {
                "id": item_id,
                "url": current_url,
                "title": "",
                "likes": 0,
                "likes_string": "",
                "comments": 0,
                "comments_string": "",
                "shares": 0,
                "shares_string": "",
                "images": [],
                "users": [],
                "tags": [],
                "publishedAt": "",
                "publishedAt_string": "",
            }
            main = self.driver.find_element(By.XPATH, '//div[@role="dialog" and @aria-labelledby]')

            if locationId is not None:
                item['tags'] = [f"Facebook:{locationId}"]

            try:
                item["title"] = self.driver.find_element(By.XPATH, './/div[@data-ad-rendering-role="story_message"]//div[not(@id)]').text
            except Exception as ex:
                logger.info(f"[search_post] Cannot find title... {story_url}")
            
            try:
                share_count = main.find_element(By.XPATH, './/span[contains(text(), "share")]').text
                if share_count:
                    share_count = share_count.split(' share')[0]
                    item['shares_string'] = share_count
                    item['shares'] = get_number_from_text(share_count)
            except Exception as e:
                logger.info(f"[search_post] Cannot find shares... {current_url}")

            try:
                like_count = main.find_element(By.XPATH, './/div[text()="All reactions:"]/following-sibling::span[1]/span/span').text
                if like_count:
                    item['likes_string'] = like_count
                    item['likes'] = get_number_from_text(like_count)
            except Exception as e:
                logger.info(f"[search_post] Cannot find likes... {current_url}")

            try:
                comment_count = main.find_element(By.XPATH, './/span[contains(text(), "comment")]').text
                if comment_count:
                    comment_count = comment_count.split(' comment')[0]
                    item['comments_string'] = comment_count
                    item['comments'] = get_number_from_text(comment_count)
            except Exception as e:
                logger.info(f"[search_post] Cannot find comments... {current_url}")

            # get posting date
            try:
                date_extract = main.find_elements(By.XPATH, './/a[@role="link"]/span/span/span/span[not(contains(@class, "cdrI"))]')
                date_match = {}
                date_text = ''
                for date in date_extract:
                    date_class = date.get_attribute('class')
                    date_cont = date.text
                    date_match[date_class] = date_cont
                date_match = dict(sorted(date_match.items(), key=operator.itemgetter(0)))
                for _, value in date_match.items():
                    date_text += value
            
                item['publishedAt'] = parse_datetime(date_text)
                item['publishedAt_string'] = date_text
            except Exception as e:
                logger.info(f"[search_post] Cannot find date... {current_url}")
                continue

            # add images
            try:
                images = main.find_elements(By.XPATH, './/a[@aria-label]//img')
                for image in images:
                    src = image.get_attribute('src')
                    item['images'].append({
                        "id": hashlib.sha1(src.encode('utf-8')).hexdigest()[:16],
                        "url": src,
                        "type": "image-1"
                    })
            except Exception as e:
                logger.info(f"[search_post] Cannot find images... {current_url}")

            if len(item["images"]) == 0 and item["title"] == "":
                traceback.print_exc()
                logger.error(f"[search_post] Both of image and title are empty... {item['url']}")
                continue

            # add users
            user_icon = main.find_element(By.XPATH, './/a[@role="link"]')
            user = self.extract_user_data(user_icon)
            user['type'] = 'user-1'
            item["users"] = [user]

            # add reaction users
            if item['likes']:
                try:
                    reactions_button = main.find_element(By.XPATH, './/div[@role="button"]/div[text()="All reactions:"]/..')
                    reactions_button.click()
                    time.sleep(3)
                    nb_reactions = 0
                    while True:
                        rows = self.wait.until(EC.visibility_of_all_elements_located((By.XPATH, '//div[@class="x78zum5 xdt5ytf x1iyjqo2 x1n2onr6"]/div[@data-visualcompletion="ignore-dynamic"]')))
                        old_react = nb_reactions
                        nb_reactions = len(rows)
                        logger.info(f"[search_post] See more ractions ... {nb_reactions}")
                        if nb_reactions >= reaction_limit:
                            logger.info(f"[search_post] reaction_limit({reaction_limit}) reached.")
                            break
                        if old_react == nb_reactions:
                            logger.info(f"[search_post] no more reactions. {nb_reactions}")
                            break
                        self.driver.execute_script("arguments[0].scrollIntoView();", rows[-1])
                        time.sleep(1)
                    for row in rows[:reaction_limit]:
                        try:
                            user_path = row.find_element(By.XPATH, './/a[@role="link"]')
                            user = self.extract_user_data(user_path)
                            user['type'] = 'user'
                            item['reactions'].append(user)
                        except Exception as e:
                            logger.error(f"[search_post] Error while getting reaction: {ex}")
                except Exception as e:
                    logger.error(f"[search_post] Error while getting reaction: {ex}")
            results.append(item)
            logger.info(f"[search_post] {len(results)} items grabbed. {item_id}")
        return results
