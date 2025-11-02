from django.conf.urls import url
from django.urls import path

from . import views

urlpatterns = [
    
    url(r'^search_user', views.search_user, name='search_user'),
    url(r'^get_post_for_user', views.get_post_for_user, name='get_post_for_user'),
    
    url(r'^get_post_for_location', views.get_post_for_location, name='get_post_for_location'),
    
    url(r'^search_post', views.search_post, name='search_post'),
]