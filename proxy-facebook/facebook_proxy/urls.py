from django.conf.urls import url
from django.urls import path

from . import views

urlpatterns = [

    url(r'^status', views.status, name='status'),

    url(r'^search_user', views.search_user, name='search_user'),
    url(r'^search_location', views.search_location, name='search_location'),
    url(r'^get_post_for_user', views.get_post_for_user, name='get_post_for_user'),

    url(r'^search_post', views.search_post, name='search_post'),
]