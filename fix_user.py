import pymysql
pymysql.install_as_MySQLdb()

import bcrypt

from app import app
from utils.db import mysql


with app.app_context():
    cur = mysql.connection.cursor()

    password = "admin123"
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    cur.execute(
        """
        UPDATE usuario
        SET password = %s,
            estado = 'Activo',
            rol = 'Administrador'
        WHERE correo = %s
        """,
        (hashed, "admin@laboratorio.edu"),
    )

    mysql.connection.commit()
    print("Password actualizado correctamente para admin@laboratorio.edu")
