from django.urls import path, include
from userauth import views

urlpatterns = [
    path('signup/', views.signup, name='signup'),
    path('email-login/', views.email_login, name='email-login'),
    path('logout/', views.logout_view, name='logout'),
    path('check-auth/', views.check_auth, name='check-auth'),
    path('check-session/', views.check_session, name='check-session'),
    path('google-auth/', views.google_auth, name='google-auth'),
    path('google-callback/', views.google_callback, name='google-callback'),
    path('csrf-token/', views.csrf_token, name='csrf-token'),
    path('auth/', include('social_django.urls', namespace='social')),
]
