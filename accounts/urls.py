
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views


urlpatterns = [
    path(
        '',
        views.home,
        name='home'
    ),

    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='accounts/login.html'
        ),
        name='login'
    ),

    path(
        'dashboard/',
        views.dashboard,
        name='dashboard'
    ),

    path(
        'set-password/<uidb64>/<token>/',
        views.set_password_view,
        name='set_password'
    ),

]