import logging
from hashlib import sha256
from smtplib import SMTPException

from django import forms
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.forms import SetPasswordForm
from django.contrib.auth.password_validation import password_changed
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.core.cache import cache
from django.core.exceptions import ImproperlyConfigured
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from .account_mail import send_account_link
from .models import AccountLoginName

logger = logging.getLogger(__name__)


class EmailForm(forms.Form):
    email = forms.EmailField(label="E-mail", max_length=254)


class LoginForm(forms.Form):
    identifier = forms.CharField(max_length=254)
    password = forms.CharField(strip=False, widget=forms.PasswordInput)


class RegistrationForm(EmailForm):
    username = forms.CharField(label="Имя пользователя", max_length=150)

    def clean_username(self):
        name = self.cleaned_data["username"]
        if "@" in name:
            raise forms.ValidationError("Имя пользователя не должно содержать символ @.")
        if login_name_taken(name):
            raise forms.ValidationError("Это имя пользователя уже занято.")
        return name


def account_username(email):
    return "email-" + sha256(email.encode()).hexdigest()


def staff_usernames(identifier):
    staff = get_user_model().objects.filter(is_staff=True).values_list("username", flat=True)
    return [username for username in staff if username.casefold() == identifier.casefold()]


def login_name_taken(name):
    return AccountLoginName.objects.filter(normalized_name=name.casefold()).exists() or bool(staff_usernames(name))


def public_account_by_email(email):
    users = list(get_user_model().objects.filter(
        Q(username=account_username(email.lower())) | Q(accountloginname__isnull=False),
        email__iexact=email, is_active=True, is_staff=False, is_superuser=False,
    )[:2])
    return users[0] if len(users) == 1 else None


def form_errors(form):
    return JsonResponse({"errors": form.errors.get_json_data()}, status=400)


def send_link(request, email, purpose, payload, subject, instructions, feedback, *, resend=False):
    key = f"account-mail:{purpose}:{account_username(email)}"
    sent = False
    if cache.add(key, True, timeout=60):
        token = signing.dumps(payload, salt=f"account-{purpose}")
        path = reverse(f"core:{purpose}", args=[token])
        try:
            send_account_link(request, email, subject, instructions, path)
            sent = True
        except (OSError, SMTPException, ImproperlyConfigured) as error:
            if isinstance(error, ImproperlyConfigured):
                logger.warning("Account mail configuration error: %s", error)
            else:
                logger.warning(
                    "Account mail transport failed: %s (SMTP status: %s)",
                    type(error).__name__, getattr(error, "smtp_code", None),
                )
            cache.delete(key)
            return JsonResponse({"errors": {"__all__": [
                {"message": "Отправка писем временно недоступна. Попробуйте позже."},
            ]}}, status=503)
    elif resend:
        return JsonResponse({"errors": {"__all__": [
            {"message": "Повторную отправку можно запросить через минуту после предыдущей."},
        ]}}, status=429)
    if resend:
        feedback = {**feedback, "mail_sent": sent}
    return JsonResponse({"ok": True, **feedback})


def password_page(request, title, form=None, message=""):
    response = render(request, "core/account_password.html", {
        "title": title, "form": form, "message": message,
    })
    # Allow the browser to send Origin for native same-site password form submissions.
    response["Referrer-Policy"] = "same-origin"
    return response


@require_POST
def sign_in(request):
    if not request.user.is_authenticated:
        form = LoginForm(request.POST)
        if not form.is_valid():
            return form_errors(form)
        identifier = form.cleaned_data["identifier"]
        fallback = account_username(identifier.lower())
        if "@" in identifier:
            account = public_account_by_email(identifier)
            username = account.username if account else None
        else:
            username = AccountLoginName.objects.filter(normalized_name=identifier.casefold()).values_list(
                "user__username", flat=True,
            ).first()
        if username is None:
            staff = staff_usernames(identifier)
            if identifier in staff:
                username = identifier
            elif len(staff) == 1:
                username = staff[0]
        user = authenticate(request, username=username or fallback, password=form.cleaned_data["password"])
        if user is None:
            form.add_error(None, "Неверный e-mail, имя пользователя или пароль.")
            return form_errors(form)
        login(request, user)
    return JsonResponse({"ok": True})


@require_POST
def sign_up(request):
    if request.user.is_authenticated:
        return JsonResponse({"ok": True})

    form = RegistrationForm(request.POST)
    if not form.is_valid():
        return form_errors(form)
    email = form.cleaned_data["email"].lower()
    feedback = {"registration_sent": True}
    if get_user_model().objects.filter(username=account_username(email)).exists():
        return JsonResponse({"ok": True, **feedback})
    return send_link(
        request, email, "confirm_email", [email, form.cleaned_data["username"]], "Подтверждение e-mail в RF4 Assistant",
        "Подтвердите e-mail и задайте пароль по ссылке:", feedback,
        resend=request.POST.get("resend") == "1",
    )


@never_cache
@require_http_methods(["GET", "POST"])
def confirm_email(request, token):
    title = "Подтверждение e-mail"
    try:
        details = signing.loads(token, salt="account-confirm_email", max_age=3600)
    except signing.BadSignature:
        return password_page(request, title, message="Ссылка недействительна или истекла. Запросите новую.")
    email, display_name = (details, "") if isinstance(details, str) else details
    User = get_user_model()
    username = account_username(email)
    if User.objects.filter(username=username).exists():
        return password_page(request, title, message="Этот адрес уже подтверждён. Войдите в аккаунт.")
    if not display_name or login_name_taken(display_name):
        return password_page(request, title, message="Имя пользователя недоступно. Заполните форму регистрации заново.")

    user = User(username=username, email=email, first_name=display_name)
    form = SetPasswordForm(user, request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        form.save(commit=False)
        try:
            with transaction.atomic():
                user.save(force_insert=True)
                AccountLoginName.objects.create(user=user, normalized_name=display_name.casefold())
        except IntegrityError:
            if User.objects.filter(username=username).exists():
                return password_page(request, title, message="Этот адрес уже подтверждён. Войдите в аккаунт.")
            if AccountLoginName.objects.filter(normalized_name=display_name.casefold()).exists():
                return password_page(request, title, message="Имя пользователя уже занято. Заполните форму регистрации заново.")
            raise
        login(request, user)
        return redirect("core:home")
    return password_page(request, title, form=form)


@require_POST
def request_password_reset(request):
    form = EmailForm(request.POST)
    if not form.is_valid():
        return form_errors(form)
    email = form.cleaned_data["email"].lower()
    message = "Если для этого e-mail есть аккаунт, мы отправим ссылку для сброса пароля."
    user = public_account_by_email(email)
    if user is None:
        return JsonResponse({"ok": True, "message": message})
    return send_link(
        request, user.email, "reset_password", [user.pk, default_token_generator.make_token(user)],
        "Сброс пароля в RF4 Assistant", "Чтобы задать новый пароль, откройте ссылку:", {"message": message},
    )


@never_cache
@require_http_methods(["GET", "POST"])
def reset_password(request, token):
    title = "Новый пароль"
    try:
        user_id, password_token = signing.loads(token, salt="account-reset_password", max_age=3600)
    except signing.BadSignature:
        return password_page(request, title, message="Ссылка недействительна или истекла. Запросите новую.")
    user = get_user_model().objects.filter(pk=user_id, is_active=True).first()
    if not default_token_generator.check_token(user, password_token):
        return password_page(request, title, message="Ссылка недействительна или истекла. Запросите новую.")
    form = SetPasswordForm(user, request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        old_password = user.password
        form.save(commit=False)
        changed = get_user_model().objects.filter(pk=user.pk, password=old_password).update(password=user.password)
        if changed:
            password_changed(form.cleaned_data["new_password1"], user)
            return password_page(request, title, message="Пароль обновлён. Теперь можно войти с новым паролем.")
        return password_page(request, title, message="Ссылка недействительна или истекла. Запросите новую.")
    return password_page(request, title, form=form)


@require_POST
def sign_out(request):
    logout(request)
    if request.headers.get("Accept") == "application/json":
        return JsonResponse({"ok": True})
    return redirect("core:home")
