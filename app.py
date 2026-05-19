# =========================
# 🔥 IMPORTANTE (SIEMPRE ARRIBA)
# =========================
import pymysql
pymysql.install_as_MySQLdb()

# =========================
# IMPORTS
# =========================
from flask import Flask, session, redirect, render_template
from utils.db import init_db

# Controllers
from controllers.auth_controller import auth_bp
from controllers.acceso_controller import acceso_bp
from controllers.usuarios_controller import usuarios_bp
from controllers.equipos_controller import equipos_bp
from controllers.incidencias_controller import incidencias_bp
from controllers.reportes_controller import reportes_bp
from controllers.respaldos_controller import respaldos_bp

# =========================
# CONFIGURACIÓN APP
# =========================
app = Flask(__name__)
app.secret_key = "super_secret_key"

# Inicializar DB
init_db(app)

# =========================
# REGISTRO DE BLUEPRINTS
# =========================
app.register_blueprint(auth_bp)
app.register_blueprint(acceso_bp)
app.register_blueprint(usuarios_bp)
app.register_blueprint(equipos_bp)
app.register_blueprint(incidencias_bp)
app.register_blueprint(reportes_bp)
app.register_blueprint(respaldos_bp)

# =========================
# RUTA PRINCIPAL (LOGIN)
# =========================
@app.route('/')
def home():
    if 'user_id' in session:
        return redirect('/dashboard')
    return render_template('login.html', error="", correo="")


# =========================
# DASHBOARD (PROTEGIDO)
# =========================
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/')

    from models.dashboard_model import (
        obtener_accesos_por_hora_hoy,
        obtener_accesos_recientes,
        obtener_incidencias_recientes,
        obtener_resumen_dashboard,
    )

    return render_template(
        'dashboard.html',
        resumen=obtener_resumen_dashboard(),
        accesos_hora=obtener_accesos_por_hora_hoy(),
        accesos_recientes=obtener_accesos_recientes(),
        incidencias_recientes=obtener_incidencias_recientes(),
    )


# =========================
# TEST BD (OPCIONAL)
# =========================
@app.route('/test-db')
def test_db():
    from utils.db import mysql

    try:
        cur = mysql.connection.cursor()
        cur.execute("SELECT 1")
        return "✅ Conexión a MySQL OK"
    except Exception as e:
        return f"❌ Error: {str(e)}"


# =========================
# EJECUCIÓN
# =========================
if __name__ == '__main__':
    app.run(debug=True)
