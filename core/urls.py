from django.urls import path
from . import auth_views
from . import views

app_name = "core"
urlpatterns = [
    path("", views.home, name="home"),
    path("shop-prices/", views.shop_prices, name="shop_prices"),
    path("cafe/", views.cafe, name="cafe"),
    path("account/login/", auth_views.sign_in, name="sign_in"),
    path("account/register/", auth_views.sign_up, name="sign_up"),
    path("account/confirm/<str:token>/", auth_views.confirm_email, name="confirm_email"),
    path("account/password/request/", auth_views.request_password_reset, name="request_password_reset"),
    path("account/password/reset/<str:token>/", auth_views.reset_password, name="reset_password"),
    path("account/logout/", auth_views.sign_out, name="sign_out"),
]
