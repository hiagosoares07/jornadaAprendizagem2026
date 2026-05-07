from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User

# Create your views here.

def register_user(request):
    if request.method == "POST":
        first_name = request.POST.get("first_name")
        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")
        confirm_password = request.POST.get("confirm_password")

        if password != confirm_password:
            messages.error(request, "As senhas não coincidem.")
        
        # Adicionar requisitos de senha
        # Comprimento >= 8
        # Pelo menos uma letra Maiúscula
        # Pelo menos um símbolo especial
        # Pelo menos um número

        elif User.objects.filter(email=email).exists():
            messages.error(request, "O e-mail já está em uso.")
        
        elif User.objects.filter(username=username).exists():
            messages.error(request, "O nome de usuário já está em uso.")
        
        else:
            User.objects.create_user(username=username, first_name=first_name, email=email, password=password)
            messages.success(request, "Usuário registrado com sucesso.")
            return redirect("login_user")
    
    return render(request, "register.html")


def login_user(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, "Login realizado com sucesso.")
            return redirect("teste_page")
        
        else:
            messages.error(request, "Nome de usuário ou senha incorretos.")

    return render(request, "login.html")


def logout_user(request):
    logout(request)
    return redirect("login_user")


def teste_page(request): # Apagar depois
    return render(request, "teste.html")