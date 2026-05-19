Sistema de Gestión de Laboratorio de Cómputo
Descripción

Sistema web desarrollado para la administración y control de un laboratorio de cómputo escolar.
El sistema permite gestionar usuarios, accesos, equipos, incidencias y respaldos, además de integrar funciones de autenticación y control administrativo.

Características principales
Inicio de sesión de usuarios
Control de acceso
Gestión de equipos
Registro de incidencias
Administración de usuarios
Sistema de respaldos
Base de datos MySQL
Interfaz web responsive
Configuración mediante variables de entorno
Generación de instalador ejecutable
Tecnologías utilizadas
Backend
Python
Flask
Frontend
HTML5
CSS3
JavaScript
Bootstrap
Base de datos
MySQL
XAMPP
Librerías principales
Flask
PyMySQL
dotenv

Estructura del proyecto

LaboratorioComputo/

│

├── controllers/

├── models/

├── templates/

├── static/

├── sql/

├── utils/

├── scripts/

├── instalador/

├── respaldos_sistema/

│

├── app.py

├── config.py

├── requirements.txt

└── .env.example

Instalación
1. Clonar repositorio
git clone https://github.com/luissosa23VC0019/LaboratorioComputo.git
2. Entrar al proyecto
cd LaboratorioComputo
3. Crear entorno virtual
python -m venv venv
4. Activar entorno virtual
Windows
venv\Scripts\activate
Linux/Mac
source venv/bin/activate
5. Instalar dependencias
pip install -r requirements.txt
6. Configurar base de datos
Abrir XAMPP
Iniciar:
Apache
MySQL
Importar el archivo SQL ubicado en:
sql/
7. Configurar variables de entorno

Crear archivo:

.env

Basarse en:

.env.example
8. Ejecutar sistema
python app.py
Requisitos
Python 3.10+
XAMPP
MySQL
Git

Autor
Luis Sosa
Instituto Tecnológico Superior de Valladolid
Licencia

Proyecto desarrollado con fines educativos.
