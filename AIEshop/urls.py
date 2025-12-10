from django.contrib import admin
from django.urls import path, include, re_path
from django.views.generic.base import RedirectView

urlpatterns = [
    # ✅ Redirect root path to /shop/
    path('', RedirectView.as_view(url='/shop/', permanent=False)),

    # Redirect /users (no slash) to /users/
    re_path(r'^users$', RedirectView.as_view(url='/users/', permanent=True)),

    # App routes
    path('shop/', include('shop.urls')),
    path('admin/', admin.site.urls),
    path('users/', include('users.urls')),
    path('negotiation/', include('negotiation.urls')),
]