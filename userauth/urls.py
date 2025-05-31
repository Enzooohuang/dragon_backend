from django.urls import path
from userauth import views

urlpatterns = [
    path('email-login/', views.email_login, name='email-login'),
]
