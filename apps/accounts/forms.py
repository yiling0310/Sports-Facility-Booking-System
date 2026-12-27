from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.exceptions import ValidationError

from .models import Role, User


class RegistrationForm(UserCreationForm):
    """Public registration is restricted to Student accounts."""

    full_name = forms.CharField(max_length=150, label="Full name")
    email = forms.EmailField(label="Email address")
    student_id = forms.CharField(max_length=30, label="Student ID")

    class Meta:
        model = User
        fields = ("full_name", "email", "student_id")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")
        self.fields["password1"].label = "Password"
        self.fields["password2"].label = "Confirm password"

    def clean_email(self):
        email = User.objects.normalize_email(self.cleaned_data["email"])
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with this email already exists.")
        return email

    def clean_student_id(self):
        student_id = self.cleaned_data["student_id"].strip()
        if User.objects.filter(student_id__iexact=student_id).exists():
            raise ValidationError("An account with this Student ID already exists.")
        return student_id

    def save(self, commit=True):
        user = super().save(commit=False)
        user.full_name = self.cleaned_data["full_name"].strip()
        user.email = self.cleaned_data["email"]
        user.student_id = self.cleaned_data["student_id"]
        user.role = Role.objects.get(role_name__iexact="Student")
        user.is_active = True
        if commit:
            user.save()
        return user


class EmailAuthenticationForm(AuthenticationForm):
    username = forms.EmailField(label="Email address", widget=forms.EmailInput(attrs={
        "autofocus": True, "autocomplete": "email", "class": "form-control"
    }))
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password", "class": "form-control"}),
    )
    consent = forms.BooleanField(
        error_messages={"required": "Tick the privacy notice box to log in."},
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    def clean(self):
        # Without consent the credentials are not processed at all.
        if not self.cleaned_data.get("consent"):
            return self.cleaned_data
        return super().clean()
