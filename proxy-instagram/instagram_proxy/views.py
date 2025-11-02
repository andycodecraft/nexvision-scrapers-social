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
from instagram_api import Instagram
from requests import Request

CACHE_TIME = int(os.environ.get('CACHE_TIME')) * 3600
USERNAME = os.environ.get('USERNAME')
PASSWORD = os.environ.get('PASSWORD')
# USERNAME = "antonioNR73@gmail.com"
# PASSWORD = "P@ssw0rd"


if 'runserver' in sys.argv:
    api_backend = Instagram(USERNAME, PASSWORD)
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
        res = api_backend.search_user(params['q'], results=[])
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
        res = api_backend.search_location(params['location'], results=[])
    except Exception as ex:
        traceback.print_exc()
        print("Error[search_location]:", ex)
        statusCode = 500
    finally:
        mutex_backend.release()
    sys.stdout.flush()
    return JsonResponse(remove_amp_from_url(res), safe=False, status=statusCode)


# search content
@cache_page(CACHE_TIME)
def get_post_for_user(request):

    params = request.GET.copy()
    if 'id' not in params:
        return JsonResponse([], safe=False)

    res = []
    statusCode = 200
    mutex_backend.acquire()
    try:
        res = api_backend.get_post_for_user(params['id'], results=[])
    except Exception as ex:
        traceback.print_exc()
        print("Error[get_post_for_user]:", ex)
        statusCode = 500
    finally:
        mutex_backend.release()
    sys.stdout.flush()
    return JsonResponse(remove_amp_from_url(res), safe=False, status=statusCode)


# search content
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
            res = api_backend.search_post(params['q'], params['period'], results=[])
        else:
            res = api_backend.search_post(params['q'], results=[])
    except Exception as ex:
        traceback.print_exc()
        print("Error[search_post]:", ex)
        statusCode = 500
    finally:
        mutex_backend.release()
    sys.stdout.flush()
    return JsonResponse(remove_amp_from_url(res), safe=False, status=statusCode)






