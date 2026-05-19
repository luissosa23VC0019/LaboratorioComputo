import bcrypt
from flask import Blueprint, redirect, render_template, request, session
from pymysql.err import MySQLError

from models.usuario_model import obtener_usuario_por_correo


auth_bp = Blueprint('auth', __name__)


# =========================
# LOGIN
# =========================
@auth_bp.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'GET' and 'user_id' in session:
        return redirect('/dashboard')

    if request.method == 'POST':
        correo = (request.form.get('correo') or "").strip()
        password = request.form.get('password') or ""

        try:
            user = obtener_usuario_por_correo(correo)
        except MySQLError:
            return render_template(
                'login.html',
                error="No se pudo conectar con MySQL. Verifique XAMPP y el puerto configurado.",
                correo=correo,
            ), 503

        if not user:
            return render_template(
                'login.html',
                error="Correo o contrasena incorrectos",
                correo=correo,
            ), 401

        id_usuario, nombre, correo_db, password_hash, rol, estado = user

        if estado != 'Activo':
            return render_template(
                'login.html',
                error="El usuario esta inactivo",
                correo=correo,
            ), 401

        try:
            if isinstance(password_hash, str):
                password_hash = password_hash.encode('utf-8')

            password_ok = bcrypt.checkpw(password.encode('utf-8'), password_hash)
        except (TypeError, ValueError):
            return render_template(
                'login.html',
                error="No se pudo validar la contrasena",
                correo=correo,
            ), 401

        if not password_ok:
            return render_template(
                'login.html',
                error="Correo o contrasena incorrectos",
                correo=correo,
            ), 401

        session['user_id'] = id_usuario
        session['user_name'] = nombre
        session['rol'] = rol

        return redirect('/dashboard')

    return render_template('login.html', error="", correo="")


# =========================
# LOGOUT
# =========================
@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect('/')
