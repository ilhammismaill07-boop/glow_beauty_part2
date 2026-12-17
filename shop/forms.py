from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Store, Product, Review


# Registration form for vendors and buyers.
class RegistrationForm(UserCreationForm):
    ROLE_CHOICES = [
        ("vendor", "Vendor"),
        ("buyer", "Buyer"),
    ]

    email = forms.EmailField(required=True)
    role = forms.ChoiceField(choices=ROLE_CHOICES, label="Account type")

    class Meta:
        model = User
        fields = [
            "username",
            "email",
            "role",
            "password1",
            "password2",
        ]

    def clean_email(self):
        email = self.cleaned_data["email"]

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "A account with this email already exists."
            )

        return email


# Form for creating and editing stores.
class StoreForm(forms.ModelForm):
    class Meta:
        model = Store
        fields = ["name", "description"]


# Form for adding and editing products.
class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["name", "description", "price", "stock"]


# Form for submitting reviews.
class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["rating", "comment"]


# Form for requesting a password reset.
class PasswordResetRequestForm(forms.Form):
    email = forms.EmailField()


# Form for selecting a new password.
class NewPasswordForm(forms.Form):
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password:
            if password != confirm_password:
                raise forms.ValidationError("The passwords do not match.")

        return cleaned_data
