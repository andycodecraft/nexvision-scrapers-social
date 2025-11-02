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
from linkedin_api import LinkedIn
from requests import Request

# CACHE_TIME = int(os.environ.get('CACHE_TIME')) * 3600
CACHE_TIME = int(os.environ.get('CACHE_TIME'))
LINKEDIN_USERNAME = os.environ.get('LINKEDIN_USERNAME')
LINKEDIN_PASSWORD = os.environ.get('LINKEDIN_PASSWORD')
# LINKEDIN_USERNAME = "nexvisionlab@gmail.com"
# LINKEDIN_PASSWORD = "Password2020!"

if 'runserver' in sys.argv:
    api_backend = LinkedIn(LINKEDIN_USERNAME, LINKEDIN_PASSWORD)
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
        res = api_backend.search_people(params['q'], filter=params.get('filter', None), results=[])
        print("Success[search_user]:", f"Returned {len(res)} results", flush=True)
    except Exception as ex:
        traceback.print_exc()
        print("Error[search_user]:", ex)
        statusCode = 500
    finally:
        mutex_backend.release()
    sys.stdout.flush()
    return JsonResponse(remove_amp_from_url(res), safe=False, status=statusCode)


# get user filter
@cache_page(CACHE_TIME)
def get_user_filter(request):

    params = request.GET.copy()
    if 'q' not in params:
        return JsonResponse([], safe=False)

    res = []
    statusCode = 200
    mutex_backend.acquire()
    try:
        res = api_backend.get_people_filter(params['q'])
        print("Success[get_user_filter]:", f"Returned {len(res)} results", flush=True)
    except Exception as ex:
        traceback.print_exc()
        print("Error[get_user_filter]:", ex)
        statusCode = 500
    finally:
        mutex_backend.release()
    sys.stdout.flush()
    return JsonResponse(remove_amp_from_url(res), safe=False, status=statusCode)


# get user detail
@cache_page(CACHE_TIME)
def get_user_detail(request):

    params = request.GET.copy()
    if 'q' not in params:
        return JsonResponse([], safe=False)

    res = []
    statusCode = 200
    mutex_backend.acquire()
    try:
        res = api_backend.get_people_detail(params['q'])
        print("Success[get_user_detail]:", f"Returned {len(res)} results", flush=True)
    except Exception as ex:
        traceback.print_exc()
        print("Error[get_user_detail]:", ex)
        statusCode = 500
    finally:
        mutex_backend.release()
    sys.stdout.flush()
    return JsonResponse(remove_amp_from_url(res), safe=False, status=statusCode)


# search content
@cache_page(CACHE_TIME * 3600)
def get_post_for_user(request):

    params = request.GET.copy()
    if 'id' not in params:
        return JsonResponse([], safe=False)

    res = []
    statusCode = 200
    mutex_backend.acquire()
    try:
        res = api_backend.get_post_for_people(params['id'], results=[])
        print("Success[get_post_for_user]:", f"Returned {len(res)} results", flush=True)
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
            res = api_backend.search_post(params['q'], period=params['period'], limit=300, results=[])
        else:
            res = api_backend.search_post(params['q'], limit=100, results=[])
        print("Success[search_post]:", f"Returned {len(res)} results", flush=True)
    except Exception as ex:
        traceback.print_exc()
        print("Error[search_post]:", ex)
        statusCode = 500
    finally:
        mutex_backend.release()
    sys.stdout.flush()
    return JsonResponse(remove_amp_from_url(res), safe=False, status=statusCode)
