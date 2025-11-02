from django.conf.urls import url
from django.urls import path

from . import views

urlpatterns = [
    url(r'^facebook/(?P<url>.*)$', views.facebook_proxy, name='facebook_proxy'),
    url(r'^linkedin/(?P<url>.*)$', views.linkedin_proxy, name='linkedin_proxy'),
    url(r'^instagram/(?P<url>.*)$', views.instagram_proxy, name='instagram_proxy'),
    url(r'^twitter/(?P<url>.*)$', views.twitter_proxy, name='twitter_proxy'),
    url(r'^tiktok/(?P<url>.*)$', views.tiktok_proxy, name='tiktok_proxy'),
    url(r'^amazon/(?P<url>.*)$', views.amazon_proxy, name='amazon_proxy'),
    url(r'^youtube/(?P<url>.*)$', views.youtube_proxy, name='youtube_proxy'),
]