from django.contrib import admin
from django.urls import path, include
from api.views import HelloWorld  # Ensure correct import path
from rest_framework.authoken.views import obtain_auth_token
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('hello/', HelloWorld.as_view(), name='hello_world'),
    path('api/', include('api.urls')),  # Ensure 'api.urls' exists
    path('api/exam/chat', include('api.exam.urls')),
    path('api/auth/token/', obtain_auth_token),
    path('api/auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]
