from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    UserCreationForm,
)

from core.forms import BootstrapFormMixin
from locations.models import City

from .models import Profile, User


class EmailNormalizationMixin:
    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        others = User.objects.filter(email__iexact=email)
        if self.instance and self.instance.pk:
            others = others.exclude(pk=self.instance.pk)
        if others.exists():
            raise forms.ValidationError(
                "An account with this e-mail address already exists."
            )
        return email


class RegistrationForm(EmailNormalizationMixin, BootstrapFormMixin, UserCreationForm):
    home_city = forms.ModelChoiceField(
        queryset=City.objects.all(),
        required=False,
        empty_label="— choose your city —",
        help_text="We will subscribe you to alerts for this city. You can change it later.",
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "first_name", "last_name")
        labels = {"email": "E-mail"}
        help_texts = {
            "username": "Letters, digits and @/./+/-/_ only. Shown publicly on your reports.",
            "email": "Used for alerts about pets near you. Never shown publicly.",
        }
        widgets = {
            "username": forms.TextInput(attrs={"placeholder": "e.g. maria_s", "autofocus": True}),
            "email": forms.EmailInput(attrs={"placeholder": "you@example.com"}),
            "first_name": forms.TextInput(attrs={"placeholder": "Maria"}),
            "last_name": forms.TextInput(attrs={"placeholder": "Petrova"}),
        }
        error_messages = {
            "username": {"unique": "This username is already taken – please pick another one."},
        }

    RESERVED_USERNAMES = {"me", "register", "login", "logout", "admin", "api"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True
        self.fields["password1"].widget.attrs["placeholder"] = "At least 8 characters"
        self.fields["password2"].widget.attrs["placeholder"] = "Repeat the password"

    def clean_username(self):
        username = super().clean_username()
        if username.lower() in self.RESERVED_USERNAMES:
            raise forms.ValidationError("This username is reserved – please pick another one.")
        return username

    def save(self, commit: bool = True) -> User:
        user = super().save(commit=commit)
        if commit:
            self.save_profile(user)
        return user

    def save_profile(self, user: User) -> None:
        city = self.cleaned_data.get("home_city")
        if city:
            profile = user.profile
            profile.home_city = city
            profile.save(update_fields=["home_city"])
            profile.subscribed_cities.add(city)


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    error_messages = {
        "invalid_login": "Wrong username or password. Please try again.",
        "inactive": "This account has been deactivated.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs["placeholder"] = "Your username"
        self.fields["password"].widget.attrs["placeholder"] = "Your password"


class UserUpdateForm(EmailNormalizationMixin, BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email")
        labels = {"email": "E-mail"}
        help_texts = {"username": "Usernames cannot be changed."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].disabled = True
        self.fields["email"].required = True


class ProfileForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Profile
        fields = (
            "avatar", "bio", "phone", "show_phone",
            "home_city", "subscribed_cities", "receive_daily_digest",
        )
        labels = {
            "bio": "About you",
            "show_phone": "Show my phone number on my reports",
            "subscribed_cities": "Send me alerts for",
            "receive_daily_digest": "Daily digest e-mail",
        }
        widgets = {
            "bio": forms.Textarea(attrs={
                "rows": 3, "placeholder": "A few words about you and your pets…",
            }),
            "phone": forms.TextInput(attrs={"placeholder": "+359 888 123 456"}),
            "subscribed_cities": forms.CheckboxSelectMultiple,
            "avatar": forms.ClearableFileInput(attrs={"accept": "image/*"}),
        }

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("show_phone") and not cleaned.get("phone"):
            self.add_error("phone", "Add a phone number if you want it to be shown.")
        return cleaned


class StyledPasswordChangeForm(BootstrapFormMixin, PasswordChangeForm):
    pass


class AccountDeleteForm(BootstrapFormMixin, forms.Form):
    password = forms.CharField(
        label="Confirm with your password",
        strip=False,
        widget=forms.PasswordInput(attrs={"placeholder": "Your current password"}),
    )

    def __init__(self, *args, user: User | None = None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_password(self):
        password = self.cleaned_data["password"]
        if not authenticate(username=self.user.username, password=password):
            raise forms.ValidationError("The password is incorrect.")
        return password
