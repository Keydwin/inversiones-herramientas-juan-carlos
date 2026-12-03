import io, os
from flask import Blueprint, render_template, redirect, session, url_for, request, flash, make_response, current_app
from sqlalchemy import case, func, or_
from models import db, Marca, Producto, Inventario  
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload
from xhtml2pdf import pisa

# Create the Blueprint for the branding module
inventory_blueprint = Blueprint('inventory', __name__)

@inventory_blueprint.route('/inventario')
def query_inventory():
    session.pop('alerta_stock_critico', None)
    page = request.args.get('page', 1, type=int)
    PER_PAGE = 15

    # 1. Capturar únicamente búsqueda por texto/código y el filtro de críticos
    busqueda = request.args.get('inventory', '', type=str).strip()
    solo_criticos = request.args.get('criticos', '0', type=str)

    # 2. Prioridad de ordenamiento: Stock crítico primero
    prioridad_stock = case(
        (Inventario.CantidadProducto <= func.coalesce(Producto.StockMinimo, 0), 0),
        else_=1
    )

    # 3. Consulta base uniendo las 3 tablas para mostrar todos los datos
    query = db.select(Inventario)\
        .join(Producto, Inventario.IdProducto == Producto.IdProducto)\
        .join(Marca, Producto.IdMarca == Marca.IdMarca)\
        .options(
            joinedload(Inventario.producto).joinedload(Producto.marca)
        )

    # 4. Aplicar filtros dinámicos
    if busqueda:
        query = query.where(
            or_(
                Producto.NombreProducto.ilike(f'%{busqueda}%'),
                db.cast(Producto.IdProducto, db.String).ilike(f'%{busqueda}%')
            )
        )

    if solo_criticos == '1':
        query = query.where(
            Inventario.CantidadProducto <= func.coalesce(Producto.StockMinimo, 0)
        )

    # 5. Ordenamiento jerárquico (Críticos arriba + tu orden secundario actual)
    query = query.order_by(
        prioridad_stock.asc(),
        Producto.NombreProducto.asc()
    )

    # 6. Paginación automática
    pagination = db.paginate(query, page=page, per_page=PER_PAGE, error_out=False)

    return render_template('inventory.html', pagination=pagination, filtros={'inventory': busqueda, 'criticos': solo_criticos})


@inventory_blueprint.route('/cerrar-alerta-stock', methods=['POST'])
def cerrar_alerta_stock():
    session.pop('alerta_stock_critico', None)
    return '', 204

def actualizar_alerta_stock():
    criticos = db.session.scalar(
        db.select(func.count(Inventario.IdProducto))
        .join(Producto, Inventario.IdProducto == Producto.IdProducto)
        .where(Inventario.CantidadProducto <= func.coalesce(Producto.StockMinimo, 0))
    ) or 0

    if criticos > 0:
        session['alerta_stock_critico'] = criticos
    else:
        session.pop('alerta_stock_critico', None)





@inventory_blueprint.route('/inventario/reporte')
def generate_inventory_report():
    busqueda = request.args.get('inventory', '', type=str).strip()
    solo_criticos = request.args.get('criticos', '0', type=str)

    prioridad_stock = case(
        (Inventario.CantidadProducto <= func.coalesce(Producto.StockMinimo, 0), 0),
        else_=1
    )

    query = db.select(Inventario)\
        .join(Producto, Inventario.IdProducto == Producto.IdProducto)\
        .join(Marca, Producto.IdMarca == Marca.IdMarca)\
        .options(
            joinedload(Inventario.producto).joinedload(Producto.marca)
        )

    if busqueda:
        query = query.where(
            or_(
                Producto.NombreProducto.ilike(f'%{busqueda}%'),
                Producto.Codigo.ilike(f'%{busqueda}%'),
                db.cast(Producto.IdProducto, db.String).ilike(f'%{busqueda}%')
            )
        )

    if solo_criticos == '1':
        query = query.where(
            Inventario.CantidadProducto <= func.coalesce(Producto.StockMinimo, 0)
        )

    query = query.order_by(
        prioridad_stock.asc(),
        Producto.NombreProducto.asc()
    )

    items = db.session.scalars(query).all()
    ruta_static = os.path.join(current_app.root_path, 'static')

    html_renderizado = render_template(
        'pdf_inventory.html',
        items=items,
        base_dir=ruta_static,
        filtros={'inventory': busqueda, 'criticos': solo_criticos}
    )
    output_memoria = io.BytesIO()
    pisa_status = pisa.CreatePDF(html_renderizado, dest=output_memoria)

    if pisa_status.err:
        return "Error al generar el PDF de inventario", 500

    output_memoria.seek(0)
    response = make_response(output_memoria.getvalue())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = 'attachment; filename=reporte_inventario.pdf'
    return response

"""@trademark_blueprint.route('/marcas/trademark_report')
def generate_trademark_report():
    # Get data from PostgreSQL
    trademark = Marca.query.order_by(Marca.Marca).all()
    
    # Obsolute path to the static folder
    ruta_static = os.path.join(current_app.root_path, 'static')
    
    # Render HTML template with data and static path
    html_renderizado = render_template('pdf_trademark.html', trademark=trademark, base_dir=ruta_static)
    
    # Create an in-memory byte buffer
    output_memoria = io.BytesIO()
    
    # Convert HTML to PDF and store it in memory
    pisa_status = pisa.CreatePDF(html_renderizado, dest=output_memoria)
    
    # Check for rendering errors
    if pisa_status.err:
        return "Error al generar el PDF", 500
        
    # Move pointer to the beginning of the buffer
    output_memoria.seek(0)
    
    # Send PDF file back to the browser as a download
    response = make_response(output_memoria.getvalue())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = 'attachment; filename=reporte_marcas.pdf'
    
    return response"""