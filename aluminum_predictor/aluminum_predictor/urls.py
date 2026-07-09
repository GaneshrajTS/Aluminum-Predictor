"""
URL configuration for aluminum_predictor project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
# aluminum_predictor/urls.py

from django.urls import path
from predictions import views
from predictions.views import predict, generate_pdf


urlpatterns = [
    path('', views.home, name='home'),  
    path('predict/<str:raw_material>/', views.predict, name='predict'),  
    path('products/<str:yield_value>/', views.products_view, name='products'),  
    path('wastage/<str:yield_value>/', views.wastage_view, name='wastage'),  
    path('predict/', predict, name='predict'),
    path('download-pdf/<str:raw_material>/<str:predicted_yield>/<str:predicted_wastage>/<str:predicted_recycle>/', generate_pdf, name='generate_pdf'),
    path('predict_again/', views.predict_again, name='predict_again')  
    
]

