# Signed-in sessions

allauth's sessions page lists the browsers and devices a person is signed in from,
and it renders in the Account Center like the other management pages. This
package adds a Sessions entry and card for it, and draws its table with
django-mvp's table class inside a wrapper that scrolls sideways on a narrow
screen. To turn the page on, install allauth's user sessions app, its
middleware and `django.contrib.humanize`, which allauth's page loads its date
filters from, as
[allauth documents](https://docs.allauth.org/en/latest/usersessions/index.html):

```python
INSTALLED_APPS = [
    # ...
    "allauth.usersessions",
    "django.contrib.humanize",
]

MIDDLEWARE = [
    # ...
    "allauth.account.middleware.AccountMiddleware",
    "allauth.usersessions.middleware.UserSessionsMiddleware",
]
```

Set `USERSESSIONS_TRACK_ACTIVITY = True` to add a "Last seen at" column. The
package leaves the setting to the project.

Only sessions allauth has recorded are listed. A browser that was already signed
in before the app was installed appears after its next sign-in, or after its
next request when activity tracking is on. The page offers one action: signing
out every session except the current one, without asking first, as allauth's
does. Signing out one chosen session is not offered, because allauth does not
offer it.

Without the user sessions app the Account Center has no Sessions entry or card,
and nothing else changes.
