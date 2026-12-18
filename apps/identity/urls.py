from django.urls import path

from apps.identity.views import (
    ConfirmOtpView,
    CreateNewPasswordView,
    EmailVerificationView,
    ForgetPasswordView,
    LoginView,
    ResendEmailVerificationView,
    UserRegistrationView,
)

urlpatterns = [
    path("login/", LoginView.as_view()),
    path("register/", UserRegistrationView.as_view()),
    path("email/confirmation/", EmailVerificationView.as_view()),
    path("email/resend/", ResendEmailVerificationView.as_view()),
    path("password/forgot/", ForgetPasswordView.as_view()),
    path("password/verify-otp/", ConfirmOtpView.as_view()),
    path("password/reset/", CreateNewPasswordView.as_view()),
]
