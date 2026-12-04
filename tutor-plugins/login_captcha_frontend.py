from tutor import hooks
from tutormfe.hooks import PLUGIN_SLOTS
from tutormfe.hooks import EXTERNAL_SCRIPTS

PLUGIN_SLOTS.add_item((
    "authn",
    "org.openedx.frontend.authn.login_component.v1",
    """
    {
      op: PLUGIN_OPERATIONS.Insert,
      widget: {
        id: 'login_captcha_widget',
        type: DIRECT_PLUGIN,
        priority: 1,
        RenderWidget: LoginCaptchaWidget,
      },
    }
    """,
))

hooks.Filters.ENV_PATCHES.add_items([
    (
        "mfe-env-config-buildtime-imports",
        """
import { useEffect as lcUseEffect, useRef as lcUseRef, createElement as lcCreateElement } from 'react';
import { getAuthenticatedHttpClient } from '@edx/frontend-platform/auth';
""",
    ),
    (
        "mfe-env-config-buildtime-definitions",
        """
const LC_SITE_KEY = '{{ LOGIN_CAPTCHA_SITE_KEY }}';
let lcToken = '';
let lcWidgetId = null;
let lcInterceptorAdded = false;

const lcLoadScript = () => new Promise((resolve) => {
  if (window.grecaptcha && window.grecaptcha.render) {
    resolve();
    return;
  }
  window.lcOnLoaded = () => resolve();
  const script = document.createElement('script');
  script.src = 'https://www.google.com/recaptcha/api.js?onload=lcOnLoaded&render=explicit';
  script.async = true;
  document.head.appendChild(script);
});

const lcAddInterceptor = () => {
  if (lcInterceptorAdded) {
    return;
  }
  lcInterceptorAdded = true;
  getAuthenticatedHttpClient().interceptors.request.use((config) => {
    const isLogin = config.method === 'post'
      && typeof config.url === 'string'
      && config.url.indexOf('/login_session/') !== -1
      && typeof config.data === 'string';
    if (isLogin) {
      config.data += '&captcha_token=' + encodeURIComponent(lcToken);
      lcToken = '';
      if (window.grecaptcha && lcWidgetId !== null) {
        window.grecaptcha.reset(lcWidgetId);
      }
    }
    return config;
  });
};

const LoginCaptchaWidget = () => {
  const boxRef = lcUseRef(null);
  lcUseEffect(() => {
    let cancelled = false;
    lcLoadScript().then(() => {
      if (cancelled || !boxRef.current) {
        return;
      }
      lcWidgetId = window.grecaptcha.render(boxRef.current, {
        sitekey: LC_SITE_KEY,
        callback: (token) => { lcToken = token; },
        'expired-callback': () => { lcToken = ''; },
      });
      lcAddInterceptor();
    });
    return () => {
      cancelled = true;
      lcWidgetId = null;
      lcToken = '';
    };
  }, []);
  return lcCreateElement('div', { ref: boxRef, className: 'd-flex justify-content-center my-3' });
};
""",
    ),
])

EXTERNAL_SCRIPTS.add_item(("authn", "SignupCaptchaLoader"))

hooks.Filters.ENV_PATCHES.add_item(
    (
        "mfe-env-config-buildtime-definitions",
        """
class SignupCaptchaLoader {
  constructor({ config }) {
    this.config = config;
  }

  loadScript() {
    const SITE_KEY = '{{ LOGIN_CAPTCHA_SITE_KEY }}';
    const state = { token: '', widgetId: null };

    const mount = () => {
      const button = document.getElementById('register-user');
      if (!button || !button.parentNode) {
        return;
      }
      const prev = button.previousElementSibling;
      if (prev && prev.id === 'signup-captcha-box') {
        return;
      }
      const box = document.createElement('div');
      box.id = 'signup-captcha-box';
      box.className = 'd-flex justify-content-center mt-3';
      button.parentNode.insertBefore(box, button);
      state.token = '';
      lcLoadScript().then(() => {
        if (!box.isConnected) {
          return;
        }
        state.widgetId = window.grecaptcha.render(box, {
          sitekey: SITE_KEY,
          callback: (t) => { state.token = t; },
          'expired-callback': () => { state.token = ''; },
        });
      });
    };

    new MutationObserver(mount).observe(document.documentElement, { childList: true, subtree: true });

    const origOpen = XMLHttpRequest.prototype.open;
    const origSend = XMLHttpRequest.prototype.send;
    XMLHttpRequest.prototype.open = function (method, url) {
      this._scMethod = String(method).toUpperCase();
      this._scUrl = String(url);
      return origOpen.apply(this, arguments);
    };
    XMLHttpRequest.prototype.send = function (body) {
      const isSignup = this._scMethod === 'POST'
        && this._scUrl.indexOf('/account/registration/') !== -1
        && typeof body === 'string';
      if (isSignup) {
        body += '&captcha_token=' + encodeURIComponent(state.token);
        state.token = '';
        if (window.grecaptcha && state.widgetId !== null) {
          window.grecaptcha.reset(state.widgetId);
        }
      }
      return origSend.call(this, body);
    };
  }
}
""",
    )
)
