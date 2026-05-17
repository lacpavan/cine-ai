from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from sqlite3 import IntegrityError

from models.user import User

auth_bp = Blueprint("auth", __name__)


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if not session.get("user"):
            flash("Faça login para acessar essa funcionalidade.", "error")
            return redirect(url_for("auth.login", next=request.full_path))
        return view(*args, **kwargs)

    return wrapped_view


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    next_page = request.args.get("next") or request.form.get("next") or url_for("movies.home")
    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "").strip()

        if not identifier or not password:
            flash("Informe usuário/e-mail e senha para entrar.", "error")
            return render_template("login.html", next_page=next_page, identifier=identifier)

        user = User.authenticate(identifier, password)
        if not user:
            flash("Credenciais inválidas. Tente novamente.", "error")
            return render_template("login.html", next_page=next_page, identifier=identifier)

        session["user"] = user["username"]
        session["user_id"] = user["id"]
        flash("Login realizado com sucesso.", "success")
        return redirect(next_page)

    return render_template("login.html", next_page=next_page, identifier="")


@auth_bp.route("/cadastro", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()
        confirm = request.form.get("confirm", "").strip()

        if not username or not email or not password or not confirm:
            flash("Preencha todos os campos para criar sua conta.", "error")
            return render_template("register.html", username=username, email=email)
        if len(password) < 6:
            flash("A senha deve ter pelo menos 6 caracteres.", "error")
            return render_template("register.html", username=username, email=email)
        if password != confirm:
            flash("As senhas informadas não coincidem.", "error")
            return render_template("register.html", username=username, email=email)

        try:
            User.create(username, email, password)
        except IntegrityError:
            flash("Usuário ou e-mail já cadastrado.", "error")
            return render_template("register.html", username=username, email=email)

        session["user"] = username
        session["user_id"] = User.find_by_identifier(username)["id"]
        flash("Cadastro realizado com sucesso.", "success")
        return redirect(url_for("movies.home"))

    return render_template("register.html", username="", email="")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("Você saiu do CineAI.", "success")
    return redirect(url_for("movies.home"))
