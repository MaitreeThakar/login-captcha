"""
URLs for login_captcha.
"""
from django.urls import path  
from .views import SendLoginOtpView, SendOtpView, verify_login_otp
urlpatterns = [
    # TODO: Fill in URL patterns and views here.
    path("v1/send_otp", SendOtpView.as_view(), name="send_otp"),
    path("v1/send_login_otp", SendLoginOtpView.as_view(), name="send_login_otp"),
    path("v1/verify_login_otp", verify_login_otp, name="verify_login_otp"),
]


