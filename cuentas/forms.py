"""Formularios de cuentas."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm

ESTILO_CAMPO = "campo"


class IngresarForm(AuthenticationForm):
    """Usuario y clave con los estilos de la interfaz."""

    username = forms.CharField(
        label="Usuario",
        max_length=254,
        widget=forms.TextInput(
            attrs={
                "class": ESTILO_CAMPO,
                "autofocus": True,
                "autocomplete": "username",
                "placeholder": "usuario",
            }
        ),
    )
    password = forms.CharField(
        label="Clave",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": ESTILO_CAMPO,
                "autocomplete": "current-password",
            }
        ),
    )
