from datetime import date
import io, os
from flask import Blueprint, render_template, redirect, url_for, request, flash, make_response, current_app, jsonify
from models import db, Estado, Municipio, Parroquia
from sqlalchemy.exc import IntegrityError
from xhtml2pdf import pisa

# Create the Blueprint for the parish module
parish_blueprint = Blueprint('parish', __name__)

@parish_blueprint.route('/parroquias')
def query_parishes():
    page = request.args.get('page', 1, type=int)
    search_query = request.args.get('parish', '', type=str).strip()
    state_filter = request.args.get('state_id', '', type=str).strip()
    municipality_filter = request.args.get('municipality_id', '', type=str).strip()
    
    per_page = 11  # Rows per page

    # Query joining Municipio and Estado to sort and display the full hierarchy
    query = Parroquia.query.join(Municipio).join(Estado).order_by(
        Estado.Estado.asc(), 
        Municipio.Municipio.asc(), 
        Parroquia.Parroquia.asc()
    )

    if search_query:
        query = query.filter(Parroquia.Parroquia.ilike(f"%{search_query}%"))
        
    if state_filter and state_filter.isdigit():
        query = query.filter(Municipio.IdEstado == int(state_filter))
        
    if municipality_filter and municipality_filter.isdigit():
        query = query.filter(Parroquia.IdMunicipio == int(municipality_filter))

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    # States for dropdowns
    states = Estado.query.order_by(Estado.Estado.asc()).all()
    
    # Municipalities for the search filter (only if a state is selected)
    filter_municipalities = []
    if state_filter and state_filter.isdigit():
        filter_municipalities = Municipio.query.filter_by(IdEstado=int(state_filter)).order_by(Municipio.Municipio.asc()).all()

    return render_template(
        'parish.html', 
        pagination=pagination, 
        search_query=search_query,
        state_filter=state_filter,
        municipality_filter=municipality_filter,
        states=states,
        filter_municipalities=filter_municipalities
    )

# Endpoint JSON para cargar municipios dependientes en los modales
@parish_blueprint.route('/parroquias/get_municipalities/<int:IdEstado>')
def get_municipalities_by_state(IdEstado):
    municipalities = Municipio.query.filter_by(IdEstado=IdEstado).order_by(Municipio.Municipio.asc()).all()
    return jsonify([
        {'id': m.IdMunicipio, 'nombre': m.Municipio.strip()} 
        for m in municipalities
    ])

@parish_blueprint.route('/parroquias/register_parish', methods=['POST'])
def register_parish():
    parish_name = request.form.get('Parroquia', '').strip()
    municipality_id = request.form.get('IdMunicipio')
        
    if not parish_name or not municipality_id:
        flash("Todos los campos son obligatorios", "danger")
        return redirect(url_for('parish.query_parishes'))

    # Verify duplicate in the SAME municipality
    existe = Parroquia.query.filter_by(Parroquia=parish_name, IdMunicipio=municipality_id).first()
    if existe:
        flash("Esta parroquia ya se encuentra registrada en el municipio seleccionado", "danger")
        return redirect(url_for('parish.query_parishes'))

    new_parish = Parroquia(Parroquia=parish_name, IdMunicipio=municipality_id)
    db.session.add(new_parish)
    db.session.commit()
    flash('Parroquia registrada con éxito.', 'success')
            
    return redirect(url_for('parish.query_parishes'))

@parish_blueprint.route('/parroquias/update_parish/<int:IdParroquia>', methods=['POST'])
def update_parish(IdParroquia):
    parish = Parroquia.query.get_or_404(IdParroquia)
    parish_name = request.form.get('Parroquia', '').strip()
    municipality_id = request.form.get('IdMunicipio')
    
    if parish_name and municipality_id:
        existe = Parroquia.query.filter(
            Parroquia.Parroquia == parish_name,
            Parroquia.IdMunicipio == municipality_id,
            Parroquia.IdParroquia != IdParroquia
        ).first()
        
        if existe:
            flash("Ya existe otra parroquia con ese nombre en el municipio seleccionado", "danger")
            return redirect(url_for('parish.query_parishes'))

        parish.Parroquia = parish_name
        parish.IdMunicipio = municipality_id
        db.session.commit()
        flash('Parroquia modificada con éxito.', 'success')
        
    return redirect(url_for('parish.query_parishes'))

@parish_blueprint.route('/parroquias/delete_parish/<int:IdParroquia>', methods=['POST'])
def delete_parish(IdParroquia):
    try:
        parish = Parroquia.query.get_or_404(IdParroquia)
        db.session.delete(parish)
        db.session.commit()
        flash('Parroquia eliminada exitosamente', 'success')
        
    except IntegrityError:
        db.session.rollback()
        flash('No se puede eliminar la parroquia porque tiene registros asociados', 'danger')
        
    except Exception as e:
        db.session.rollback()
        flash('Error al intentar eliminar la parroquia', 'danger')
    
    return redirect(url_for('parish.query_parishes'))

@parish_blueprint.route('/parroquias/parish_report')
def generate_parish_report():
    parishes = Parroquia.query.join(Municipio).join(Estado).order_by(
        Estado.Estado.asc(), 
        Municipio.Municipio.asc(), 
        Parroquia.Parroquia.asc()
    ).all()
    
    ruta_static = os.path.join(current_app.root_path, 'static')
    html_renderizado = render_template('pdf_parish.html', parishes=parishes, base_dir=ruta_static)
    
    output_memoria = io.BytesIO()
    pisa_status = pisa.CreatePDF(html_renderizado, dest=output_memoria)
    
    if pisa_status.err:
        return "Error al generar el PDF", 500
        
    output_memoria.seek(0)
    fecha_hoy = date.today().strftime("%Y-%m-%d")
    
    response = make_response(output_memoria.getvalue())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename="reporte_parroquias_{fecha_hoy}.pdf"'
    
    return response