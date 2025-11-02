from django.conf.urls import url
from django.urls import path

from . import views

urlpatterns = [

    url(r'^status', views.status, name='status'),

    url(r'^search_user', views.search_user, name='search_user'),
    url(r'^get_user_filter', views.get_user_filter, name='get_user_filter'),
    url(r'^get_user_detail', views.get_user_detail, name='get_user_detail'),

    url(r'^get_post_for_user', views.get_post_for_user, name='get_post_for_user'),

    url(r'^search_post', views.search_post, name='search_post'),
]