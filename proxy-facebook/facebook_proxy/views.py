import json
import os
import re
import sys
import time
import traceback
from threading import Lock, Thread
from urllib.parse import urlparse

import requests
from django.http import HttpResponse, JsonResponse, QueryDict
from django.views.decorators.cache import cache_page
from django.views.decorators.csrf import csrf_exempt
from facebook_api import Facebook
from requests import Request

CACHE_TIME = int(os.environ.get('CACHE_TIME')) * 3600
USERNAME = os.environ.get('USERNAME')
PASSWORD = os.environ.get('PASSWORD')
# USERNAME = "andreapsg4@yahoo.com"
# PASSWORD = "Password2020!"


if 'runserver' in sys.argv:
    api_backend = Facebook(USERNAME, PASSWORD)
else:
    api_backend = None
mutex_backend = Lock()


def remove_amp_from_url(jsonData):
    return json.loads(json.dumps(jsonData).replace("&amp;", "&"))


def status(request):
    statusCode = 200
    mutex_backend.acquire()
    try:
        res = api_backend.check_status()
    except Exception as ex:
        traceback.print_exc()
        print("Error[status]:", ex)
        statusCode = 500
    finally:
        mutex_backend.release()
    return HttpResponse(status=statusCode)


# search user
@cache_page(CACHE_TIME)
def search_user(request):

    params = request.GET.copy()
    if 'q' not in params:
        return JsonResponse([], safe=False)

    res = []
    statusCode = 200
    mutex_backend.acquire()
    try:
        if 'detail' in params and params['detail'] == 'true':
            res = api_backend.search_people(params['q'], limit=30)
        else:
            res = api_backend.search_people(params['q'])
    except Exception as ex:
        traceback.print_exc()
        print("Error[search_user]:", ex)
        statusCode = 500
    finally:
        mutex_backend.release()
    sys.stdout.flush()
    return JsonResponse(remove_amp_from_url(res), safe=False, status=statusCode)


# search location
@cache_page(CACHE_TIME*7)
def search_location(request):

    params = request.GET.copy()
    if 'q' not in params or 'location' not in params:
        return JsonResponse([], safe=False)

    res = []
    statusCode = 200
    mutex_backend.acquire()
    try:
        res = api_backend.search_location(params['q'], params['location'])
    except Exception as ex:
        traceback.print_exc()
        print("Error[search_location]:", ex)
        statusCode = 500
    finally:
        mutex_backend.release()
    sys.stdout.flush()
    return JsonResponse(remove_amp_from_url(res), safe=False, status=statusCode)


# search content
noResultCountDictUser = {}
@cache_page(CACHE_TIME)
def get_post_for_user(request):

    params = request.GET.copy()
    if 'id' not in params:
        return JsonResponse([], safe=False)

    res = []
    statusCode = 200
    mutex_backend.acquire()
    try:
        res = api_backend.get_post_for_people(params['id'], results=[])
        if len(res) == 0:
            if params['id'] not in noResultCountDictUser:
                noResultCountDictUser[params['id']] = 0
            noResultCountDictUser[params['id']] += 1
            if noResultCountDictUser[params['id']] >= 5:
                noResultCountDictUser[params['id']] = 0
            else:
                raise Exception(f"No results. retry: {noResultCountDictUser[params['id']]}")
    except Exception as ex:
        traceback.print_exc()
        print("Error[get_post_for_user]:", ex)
        statusCode = 500
    finally:
        mutex_backend.release()
    sys.stdout.flush()
    return JsonResponse(remove_amp_from_url(res), safe=False, status=statusCode)


# search content
noResultCountDictPost = {}
@cache_page(CACHE_TIME)
def search_post(request):

    params = request.GET.copy()
    if 'q' not in params:
        return JsonResponse([], safe=False)

    res = []
    statusCode = 200
    mutex_backend.acquire()
    try:
        if 'period' in params:
            res = api_backend.search_post(params['q'], period=params['period'], limit=100, results=[])
        else:
            res = api_backend.search_post(params['q'], limit=100, results=[])
        if len(res) == 0:
            if params['q'] not in noResultCountDictPost:
                noResultCountDictPost[params['q']] = 0
            noResultCountDictPost[params['q']] += 1
            if noResultCountDictPost[params['q']] >= 5:
                noResultCountDictPost[params['q']] = 0
            else:
                raise Exception(f"No results. retry: {noResultCountDictPost[params['q']]}")
    except Exception as ex:
        traceback.print_exc()
        print("Error[search_post]:", ex)
        statusCode = 500
    finally:
        mutex_backend.release()
    sys.stdout.flush()
    return JsonResponse(remove_amp_from_url(res), safe=False, status=statusCode)
