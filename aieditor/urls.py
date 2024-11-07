from django.urls import path
from aieditor import views

urlpatterns = [
    path('get-ai-response/', views.get_ai_response, name='get-ai-response'),
]
