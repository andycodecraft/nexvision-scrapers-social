"""
Provides linkedin api-related code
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

import requests
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.command import Command

from .selenium_wrap import SeleniumDriver

logger = logging.getLogger(__name__)

tcaptcha_api_key = os.environ['TCAPTCHA_API_KEY']
# tcaptcha_api_key = "5053e1721ce8ea1e8b63ed739585b0f0"


def default_evade():
    """
    A catch-all method to try and evade suspension from LinkedIn.
    Currenly, just delays the request by a random (bounded) time
    """
    time.sleep(random.randint(5, 15))  # sleep a random duration to try and evade suspention


class LinkedIn(object):
    """
    Class for accessing LinkedIn API.
    """
    API_BASE_URL = "https://www.linkedin.com/voyager/api"
    AUTH_BASE_URL = "https://www.linkedin.com"
    API_HEADERS = {
        "accept": "application/vnd.linkedin.normalized+json+2.1",
        "x-li-lang": "en_US",
        "x-li-track": '{"clientVersion":"1.11.4302","mpVersion":"1.11.4302","osName":"web","timezoneOffset":0,"timezone":"UTC","deviceFormFactor":"DESKTOP","mpName":"voyager-web","displayDensity":1,"displayWidth":1360,"displayHeight":1020}',
        "x-restli-protocol-version": "2.0.0",
    }

    _MAX_SEARCH_COUNT = 10  # max seems to be 49
    _MAX_REPEATED_REQUESTS = (
        200
    )  # VERY conservative max requests count to avoid rate-limit

    def __init__(self, username, password, debug=False):

        # logger initialization
        logging.basicConfig(
            level=logging.DEBUG if debug else logging.INFO,
            # filename="linkedin-scraper.log",
            # filemode='a',
            # format='%(asctime)s,%(msecs)d %(name)s %(levelname)s %(message)s',
            # datefmt='%H:%M:%S',
            )
        self.logger = logger

        self.logger.info(f"Initializing scraper....")

        self.driver = SeleniumDriver()

        self.logger.info(f"Login to user: {username}")
        self.driver.get("https://linkedin.com/login")
        while True:
            try:
                time.sleep(3)
                self.logger.info(f'Response URL: {self.driver.current_url}')
                current_url = self.driver.current_url
                if '/feed/' in current_url:
                    break
            #     print(">>>>>>>>>>>>>>>>>>>1")
            #     username_box = self.driver.find_element_by_xpath("//input[@name='session_key']")
            #     print(">>>>>>>>>>>>>>>>>>>2")
            #     username_box.clear()
            #     print(">>>>>>>>>>>>>>>>>>>3")
            #     username_box.send_keys(username)
            #     print(">>>>>>>>>>>>>>>>>>>")
            #     time.sleep(3)
            #     password_box = self.driver.find_element_by_xpath("//input[@name='session_password']")
            #     password_box.clear()
            #     password_box.send_keys(password)
            #     password_box.send_keys(Keys.ENTER)
            #     time.sleep(5)

            #     try:
            #         sitekey_box = self.driver.find_element_by_xpath("//input[@name='captchaSiteKey']")
            #         sitekey = sitekey_box.get_attribute("value")
            #         self.logger.info(f"Sitekey: {sitekey}")
            #         self._bypass_challenge(sitekey)
            #         self.logger.info(f"Successfully logged in to LinkedIn!!!")
            #     except Exception as ex:
            #         pass
            except Exception as ex:
                self.logger.error(f"Cannot login to LinkedIn: {ex}")
                break
        self.logger.info(f"Successfully logged in to LinkedIn!!!")

    def check_status(self):
        self.driver.execute_script("return 1;")

    def _bypass_challenge(self, sitekey):
        self.logger.info("Bypassing Challenge.....")

        form = {"method": "userrecaptcha",
                "googlekey": sitekey,
                "key": tcaptcha_api_key,
                "pageurl": self.driver.current_url,
                "json": 1}
        response = requests.post('http://2captcha.com/in.php', data=form)
        request_id = response.json()['request']
        url = f"http://2captcha.com/res.php?key={tcaptcha_api_key}&action=get&id={request_id}&json=1"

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


    def _fetch(self, uri, evade=default_evade, **kwargs):
        """
        GET request to LinkedIn API
        """
        # evade()

        url = f"{self.API_BASE_URL}{uri}"

        command_list = []
        for param in kwargs:
            if param == 'headers':
                for key in kwargs[param]:
                    kwargs[param][key] = kwargs[param][key]
                    command_list.append(f"xhttp.setRequestHeader('{key}', '{kwargs[param][key]}');")

        command_list.append("""
        function getCookie(name) {
            const value = `; ${document.cookie}`;
            const parts = value.split(`; ${name}=`);
            if (parts.length === 2) return parts.pop().split(';').shift();
        }
        """)
        command_list.append(f"""
        xhttp.setRequestHeader("csrf-token", getCookie("JSESSIONID").replaceAll('"', ''));
        """)
        command_list = "\n".join(command_list)

        js = f"""
        var xhttp = new XMLHttpRequest();
        xhttp.open("GET", "{url}", false);
        {command_list}
        xhttp.send();
        return xhttp.responseText;
        """

        try:
            res = self.driver.execute_script(js)
        except:
            try:
                time.sleep(30)
                res = self.driver.execute_script(js)
            except:
                time.sleep(90)
                res = self.driver.execute_script(js)
        return res


    def search_people(self, keywords, filter=None, results=[]):
        """
        Do a content search.
        """
        filter_str = ''
        try:
            filter = json.loads(filter)
        except:
            filter = {}
        filter['resultType'] = ['PEOPLE']
        filter_str = ",".join([f"{k}:List({','.join(v)})" for k, v in filter.items()])

        count = LinkedIn._MAX_SEARCH_COUNT
        params = {
            'origin': 'GLOBAL_SEARCH_HEADER',
            'q': 'all',
            'start': len(results),
            'query': f'(keywords:{urllib.parse.quote_plus(keywords.strip())},flagshipSearchIntent:SEARCH_SRP,queryParameters:({filter_str}),includeFiltersInResponse:false)',
        }
        api_url = f"/search/dash/clusters?{'&'.join([f'{key}={value}' for key, value in params.items()])}"

        self.logger.info(f"making search_user request... {api_url}")

        res = self._fetch(
            api_url,
            headers=self.API_HEADERS,
        )

        data = json.loads(res)
        print(">>>>>>>>>>>>>>>")
        print(data)
        print("<<<<<<<<<<<<<<<")

        new_elements = []

        count = 0
        for user_element in data["included"]:

            if user_element["$type"] == "com.linkedin.voyager.dash.search.EntityResultViewModel":
                try:
                    picture_element = user_element["image"]["attributes"][0]["detailDataUnion"]["nonEntityProfilePicture"]
                    results.append({
                        "id": user_element["trackingUrn"],
                        "username": user_element["navigationUrl"].split('?')[0].split('/')[-1],
                        "name": user_element["title"]["text"],
                        "description": user_element["primarySubtitle"]["text"],
                        "profileImage": picture_element["vectorImage"]["rootUrl"] + picture_element["vectorImage"]["artifacts"][0]["fileIdentifyingUrlPathSegment"] if "vectorImage" in picture_element else "",
                        "from": "EntityResultViewModel",
                    })
                except Exception as ex:
                    logger.error(f"Cannot add User from EntityResultViewModel.")
                    logger.error(f"Exception Detail: {ex}")
                    logger.error(f"Item Detail: {json.dumps(user_element)}")

        return results


    def get_people_filter(self, keywords):
        """
        Get the filters for user search.
        """

        count = LinkedIn._MAX_SEARCH_COUNT
        params = {
            'origin': 'GLOBAL_SEARCH_HEADER',
            'q': 'filters',
            'query': f'(keywords:{urllib.parse.quote_plus(keywords.strip())},flagshipSearchIntent:SEARCH_SRP,queryParameters:(resultType:List(PEOPLE)))',
        }
        api_url = f"/voyagerSearchDashFilterClusters?{'&'.join([f'{key}={value}' for key, value in params.items()])}"

        self.logger.info(f"making get_people_filter request... {api_url}")

        res = self._fetch(
            api_url,
            headers=self.API_HEADERS,
        )

        data = json.loads(res)

        results = []
        parameters_to_ignore = ['resultType', 'network', 'connectionOf', 'followerOf']

        for filter_element in data["data"]["elements"][0]["secondaryFilterGroups"]:

            if filter_element["$type"] == "com.linkedin.voyager.dash.search.SearchFilterGroupViewModel":
                try:
                    if filter_element["filters"][0]["parameterName"] in parameters_to_ignore:
                        continue
                    results.append({
                        "title": filter_element["title"],
                        "parameter": filter_element["filters"][0]["parameterName"],
                        "values": [{
                            "title": x["displayName"],
                            "value": x["value"],
                            "count": x.get("count", None),
                        } for x in filter_element["filters"][0]["secondaryFilterValues"]],
                    })
                except Exception as ex:
                    logger.error(f"Cannot add filter from SearchFilterGroupViewModel.")
                    logger.error(f"Exception Detail: {ex}")
                    logger.error(f"Item Detail: {json.dumps(filter_element)}")

        return results


    def get_people_detail(self, user_id):
        """
        Get the detail of a user.
        """

        count = LinkedIn._MAX_SEARCH_COUNT
        params = {
            'q': 'memberIdentity',
            'memberIdentity': user_id,
            'decorationId': 'com.linkedin.voyager.dash.deco.identity.profile.TopCardSupplementary-110',
        }
        api_url = f"/identity/dash/profiles?{'&'.join([f'{key}={value}' for key, value in params.items()])}"
        res = self._fetch(
            api_url,
            headers=self.API_HEADERS,
        )
        data = json.loads(res)
        profile_id = data['data']['*elements'][0]
        self.logger.info(f"{profile_id} making get_people_detail request... {api_url}")

        results = {}

        # get main info
        for included_element in data['included']:
            if included_element['$type'] == 'com.linkedin.voyager.dash.identity.profile.Profile' and included_element.get('publicIdentifier', None) == user_id:
                results['firstName'] = included_element['firstName']
                results['lastName'] = included_element['lastName']
                results['headline'] = included_element['headline']
            elif included_element['$type'] == 'com.linkedin.voyager.dash.identity.profile.Position':
                results['recent_company'] = included_element['companyName']
            elif included_element['$type'] == 'com.linkedin.voyager.dash.identity.profile.Education':
                results['recent_school'] = included_element['schoolName']

        # get about, expereinces and educations
        params = {
            'includeWebMetadata': 'true',
            'variables': f"(profileUrn:{urllib.parse.quote_plus(profile_id)})",
            'queryId': 'voyagerIdentityDashProfileCards.cbd8be1925047f7455c602a64807bb1a',
        }
        api_url = f"/graphql?{'&'.join([f'{key}={value}' for key, value in params.items()])}"
        res = self._fetch(
            api_url,
            headers=self.API_HEADERS,
        )
        data = json.loads(res)
        results['about'] = ''
        results['experience'] = []
        results['education'] = []
        results['license'] = []
        results['volunteer'] = []
        try:
            for included_element in data['included']:
                if included_element['$type'] == 'com.linkedin.voyager.dash.identity.profile.tetris.Card':
                    try:
                        card_type = included_element['topComponents'][0]['components']['headerComponent']['title']['text']
                        if card_type == 'About':
                            try:
                                results['about'] = included_element['topComponents'][1]['components']['textComponent']['text']['text']
                            except:
                                pass
                        card_components = included_element['topComponents'][1]['components']['fixedListComponent']['components']
                    except:
                        continue
                    if card_type == 'Licenses & certifications':
                        for component in card_components:
                            entity = component['components']['entityComponent']
                            try:
                                title = entity['title']['text']
                                subtitle = entity['subtitle']['text']
                            except:
                                continue  # Skip item if title is missing

                            try:
                                id = entity['metadata']['text']
                            except:
                                id = ""
                            try:
                                period = entity['caption']['text']
                            except:
                                period = ""
                            results['license'].append({
                                'id': id,
                                'period': period,
                                'title': title,
                                'subtitle': subtitle
                            })
                    elif card_type == 'Experience':
                        for component in card_components:
                            entity = component['components']['entityComponent']
                            try:
                                skill = entity['title']['text']
                                company = entity['subtitle']['text']
                            except (KeyError, TypeError):
                                continue  # Skip item if title is missing

                            try:
                                position = entity['metadata']['text']
                            except:
                                position = ""
                            try:
                                period = entity['caption']['text']
                            except:
                                period = ""
                            try:
                                description = entity['subComponents']['components'][0]['components']['fixedListComponent']['components'][0]['components']['textComponent']['text']['text']
                            except:
                                description = ""

                            results['experience'].append({
                                'skill': skill,
                                'company': company,
                                'period': period,
                                'position': position,
                                'description': description
                            })
                    elif card_type == 'Volunteering':
                        for component in card_components:
                            entity = component['components']['entityComponent']
                            try:
                                role = entity['title']['text']
                                company = entity['subtitle']['text']
                            except:
                                continue  # Skip item if title is missing

                            try:
                                cause = entity['metadata']['text']
                            except:
                                cause = ""
                            try:
                                period = entity['caption']['text']
                            except:
                                period = ""
                            try:
                                description = entity['subComponents']['components'][0]['components']['textComponent']['text']['text']
                            except:
                                description = ""

                            results['volunteer'].append({
                                'role': role,
                                'company': company,
                                'period': period,
                                'cause': cause,
                                'description': description,
                            })
                    elif card_type == 'Education':
                        for component in card_components:
                            entity = component['components']['entityComponent']
                            try:
                                school = entity['title']['text']
                            except:
                                continue  # Skip item if title is missing

                            try:
                                subtitle = entity['subtitle']['text']
                            except:
                                subtitle = ""
                            try:
                                period = entity['caption']['text']
                            except:
                                period = ""

                            results['education'].append({
                                'school': school,
                                'period': period,
                                'subtitle': subtitle
                            })
        except:
            pass

        # get skills
        # headers = self.API_HEADERS
        # headers["x-li-pem-metadata"] = "Voyager - Profile=view-skills-details"
        # headers["x-li-page-instance"] = "urn:li:page:d_flagship3_profile_view_base_skills_details;BAZLe4q0QX2RrNOCQU/Tcg=="
        params = {
            'variables': f"(profileUrn:{urllib.parse.quote_plus(profile_id)},sectionType:skills)",
            'queryId': 'voyagerIdentityDashProfileComponents.c5d4db426a0f8247b8ab7bc1d660775a'
        }
        api_url = f"/graphql?{'&'.join([f'{key}={value}' for key, value in params.items()])}"
        time.sleep(2)
        res = self._fetch(
            api_url,
            headers=self.API_HEADERS,
        )
        data = json.loads(res)
        results['skill'] = []
        results['endorsement'] = []
        try:
            for item in data['included']:
                if 'SKILLS_VIEW_DETAILS,urn:li:fsd_profileTabSection:ALL_SKILLS' in item['entityUrn']:
                    for skill in item['components']['elements']:
                        try:
                            title = skill['components']['entityComponent']['titleV2']['text']['text']
                        except (KeyError, TypeError):
                            continue  # Skip item if title is missing
                        subtitle = ''
                        try:
                            for subitem in skill['components']['entityComponent']['subComponents']['components']:
                                subtitle = subtitle + '\n' + subitem['components']['insightComponent']['text']['text']['text']
                                # get endorsements
                                if "endorsement" in subitem['components']['insightComponent']['text']['text']['text']:
                                    parent_item_urn = subitem['components']['insightComponent']["actionTarget"].split("/")[7]
                                    headers = self.API_HEADERS
                                    headers["x-li-pem-metadata"] = "Voyager - Profile Non Critical=view-skills-endorsers-details"
                                    headers["x-li-page-instance"] = "urn:li:page:d_flagship3_profile_view_base_skill_endorsers_details_modal;QeIWqzNeQzK52Fht+hYk5Q=="
                                    params = {
                                        'variables': f"(profileUrn:{urllib.parse.quote_plus(profile_id)},sectionType:skills,subSectionType:endorsers,tabIndex:0,parentItemUrn:{urllib.parse.quote_plus(parent_item_urn)})",
                                        'queryId': 'voyagerIdentityDashProfileComponents.c5d4db426a0f8247b8ab7bc1d660775a'
                                    }
                                    api_url = f"/graphql?{'&'.join([f'{key}={value}' for key, value in params.items()])}"
                                    time.sleep(2)
                                    res = self._fetch(
                                        api_url,
                                        headers=headers,
                                    )
                                    data = json.loads(res)
                                    for item in data['included']:
                                        if item['$type'] == 'com.linkedin.voyager.dash.identity.profile.tetris.PagedListComponent':
                                            for end in item['components']['elements']:
                                                results['endorsement'].append({
                                                    'skill': title,
                                                    'name': end['components']['entityComponent']['titleV2']['text']['text'],
                                                    'subtitle': end['components']['entityComponent']['subtitle']['text']
                                                })
                        except:
                            pass
                        results['skill'].append({
                            'title': title,
                            'subtitle': subtitle
                        })
        except:
            pass

        # get interests and recommendations
        headers = self.API_HEADERS
        headers['x-li-pem-metadata'] = 'Voyager - Profile=profile-tab-deferred-cards'
        params = {
            'includeWebMetadata': 'true',
            'variables': f"(profileUrn:{urllib.parse.quote_plus(profile_id)})",
            'queryId': 'voyagerIdentityDashProfileCards.4d4cc0bd80695abbb83bfbbae44b84c9',
        }
        api_url = f"/graphql?{'&'.join([f'{key}={value}' for key, value in params.items()])}"
        res = self._fetch(
            api_url,
            headers=self.API_HEADERS,
        )
        data = json.loads(res)
        results['interest'] = []
        results['recommendation'] = []
        for included_element in data['included']:
            try:
                if included_element['$type'] == 'com.linkedin.voyager.dash.identity.profile.tetris.Card':
                    try:
                        card_type = included_element['topComponents'][0]['components']['headerComponent']['title']['text']
                        card_components = included_element['topComponents'][1]['components']['tabComponent']['sections']
                    except:
                        continue
                    if card_type == 'Interests':
                        for card in card_components:
                            for item in card['subComponent']['components']['fixedListComponent']['components']:
                                results['interest'].append({
                                    'type': card['label']['text'],
                                    'name':item['components']['entityComponent']['titleV2']['text']['text'],
                                    'count': item['components']['entityComponent']['caption']['text']
                                })
                    if card_type == 'Recommendations':
                        for card in card_components:
                            print(f">>>>>>>>>>> Recommendations: {card}")
                            for item in card['subComponent']['components']['fixedListComponent']['components']:
                                try:
                                    type = card['label']['text']
                                    title = item['components']['entityComponent']['titleV2']['text']['text']
                                except (KeyError, TypeError):
                                    continue  # Skip item if title is missing

                                try:
                                    subtitle = item['components']['entityComponent']['subtitle']['text']
                                except (KeyError, IndexError, TypeError):
                                    subtitle = ""
                                try:
                                    date = item['components']['entityComponent']['caption']['text']
                                except (KeyError, IndexError, TypeError):
                                    date = ""
                                try:
                                    content = item['components']['entityComponent']['subComponents']['components'][0]['components']['fixedListComponent']['components'][0]['components']['textComponent']['text']['text']
                                except (KeyError, IndexError, TypeError):
                                    content = ""
                                results['recommendation'].append({
                                    'type': type,
                                    'title': title,
                                    'subtitle': subtitle,
                                    'date': date,
                                    'content': content
                                })
            except:
                pass

        # get connections
        # headers = self.API_HEADERS
        # headers['x-li-pem-metadata'] = 'Voyager - Profile Non Critical=view-pymk-recommendations-from-title-details'
        params = {
            'includeWebMetadata': 'true',
            'variables': f"(profileUrn:{urllib.parse.quote_plus(profile_id)},sectionType:pymk-recommendations-from-title)",
            'queryId': 'voyagerIdentityDashProfileComponents.c5d4db426a0f8247b8ab7bc1d660775a',
        }
        api_url = f"/graphql?{'&'.join([f'{key}={value}' for key, value in params.items()])}"
        res = self._fetch(
            api_url,
            headers=self.API_HEADERS,
        )
        data = json.loads(res)
        results['connection'] = []
        try:
            main_info = data['data']['data']['identityDashProfileComponentsBySectionType']['elements'][0]['components']['tabComponent']['sections']
            for category in main_info:
                items = category['subComponent']['components']['fixedListComponent']['components']
                for item in items:
                    try:
                        type = category['label']['text']
                        name = item['components']['entityComponent']['titleV2']['text']['text']
                    except (KeyError, TypeError):
                        continue  # Skip item if title is missing

                    try:
                        headline = item['components']['entityComponent']['subtitle']['text']
                    except (KeyError, IndexError, TypeError):
                        headline = ""
                    results['connection'].append({
                        'type': type,
                        'name': name,
                        'headline': headline
                    })
        except:
            pass

        # get recommendations
        # headers = self.API_HEADERS
        # headers['x-li-pem-metadata'] = 'Voyager - Profile Non Critical=view-company-recommendations-details'
        # params = {
        #     'includeWebMetadata': 'true',
        #     'variables': f"(profileUrn:{urllib.parse.quote_plus(profile_id)},sectionType:company-recommendations)",
        #     'queryId': 'voyagerIdentityDashProfileComponents.cbd8be1925047f7455c602a64807bb1a',
        # }
        # api_url = f"/graphql?{'&'.join([f'{key}={value}' for key, value in params.items()])}"
        # res = self._fetch(
        #     api_url,
        #     headers=headers,
        # )
        # data = json.loads(res)
        # results['recommendation'] = []
        # try:
        #     main_info = data['data']['data']['identityDashProfileComponentsBySectionType']['elements'][0]['components']['tabComponent']['sections']
        #     for category in main_info:
        #         items = category['subComponent']['components']['fixedListComponent']['components']
        #         for item in items:
        #             try:
        #                 type = category['label']['text']
        #                 title = item['components']['entityComponent']['title']['text']
        #                 count = item['components']['entityComponent']['caption']['text']
        #             except (KeyError, TypeError):
        #                 continue  # Skip item if title is missing

        #             try:
        #                 subtitle = item['components']['entityComponent']['subtitle']['text']
        #             except (KeyError, IndexError, TypeError):
        #                 subtitle = ""
        #             results['recommendation'].append({
        #                 'type': type,
        #                 'count': count,
        #                 'title': title,
        #                 'subtitle': subtitle
        #             })
        # except:
        #     pass

        return results


    def get_post_for_people(self, publicId, limit=None, results=[], pageInfo=None):
        user_info = []
        default_evade()
        if pageInfo is None:
            pageInfo = {}
            pageInfo['paginationToken'] = None
            params = {
                'q': 'memberIdentity',
                'includeWebMetadata': 'false',
                'memberIdentity': publicId,
                'decorationId': 'com.linkedin.voyager.dash.deco.identity.profile.WebTopCardCore-20',
            }
            api_url = f"/identity/dash/profiles?{urllib.parse.urlencode(params)}"
            self.logger.info(f"making get_post_for_people first page request... {publicId}")
            res = self._fetch(
                api_url,
                headers=self.API_HEADERS,
            )

            rows = json.loads(res)['included']
            for row in rows:
                if row['$type'] == 'com.linkedin.voyager.dash.identity.profile.Profile':
                    username_id = row['publicIdentifier']
                    if username_id != publicId:
                        continue
                    profileId = row['entityUrn'].split(':')[-1]
                    pageInfo['profileId'] = profileId
                    self.logger.info(f"Profile ID for {publicId}: {profileId}")
                    return self.get_post_for_people(publicId, results=results, limit=limit, pageInfo=pageInfo)   
            return []
        else:
            count = (
                limit
                if limit and limit <= LinkedIn._MAX_SEARCH_COUNT
                else LinkedIn._MAX_SEARCH_COUNT
            )
            api_url = f"/graphql?variables=(count:{count},start:{len(results)},profileUrn:urn%3Ali%3Afsd_profile%3A{pageInfo['profileId']}{',paginationToken:' + pageInfo['paginationToken'] if pageInfo['paginationToken'] else ''})&queryId=voyagerFeedDashProfileUpdates.3674dc8bb556ad5b86f366309bb96671"
            self.logger.info(f"making get_post_for_people update request... {api_url}")
            res = self._fetch(
                api_url,
                headers=self.API_HEADERS,
            )
            data = json.loads(res)
            # update page info
            pageInfo['paginationToken'] = data['data']['data']['feedDashProfileUpdatesByMemberShareFeed']['metadata']['paginationToken']


        videos_data = {}
        social_counts = {}
        for row in data['included']:
            if row['$type'] == 'com.linkedin.voyager.dash.feed.SocialActivityCounts':
                social_counts[row['urn']] = {
                    '#likes': row['numLikes'],
                    '#comments': row['numComments'],
                    '#shares': row['numShares'],
                }
            elif row['$type'] == 'com.linkedin.videocontent.VideoPlayMetadata':
                video_urn = row['entityUrn']
                videos_data[video_urn] ={
                    "id": video_urn,
                    "url": row["thumbnail"]["rootUrl"] + row["thumbnail"]["artifacts"][0]["fileIdentifyingUrlPathSegment"],
                    "expiresAt": row["thumbnail"]["artifacts"][0]["expiresAt"],
                    "from": "LinkedInVideo"
                }

        new_elements = []

        count = 0
        for included_element in data["included"]:
            if included_element['$type'] == 'com.linkedin.voyager.dash.feed.Update':
                count += 1

                item = {
                    "id": "",
                    "title": included_element["commentary"]["text"]["text"] if included_element["commentary"] != None else "",
                    "url": "",
                    "likes": 0,
                    "comment": 0,
                    "shares": 0,
                    "images": [],
                    "videos": [],
                    "documents": [],
                    "users": [],
                }

                if included_element["actor"] == None:
                    logger.error(f"Actor field is empty. {item['url']}")
                    new_elements.append({})
                    continue

                # get and set publish date
                publish_date = int(time.time())
                if "text" not in included_element["actor"]["subDescription"]:
                    logger.error(f"Cannot find the item date. {item['url']}")
                    new_elements.append({})
                    continue
                date_string = included_element["actor"]["subDescription"]["text"].split('•')[0].strip()
                if date_string in ["Published", "now"]:
                    publish_date = publish_date
                elif date_string.endswith("yr"): # year
                    publish_date = publish_date - 3600 * 24 * 365 * int(date_string[:-2])
                elif date_string.endswith("mo"): # month
                    publish_date = publish_date - 3600 * 24 * 30 * int(date_string[:-2])
                elif date_string.endswith("w"): # week
                    publish_date = publish_date - 3600 * 24 * 7 * int(date_string[:-1])
                elif date_string.endswith("d"): # day
                    publish_date = publish_date - 3600 * 24 * 1 * int(date_string[:-1])
                elif date_string.endswith("h"): # hour
                    publish_date = publish_date - 3600 * 1 * 1 * int(date_string[:-1])
                elif date_string.endswith("m"): # minute
                    publish_date = publish_date - 60 * 1 * 1 * int(date_string[:-1])
                else:
                    logger.error(f"Cannot parse item date: {date_string}")
                    new_elements.append({})
                    continue
                item["publishedAt"] = publish_date * 1000

                try:
                    share_uid = included_element['actor']['followAction']['*followingState'].split(':')[-1]
                except:
                    continue
                if share_uid != pageInfo['profileId']:
                    continue

                # get social counts
                activity_uid = included_element['metadata']['backendUrn']
                try:
                    uid_post = included_element['*socialDetail'].split('(')[1].split(',')[0]
                    socials = social_counts[uid_post]
                    item['likes'] = socials['#likes']
                    item['comment'] = socials['#comments']
                    item['shares'] = socials['#shares']
                    item['id'] = uid_post
                except:
                    item['id'] = activity_uid
                item['url'] = f"https://www.linkedin.com/feed/update/{activity_uid}/"

                # get people that like the post
                like_people = []
                like_max_count = item['likes']
                like_per_count = 50
                post_id = item['id'].replace(':', '%3A')
                while len(like_people) < like_max_count:
                    api_url = f"/graphql?variables=(count:{like_per_count},start:{len(like_people)},threadUrn:{post_id})&queryId=voyagerSocialDashReactions.41ebf31a9f4c4a84e35a49d5abc9010b"
                    self.logger.info(f"getting people that like the post... {api_url}")
                    res = self._fetch(
                        api_url,
                        headers=self.API_HEADERS,
                    )
                    like_data = json.loads(res)
                    like_included = like_data['included']
                    if not like_included or len(like_included) == 0:
                        break
                    for like_item in like_included:
                        actor_urn = like_item.get('actorUrn')
                        if not actor_urn:
                            continue
                        reactor_lockup = like_item.get('reactorLockup')
                        if not reactor_lockup:
                            continue
                        title = reactor_lockup.get('title')
                        if not title:
                            continue
                        subtitle = reactor_lockup.get('subtitle')
                        picture_data = reactor_lockup['image']['attributes'][0]['detailData']['nonEntityProfilePicture']
                        like_detail = {}
                        like_detail['name'] = title['text']
                        like_detail['url'] = reactor_lockup['navigationUrl']
                        if subtitle:
                            like_detail['position'] = subtitle.get('text')
                        if picture_data:
                            vector_image = picture_data['vectorImage']
                            root_url = vector_image['rootUrl']
                            segment = vector_image['artifacts'][0]['fileIdentifyingUrlPathSegment']
                            picture_url = root_url + segment
                            like_detail['image_url'] = picture_url
                        like_people.append(like_detail)
                item['like_people'] = like_people

                # get comments
                comments = []
                comment_max_count = item['comment']
                comments_per_count = 50
                while len(comments) < comment_max_count:
                    api_url = f"/graphql?variables=(count:{comments_per_count},numReplies:1,{'paginationToken:' + pageInfo['paginationToken'] if pageInfo['paginationToken'] else ''},socialDetailUrn:urn%3Ali%3Afsd_socialDetail%3A%28{post_id}%2C{post_id}%2Curn%3Ali%3AhighlightedReply%3A-%29,sortOrder:REVERSE_CHRONOLOGICAL,start:{len(comments)})&queryId=voyagerSocialDashComments.afec6d88d7810d45548797a8dac4fb87"
                    self.logger.info(f"getting comments... {api_url}")
                    res = self._fetch(
                        api_url,
                        headers=self.API_HEADERS,
                    )
                    comments_data = json.loads(res)
                    comments_included = comments_data['included']
                    if not comments_included or len(comments_included) == 0:
                        break
                    for comment_item in comments_included:
                        commenter = comment_item.get('commenter')
                        if not commenter:
                            continue
                        commentary = comment_item.get('commentary')
                        if not commentary:
                            continue
                        title = commenter.get('title')
                        if not title:
                            continue
                        position = commenter.get('subtitle')
                        comment = commentary.get('text')
                        picture_data = commenter['image']['attributes'][0]['detailData']['nonEntityProfilePicture']
                        comment_detail = {}
                        comment_detail['name'] = title['text']
                        comment_detail['url'] = commenter['navigationUrl']
                        if position:
                            comment_detail['position'] = position
                        if picture_data:
                            vector_image = picture_data['vectorImage']
                            root_url = vector_image['rootUrl']
                            segment = vector_image['artifacts'][0]['fileIdentifyingUrlPathSegment']
                            picture_url = root_url + segment
                            comment_detail['image_url'] = picture_url
                        if comment:
                            comment_detail['comment'] = comment
                        comments.append(comment_detail)
                item['comment_detail'] = comments

                # get user
                user_element = included_element['actor']
                user_url = user_element["navigationContext"]["actionTarget"].split('?')[0]
                user_pic = user_element['image']['attributes'][0]['detailData']['nonEntityProfilePicture']['vectorImage']

                user_info = self.get_people_detail(user_url.split('/')[-1])
                print(user_info)
                item["users"].append({
                    "id": user_element["backendUrn"],
                    "username": user_url.split('/')[-1],
                    "name": user_element["name"]["text"],
                    "description": "Actor Profile",
                    "profileImage": user_pic["rootUrl"] + user_pic["artifacts"][0]["fileIdentifyingUrlPathSegment"],
                    "url": user_url,
                    "from": "Actor",
                    "headline": user_info['headline'],
                    "about": user_info['about'],
                    "education": user_info['education'],
                    "experience": user_info['experience'],
                    "skill": user_info['skill'],
                    "interest": user_info['interest'],
                    "connection": user_info['connection'],
                    "recommendation": user_info['recommendation'],
                    "endorsement": user_info['endorsement'],
                    "license": user_info['license'],
                    "volunteer": user_info['volunteer'],
                })

                if len(item["users"]) == 0:
                    logger.error(f"User not find for {item['url']}")

                # get media content
                included_content = included_element["content"]
                if included_content != None:
                    article_content = included_content["articleComponent"]
                    image_content = included_content["imageComponent"]
                    video_content = included_content["linkedInVideoComponent"]

                    # ImageComponent
                    if image_content:
                        for item_image in image_content["images"]:
                            item_attribute = item_image["attributes"][0]["detailData"]["vectorImage"]
                            if not item_attribute:
                                continue
                            image_artifact = item_attribute["artifacts"][0]
                            item["images"].append({
                                "id": item_attribute["digitalmediaAsset"],
                                "url": item_attribute["rootUrl"] + image_artifact["fileIdentifyingUrlPathSegment"],
                                "width": image_artifact["width"],
                                "height": image_artifact["height"],
                                "expiresAt": image_artifact["expiresAt"],
                                "from": "Image",
                            })

                    # ArticleComponent
                    if article_content:
                        item_image = {}
                        if article_content.get("largeImage"):
                            item_image = article_content["largeImage"]
                        elif article_content.get("smallImage"):
                            item_image = article_content["smallImage"]
                        if item_image:
                            item_attribute = item_image["attributes"][0]["detailData"]["vectorImage"]
                            if not item_attribute:
                                continue
                            image_artifact = item_attribute["artifacts"][0]
                            url_image = item_attribute["rootUrl"] + image_artifact["fileIdentifyingUrlPathSegment"]
                            item["images"].append({
                                "id": f"urn:li:imageFromArticle:{str(abs(hash(url_image)) % (10 ** 16))}",
                                "url": url_image,
                                "width": image_artifact["width"],
                                "height": image_artifact["height"],
                                "expiresAt": image_artifact["expiresAt"],
                                "from": "Article",
                            })

                    # LinkedInVideoComponent
                    if video_content:
                        item["videos"].append(videos_data[video_content["*videoPlayMetadata"]])

                new_elements.append(item)
        results.extend(new_elements)
        results = results[
            :limit
        ]  # always trim results, no matter what the request returns

        logger.info(f"{len(results)} items grabbed.")
        # recursive base case
        if count == 0 or (
            limit is not None
            and (
                len(results) >= limit  # if our results exceed set limit
                # or len(results) / count >= LinkedIn._MAX_REPEATED_REQUESTS
            )
        ) or len(new_elements) == 0:
            return results

        return self.get_post_for_people(publicId, results=results, limit=limit, pageInfo=pageInfo)


    def search_companies(self, keywords, results=[]):
        """
        Do a content search.
        """
        count = LinkedIn._MAX_SEARCH_COUNT
        params = {
            'count': count,
            'filters': 'List(resultType->COMPANIES)',
            'keywords': keywords,
            'origin': 'GLOBAL_SEARCH_HEADER',
            'q': 'all',
            'queryContext': 'List()',
            'start': len(results),
        }
        api_url = f"/search/blended?{urllib.parse.urlencode(params)}"

        self.logger.info(f"making search_user request... {api_url}")

        res = self._fetch(
            api_url,
            headers=self.API_HEADERS,
        )

        data = json.loads(res)

        new_elements = []

        count = 0
        for user_element in data["included"]:

            if user_element["$type"] == "com.linkedin.voyager.entities.shared.MiniCompany":
                try:
                    results.append({
                        "id": user_element["objectUrn"],
                        "username": user_element["universalName"],
                        "name": user_element["name"],
                        "description": "Mini Company",
                        "profileImage": user_element["logo"]["rootUrl"] + user_element["logo"]["artifacts"][0]["fileIdentifyingUrlPathSegment"],
                        "from": "MiniCompany",
                    })
                except Exception as ex:
                    logger.error(f"Cannot add User from MiniCompany.")
                    logger.error(f"Exception Detail: {ex}")
                    logger.error(f"Item Detail: {json.dumps(user_element)}")

        return results


    def search_post(self, keywords, period="24h", limit=None, results=[]):
        """
        Do a content search.
        """
        count = (
            limit
            if limit and limit <= LinkedIn._MAX_SEARCH_COUNT
            else LinkedIn._MAX_SEARCH_COUNT
        )
        api_url = f"/graphql?variables=(start:{len(results)},origin:CLUSTER_EXPANSION,query:(keywords:{urllib.parse.quote_plus(keywords.strip())},flagshipSearchIntent:SEARCH_SRP,queryParameters:List((key:resultType,value:List(CONTENT)))),count:{count})&queryId=voyagerSearchDashClusters.92cc53470cef3c578ab1d34676d5320c"
        self.logger.info(f"making search_post request... {api_url}")

        default_evade()
        res = self._fetch(
            api_url,
            headers=self.API_HEADERS,
        )
        data = json.loads(res)["included"]

        social_counts = {}
        for row in data:
            if row['$type'] == 'com.linkedin.voyager.dash.feed.SocialActivityCounts':
                social_counts[row['urn']] = {
                    '#likes': row['numLikes'],
                    '#comments': row['numComments'],
                    '#shares': row['numShares'],
                }

        new_elements = []

        count = 0
        for included_element in data:
            if included_element["$type"] == "com.linkedin.voyager.dash.feed.Update":
                count += 1
                activity_uid = included_element['metadata']['backendUrn']
                item = {
                    "id": activity_uid,
                    "title": included_element["commentary"]["text"]["text"] if included_element["commentary"] != None else "",
                    "url": included_element["socialContent"]["shareUrl"].split('?')[0],
                    "likes": 0,
                    "comment": 0,
                    "shares": 0,
                    "images": [],
                    "users": [],
                }

                if included_element["actor"] == None:
                    logger.error(f"Actor field is empty. {item['url']}")
                    new_elements.append({})
                    continue

                # get and set publish date
                publish_date = int(time.time())
                date_string = included_element["actor"]["subDescription"]["text"].split('•')[0].strip()
                if date_string in ["Published", "now"]:
                    publish_date = publish_date
                elif date_string.endswith("yr"): # year
                    publish_date = publish_date - 3600 * 24 * 365 * int(date_string[:-2])
                elif date_string.endswith("mo"): # month
                    publish_date = publish_date - 3600 * 24 * 30 * int(date_string[:-2])
                elif date_string.endswith("w"): # week
                    publish_date = publish_date - 3600 * 24 * 7 * int(date_string[:-1])
                elif date_string.endswith("d"): # day
                    publish_date = publish_date - 3600 * 24 * 1 * int(date_string[:-1])
                elif date_string.endswith("h"): # hour
                    publish_date = publish_date - 3600 * 1 * 1 * int(date_string[:-1])
                elif date_string.endswith("m"): # minute
                    publish_date = publish_date - 60 * 1 * 1 * int(date_string[:-1])
                else:
                    logger.error(f"Cannot parse item date: {date_string}")
                    new_elements.append({})
                    continue
                item["publishedAt"] = publish_date * 1000

                # get likes count
                try:
                    uid_post = included_element['*socialDetail'].split('(')[1].split(',')[0]
                except:
                    uid_post = included_element['metadata']['backendUrn']
                socials = social_counts.get(uid_post)
                if socials:
                    item['likes'] = socials['#likes']
                    item['comment'] = socials['#comments']
                    item['shares'] = socials['#shares']

                # get user detail
                actor = included_element["actor"]
                actor_id = actor['backendUrn']
                is_company = False
                if ':company:' in actor_id:
                    is_company = True
                nav_url = actor['navigationContext']['actionTarget']

                if is_company:
                    username = nav_url.split('www.linkedin.com/')[-1].split('/')[1]
                    url = f"https://www.linkedin.com/company/{username}"
                else:
                    username = nav_url.split('.com/in/')[1].split('?')[0]
                    url = f"https://www.linkedin.com/in/{username}"
                base_path = actor["image"]["attributes"][0]["detailData"]
                valid = False
                if base_path.get("nonEntityCompanyLogo"):
                    base_path = base_path["nonEntityCompanyLogo"]["vectorImage"]
                    valid = True
                elif base_path.get("nonEntityProfilePicture"):
                    base_path = base_path["nonEntityProfilePicture"]["vectorImage"]
                    valid = True
                elif base_path.get('vectorImage'):
                    base_path = base_path["vectorImage"]
                    valid = True
                if valid:
                    image_artifact = base_path["artifacts"][0]
                    url_image = base_path["rootUrl"] + image_artifact["fileIdentifyingUrlPathSegment"]
                else:
                    url_image = None
                item["users"].append({
                    "id": f"{'company' if is_company else 'user'}:{username}",
                    "username": username,
                    "name": actor["name"]["text"],
                    "description": "Mini Company" if is_company else "Mini Profile",
                    "profileImage": url_image,
                    "url": url,
                    "from": "MiniCompany" if is_company else "MiniProfile",
                })

                if len(item["users"]) == 0:
                    logger.error(f"User not find for {item['url']}")

                # get media content
                included_content = included_element["content"]
                if included_content != None:
                    article_content = included_content["articleComponent"]
                    image_content = included_content["imageComponent"]
                    if image_content:
                        for item_image in image_content["images"]:
                            item_attribute = item_image["attributes"][0]["detailData"]["vectorImage"]
                            if not item_attribute:
                                continue
                            image_artifact = item_attribute["artifacts"][0]
                            item["images"].append({
                                "id": item_attribute["digitalmediaAsset"],
                                "url": item_attribute["rootUrl"] + image_artifact["fileIdentifyingUrlPathSegment"],
                                "width": image_artifact["width"],
                                "height": image_artifact["height"],
                                "expiresAt": image_artifact["expiresAt"],
                                "from": "Image",
                            })
                    if article_content:
                        item_image = {}
                        if article_content.get("largeImage"):
                            item_image = article_content["largeImage"]
                        elif article_content.get("smallImage"):
                            item_image = article_content["smallImage"]
                        if item_image:
                            item_attribute = item_image["attributes"][0]["detailData"]["vectorImage"]
                            if not item_attribute:
                                continue
                            image_artifact = item_attribute["artifacts"][0]
                            url_image = item_attribute["rootUrl"] + image_artifact["fileIdentifyingUrlPathSegment"]
                            item["images"].append({
                                "id": f"urn:li:imageFromArticle:{str(abs(hash(url_image)) % (10 ** 16))}",
                                "url": url_image,
                                "width": image_artifact["width"],
                                "height": image_artifact["height"],
                                "expiresAt": image_artifact["expiresAt"],
                                "from": "Article",
                            })
                new_elements.append(item)

        results.extend(new_elements)
        results = results[
            :limit
        ]  # always trim results, no matter what the request returns

        logger.info(f"{len(results)} items grabbed.")
        # recursive base case
        if count == 0 or (
            limit is not None
            and (
                len(results) >= limit  # if our results exceed set limit
                # or len(results) / count >= LinkedIn._MAX_REPEATED_REQUESTS
            )
        ) or len(new_elements) == 0:
            return results

        self.logger.debug(f"results grew to {len(results)}")

        return self.search_post(keywords, results=results, limit=limit)


