from django.urls import path
from . import views

app_name = "chat"

urlpatterns = [
    path("", views.chat_home, name="home"),
    path("catalog/", views.product_catalog, name="catalog"),
    path("product/<slug:slug>/", views.product_detail, name="product_detail"),
    path("api/send/", views.send_message, name="send_message"),
    path("api/clear/", views.clear_chat, name="clear_chat"),
]
