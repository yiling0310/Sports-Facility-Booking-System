from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from apps.accounts.models import Role, User
from apps.sports.models import Sport, Facility
from apps.bookings.models import BookingSlot


class BootstrapModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.setdefault("class", "form-select")
            elif isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.setdefault("class", "form-check-input")
            else:
                field.widget.attrs.setdefault("class", "form-control")


class SportForm(BootstrapModelForm):
    class Meta:
        model = Sport
        fields = ("sport_name", "description")
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class FacilityForm(BootstrapModelForm):
    class Meta:
        model = Facility
        fields = ("sport", "facility_name", "location", "capacity", "status")


class BookingSlotForm(BootstrapModelForm):
    class Meta:
        model = BookingSlot
        fields = ("facility", "booking_date", "start_time", "end_time", "status")
        widgets = {
            "booking_date": forms.DateInput(attrs={"type": "date"}),
            "start_time": forms.TimeInput(attrs={"type": "time"}),
            "end_time": forms.TimeInput(attrs={"type": "time"}),
        }

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("start_time"), cleaned.get("end_time")
        if start and end and end <= start:
            self.add_error("end_time", "End time must be later than start time.")
        return cleaned


class AdminUserCreateForm(forms.ModelForm):
    password1 = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "autocomplete": "new-password",
            "placeholder": "Enter password",
        }),
    )
    password2 = forms.CharField(
        label="Confirm password",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "autocomplete": "new-password",
            "placeholder": "Confirm password",
        }),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Do not show the blank '---------' option in the Role dropdown.
        self.fields["role"].queryset = Role.objects.order_by("role_name")
        self.fields["role"].empty_label = None
        self.fields["role"].required = True
        self.fields["role"].widget.attrs.update({"class": "form-select"})
        self.fields["full_name"].widget.attrs.update({
            "autocomplete": "off", "placeholder": "Enter full name"
        })
        self.fields["email"].widget.attrs.update({
            "autocomplete": "off", "placeholder": "name@example.com"
        })
        self.fields["student_id"].widget.attrs.update({
            "autocomplete": "off", "placeholder": "Enter Student ID (if applicable)"
        })

    class Meta:
        model = User
        fields = ("full_name", "email", "student_id", "role", "is_active")
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "student_id": forms.TextInput(attrs={
                "class": "form-control",
                "autocomplete": "off",
                "placeholder": "Enter Student ID (if applicable)",
            }),
            "role": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean_email(self):
        email = User.objects.normalize_email(self.cleaned_data["email"])
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("This email address is already in use.")
        return email

    def clean_student_id(self):
        student_id = (self.cleaned_data.get("student_id") or "").strip()
        if student_id and User.objects.filter(student_id__iexact=student_id).exists():
            raise ValidationError("This Student ID is already in use.")
        return student_id or None

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("password1") and cleaned.get("password2") and cleaned["password1"] != cleaned["password2"]:
            self.add_error("password2", "The passwords do not match.")
        password = cleaned.get("password1")
        if password:
            candidate = User(email=cleaned.get("email") or "", full_name=cleaned.get("full_name") or "")
            try:
                validate_password(password, user=candidate)
            except ValidationError as error:
                self.add_error("password1", error)
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.set_password(self.cleaned_data["password1"])
        user.username = None
        if commit:
            user.save()
        return user


class AdminUserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("full_name", "email", "student_id", "role", "is_active")
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "student_id": forms.TextInput(attrs={"class": "form-control"}),
            "role": forms.Select(attrs={"class": "form-select"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean_email(self):
        email = User.objects.normalize_email(self.cleaned_data["email"])
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise ValidationError("This email address is already in use.")
        return email

    def clean_student_id(self):
        student_id = (self.cleaned_data.get("student_id") or "").strip()
        if student_id and User.objects.filter(student_id__iexact=student_id).exclude(pk=self.instance.pk).exists():
            raise ValidationError("This Student ID is already in use.")
        return student_id or None
