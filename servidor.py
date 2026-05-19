from pathlib import Path
import logging

from waitress import serve

from app import app


HOST = "127.0.0.1"
PORT = 5000


def configurar_logs():
    log_dir = Path(__file__).resolve().parent.parent / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    handler = logging.FileHandler(log_dir / "servidor.log", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    handler.setLevel(logging.INFO)

    app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)


def main():
    configurar_logs()
    app.logger.info("Iniciando Laboratorio Computo en http://%s:%s", HOST, PORT)
    serve(app, host=HOST, port=PORT, threads=8)


if __name__ == "__main__":
    main()
