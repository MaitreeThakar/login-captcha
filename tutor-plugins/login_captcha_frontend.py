from tutor import hooks
from tutormfe.hooks import PLUGIN_SLOTS
from tutormfe.hooks import EXTERNAL_SCRIPTS

#mechanism for inserting your component into an existing MFE page.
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

PLUGIN_SLOTS.add_item((
    "authn",
    "org.openedx.frontend.authn.login_component.v1",
    """
    {
      op: PLUGIN_OPERATIONS.Insert,
      widget: {
        id: 'login_otp_widget',
        type: DIRECT_PLUGIN,
        priority: 51,
        RenderWidget: LoginOtpWidget,
      },
    }
    """,
))

PLUGIN_SLOTS.add_item((
    "authn",
    "org.openedx.frontend.authn.login_component.v1",
    """
    {
      op: PLUGIN_OPERATIONS.Hide,
      widgetId: 'default_contents',
    }
    """,
))

hooks.Filters.ENV_PATCHES.add_items([
    (
        "mfe-env-config-buildtime-imports",
        """
import { useEffect as lcUseEffect, useRef as lcUseRef, useState as lcUseState, createElement as lcCreateElement } from 'react';
import { getAuthenticatedHttpClient } from '@edx/frontend-platform/auth';
import { getConfig as lcGetConfig } from '@edx/frontend-platform';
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

    const otpMessage = (text, isError) => {
      const el = document.getElementById('signup-otp-msg');
      if (el) {
        el.textContent = text;
        el.className = 'small mt-1 ' + (isError ? 'text-danger' : 'text-success');
      }
    };

    const mountOtp = (beforeNode) => {
      const wrap = document.createElement('div');
      wrap.id = 'signup-otp-box';
      wrap.className = 'mt-3';
      wrap.innerHTML = '<div class="d-flex">'
        + '<input id="signup-otp-input" class="form-control mr-2" type="text" inputmode="numeric" maxlength="6" placeholder="Enter OTP" autocomplete="one-time-code" />'
        + '<button id="signup-otp-send" type="button" class="btn btn-outline-primary text-nowrap">Send OTP</button>'
        + '</div>'
        + '<div id="signup-otp-msg" class="small mt-1"></div>';
      beforeNode.parentNode.insertBefore(wrap, beforeNode);

      const sendBtn = wrap.querySelector('#signup-otp-send');
      sendBtn.addEventListener('click', () => {
        const mobileInput = document.querySelector('input[name="mobile_number"]');
        const mobile = mobileInput ? mobileInput.value.trim() : '';
        if (!mobile) {
          otpMessage('Enter your mobile number above first.', true);
          return;
        }
        sendBtn.disabled = true;
        otpMessage('Sending OTP...', false);
        const url = lcGetConfig().LMS_BASE_URL + '/api/login_captcha/v1/send_otp';
        fetch(url, { method: 'POST', body: new URLSearchParams({ mobile_number: mobile }) })
          .then((res) => res.json().catch(() => ({})).then((data) => ({ status: res.status, data: data })))
          .then((result) => {
            if (result.status === 200) {
              otpMessage('OTP sent. Enter it below.', false);
              let left = 60;
              sendBtn.textContent = 'Resend in ' + left + 's';
              const timer = setInterval(() => {
                left -= 1;
                if (left <= 0) {
                  clearInterval(timer);
                  sendBtn.disabled = false;
                  sendBtn.textContent = 'Resend OTP';
                } else {
                  sendBtn.textContent = 'Resend in ' + left + 's';
                }
              }, 1000);
              return;
            }
            sendBtn.disabled = false;
            if (result.data.error_code === 'invalid-mobile') {
              otpMessage('Enter a valid Indian mobile number.', true);
            } else if (result.status === 429) {
              otpMessage('Please wait before requesting another OTP.', true);
            } else {
              otpMessage('Could not send OTP. Please try again.', true);
            }
          })
          .catch(() => {
            sendBtn.disabled = false;
            otpMessage('Could not reach the server.', true);
          });
      });
    };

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
      mountOtp(box);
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
        const otpInput = document.getElementById('signup-otp-input');
        body += '&captcha_token=' + encodeURIComponent(state.token);
        body += '&otp=' + encodeURIComponent(otpInput ? otpInput.value.trim() : '');
        state.token = '';
        if (window.grecaptcha && state.widgetId !== null) {
          window.grecaptcha.reset(state.widgetId);
        }
        this.addEventListener('load', () => {
          if (this.status === 400 && String(this.responseText).indexOf('otp-invalid') !== -1) {
            otpMessage('Invalid or expired OTP. Please send a new OTP.', true);
          }
        });
      }
      return origSend.call(this, body);
    };
  }
}
""",
    )
)

hooks.Filters.ENV_PATCHES.add_item(
    (
        "mfe-env-config-buildtime-definitions",
        """
const LoginOtpWidget = () => {
  const [identifier, setIdentifier] = lcUseState('');
  const [otp, setOtp] = lcUseState('');
  const [sent, setSent] = lcUseState(false);
  const [message, setMessage] = lcUseState({ text: '', error: false });
  const [wait, setWait] = lcUseState(0);
  const [busy, setBusy] = lcUseState(false);

  lcUseEffect(() => {
    if (wait <= 0) {
      return undefined;
    }
    const timer = setTimeout(() => setWait(wait - 1), 1000);
    return () => clearTimeout(timer);
  }, [wait]);

  const showError = (text) => setMessage({ text: text, error: true });

  const onIdentifierChange = (e) => {
    setIdentifier(e.target.value);
    setSent(false);
  };

  const sendOtp = async () => {
    const value = identifier.trim();
    if (!value) {
      showError('Enter your email or mobile number.');
      return;
    }
    setBusy(true);
    try {
      const url = lcGetConfig().LMS_BASE_URL + '/api/login_captcha/v1/send_login_otp';
      const res = await fetch(url, { method: 'POST', body: new URLSearchParams({ identifier: value }) });
      const data = await res.json().catch(() => ({}));
      if (res.status === 200) {
        setSent(true);
        setOtp('');
        setWait(60);
        setMessage({ text: data.message, error: false });
      } else if (data.error_code === 'invalid-identifier') {
        showError('Enter a valid email or Indian mobile number.');
      } else if (res.status === 429) {
        showError('Please wait before requesting another OTP.');
      } else {
        showError('Could not send OTP. Please try again.');
      }
    } catch (e) {
      showError('Could not reach the server.');
    }
    setBusy(false);
  };

  const verifyOtp = async () => {

    if (!sent) {
      showError('Please send an OTP first.');
      return;
    }
    if (!otp.trim()) {
      showError('Enter the OTP.');
      return;
    }
    if (!lcToken) {
      showError('Please complete the CAPTCHA.');
      return;
    }
    setBusy(true);
    try {
      const body = new URLSearchParams({
        identifier: identifier.trim(),
        otp: otp.trim(),
        captcha_token: lcToken,
      });
      const url = lcGetConfig().LMS_BASE_URL + '/api/login_captcha/v1/verify_login_otp';
      const config = { headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, isPublic: true };
      const result = await getAuthenticatedHttpClient().post(url, body.toString(), config);
      window.location.href = result.data.redirect_url || (lcGetConfig().LMS_BASE_URL + '/dashboard');
    } catch (e) {
      lcToken = '';
      if (window.grecaptcha && lcWidgetId !== null) {
        window.grecaptcha.reset(lcWidgetId);
      }
      const data = e && e.response && e.response.data;
      showError((data && data.value) || 'Login failed. Please try again.');
      setBusy(false);
    }
  };

  return (
    <div className="mw-xs">
      <div className="d-flex mb-2">
        <input
          className="form-control mr-2"
          type="text"
          placeholder="Email or mobile number"
          value={identifier}
          onChange={onIdentifierChange}
        />
        <button type="button" className="btn btn-outline-primary text-nowrap" disabled={busy || wait > 0} onClick={sendOtp}>
          {wait > 0 ? 'Resend in ' + wait + 's' : (sent ? 'Resend OTP' : 'Send OTP')}
        </button>
      </div>
      <input
        className="form-control mb-2"
        type="text"
        inputMode="numeric"
        maxLength={6}
        placeholder="Enter OTP"
        value={otp}
        onChange={(e) => setOtp(e.target.value)}
      />
      <button type="button" className="btn btn-brand" disabled={busy} onClick={verifyOtp}>
        Sign in
      </button>
      {message.text && (
        <div className={'small mt-2 ' + (message.error ? 'text-danger' : 'text-success')}>{message.text}</div>
      )}
    </div>
  );
};
""",
    )
)
