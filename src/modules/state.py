from datetime import date
import io, os
from flask import Blueprint, render_template, redirect, url_for, request, flash, make_response, current_app
from models import db, Estado
from sqlalchemy.exc import IntegrityError
from xhtml2pdf import pisa

# Create the Blueprint for the branding module
state_blueprint = Blueprint('state', __name__)

@state_blueprint.route('/estados')
def query_states():
    # Get URL parameters
    page = request.args.get('page', 1, type=int)
    search_query = request.args.get('state', '', type=str).strip()
    
    per_page = 11  # Rows per page

    # Query and sort from the Marca model
    query = Estado.query.order_by(Estado.Estado.asc())

    # Apply search filter if query exists
    if search_query:
        query = query.filter(Estado.Estado.ilike(f"%{search_query}%"))

    # Execute pagination
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    # Render template with data
    return render_template('state.html', pagination=pagination, search_query=search_query)

@state_blueprint.route('/estados/register_state', methods=['POST'])
def register_state():
    # Get value from form input
    state_name = request.form.get('Estado').strip()
        
    # Verify that no state with the same name exists.
    existe = Estado.query.filter_by(Estado=state_name).first()
    if existe:
        flash("Este estado ya se encuentra registrado", "danger")
        return redirect(url_for('state.query_states'))

    # Clean and save to database if valid
    if state_name:
        state_name = state_name.strip()
        
        new_state = Estado(Estado=state_name)
        db.session.add(new_state)
        db.session.commit()
        flash('Estado Registrado con éxito.', 'success')
            
    # Redirect back to states list
    return redirect(url_for('state.query_states'))

@state_blueprint.route('/estados/update_state/<int:IdEstado>', methods=['POST'])
def update_state(IdEstado):
    # We search in Postgres using the exact ID.
    state = Estado.query.get_or_404(IdEstado)
    state_name = request.form.get('Estado')
    
    if state_name:
        state.Estado = state_name.strip()
        db.session.commit()
        flash('Estado Modificado con éxito.', 'success')
        
    return redirect(url_for('state.query_states'))

@state_blueprint.route('/estados/delete_state/<int:IdEstado>', methods=['POST'])
def delete_state(IdEstado):
    try:
        # The State model must be consulted.
        state = Estado.query.get_or_404(IdEstado)
        db.session.delete(state)
        db.session.commit()
        flash('Estado eliminado exitosamente', 'success')
        
    except IntegrityError:
        db.session.rollback()
        flash('No se puede eliminar el estado porque tiene productos asociados', 'danger')
        
    except Exception as e:
        db.session.rollback()
        flash('Error al intentar eliminar el estado', 'danger')
    
    return redirect(url_for('state.query_states'))

@state_blueprint.route('/estados/state_report')
def generate_state_report():
    # Get data from PostgreSQL
    state = Estado.query.order_by(Estado.Estado).all()
    
    # Obsolute path to the static folder
    ruta_static = os.path.join(current_app.root_path, 'static')
    
    # Render HTML template with data and static path
    html_renderizado = render_template('pdf_state.html', state=state, base_dir=ruta_static)
    
    # Create an in-memory byte buffer
    output_memoria = io.BytesIO()
    
    # Convert HTML to PDF and store it in memory
    pisa_status = pisa.CreatePDF(html_renderizado, dest=output_memoria)
    
    # Check for rendering errors
    if pisa_status.err:
        return "Error al generar el PDF", 500
        
    # Move pointer to the beginning of the buffer
    output_memoria.seek(0)
    fecha_hoy = date.today().strftime("%Y-%m-%d")
    # Send PDF file back to the browser as a download
    response = make_response(output_memoria.getvalue())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = 'attachment; filename=reporte_estados_' + fecha_hoy + '.pdf'
    
    return response