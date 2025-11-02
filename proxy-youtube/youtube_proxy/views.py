import os
import re
import sys
import time
import json
import requests
import traceback
from requests import Request
from urllib.parse import urlparse
from threading import Thread, Lock

from django.http import HttpResponse, JsonResponse
from django.http import QueryDict
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.cache import cache_page


from youtube_api import Youtube

CACHE_TIME = int(os.environ.get('CACHE_TIME')) * 3600
YOUTUBE_KEY = os.environ.get('GOOGLE_KEY')

api_backend = Youtube(YOUTUBE_KEY)


# search user
@cache_page(CACHE_TIME)
def search_user(request):

    params = request.GET.copy()
    if 'q' not in params:
        return JsonResponse([], safe=False)

    res = []
    statusCode = 200
    try:
        if 'detail' in params and params['detail'] == 'true':
            res = api_backend.search_people(params['q'], limit=30)
        else:
            res = api_backend.search_people(params['q'])
    except Exception as ex:
        traceback.print_exc()
        print("Error[search_user]:", ex)
        statusCode = 500
    sys.stdout.flush()
    return JsonResponse(res, safe=False, status=statusCode)


# search content
@cache_page(CACHE_TIME)
def get_post_for_user(request):

    params = request.GET.copy()
    if 'id' not in params:
        return JsonResponse([], safe=False)
    
    res = []
    statusCode = 200
    try:
        res = api_backend.get_post_for_people(params['id'], results=[])
    except Exception as ex:
        traceback.print_exc()
        print("Error[get_post_for_user]:", ex)
        statusCode = 500
    sys.stdout.flush()
    return JsonResponse(res, safe=False, status=statusCode)


# search content
@cache_page(CACHE_TIME)
def get_post_for_location(request):

    params = request.GET.copy()
    if 'center_lat' not in params or 'center_lon' not in params or 'radius' not in params:
        return JsonResponse([], safe=False)
    
    res = []
    statusCode = 200
    try:
        res = api_backend.get_post_for_location(
            (float(params['center_lat']), float(params['center_lon'])),
            radius=int(float(params['radius'])),
            results=[]
            )
    except Exception as ex:
        traceback.print_exc()
        print("Error[get_post_for_location]:", ex)
        statusCode = 500
    sys.stdout.flush()
    return JsonResponse(res, safe=False, status=statusCode)


# search content
@cache_page(CACHE_TIME)
def search_post(request):

    params = request.GET.copy()
    if 'q' not in params:
        return JsonResponse([], safe=False)
    
    res = []
    statusCode = 200
    try:
        if 'period' in params:
            res = api_backend.search_post(params['q'], period=params['period'], limit=100, results=[])
        else:
            res = api_backend.search_post(params['q'], limit=100, results=[])
    except Exception as ex:
        traceback.print_exc()
        print("Error[search_post]:", ex)
        statusCode = 500
    sys.stdout.flush()
    return JsonResponse(res, safe=False, status=statusCode)






