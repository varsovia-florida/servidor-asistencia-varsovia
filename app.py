import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
CORS(app)

# Configuración de la base de datos (Render inyectará la URL automáticamente)
db_url = os.environ.get('DATABASE_URL')
if db_url and db_url.startswith('postgres://'):
    db_url = db_url.replace('postgres://', 'postgresql://', 1)
# Forzar el uso de psycopg v3
if db_url and db_url.startswith('postgresql://'):
    db_url = db_url.replace('postgresql://', 'postgresql+psycopg://', 1)
app.config['SQLALCHEMY_DATABASE_URI'] = db_url or 'sqlite:///local.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Modelo de la tabla de asistencias
class Asistencia(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    estudiante_id = db.Column(db.Integer, nullable=False)
    fecha = db.Column(db.String(50), nullable=False)
    estado = db.Column(db.String(20), nullable=False)
    justificada = db.Column(db.Integer, default=0)
    docente_id = db.Column(db.Integer, nullable=False)

# Crear las tablas al iniciar (solo si no existen)
with app.app_context():
    db.create_all()

@app.route('/sincronizar', methods=['POST'])
def sincronizar():
    try:
        datos = request.json
        asistencias = datos.get('asistencias', [])
        
        if not asistencias:
            return jsonify({"mensaje": "No se recibieron datos"}), 400

        for a in asistencias:
            # Insertar o actualizar si el ID ya existe
            existente = db.session.get(Asistencia, a['id'])
            if existente:
                existente.estudiante_id = a['estudiante_id']
                existente.fecha = a['fecha']
                existente.estado = a['estado']
                existente.justificada = a['justificada']
                existente.docente_id = a['docente_id']
            else:
                nueva = Asistencia(
                    id=a['id'],
                    estudiante_id=a['estudiante_id'],
                    fecha=a['fecha'],
                    estado=a['estado'],
                    justificada=a['justificada'],
                    docente_id=a['docente_id']
                )
                db.session.add(nueva)
        
        db.session.commit()
        print(f"✅ Se sincronizaron {len(asistencias)} registros.")
        return jsonify({"mensaje": f"Se sincronizaron {len(asistencias)} registros exitosamente"}), 200

    except Exception as e:
        print(f"❌ Error: {e}")
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)

# ... (código anterior) ...

class Estudiante(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    sede = db.Column(db.String(50), nullable=False)
    grado = db.Column(db.String(50), nullable=False)
    foto_ruta = db.Column(db.String(255), nullable=True)

# ... (dentro de app.app_context(): db.create_all()) ...

@app.route('/estudiantes', methods=['GET'])
def obtener_estudiantes():
    estudiantes = Estudiante.query.all()
    return jsonify([{
        'id': e.id, 'nombre': e.nombre, 'sede': e.sede, 'grado': e.grado
    } for e in estudiantes]), 200

@app.route('/sincronizar_estudiantes', methods=['POST'])
def sincronizar_estudiantes():
    datos = request.json
    estudiantes = datos.get('estudiantes', [])
    for e in estudiantes:
        existente = db.session.get(Estudiante, e['id'])
        if not existente:
            nuevo = Estudiante(id=e['id'], nombre=e['nombre'], sede=e['sede'], grado=e['grado'])
            db.session.add(nuevo)
    db.session.commit()
    return jsonify({"mensaje": "Estudiantes sincronizados"}), 200
