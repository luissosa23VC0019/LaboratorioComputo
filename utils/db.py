# utils/db.py
from flask import current_app, g
import pymysql


class MySQL:
    def init_app(self, app):
        app.config.from_object("config.Config")
        app.teardown_appcontext(self.close_connection)

    @property
    def connection(self):
        if "mysql_connection" not in g:
            opciones = current_app.config.get("MYSQL_CUSTOM_OPTIONS", {})
            g.mysql_connection = pymysql.connect(
                host=current_app.config.get("MYSQL_HOST", "127.0.0.1"),
                user=current_app.config.get("MYSQL_USER", "root"),
                password=current_app.config.get("MYSQL_PASSWORD", ""),
                database=current_app.config.get("MYSQL_DB", "laboratorio"),
                port=current_app.config.get("MYSQL_PORT", 3306),
                charset="utf8mb4",
                connect_timeout=current_app.config.get("MYSQL_CONNECT_TIMEOUT", 5),
                read_timeout=opciones.get("read_timeout", 5),
                write_timeout=opciones.get("write_timeout", 5),
                autocommit=False,
            )
        return g.mysql_connection

    def close_connection(self, _exception=None):
        connection = g.pop("mysql_connection", None)
        if connection is not None:
            connection.close()


mysql = MySQL()


def init_db(app):
    mysql.init_app(app)
