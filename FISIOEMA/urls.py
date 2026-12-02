"""Configuración de URL del proyecto FISIOEMA."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('fisio.urls')),
]
