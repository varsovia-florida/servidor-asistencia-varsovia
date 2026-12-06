import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
CORS(app)

# Configuración de la base de datos
db_url = os.environ.get('DATABASE_URL')
if db_url and db_url.startswith('postgres://'):
    db_url = db_url.replace('postgres://', 'postgresql://', 1)
if db_url and db_url.startswith('postgresql://'):
    db_url = db_url.replace('postgresql://', 'postgresql+psycopg://', 1)

app.config['SQLALCHEMY_DATABASE_URI'] = db_url or 'sqlite:///local.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# --- MODELOS ---
class Asistencia(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    estudiante_id = db.Column(db.Integer, nullable=False)
    fecha = db.Column(db.String(50), nullable=False)
    estado = db.Column(db.String(20), nullable=False)
    justificada = db.Column(db.Integer, default=0)
    docente_id = db.Column(db.Integer, nullable=False)

class Usuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    usuario = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(50), nullable=False)
    rol = db.Column(db.String(20), nullable=False)
    sede = db.Column(db.String(50), nullable=True)

class Estudiante(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    sede = db.Column(db.String(50), nullable=False)
    grado = db.Column(db.String(50), nullable=False)
    # No sincronizamos foto_ruta porque las fotos son locales de cada tablet

with app.app_context():
    db.create_all()

# --- RUTAS DE ASISTENCIAS ---
@app.route('/sincronizar', methods=['POST'])
def sincronizar():
    try:
        asistencias = request.json.get('asistencias', [])
        for a in asistencias:
            existente = db.session.get(Asistencia, a['id'])
            if not existente:
                db.session.add(Asistencia(**{k: a[k] for k in ['id', 'estudiante_id', 'fecha', 'estado', 'justificada', 'docente_id']}))
        db.session.commit()
        return jsonify({"mensaje": "Sincronizado"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# --- RUTAS DE USUARIOS (DOCENTES) ---
@app.route('/sincronizar_usuarios', methods=['POST'])
def sincronizar_usuarios():
    usuarios = request.json.get('usuarios', [])
    for u in usuarios:
        existente = db.session.get(Usuario, u['id'])
        if not existente:
            db.session.add(Usuario(**{k: u[k] for k in ['id', 'nombre', 'usuario', 'password', 'rol', 'sede']}))
    db.session.commit()
    return jsonify({"mensaje": "Usuarios sincronizados"}), 200

@app.route('/usuarios', methods=['GET'])
def obtener_usuarios():
    usuarios = Usuario.query.all()
    return jsonify([{'id': u.id, 'nombre': u.nombre, 'usuario': u.usuario, 'password': u.password, 'rol': u.rol, 'sede': u.sede} for u in usuarios]), 200

# --- RUTAS DE ESTUDIANTES ---
@app.route('/sincronizar_estudiantes', methods=['POST'])
def sincronizar_estudiantes():
    estudiantes = request.json.get('estudiantes', [])
    for e in estudiantes:
        existente = db.session.get(Estudiante, e['id'])
        if not existente:
            db.session.add(Estudiante(**{k: e[k] for k in ['id', 'nombre', 'sede', 'grado']}))
    db.session.commit()
    return jsonify({"mensaje": "Estudiantes sincronizados"}), 200

@app.route('/estudiantes', methods=['GET'])
def obtener_estudiantes():
    estudiantes = Estudiante.query.all()
    return jsonify([{'id': e.id, 'nombre': e.nombre, 'sede': e.sede, 'grado': e.grado} for e in estudiantes]), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
