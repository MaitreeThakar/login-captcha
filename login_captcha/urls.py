"""
URLs for login_captcha.
"""
from django.urls import path  
from .views import SendOtpView


urlpatterns = [
    # TODO: Fill in URL patterns and views here.
    path("v1/send_otp", SendOtpView.as_view(), name="send_otp"),

]


