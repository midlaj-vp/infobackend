from django.urls import path
from .views import live_prediction

urlpatterns = [
    path('live/', live_prediction, name='live_prediction'),
]
