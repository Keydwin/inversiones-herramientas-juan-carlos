from functools import wraps

from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for
from sqlalchemy import func
from models import Usuario, db, Producto, Inventario
from modules.inventory import actualizar_alerta_stock

login_blueprint = Blueprint('login', __name__)

def _obtener_credenciales():
    # Get credentials from JSON or HTML form
    if request.is_json:
        data = request.get_json(silent=True) or {}
        username = (data.get('usuario') or data.get('NombreUsuario') or '').strip()
        password = (data.get('password') or data.get('contraseña') or '').strip()
        return username, password

    username = (request.form.get('usuario') or request.form.get('NombreUsuario') or '').strip()
    password = (request.form.get('password') or request.form.get('contraseña') or '').strip()
    return username, password


@login_blueprint.route('/login', methods=['GET', 'POST'])
def login():
    # Render login page and authenticate user
    if session.get('usuario_id') and request.method == 'GET':
        return redirect(url_for('inventory.query_inventory'))

    if request.method == 'GET':
        return render_template('login.html')

    username, password = _obtener_credenciales()

    if not username or not password:
        if request.is_json:
            return jsonify({'success': False, 'error': 'Debe llenar todos los campos.'}), 400
        return render_template('login.html')

    usuario_db = Usuario.query.filter_by(NombreUsuario=username).first()

    # Comparación directa de texto plano sin encriptación
    if usuario_db and usuario_db.Password.strip() == password:
        session.clear()
        session['usuario_id'] = usuario_db.IdUsuario
        session['usuario'] = usuario_db.NombreUsuario.strip() if usuario_db.NombreUsuario else usuario_db.NombreUsuario
        session['id_trabajador'] = usuario_db.IdTrabajador
        session['privilegios'] = usuario_db.Privilegios

        actualizar_alerta_stock()
        
        if request.is_json:
            return jsonify({'success': True, 'redirect': url_for('inventory.query_inventory')})
            session['alerta_stock_critico'] = criticos

        if request.is_json:
            return jsonify({'success': True, 'redirect': url_for('inventory.query_inventory')})

        return redirect(url_for('inventory.query_inventory'))

    if request.is_json:
        return jsonify({'success': False, 'error': 'Usuario o contraseña incorrectos.'}), 401

    return render_template('login.html')


@login_blueprint.route('/logout', methods=['GET', 'POST'])
def logout():
    # Clear user session and redirect to login
    session.clear()
    return redirect(url_for('login.login'))


def requiere_rol(roles_permitidos, ruta_destino='inventory.query_inventory'):
    def decorador(f):
        @wraps(f)
        def funcion_envuelta(*args, **kwargs):
            privilegio = int(session.get('privilegios', 0))
            if privilegio not in roles_permitidos:
                flash('No tienes permisos para realizar esta acción.', 'danger')
                return redirect(url_for(ruta_destino))
            return f(*args, **kwargs)
        return funcion_envuelta
    return decorador

@login_blueprint.before_app_request
def verificar_sesion_global():
    if not request.endpoint or request.endpoint.endswith('static'):
        return

    rutas_publicas = ['login.login']

    if 'usuario_id' not in session and request.endpoint not in rutas_publicas:
        return redirect(url_for('login.login'))