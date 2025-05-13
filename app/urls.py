from django.contrib import admin
from django.urls import path, include
from django.views.decorators.csrf import ensure_csrf_cookie
from django.http import JsonResponse
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from django.middleware.csrf import get_token  # You need this for the CSRF token

# CSRF token view
def get_csrf_token(request):
    return JsonResponse({'csrfToken': get_token(request)})  # Use get_token to get the actual CSRF token

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),  
    path('api/exam/', include('api.exam_urls')),
    path('api/product/', include('api.product_urls')),
    path('api/get-csrf-token/', ensure_csrf_cookie(get_csrf_token), name='get-csrf-token'),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]
