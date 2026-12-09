"""Shared helpers for form tests across apps."""

import time

from django.core import signing


def spam_fields(seconds_ago=10):
    """The hidden anti-spam fields a real browser would submit."""
    return {"website": "", "form_ts": signing.dumps(int(time.time()) - seconds_ago)}
