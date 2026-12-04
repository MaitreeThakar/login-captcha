"""Settings for login_captcha."""

FILTER_STEPS = {
    "org.openedx.learning.student.registration.requested.v1":
        "login_captcha.pipeline.RegistrationCaptchaStep",
}

MIDDLEWARE_CLASS = "login_captcha.middleware.LoginCaptchaMiddleware"


def plugin_settings(settings):
    """Add our signup filter step, login middleware and extension form."""
    for filter_type, step in FILTER_STEPS.items():
        config = settings.OPEN_EDX_FILTERS_CONFIG.setdefault(filter_type, {})
        config["fail_silently"] = False
        pipeline = config.setdefault("pipeline", [])
        if step not in pipeline:
            pipeline.append(step)

    if MIDDLEWARE_CLASS not in settings.MIDDLEWARE:
        settings.MIDDLEWARE.append(MIDDLEWARE_CLASS)

    settings.PROFILE_EXTENSION_FORM = "login_captcha.forms.UserMobileForm"
