"""
Root URL configuration.

Each app owns its own urls.py; this file just mounts them under a prefix.
Apps are added here as each phase builds them.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path

urlpatterns = [
    path("admin/", admin.site.urls),
]

# In development Django serves uploaded media files itself. In production a
# proper file host does this instead, so this block is skipped when DEBUG is off.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
