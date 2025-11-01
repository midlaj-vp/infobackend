from django.urls import path
from . import views

urlpatterns = [
    path('predict/', views.predict_weather, name='predict_weather'),
]
