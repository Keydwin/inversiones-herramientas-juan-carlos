from datetime import date
import io, os
from flask import Blueprint, render_template, redirect, url_for, request, flash, make_response, current_app
from models import db, Estado, Municipio
from sqlalchemy.exc import IntegrityError
from xhtml2pdf import pisa

# Create the Blueprint for the municipality module
municipality_blueprint = Blueprint('municipality', __name__)

@municipality_blueprint.route('/municipios')
def query_municipalities():
    # Get URL parameters
    page = request.args.get('page', 1, type=int)
    search_query = request.args.get('municipality', '', type=str).strip()
    state_filter = request.args.get('state_id', '', type=str).strip()
    
    per_page = 11  # Rows per page

    # Query joining Estado to sort and display the state name
    query = Municipio.query.join(Estado).order_by(Estado.Estado.asc(), Municipio.Municipio.asc())

    # Apply search filter if query exists
    if search_query:
        query = query.filter(Municipio.Municipio.ilike(f"%{search_query}%"))
        
    # Apply dependent state filter if selected
    if state_filter and state_filter.isdigit():
        query = query.filter(Municipio.IdEstado == int(state_filter))

    # Execute pagination
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    # Get all states for the dropdowns (filter, register, and edit modals)
    states = Estado.query.order_by(Estado.Estado.asc()).all()

    # Render template with data
    return render_template(
        'municipality.html', 
        pagination=pagination, 
        search_query=search_query,
        state_filter=state_filter,
        states=states
    )

@municipality_blueprint.route('/municipios/register_municipality', methods=['POST'])
def register_municipality():
    municipality_name = request.form.get('Municipio', '').strip()
    state_id = request.form.get('IdEstado')
        
    if not municipality_name or not state_id:
        flash("Todos los campos son obligatorios", "danger")
        return redirect(url_for('municipality.query_municipalities'))

    # Verify that no municipality with the same name exists IN THE SAME STATE
    existe = Municipio.query.filter_by(Municipio=municipality_name, IdEstado=state_id).first()
    if existe:
        flash("Este municipio ya se encuentra registrado en el estado seleccionado", "danger")
        return redirect(url_for('municipality.query_municipalities'))

    # Save to database
    new_municipality = Municipio(Municipio=municipality_name, IdEstado=state_id)
    db.session.add(new_municipality)
    db.session.commit()
    flash('Municipio registrado con éxito.', 'success')
            
    return redirect(url_for('municipality.query_municipalities'))

@municipality_blueprint.route('/municipios/update_municipality/<int:IdMunicipio>', methods=['POST'])
def update_municipality(IdMunicipio):
    municipality = Municipio.query.get_or_404(IdMunicipio)
    municipality_name = request.form.get('Municipio', '').strip()
    state_id = request.form.get('IdEstado')
    
    if municipality_name and state_id:
        # Check duplicates in the target state excluding current record
        existe = Municipio.query.filter(
            Municipio.Municipio == municipality_name,
            Municipio.IdEstado == state_id,
            Municipio.IdMunicipio != IdMunicipio
        ).first()
        
        if existe:
            flash("Ya existe otro municipio con ese nombre en el estado seleccionado", "danger")
            return redirect(url_for('municipality.query_municipalities'))

        municipality.Municipio = municipality_name
        municipality.IdEstado = state_id
        db.session.commit()
        flash('Municipio modificado con éxito.', 'success')
        
    return redirect(url_for('municipality.query_municipalities'))

@municipality_blueprint.route('/municipios/delete_municipality/<int:IdMunicipio>', methods=['POST'])
def delete_municipality(IdMunicipio):
    try:
        municipality = Municipio.query.get_or_404(IdMunicipio)
        db.session.delete(municipality)
        db.session.commit()
        flash('Municipio eliminado exitosamente', 'success')
        
    except IntegrityError:
        db.session.rollback()
        flash('No se puede eliminar el municipio porque tiene registros asociados', 'danger')
        
    except Exception as e:
        db.session.rollback()
        flash('Error al intentar eliminar el municipio', 'danger')
    
    return redirect(url_for('municipality.query_municipalities'))

@municipality_blueprint.route('/municipios/municipality_report')
def generate_municipality_report():
    # Get data ordered by State and then Municipality
    municipalities = Municipio.query.join(Estado).order_by(Estado.Estado.asc(), Municipio.Municipio.asc()).all()
    
    ruta_static = os.path.join(current_app.root_path, 'static')
    html_renderizado = render_template('pdf_municipality.html', municipalities=municipalities, base_dir=ruta_static)
    
    output_memoria = io.BytesIO()
    pisa_status = pisa.CreatePDF(html_renderizado, dest=output_memoria)
    
    if pisa_status.err:
        return "Error al generar el PDF", 500
        
    output_memoria.seek(0)
    fecha_hoy = date.today().strftime("%Y-%m-%d")
    
    response = make_response(output_memoria.getvalue())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename="reporte_municipios_{fecha_hoy}.pdf"'
    
    return response