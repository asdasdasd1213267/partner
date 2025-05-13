# api/urls.py
from django.urls import path
from .views import HelloWorld, Students, ContactListView, ProductListCreateView, PaymentView, ProductCreateView # Import the Product view
from .exam_views import ChatView
from django.views.decorators.csrf import ensure_csrf_cookie
from django.urls import path
from django.views.decorators.csrf import ensure_csrf_cookie
from django.http import JsonResponse
from .views import some_view  # Import any views you need

# Ensure CSRF token view is defined before urlpatterns
def get_csrf_token(request):
    from django.middleware.csrf import get_token
    return JsonResponse({'csrfToken': get_token(request)})

urlpatterns = [
    path('hello/', Students.as_view(), name='hello_world'),
    path('contact/', Students.as_view(), name='contact_new'),
    path('students/', Students.as_view(), name='list_student'),
    path('api/contact/', Students.as_view(), name='contact'),
    path('exam/', ChatView.as_view(), name='chat_view'),
    path('product/', ProductListCreateView.as_view(), name='product_list_create'),
    path('api/payment/', PaymentView.as_view(), name='payment_create'),
    path('add_product/', ProductCreateView.as_view(), name='add_product'),
    path('api/get-csrf-token/', ensure_csrf_cookie(get_csrf_token), name='get-csrf-token'),
]
