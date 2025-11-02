import os
import re
import sys
import time
import json
import hashlib
import requests
import traceback
from requests import Request
from urllib.parse import urlparse
from threading import Thread, Lock

from django.http import HttpResponse, JsonResponse
from django.http import QueryDict
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.cache import cache_page



def facebook_proxy(request, url, requests_args=None):
    api_roots = [
        'http://proxy-facebook1/',
        'http://proxy-facebook2/',
        'http://proxy-facebook3/',
    ]
    if 'user' in url:
        api_root = api_roots[0]
    else:
        params = request.GET.copy()
        api_index = int(hashlib.sha1(json.dumps(params).encode("utf-8")).hexdigest(), 16) % (len(api_roots)-1)
        api_root = api_roots[api_index+1]
    print(f"Routing to {api_root} from {url}")
    return proxy_response(api_root, request, url, requests_args)


def linkedin_proxy(request, url, requests_args=None):
    api_roots = [
        'http://proxy-linkedin1/',
        'http://proxy-linkedin2/',
    ]
    if 'user' in url:
        api_root = api_roots[0]
    else:
        params = request.GET.copy()
        api_index = int(hashlib.sha1(json.dumps(params).encode("utf-8")).hexdigest(), 16) % (len(api_roots)-1)
        api_root = api_roots[api_index+1]
    print(f"Routing to {api_root} from {url}")
    return proxy_response(api_root, request, url, requests_args)


def instagram_proxy(request, url, requests_args=None):
    api_roots = [
        'http://proxy-instagram1/',
        'http://proxy-instagram2/',
    ]
    if 'user' in url:
        api_root = api_roots[0]
    else:
        params = request.GET.copy()
        api_index = int(hashlib.sha1(json.dumps(params).encode("utf-8")).hexdigest(), 16) % (len(api_roots)-1)
        api_root = api_roots[api_index+1]
    print(f"Routing to {api_root} from {url}")
    return proxy_response(api_root, request, url, requests_args)


def twitter_proxy(request, url, requests_args=None):
    api_roots = [
        'http://proxy-twitter1/',
        'http://proxy-twitter2/',
    ]
    if 'user' in url:
        api_root = api_roots[0]
    else:
        params = request.GET.copy()
        api_index = int(hashlib.sha1(json.dumps(params).encode("utf-8")).hexdigest(), 16) % (len(api_roots)-1)
        api_root = api_roots[api_index+1]
    print(f"Routing to {api_root} from {url}")
    return proxy_response(api_root, request, url, requests_args)


def tiktok_proxy(request, url, requests_args=None):
    api_roots = [
        'http://proxy-tiktok1/',
        'http://proxy-tiktok2/',
    ]
    if 'user' in url:
        api_root = api_roots[0]
    else:
        params = request.GET.copy()
        api_index = int(hashlib.sha1(json.dumps(params).encode("utf-8")).hexdigest(), 16) % (len(api_roots)-1)
        api_root = api_roots[api_index+1]
    print(f"Routing to {api_root} from {url}")
    return proxy_response(api_root, request, url, requests_args)


def amazon_proxy(request, url, requests_args=None):
    api_roots = [
        'http://proxy-amazon1/',
    ]
    params = request.GET.copy()
    api_index = int(hashlib.sha1(json.dumps(params).encode("utf-8")).hexdigest(), 16) % (len(api_roots))
    api_root = api_roots[api_index]
    print(f"Routing to {api_root} from {url}")
    return proxy_response(api_root, request, url, requests_args)


def youtube_proxy(request, url, requests_args=None):
    api_roots = [
        'http://proxy-youtube1/',
    ]
    params = request.GET.copy()
    api_index = int(hashlib.sha1(json.dumps(params).encode("utf-8")).hexdigest(), 16) % (len(api_roots))
    api_root = api_roots[api_index]
    print(f"Routing to {api_root} from {url}")
    return proxy_response(api_root, request, url, requests_args)





def proxy_response(api_root, request, url, requests_args=None):

    """
    Forward as close to an exact copy of the request as possible along to the
    given url.  Respond with as close to an exact copy of the resulting
    response as possible.
    If there are any additional arguments you wish to send to requests, put
    them in the requests_args dictionary.
    """
    requests_args = {}
    headers = get_headers(request.META)
    params = request.GET.copy()

    if 'headers' not in requests_args:
        requests_args['headers'] = {}
    if 'data' not in requests_args:
        requests_args['data'] = request.body
    if 'params' not in requests_args:
        requests_args['params'] = QueryDict('', mutable=True)

    # Overwrite any headers and params from the incoming request with explicitly
    # specified values for the requests library.
    headers.update(requests_args['headers'])
    params.update(requests_args['params'])

    # If there's a content-length header from Django, it's probably in all-caps
    # and requests might not notice it, so just remove it.
    for key in list(headers.keys()):
        if key.lower() == 'content-length':
            del headers[key]

    requests_args['headers'] = headers
    requests_args['params'] = params

    for _ in range(10):
        try:
            response = requests.request(request.method, api_root + url, **requests_args)
            break
        except requests.exceptions.ConnectionError:
            print(f"Error: Cannot connect to backend: {request.method} {api_root + url}")
            time.sleep(60)
    else:
        print(f"Error: Cannot connect to backend: {request.method} {api_root + url}")
        return HttpResponse(status=500)

    # do manipulation for response
    resp_content = response.content
    ###

    proxy_response = HttpResponse(
        resp_content,
        status=response.status_code)

    excluded_headers = set([
        # Hop-by-hop headers
        # ------------------
        # Certain response headers should NOT be just tunneled through.  These
        # are they.  For more info, see:
        # http://www.w3.org/Protocols/rfc2616/rfc2616-sec13.html#sec13.5.1
        'connection', 'keep-alive', 'proxy-authenticate',
        'proxy-authorization', 'te', 'trailers', 'transfer-encoding',
        'upgrade',

        # Although content-encoding is not listed among the hop-by-hop headers,
        # it can cause trouble as well.  Just let the server set the value as
        # it should be.
        'content-encoding',

        # Since the remote server may or may not have sent the content in the
        # same encoding as Django will, let Django worry about what the length
        # should be.
        'content-length',
    ])
    for key, value in response.headers.items():
        if key.lower() in excluded_headers:
            continue
        elif key.lower() == 'location':
            # If the location is relative at all, we want it to be absolute to
            # the upstream server.
            proxy_response[key] = make_absolute_location(response.url, value)
        else:
            proxy_response[key] = value

    return proxy_response


def get_headers(environ):
    """
    Retrieve the HTTP headers from a WSGI environment dictionary.  See
    https://docs.djangoproject.com/en/dev/ref/request-response/#django.http.HttpRequest.META
    """
    headers = {}
    for key, value in environ.items():
        # Sometimes, things don't like when you send the requesting host through.
        if key.startswith('HTTP_') and key != 'HTTP_HOST':
            headers[key[5:].replace('_', '-')] = value
        elif key in ('CONTENT_TYPE', 'CONTENT_LENGTH'):
            headers[key.replace('_', '-')] = value

    return headers


def make_absolute_location(base_url, location):
    """
    Convert a location header into an absolute URL.
    """
    absolute_pattern = re.compile(r'^[a-zA-Z]+://.*$')
    if absolute_pattern.match(location):
        return location

    parsed_url = urlparse(base_url)

    if location.startswith('//'):
        # scheme relative
        return parsed_url.scheme + ':' + location

    elif location.startswith('/'):
        # host relative
        return parsed_url.scheme + '://' + parsed_url.netloc + location

    else:
        # path relative
        return parsed_url.scheme + '://' + parsed_url.netloc + parsed_url.path.rsplit('/', 1)[0] + '/' + location

    return location