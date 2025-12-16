import streamlit as st
import pandas as pd
import plotly.express as px
from database.supabase_client import SupabaseClient
from datetime import date # Importar date para la fecha por defecto

# =========================================================
# FUNCIONES PRINCIPALES DEL MÓDULO DE GESTIÓN DE RIESGOS
# =========================================================

def show_gestion_riesgos():
    """Módulo de Gestión de Riesgos"""
    st.title("⚠️ Gestión de Riesgos")
    
    tab1, tab2, tab3, tab4 = st.tabs([
        "📋 Evaluar Riesgos", 
        "📊 Riesgos Identificados", 
        "📈 Planes de Acción", 
        "📋 Reportes"
    ])
    
    with tab1:
        show_evaluacion_riesgos()
    
    with tab2:
        show_riesgos_identificados()
    
    with tab3:
        show_planes_accion()
    
    with tab4:
        show_reportes_riesgos()


def show_evaluacion_riesgos():
    """Formulario de evaluación de riesgos (Corregido para dinamismo y 'Seleccionar Área')"""
    st.subheader("Nueva Evaluación de Riesgos")
    
    db_client = SupabaseClient()
    # Asume que st.session_state.user_data['empresa_id'] está definido tras el login
    if 'user_data' not in st.session_state or 'empresa_id' not in st.session_state.user_data:
        st.error("Error: No se pudo obtener la información de la empresa.")
        return
        
    empresa_id = st.session_state.user_data['empresa_id']
    
    # 1. OBTENER Y PREPARAR DATOS DE ÁREA
    areas = db_client.get_areas_empresa(empresa_id)

    if not areas:
        st.warning("No hay áreas configuradas para esta empresa.")
        return

    area_map = {a['id']: a['nombre'] for a in areas}
    # Incluir el valor vacío '' para la opción 'Seleccionar Área'
    area_options = [''] + list(area_map.keys())
    
    # =========================================================
    # 2. SELECCIÓN DE ÁREA y FECHA (FUERA DEL FORMULARIO para dinamismo)
    # =========================================================
    col_area, col_fecha = st.columns(2)
    
    with col_area:
        area_id = st.selectbox(
            "Área*", 
            options=area_options,
            # Muestra "Seleccionar Área" si el valor es ''
            format_func=lambda x: area_map.get(x, 'Seleccionar Área') 
        )
    
    with col_fecha:
        fecha_evaluacion = st.date_input("Fecha de Evaluación*", value=date.today())
    
    # 3. OBTENER PUESTOS EN BASE AL AREA SELECCIONADA
    # Esta lógica se re-ejecuta cada vez que area_id cambia.
    if area_id:
        puestos = db_client.get_puestos_trabajo(area_id)
    else:
        # Si no se ha seleccionado un área, la lista de puestos es vacía
        puestos = []
        
    puesto_map = {p['id']: p['nombre'] for p in puestos}
    puesto_options = [''] + list(puesto_map.keys())
    
    # =========================================================
    # 4. INICIO DEL FORMULARIO DE GUARDADO
    # =========================================================
    with st.form("evaluacion_riesgo_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            titulo = st.text_input("Título de la Evaluación*")
            # Dejamos un espacio vacío para mantener la alineación vertical
            st.markdown(" ") 
        
        with col2:
            puesto_trabajo_id = st.selectbox(
                "Puesto de Trabajo", 
                options=puesto_options,
                format_func=lambda x: puesto_map.get(x, 'Seleccionar')
            )
        
        st.markdown("### Identificación de Riesgos")
        
        riesgo_count = st.number_input("Número de riesgos a identificar", min_value=1, max_value=20, value=1)
        
        riesgos = []
        for i in range(riesgo_count):
            with st.expander(f"Riesgo {i+1}"):
                col1_r, col2_r = st.columns(2)
                
                with col1_r:
                    descripcion = st.text_area(f"Descripción del Riesgo {i+1}*")
                    causa = st.text_area(f"Causa {i+1}")
                    consecuencia = st.text_area(f"Consecuencia {i+1}")
                
                with col2_r:
                    probabilidad = st.slider(f"Probabilidad {i+1}", 1, 5, 3, 
                                             help="1: Muy Baja, 5: Muy Alta")
                    severidad = st.slider(f"Severidad {i+1}", 1, 5, 3,
                                             help="1: Leve, 5: Catastrófica")
                    controles = st.text_area(f"Controles Existentes {i+1}")
                
                if descripcion:
                    nivel_riesgo = probabilidad * severidad
                    categoria = "Bajo" if nivel_riesgo <= 4 else "Medio" if nivel_riesgo <= 9 else "Alto"
                    
                    st.markdown(f"**Nivel de Riesgo Calculado:** **{nivel_riesgo}** ({categoria})")
                    
                    riesgos.append({
                        'descripcion': descripcion,
                        'causa': causa,
                        'consecuencia': consecuencia,
                        'probabilidad': probabilidad,
                        'severidad': severidad,
                        'controles_existentes': controles,
                        'nivel_riesgo': nivel_riesgo, 
                        'categoria_riesgo': categoria 
                    })
        
        submitted = st.form_submit_button("Guardar Evaluación")
        
        if submitted:
            # Validación
            if not titulo:
                st.error("El Título de la Evaluación es obligatorio.")
                return
            if not area_id:
                st.error("Debe seleccionar un Área para guardar la evaluación.")
                return
            if not any(r['descripcion'] for r in riesgos):
                st.error("Debe identificar al menos un riesgo con descripción.")
                return

            # Obtener id del evaluador desde user_data (usuario logueado)
            user_data = st.session_state.get('user_data') or {}
            evaluador_id = user_data.get('id')  # aquí va el UUID del usuario logueado

            if not evaluador_id:
                st.error("No se pudo obtener el usuario evaluador. Vuelva a iniciar sesión.")
                return
            
            # 5. GUARDAR EVALUACIÓN Y RIESGOS
            try:
                evaluacion_data = {
                    'empresa_id': empresa_id,
                    'area_id': area_id,
                    'puesto_trabajo_id': puesto_trabajo_id if puesto_trabajo_id else None,
                    'titulo': titulo,
                    'fecha_evaluacion': fecha_evaluacion.isoformat(),
                    'evaluador_id': evaluador_id,
                    'estado': 'borrador'
                }
                
                evaluacion = db_client.insert_data('evaluaciones_riesgo', evaluacion_data)
                
                if evaluacion and 'id' in evaluacion:
                    evaluacion_id = evaluacion['id']
                    
                    for riesgo in riesgos:
                        riesgo_data = {
                            'evaluacion_id': evaluacion_id,
                            'descripcion': riesgo['descripcion'],
                            'causa': riesgo['causa'],
                            'consecuencia': riesgo['consecuencia'],
                            'probabilidad': riesgo['probabilidad'],
                            'severidad': riesgo['severidad'],
                            'controles_existentes': riesgo['controles_existentes'],
                            # Asumiendo que estas columnas existen en la DB para la tabla riesgos_identificados
                            #'nivel_riesgo': riesgo['nivel_riesgo'], 
                            #'categoria_riesgo': riesgo['categoria_riesgo'] 
                        }
                        db_client.insert_data('riesgos_identificados', riesgo_data)
                    
                    st.success("✅ Evaluación de riesgos guardada exitosamente")
                else:
                    st.error("Error al guardar la evaluación principal. Inténtelo de nuevo.")
            except Exception as e:
                st.error(f"Error crítico al guardar en la base de datos: {e}")

# =========================================================
# FUNCIONES DE VISUALIZACIÓN
# =========================================================

def _get_all_risks_data(db_client, empresa_id):
    """Función auxiliar para obtener y consolidar todos los riesgos de la empresa."""
    evaluaciones = db_client.get_data('evaluaciones_riesgo', {'empresa_id': empresa_id})
    areas = db_client.get_areas_empresa(empresa_id)
    area_map_name = {a['id']: a['nombre'] for a in areas}
    
    riesgos_data = []
    for eval in evaluaciones:
        # Nota: Aquí se asume que la tabla riesgos_identificados tiene las columnas 'nivel_riesgo' y 'categoria_riesgo'
        riesgos = db_client.get_data('riesgos_identificados', {'evaluacion_id': eval['id']})
        for riesgo in riesgos:
            riesgos_data.append({
                'ID': riesgo.get('id', 'N/A'),
                'Evaluación': eval.get('titulo', 'Sin Título'),
                'Área': area_map_name.get(eval.get('area_id'), 'N/A'),
                'Descripción': riesgo.get('descripcion', ''),
                'Probabilidad': riesgo.get('probabilidad', 0),
                'Severidad': riesgo.get('severidad', 0),
                'Nivel Riesgo': riesgo.get('nivel_riesgo', 0),
                'Categoría': riesgo.get('categoria_riesgo', 'Bajo'),
                'Fecha': eval.get('fecha_evaluacion', 'N/A')
            })
    return pd.DataFrame(riesgos_data)


def show_riesgos_identificados():
    """Mostrar riesgos identificados en una tabla con filtros"""
    st.subheader("Riesgos Identificados")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    df = _get_all_risks_data(db_client, empresa_id)
    
    if df.empty:
        st.info("No se han identificado riesgos aún.")
        return
        
    # Filtros
    col1, col2, col3 = st.columns(3)
    with col1:
        filtro_area = st.selectbox("Filtrar por Área", ['Todas'] + sorted(df['Área'].unique().tolist()))
    with col2:
        filtro_categoria = st.selectbox("Filtrar por Categoría", 
                                     ['Todas', 'Alto', 'Medio', 'Bajo'])
    with col3:
        filtro_estado = st.selectbox("Filtrar por Estado", 
                                   ['Todos', 'Pendiente', 'En Mitigación', 'Controlado']) # Asumiendo que el estado se añade a df más adelante
    
    # Aplicar filtros
    df_filtrado = df.copy()
    if filtro_area != 'Todas':
        df_filtrado = df_filtrado[df_filtrado['Área'] == filtro_area]
    if filtro_categoria != 'Todas':
        df_filtrado = df_filtrado[df_filtrado['Categoría'] == filtro_categoria]
    
    st.dataframe(df_filtrado, use_container_width=True)
    
    # Exportar datos
    col1, col2 = st.columns(2)
    with col1:
        if st.button("📊 Generar Reporte PDF", key="btn_pdf"):
            st.info("Funcionalidad de reporte PDF en desarrollo")
    with col2:
        csv = df_filtrado.to_csv(index=False)
        st.download_button(
            "📥 Descargar CSV",
            data=csv,
            file_name="riesgos_identificados.csv",
            mime="text/csv"
        )


def show_planes_accion():
    """Mostrar y gestionar planes de acción"""
    st.subheader("Planes de Acción para Riesgos")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    # Obtener datos base para los selectbox
    riesgos_todos = db_client.get_data('riesgos_identificados') 
    usuarios = db_client.get_data('usuarios', {'empresa_id': empresa_id})
    
    # Mapeos
    riesgo_map_desc = {r['id']: r['descripcion'] for r in riesgos_todos}
    usuario_map_name = {u['id']: f"{u['nombres']} {u['apellidos']}" for u in usuarios}
    
    # Formulario para nuevo plan de acción
    with st.expander("➕ Crear Nuevo Plan de Acción"):
        if not riesgos_todos or not usuarios:
            st.warning("Asegúrese de tener riesgos identificados y usuarios creados.")
        else:
            # Valores por defecto en session_state
            if 'plan_riesgo_id' not in st.session_state:
                st.session_state['plan_riesgo_id'] = ''
            if 'plan_responsable_id' not in st.session_state:
                st.session_state['plan_responsable_id'] = ''
            if 'plan_accion' not in st.session_state:
                st.session_state['plan_accion'] = ''
            if 'plan_tipo_accion' not in st.session_state:
                st.session_state['plan_tipo_accion'] = 'Preventiva'
            if 'plan_fecha_limite' not in st.session_state:
                st.session_state['plan_fecha_limite'] = date.today()

            with st.form("plan_accion_form"):
                
                # Opciones de riesgo para el selectbox
                riesgo_options = [''] + list(riesgo_map_desc.keys())
                usuario_options = [''] + list(usuario_map_name.keys())
                
                riesgo_id = st.selectbox(
                    "Riesgo*",
                    options=riesgo_options,
                    format_func=lambda x: riesgo_map_desc.get(x, 'Seleccionar Riesgo')[:80] + "..." if x else 'Seleccionar Riesgo',
                    key="plan_riesgo_id"
                )
                
                accion = st.text_area(
                    "Acción Correctiva/Preventiva*",
                    key="plan_accion"
                )
                tipo_accion = st.selectbox(
                    "Tipo de Acción*",
                    ["Preventiva", "Correctiva"],
                    key="plan_tipo_accion"
                )
                
                responsable_id = st.selectbox(
                    "Responsable*",
                    options=usuario_options,
                    format_func=lambda x: usuario_map_name.get(x, 'Seleccionar Responsable'),
                    key="plan_responsable_id"
                )
                
                fecha_limite = st.date_input(
                    "Fecha Límite*",
                    value=st.session_state.get('plan_fecha_limite', date.today()),
                    key="plan_fecha_limite"
                )
                
                submitted = st.form_submit_button("Guardar Plan de Acción")
                
                if submitted:
                    if not riesgo_id or not responsable_id or not accion:
                        st.error("Todos los campos con * son obligatorios.")
                    else:
                        plan_data = {
                            'riesgo_id': riesgo_id,
                            'accion': accion,
                            'tipo_accion': tipo_accion,
                            'responsable_id': responsable_id,
                            'fecha_limite': fecha_limite.isoformat(),
                            'estado': 'pendiente'
                        }
                        
                        if db_client.insert_data('planes_accion_riesgo', plan_data):
                            # db_client.update_data('riesgos_identificados', {'id': riesgo_id}, {'estado': 'En Mitigación'})
                            st.success("✅ Plan de acción guardado exitosamente")

                            # Limpiar campos del formulario
                            st.session_state['plan_riesgo_id'] = ''
                            st.session_state['plan_responsable_id'] = ''
                            st.session_state['plan_accion'] = ''
                            st.session_state['plan_tipo_accion'] = 'Preventiva'
                            st.session_state['plan_fecha_limite'] = date.today()

                            st.rerun()

    # Mostrar planes de acción existentes
    st.markdown("### Planes de Acción Activos")

    # Obtener todos los planes (si quieres solo activos, filtra por estado='pendiente' o similar)
    planes = db_client.get_data('planes_accion_riesgo')

    if not planes:
        st.info("No se han registrado planes de acción aún.")
        return

    # Construir filas legibles usando los mapeos existentes
    filas = []
    for p in planes:
        filas.append({
            "Riesgo": riesgo_map_desc.get(p.get('riesgo_id'), "N/A"),
            "Acción": p.get('accion', ''),
            "Tipo de Acción": p.get('tipo_accion', ''),
            "Responsable": usuario_map_name.get(p.get('responsable_id'), "N/A"),
            "Fecha Límite": p.get('fecha_limite', ''),
            "Estado": p.get('estado', '')
        })

    df_planes = pd.DataFrame(filas)
    st.dataframe(df_planes, use_container_width=True)


def show_reportes_riesgos():
    """Generar reportes y gráficos de riesgos (Nuevo Contenido)"""
    st.subheader("Reportes y Análisis de Riesgos")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    # Obtener el DataFrame consolidado
    df = _get_all_risks_data(db_client, empresa_id)
    
    if df.empty:
        st.info("No hay datos suficientes para generar reportes.")
        return

    st.markdown("---")

    # 1. Gráfico de Distribución de Riesgos por Categoría (Matriz de Riesgo)
    st.markdown("#### 1. Distribución de Riesgos por Categoría")
    
    category_order = ['Alto', 'Medio', 'Bajo']
    # Aseguramos que sea string y luego filtramos solo categorías válidas
    df['Categoría'] = df['Categoría'].astype(str)
    risk_counts = df.groupby('Categoría').size().reset_index(name='Total')
    risk_counts = risk_counts[risk_counts['Categoría'].isin(category_order)]
    
    # Definir colores para las categorías (Alto=Rojo, Medio=Amarillo, Bajo=Verde)
    color_map = {'Alto': 'red', 'Medio': 'orange', 'Bajo': 'green'}
    
    if not risk_counts.empty:
        fig_cat = px.bar(
            risk_counts, 
            x='Categoría', 
            y='Total', 
            color='Categoría',
            category_orders={'Categoría': category_order},
            color_discrete_map=color_map,
            title='Cantidad de Riesgos por Nivel (Alto, Medio, Bajo)'
        )
        fig_cat.update_layout(xaxis_title="Nivel de Riesgo", yaxis_title="Número de Riesgos")
        st.plotly_chart(fig_cat, use_container_width=True)
    else:
        st.info("No hay datos para graficar por categoría de riesgo.")
    st.markdown("---")

    # 2. Gráfico de Riesgos por Área
    st.markdown("#### 2. Riesgos por Área de la Empresa")
    area_counts = df.groupby('Área').size().reset_index(name='Total')
    
    if not area_counts.empty:
        fig_area = px.bar(
            area_counts,
            x='Área',
            y='Total',
            color='Área',
            title='Total de Riesgos Identificados por Área'
        )
        fig_area.update_layout(xaxis_title="Área", yaxis_title="Número de Riesgos")
        st.plotly_chart(fig_area, use_container_width=True)
    else:
        st.info("No hay datos para graficar por área.")
    st.markdown("---")
    
    # 3. Matriz de Frecuencia (Nivel de Riesgo vs. Recuento)
    st.markdown("#### 3. Matriz de Frecuencia de Nivel de Riesgo (Probabilidad x Severidad)")
    
    df['Nivel Riesgo'] = df['Nivel Riesgo'].astype(str)
    
    if not df['Nivel Riesgo'].empty:
        fig_level = px.histogram(
            df,
            x='Nivel Riesgo',
            title='Frecuencia de Niveles de Riesgo (1 a 25)',
            labels={'Nivel Riesgo': 'Nivel de Riesgo (P x S)'}
        )
        st.plotly_chart(fig_level, use_container_width=True)
    else:
        st.info("No hay datos para graficar la matriz de frecuencia.")

    st.success("Reportes básicos generados. ¡Utilice estos gráficos para priorizar acciones!")


# =========================================================
# FUNCIÓN DEL LAYOUT PRINCIPAL (si es necesario)
# =========================================================
