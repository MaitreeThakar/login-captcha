import logging

from django.conf import settings
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .mobile import normalize_mobile
from .otp import create_otp

log = logging.getLogger(__name__)


class SendOtpView(APIView):
    authentication_classes = []  # user is not logged in yet
    permission_classes = [AllowAny]

    def post(self, request):
        mobile = normalize_mobile(request.data.get("mobile_number"))
        if not mobile:
            return Response({"error_code": "invalid-mobile"}, status=400)
        code = create_otp(mobile)
        if code is None:
            return Response({"error_code": "otp-rate-limited"}, status=429)
        if settings.DEBUG:  # development only
            log.warning("[OTP] %s -> %s", mobile, code)
        return Response({"sent": True})