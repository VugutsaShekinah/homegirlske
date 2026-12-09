"""
Root URL configuration.

Each app owns its own urls.py; this file just mounts them under a prefix.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("together-for-good/", include("initiatives.urls")),
    path("together-for-good/volunteer/", include("volunteers.urls")),
    path("together-for-good/contribute/", include("donations.urls")),
    path("events/", include("events.urls")),
]

# In development Django serves uploaded media files itself. In production a
# proper file host does this instead, so this block is skipped when DEBUG is off.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

admin.site.site_header = "HomeGirls KE administration"
admin.site.site_title = "HomeGirls KE admin"
admin.site.index_title = "Manage website content"
