from tutor import hooks

hooks.Filters.CONFIG_DEFAULTS.add_items([
    ("LOGIN_CAPTCHA_SITE_KEY", ""),
    ("LOGIN_CAPTCHA_SECRET_KEY", ""),
])

hooks.Filters.ENV_PATCHES.add_item((
    "openedx-lms-common-settings",
    'LOGIN_CAPTCHA_SITE_KEY = "{{ LOGIN_CAPTCHA_SITE_KEY }}"\n'
    'LOGIN_CAPTCHA_SECRET_KEY = "{{ LOGIN_CAPTCHA_SECRET_KEY }}"\n',
))

hooks.Filters.ENV_PATCHES.add_item((
    "mfe-lms-common-settings",
    'MFE_CONFIG["ENABLE_DYNAMIC_REGISTRATION_FIELDS"] = True',
))
