import io, os
from flask import Blueprint, app, render_template, redirect, url_for, request, flash, make_response, current_app, session
from models import LibroDiario, db, Nomina, NominaTrabajador, Trabajador, PuestoTrabajo, Persona, Venta 
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func
from xhtml2pdf import pisa
from datetime import date, datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from decimal import Decimal


from modules import nomina
from modules.login import requiere_rol


# Create the Blueprint for the branding module
nomina_blueprint = Blueprint('nomina', __name__)



@nomina_blueprint.route('/nomina')
@requiere_rol((2, 3))
def query_nomina():
    # Get URL parameters
    page = request.args.get('page', 1, type=int)
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    
    per_page = 11  # Rows per page

    # Query and sort from the Nomina model
    #query = Nomina.query.order_by(Nomina.FechaNomina.desc())

    query = db.session.query(
        Nomina.IdNomina,
        Nomina.FechaNomina,
        Nomina.Estatus,
        func.count(NominaTrabajador.IdNominaTrabajador).label('TotalTrabajadores'),
        func.sum(NominaTrabajador.MontoTotal).label('MontoTotalNomina')
    ).outerjoin(NominaTrabajador, Nomina.IdNomina == NominaTrabajador.IdNomina)\
     .group_by(Nomina.IdNomina)\
     .order_by(Nomina.FechaNomina.desc())
    
    if start_date:
        query = query.filter(Nomina.FechaNomina >= datetime.strptime(start_date, '%Y-%m-%d').date())
    if end_date:
        query = query.filter(Nomina.FechaNomina <= datetime.strptime(end_date, '%Y-%m-%d').date())

    # Execute pagination
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    # Render template with data
    return render_template('nomina.html', pagination=pagination, start_date=start_date, end_date=end_date)


@nomina_blueprint.route('/nomina/detalle/<int:id_nomina>')
@requiere_rol((2, 3))
def detalle_nomina(id_nomina):
    nomina_principal = Nomina.query.get_or_404(id_nomina)
    # Capturamos de qué página del catálogo general viene el usuario (por defecto la 1)
    pagina_origen_catalogo = request.args.get('catalogo_page', 1, type=int)
    
    detalles = db.session.query(
        NominaTrabajador.IdNominaTrabajador,
        NominaTrabajador.MontoTotal,
        NominaTrabajador.ComisionNomina,
        NominaTrabajador.ReferenciaBancaria,
        NominaTrabajador.SueldoNomina,
        NominaTrabajador.PorcentajeComisionNomina,
        NominaTrabajador.PuestoTrabajoNomina,
        Persona.Nombre.label('Nombre'),         # Datos de la tabla Persona
        Persona.Apellido.label('Apellido'),     # Datos de la tabla Persona
        Persona.Cedula.label('Cedula')
    ).join(Trabajador, NominaTrabajador.IdTrabajador == Trabajador.IdTrabajador)\
     .join(Persona, Trabajador.IdPersona == Persona.IdPersona)\
     .join(PuestoTrabajo, Trabajador.IdPuestoTrabajo == PuestoTrabajo.IdPuestoTrabajo)\
     .filter(NominaTrabajador.IdNomina == id_nomina)\
     .all()


    # 3. Calcular el monto total acumulado gastado en esta nómina para mostrarlo en un resumen
    monto_total_nomina = sum(fila.MontoTotal for fila in detalles)


    return render_template(
        'detalle_nomina.html', 
        nomina=nomina_principal, 
        total_acumulado=monto_total_nomina, 
        detalles=detalles
    )


@nomina_blueprint.route('/nomina/guardar-referencia/<int:id_nomina>', methods=['POST'])
@requiere_rol((2, 3))
def guardar_referencia_bancaria(id_nomina):
    try:
            # 1. Capturar las listas enviadas desde el formulario masivo
            lista_ids = request.form.getlist('id_detalle[]')
            lista_referencias = request.form.getlist('referencia[]')

            # 2. Iterar y actualizar cada trabajador en la base de datos
            for id_detalle, ref in zip(lista_ids, lista_referencias):
                ref_limpia = ref.strip()
                
                # Solo actualizamos si el usuario escribió algo en el campo
                if ref_limpia:
                    detalle = NominaTrabajador.query.get(int(id_detalle))
                    if detalle:
                        detalle.ReferenciaBancaria = ref_limpia
                        detalle.Estatus = "Pagado"

            # Hacemos un flush para aplicar los cambios temporalmente antes de validar
            db.session.flush()

            # =================================================================
            # 3. VERIFICACIÓN: ¿Toda la nómina quedó completamente pagada?
            # =================================================================
            total_trabajadores = NominaTrabajador.query.filter(NominaTrabajador.IdNomina == id_nomina, NominaTrabajador.MontoTotal > 0).count()
            
            trabajadores_con_referencia = NominaTrabajador.query.filter(
                NominaTrabajador.IdNomina == id_nomina,
                NominaTrabajador.MontoTotal > 0,
                NominaTrabajador.ReferenciaBancaria.isnot(None),
                NominaTrabajador.ReferenciaBancaria != ""
            ).count()

            # Si el conteo coincide, cerramos el estatus de la cabecera
            if total_trabajadores == trabajadores_con_referencia:
                nomina_principal = Nomina.query.get(id_nomina)
                if nomina_principal:
                    nomina_principal.Estatus = "Pagada"
                    # B) Calculamos el monto total exacto que costó esta nómina
                    monto_total_nomina = db.session.query(func.sum(NominaTrabajador.MontoTotal))\
                    .filter(NominaTrabajador.IdNomina == id_nomina).scalar() or 0
                
                    monto_decimal = Decimal(str(monto_total_nomina))

                    # C) Creamos el registro para el Libro Diario
                    ultimo_asiento = db.session.query(db.func.max(LibroDiario.NumeroDeAsentamiento)).scalar()
                    siguiente_asiento = (ultimo_asiento or 0) + 1   
                    nuevo_asiento = LibroDiario(
                        NumeroDeAsentamiento=siguiente_asiento,
                        Fecha=date.today(), # Fecha del día en que se ejecuta el pago real
                        Concepto=f"PAGO DE NÓMINA CORRESPONDIENTE AL PERIODO {nomina_principal.FechaNomina.strftime('%d/%m/%Y')}",
                        Debe=monto_decimal,
                        IdNomina=id_nomina
                    )
                    db.session.add(nuevo_asiento)

                    flash('¡Nómina completada! Todos los trabajadores tienen referencia bancaria asignada.', 'success')
            else:
                flash('Referencias actualizadas correctamente en lote.', 'info')

            # Confirmamos la transacción completa
            db.session.commit()
            return redirect(url_for('nomina.detalle_nomina', id_nomina=id_nomina))

    except Exception as e:
        db.session.rollback()
        print(f"Error en carga masiva de referencias: {e}")
        flash(f'Error al procesar la carga masiva: {str(e)}', 'danger')
        return redirect(url_for('nomina.detalle_nomina', id_nomina=id_nomina))

    
#@nomina_blueprint.route('/nomina/generar-nomina')
def tarea_nomina_automatica(app):
    with app.app_context():
       # try:
                fecha_hoy = date.today()
            
                # =================================================================
                # LÓGICA DINÁMICA: DETECTAR LA QUINCENA CORRECTA SEGÚN LA VENTANA DE EJECUCIÓN
                # =================================================================
                
                # CASO A: Ventana de la PRIMERA quincena (Se ejecuta entre el día 15 y el 17)
                if 15 <= fecha_hoy.day <= 17:
                    # La fecha contable inmutable de la nómina debe ser el 15 de este mes
                    fecha_nomina_real = date(fecha_hoy.year, fecha_hoy.month, 15)
                    
                    # Rango estricto de ventas del 1 al 15
                    fecha_inicio_q = date(fecha_hoy.year, fecha_hoy.month, 1)
                    fecha_fin_q = date(fecha_hoy.year, fecha_hoy.month, 15)
                    resultado = f"[{fecha_hoy}] Ventana de la PRIMERA quincena detectada. Nómina generada para el rango: {fecha_inicio_q} a {fecha_fin_q}."
                    #return render_template('ejemplo.html', resultado=resultado)

                # CASO B: Ventana de la SEGUNDA quincena (Se ejecuta el último día del mes o los días 1 y 2 del mes siguiente)
                elif fecha_hoy.day == 1 or fecha_hoy.day == 2 or fecha_hoy.day >= 28:
                    
                    # Si estamos en los primeros días del mes (1 o 2), la nómina corresponde al MES ANTERIOR
                    if fecha_hoy.day <= 2:
                        # Restamos los días necesarios para volver de forma segura al mes anterior
                        fecha_mes_anterior = fecha_hoy - timedelta(days=5)
                        año_corte = fecha_mes_anterior.year
                        mes_corte = fecha_mes_anterior.month
                    else:
                        año_corte = fecha_hoy.year
                        mes_corte = fecha_hoy.month

                    # Calculamos el último día exacto de ese mes de corte
                    if mes_corte == 12:
                        ultimo_dia = 31
                    else:
                        ultimo_dia = (date(año_corte, mes_corte + 1, 1) - timedelta(days=1)).day

                    fecha_nomina_real = date(año_corte, mes_corte, ultimo_dia)
                    
                    # Rango estricto de ventas del 16 al último día del mes
                    fecha_inicio_q = date(año_corte, mes_corte, 16)
                    fecha_fin_q = date(año_corte, mes_corte, ultimo_dia)
                    #return render_template('ejemplo.html', resultado=f"[{fecha_hoy}] Ventana de la SEGUNDA quincena detectada. Nómina generada para el rango: {fecha_inicio_q} a {fecha_fin_q}.")
                
                else:
                    # Si el script se ejecuta en un día fuera de las ventanas (ej: un día 7), no hace nada
                    print(f"[{fecha_hoy}] Ejecución fuera de ventana quincenal. Omitiendo proceso.")
                    return  #render_template('ejemplo.html', resultado=f"[{fecha_hoy}] Ejecución fuera de ventana quincenal. Omitiendo proceso.")
                
                #Verifica que no exista una nómina para la fecha calculada antes de crearla
                if Nomina.query.filter_by(FechaNomina=fecha_nomina_real).first():
                    print(f"[{fecha_hoy}] La nómina para el periodo {fecha_nomina_real} ya se encuentra registrada. Omitiendo...")
                    return #render_template('ejemplo.html', resultado=f"[{fecha_hoy}] La nómina para el periodo {fecha_nomina_real} ya se encuentra registrada. Omitiendo...")
                
                #Consulta trabajadores activos, si no hay trabajadores activos, se cancela el proceso
                trabajadores = db.session.query(Trabajador, PuestoTrabajo)\
                    .join(PuestoTrabajo, Trabajador.IdPuestoTrabajo == PuestoTrabajo.IdPuestoTrabajo)\
                    .filter(Trabajador.Estatus == '1')\
                    .all()

                if not trabajadores:
                    print(f"[{fecha_hoy}] CRON: No hay trabajadores activos para procesar.")
                    return
                
                #Crea la nomina principal
                nueva_nomina = Nomina(FechaNomina=fecha_nomina_real, Estatus="Pendiente")

                #Iterar y calcular montos basados en el rango quincenal estricto
                for trabajador, puesto in trabajadores:
                    monto_a_pagar = Decimal('0.00')

                    # Si el puesto tiene un sueldo fijo, se divide entre 2 para la quincena
                    if puesto.Sueldo:
                        monto_a_pagar = Decimal(str(puesto.Sueldo))/2
                        
                    # Si el trabajador tiene comisiones por venta, calculamos el total de ventas en el rango quincenal y aplicamos el porcentaje
                    comision = None
                    if trabajador.ComisionesPorVenta:
                        
                        # Evaluamos estrictamente el rango quincenal calculado
                        total_ventas = db.session.query(func.sum(Venta.MontoTotal))\
                            .filter(
                                Venta.IdTrabajador == trabajador.IdTrabajador,
                                Venta.FechaVenta >= fecha_inicio_q,
                                Venta.FechaVenta <= fecha_fin_q
                            ).scalar() or 0
                        
                        total_ventas_decimal = Decimal(str(total_ventas))
                        porcentaje_comision = Decimal(str(trabajador.ComisionesPorVenta)) / Decimal('100')
                        comision = total_ventas_decimal * porcentaje_comision
                        monto_a_pagar = monto_a_pagar + comision  # Sumamos el sueldo quincenal + comisión por ventas
                        
                    detalle_trabajador = NominaTrabajador(
                        IdTrabajador=trabajador.IdTrabajador,
                        IdNomina=nueva_nomina.IdNomina,
                        MontoTotal=monto_a_pagar,
                        ReferenciaBancaria=None, 
                        ComisionNomina=comision,
                        SueldoNomina=Decimal(str(puesto.Sueldo))/2 if puesto.Sueldo else None,
                        PuestoTrabajoNomina=puesto.NombrePuestoTrabajo,
                        PorcentajeComisionNomina=trabajador.ComisionesPorVenta if trabajador.ComisionesPorVenta else None
                    )
                    nueva_nomina.nominatrabajador.append(detalle_trabajador)
                db.session.add(nueva_nomina)
                db.session.commit()
                print(f"[{fecha_hoy}] ¡Nómina quincenal ({fecha_nomina_real}) con soporte mixto procesada exitosamente!")
                #return render_template('ejemplo.html', resultado=f"[{fecha_hoy}] ¡Nómina quincenal ({fecha_nomina_real}) con soporte mixto procesada exitosamente!")

        #except Exception as e:
         #       db.session.rollback()
          #      print(f"[{date.today()}] ERROR CRÍTICO EN NÓMINA MIXTA AP_SCHEDULER: {str(e)}")


@nomina_blueprint.route('/nomina/nomina_report')
@requiere_rol((2, 3))
def generate_nomina_report():

    # 1. Capturar los parámetros de filtro desde la URL
    filtro_inicio = request.args.get('fecha_inicio', type=str)
    filtro_fin = request.args.get('fecha_fin', type=str)
    filtro_estatus = request.args.get('estatus', type=str)

    nomina = db.session.query(
            Nomina.IdNomina,
            Nomina.FechaNomina,
            Nomina.Estatus,
            func.count(NominaTrabajador.IdNominaTrabajador).label('TotalTrabajadores'),
            func.sum(NominaTrabajador.MontoTotal).label('MontoTotalNomina')
        ).outerjoin(NominaTrabajador, Nomina.IdNomina == NominaTrabajador.IdNomina)\
         .group_by(Nomina.IdNomina)\
         .order_by(Nomina.FechaNomina.desc())
    
    # Variables para mostrar los criterios aplicados en el encabezado del PDF
    periodo_texto = "Histórico Completo"
    estatus_texto = "Todos"

    # 3. Aplicar filtros condicionales según los parámetros recibidos
    if filtro_inicio:
        fecha_i = datetime.strptime(filtro_inicio, '%Y-%m-%d').date()
        query = query.filter(Nomina.FechaNomina >= fecha_i)
        periodo_texto = f"Desde: {fecha_i.strftime('%d/%m/%Y')}"
            
    if filtro_fin:
        fecha_f = datetime.strptime(filtro_fin, '%Y-%m-%d').date()
        query = query.filter(Nomina.FechaNomina <= fecha_f)
        periodo_texto += f" Hasta: {fecha_f.strftime('%d/%m/%Y')}" if filtro_inicio else f"Hasta: {fecha_f.strftime('%d/%m/%Y')}"

    if filtro_estatus and filtro_estatus != "Todos":
        query = query.filter(Nomina.Estatus == filtro_estatus)
        estatus_texto = filtro_estatus

    # Ejecutar la consulta con los filtros aplicados
    nominas_reporte = nomina.all()

    # Calcular el gran total del subconjunto filtrado
    gran_total_desembolsado = sum(n.MontoTotalNomina for n in nominas_reporte if n.MontoTotalNomina)

    # Obsolute path to the static folder
    ruta_static = os.path.join(current_app.root_path, 'static')
    
    # Render HTML template with data and static path
    html_renderizado = render_template('pdf_nomina.html', nominas=nominas_reporte, gran_total=gran_total_desembolsado, periodo=periodo_texto, estatus_aplicado=estatus_texto, base_dir=ruta_static)
    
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
    response.headers['Content-Disposition'] = 'attachment; filename=reporte_general_nominas.pdf'
    
    return response

@nomina_blueprint.route('/nomina/detalle_nomina_report/<int:id_nomina>')
@requiere_rol((2, 3))
def generate_detalle_nomina_report(id_nomina):
    nomina_principal = Nomina.query.get_or_404(id_nomina)
    
    detalles = db.session.query(
        NominaTrabajador.IdNominaTrabajador,
        NominaTrabajador.MontoTotal,
        NominaTrabajador.ComisionNomina,
        NominaTrabajador.ReferenciaBancaria,
        NominaTrabajador.SueldoNomina,
        NominaTrabajador.PorcentajeComisionNomina,
        NominaTrabajador.PuestoTrabajoNomina,
        Persona.Nombre.label('Nombre'),         # Datos de la tabla Persona
        Persona.Apellido.label('Apellido'),     # Datos de la tabla Persona
        Persona.Cedula.label('Cedula')
    ).join(Trabajador, NominaTrabajador.IdTrabajador == Trabajador.IdTrabajador)\
     .join(Persona, Trabajador.IdPersona == Persona.IdPersona)\
     .join(PuestoTrabajo, Trabajador.IdPuestoTrabajo == PuestoTrabajo.IdPuestoTrabajo)\
     .filter(NominaTrabajador.IdNomina == id_nomina)\
     .all()
    
    gran_total_desembolsado = sum(n.MontoTotal for n in detalles if n.MontoTotal)

    # Obsolute path to the static folder
    ruta_static = os.path.join(current_app.root_path, 'static')
    
    # Render HTML template with data and static path
    html_renderizado = render_template('pdf_detalle_nomina.html', nomina=nomina_principal, detalles=detalles, gran_total=gran_total_desembolsado, base_dir=ruta_static)
    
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
    response.headers['Content-Disposition'] = 'attachment; filename=reporte_detalles_nomina.pdf'
    
    return response