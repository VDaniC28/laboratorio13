# modules/capacitacion.py
import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from database.supabase_client import SupabaseClient

def show_capacitacion():
    """Módulo completo de Capacitación"""
    st.title("📚 Capacitación y Concientización")
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🎓 Programas", 
        "📅 Sesiones", 
        "👥 Participantes",
        "📊 Encuestas",
        "📈 Reportes"
    ])
    
    with tab1:
        show_programas_capacitacion()
    
    with tab2:
        show_sesiones_capacitacion()
    
    with tab3:
        show_gestion_participantes()
    
    with tab4:
        show_encuestas_evaluacion()
    
    with tab5:
        show_reportes_capacitacion()

def show_programas_capacitacion():
    """Gestión de programas de capacitación"""
    st.subheader("🎓 Programas de Capacitación")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    # Crear nuevo programa
    with st.expander("➕ Crear Nuevo Programa", expanded=False):
        with st.form("programa_capacitacion_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                nombre = st.text_input("Nombre del Programa*")
                descripcion = st.text_area("Descripción")
                duracion_horas = st.number_input("Duración (horas)", min_value=1, value=8)
            
            with col2:
                frecuencia_meses = st.number_input("Frecuencia (meses)", min_value=0, value=12, 
                                                 help="0 para capacitación única")
                material = st.file_uploader("Material de Capacitación", 
                                          type=['pdf', 'ppt', 'pptx', 'doc', 'docx'])
            
            if st.form_submit_button("💾 Guardar Programa"):
                programa_data = {
                    'empresa_id': empresa_id,
                    'nombre': nombre,
                    'descripcion': descripcion,
                    'duracion_horas': duracion_horas,
                    'frecuencia_meses': frecuencia_meses
                }
                
                programa = db_client.insert_data('programas_capacitacion', programa_data)
                if programa:
                    st.success("✅ Programa de capacitación creado exitosamente")

    # Listar programas existentes
    st.subheader("Programas Existentes")
    programas = db_client.get_data('programas_capacitacion', {'empresa_id': empresa_id})
    
    for programa in programas:
        with st.expander(f"🎓 {programa['nombre']}"):
            col1, col2 = st.columns([3, 1])
            
            with col1:
                st.write(f"**Descripción:** {programa['descripcion']}")
                st.write(f"**Duración:** {programa['duracion_horas']} horas")
                st.write(f"**Frecuencia:** Cada {programa['frecuencia_meses']} meses")
            
            with col2:
                if st.button("📅 Crear Sesión", key=f"sesion_{programa['id']}"):
                    st.session_state.crear_sesion_programa = programa['id']

def show_sesiones_capacitacion():
    """Gestión de sesiones de capacitación"""
    st.subheader("📅 Sesiones de Capacitación")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    # Crear nueva sesión
    with st.expander("➕ Programar Nueva Sesión", expanded=True):
        programas = db_client.get_data('programas_capacitacion', {'empresa_id': empresa_id})
        
        with st.form("sesion_capacitacion_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                programa_id = st.selectbox(
                    "Programa*",
                    options=[p['id'] for p in programas],
                    format_func=lambda x: next((p['nombre'] for p in programas if p['id'] == x), '')
                )
                titulo = st.text_input("Título de la Sesión*")
                fecha_sesion = st.date_input("Fecha de la Sesión*", min_value=datetime.now().date())
                hora_sesion = st.time_input("Hora de la Sesión*")
            
            with col2:
                usuarios = db_client.get_data('usuarios', {'empresa_id': empresa_id})
                instructor_id = st.selectbox(
                    "Instructor*",
                    options=[u['id'] for u in usuarios],
                    format_func=lambda x: next((f"{u['nombres']} {u['apellidos']}" for u in usuarios if u['id'] == x), '')
                )
                lugar = st.text_input("Lugar*")
                max_participantes = st.number_input("Máximo de Participantes", min_value=1, value=20)
            
            # Recordatorios automáticos
            st.markdown("### 🔔 Recordatorios Automáticos")
            enviar_recordatorio = st.checkbox("Enviar recordatorio automático", value=True)
            if enviar_recordatorio:
                dias_antes = st.slider("Días antes de la sesión", 1, 7, 2)
            
            if st.form_submit_button("📅 Programar Sesión"):
                fecha_completa = datetime.combine(fecha_sesion, hora_sesion)
                
                sesion_data = {
                    'programa_id': programa_id,
                    'titulo': titulo,
                    'fecha_sesion': fecha_completa.isoformat(),
                    'instructor_id': instructor_id,
                    'lugar': lugar,
                    'estado': 'programada'
                }
                
                sesion = db_client.insert_data('sesiones_capacitacion', sesion_data)
                if sesion:
                    st.success("✅ Sesión programada exitosamente")
                    
                    # Aquí se integraría con n8n para los recordatorios
                    if enviar_recordatorio:
                        st.info(f"🔔 Recordatorio programado para {dias_antes} días antes de la sesión")

    # Listar sesiones
    st.subheader("Sesiones Programadas")
    sesiones = db_client.get_data('sesiones_capacitacion')
    
    # Filtrar por estado
    filtro_estado = st.selectbox("Filtrar por Estado", 
                               ['Todas', 'programada', 'realizada', 'cancelada'])
    
    for sesion in sesiones:
        if filtro_estado != 'Todas' and sesion['estado'] != filtro_estado:
            continue
            
        programa = db_client.get_data('programas_capacitacion', {'id': sesion['programa_id']})[0]
        instructor = db_client.get_data('usuarios', {'id': sesion['instructor_id']})[0]
        
        with st.expander(f"📅 {sesion['titulo']} - {sesion['fecha_sesion'][:10]}"):
            col1, col2, col3 = st.columns([2, 1, 1])
            
            with col1:
                st.write(f"**Programa:** {programa['nombre']}")
                st.write(f"**Instructor:** {instructor['nombres']} {instructor['apellidos']}")
                st.write(f"**Lugar:** {sesion['lugar']}")
                st.write(f"**Estado:** {sesion['estado']}")
            
            with col2:
                if sesion['estado'] == 'programada':
                    if st.button("✅ Realizar", key=f"realizar_{sesion['id']}"):
                        db_client.update_data('sesiones_capacitacion', {'estado': 'realizada'}, sesion['id'])
                        st.rerun()
            
            with col3:
                if st.button("👥 Gestionar", key=f"gestionar_{sesion['id']}"):
                    st.session_state.gestionar_sesion = sesion['id']

def show_gestion_participantes():
    """Gestión de participantes en sesiones"""
    st.subheader("👥 Gestión de Participantes")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    # Seleccionar sesión
    sesiones = db_client.get_data('sesiones_capacitacion')
    if not sesiones:
        st.info("No hay sesiones programadas")
        return
    
    sesion_seleccionada = st.selectbox(
        "Seleccionar Sesión",
        options=[s['id'] for s in sesiones],
        format_func=lambda x: next((f"{s['titulo']} - {s['fecha_sesion'][:10]}" for s in sesiones if s['id'] == x), '')
    )
    
    if sesion_seleccionada:
        sesion = next(s for s in sesiones if s['id'] == sesion_seleccionada)
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Agregar Participantes")
            usuarios = db_client.get_data('usuarios', {'empresa_id': empresa_id})
            
            # Filtrar usuarios que no están ya inscritos
            participantes_actuales = db_client.get_data('participantes_capacitacion', 
                                                      {'sesion_id': sesion_seleccionada})
            usuarios_inscritos = [p['usuario_id'] for p in participantes_actuales]
            
            usuarios_disponibles = [u for u in usuarios if u['id'] not in usuarios_inscritos]
            
            for usuario in usuarios_disponibles:
                if st.button(f"➕ {usuario['nombres']} {usuario['apellidos']}", 
                           key=f"add_{usuario['id']}"):
                    participante_data = {
                        'sesion_id': sesion_seleccionada,
                        'usuario_id': usuario['id'],
                        'asistio': False
                    }
                    db_client.insert_data('participantes_capacitacion', participante_data)
                    st.rerun()
        
        with col2:
            st.subheader("Participantes Inscritos")
            participantes = db_client.get_data('participantes_capacitacion', 
                                             {'sesion_id': sesion_seleccionada})
            
            for participante in participantes:
                usuario = db_client.get_data('usuarios', {'id': participante['usuario_id']})[0]
                col1, col2, col3 = st.columns([3, 1, 1])
                
                with col1:
                    st.write(f"{usuario['nombres']} {usuario['apellidos']}")
                
                with col2:
                    asistio = st.checkbox(
                        "Asistió", 
                        value=participante['asistio'],
                        key=f"asistio_{participante['id']}"
                    )
                    if asistio != participante['asistio']:
                        db_client.update_data('participantes_capacitacion', 
                                            {'asistio': asistio}, 
                                            participante['id'])
                
                with col3:
                    if st.button("🗑️", key=f"del_part_{participante['id']}"):
                        db_client.client.table('participantes_capacitacion').delete().eq('id', participante['id']).execute()
                        st.rerun()

def show_encuestas_evaluacion():
    """Encuestas post-capacitación y sus respuestas (sin simulación)"""
    import streamlit as st
    from database.supabase_client import SupabaseClient
    
    st.subheader("📊 Encuestas de Evaluación")
    
    db_client = SupabaseClient()
    # 1. Validación de sesión y obtención del ID de la empresa (CRÍTICO)
    if 'user_data' not in st.session_state or 'empresa_id' not in st.session_state.user_data:
        st.warning("Información de usuario o empresa no disponible. Inicie sesión.")
        return
        
    empresa_id = st.session_state.user_data['empresa_id']

    # 2. Obtener sesiones realizadas de la empresa (CRÍTICO: Multi-Tenancy Filter)
    programas = db_client.get_data('programas_capacitacion', {'empresa_id': empresa_id})
    programa_ids = {p['id'] for p in programas}
    all_sesiones = db_client.get_data('sesiones_capacitacion', {'estado': 'realizada'})
    sesiones_realizadas_empresa = [s for s in all_sesiones if s.get('programa_id') in programa_ids]
    
    if not sesiones_realizadas_empresa:
        st.info("No hay sesiones realizadas para crear o evaluar encuestas.")
        return
    
    sesion_seleccionada = st.selectbox(
        "Seleccionar Sesión para Evaluar",
        options=[s['id'] for s in sesiones_realizadas_empresa],
        format_func=lambda x: next((f"{s['titulo']} - {s['fecha_sesion'][:10]}" for s in sesiones_realizadas_empresa if s['id'] == x), '')
    )
    
    if sesion_seleccionada:
        # Obtener preguntas de encuesta existentes para esta sesión
        preguntas_encuesta = db_client.get_data('encuestas_capacitacion', {'sesion_id': sesion_seleccionada})
        
        # Crear encuesta
        with st.expander("➕ Crear Encuesta de Satisfacción", expanded=not bool(preguntas_encuesta)):
            num_preguntas = st.number_input("Número de preguntas", min_value=1, max_value=10, value=3)
            
            preguntas_a_guardar = []
            with st.form("form_crear_encuesta"):
                for i in range(num_preguntas):
                    # Se mantiene la estructura con columnas para mejor diseño
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        pregunta = st.text_input(f"Pregunta {i+1}*", key=f"preg_enc_{i}")
                    with col2:
                        tipo = st.selectbox(
                            f"Tipo respuesta {i+1}",
                            ["escala", "texto", "si_no"],
                            key=f"tipo_enc_{i}"
                        )
                    
                    # Se recolectan las preguntas ingresadas
                    if pregunta:
                        preguntas_a_guardar.append({
                            'pregunta': pregunta,
                            'tipo_respuesta': tipo,
                            'orden': i
                        })
                
                # Usar st.form_submit_button para manejar la lógica de guardado
                if st.form_submit_button("💾 Guardar Encuesta") and preguntas_a_guardar:
                    for pregunta in preguntas_a_guardar:
                        encuesta_data = {
                            'sesion_id': sesion_seleccionada,
                            'pregunta': pregunta['pregunta'],
                            'tipo_respuesta': pregunta['tipo_respuesta'],
                            'orden': pregunta['orden']
                        }
                        db_client.insert_data('encuestas_capacitacion', encuesta_data)
                    st.success("✅ Encuesta creada exitosamente")
                    st.rerun()

        # Visualizar resultados
        st.subheader("Resultados de Encuestas")
        if preguntas_encuesta:
            st.info("Para ver resultados, debe existir una tabla 'respuestas_encuesta' en su base de datos Supabase con los datos de las respuestas enviadas por los usuarios.")
            for pregunta in preguntas_encuesta:
                st.write(f"**- {pregunta['pregunta']}** *(Tipo: {pregunta['tipo_respuesta']})*")
                # Aquí iría la lógica para obtener y mostrar datos reales de respuestas
                st.caption("Estructura lista para cargar datos de respuestas.")
        else:
            st.info("Aún no se ha creado una encuesta para esta sesión.")

def show_reportes_capacitacion():
    """Reportes de capacitación, filtrados por la empresa del usuario."""
    import streamlit as st
    import pandas as pd
    from database.supabase_client import SupabaseClient
    from datetime import datetime
    
    st.subheader("📈 Reportes de Capacitación")
    
    db_client = SupabaseClient()
    
    # 1. Validación de sesión y obtención del ID de la empresa
    if 'user_data' not in st.session_state or 'empresa_id' not in st.session_state.user_data:
        st.warning("Información de usuario o empresa no disponible. Inicie sesión.")
        return
        
    empresa_id = st.session_state.user_data['empresa_id']
    
    # --- FILTRADO SEGURO DE DATOS POR EMPRESA (MULTI-TENANCY) ---
    
    # Paso A: Obtener Programas de la empresa (Filtro Directo)
    programas = db_client.get_data('programas_capacitacion', {'empresa_id': empresa_id})
    programa_map = {p['id']: p for p in programas}
    programa_ids = list(programa_map.keys())
    
    if not programa_ids:
        st.info("No hay programas de capacitación definidos para la empresa. No hay reportes disponibles.")
        return

    # Paso B: Obtener Sesiones que pertenecen a esos Programas (Filtro Indirecto)
    all_sesiones = db_client.get_data('sesiones_capacitacion')
    sesiones_empresa = [s for s in all_sesiones if s.get('programa_id') in programa_ids]
    sesion_ids = {s['id'] for s in sesiones_empresa}

    # Paso C: Obtener Participantes que pertenecen a esas Sesiones (Filtro Indirecto)
    all_participantes = db_client.get_data('participantes_capacitacion')
    participantes_empresa = [p for p in all_participantes if p.get('sesion_id') in sesion_ids]

    # --- MÉTRICAS GENERALES DE RENDIMIENTO ---
    
    sesiones_realizadas = [s for s in sesiones_empresa if s['estado'] == 'realizada']
    total_inscritos = len(participantes_empresa)
    asistentes_confirmados = len([p for p in participantes_empresa if p.get('asistio') == True])
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Programas Activos", len(programas))
    with col2:
        st.metric("Sesiones Realizadas", len(sesiones_realizadas))
    with col3:
        st.metric("Total Inscritos", total_inscritos)
    with col4:
        # Cálculo de la Tasa de Asistencia
        tasa_asistencia = (asistentes_confirmados / total_inscritos) * 100 if total_inscritos > 0 else 0
        st.metric("Tasa de Asistencia", f"{tasa_asistencia:.1f}%", help="Asistencia confirmada sobre el total de inscritos.")

    st.markdown("---")

    # --- ANÁLISIS DE TENDENCIA DE SESIONES ---
    
    st.subheader("Tendencia de Sesiones Realizadas por Mes")
    
    if not sesiones_realizadas:
        st.info("No hay sesiones realizadas para graficar la tendencia.")
    else:
        try:
            df_sesiones = pd.DataFrame(sesiones_realizadas)
            # Asegura la conversión a formato datetime y maneja posibles errores de ISO
            df_sesiones['Fecha'] = pd.to_datetime(df_sesiones['fecha_sesion'], errors='coerce') 
            df_sesiones.dropna(subset=['Fecha'], inplace=True) # Eliminar filas con fechas inválidas
            
            # Agrupar por mes y contar
            df_sesiones['Mes'] = df_sesiones['Fecha'].dt.to_period('M')
            conteo_mensual = df_sesiones.groupby('Mes').size().reset_index(name='Cantidad')
            conteo_mensual['Mes'] = conteo_mensual['Mes'].astype(str)

            # Mostrar gráfico
            st.bar_chart(conteo_mensual.set_index('Mes'), use_container_width=True)
            
        except Exception as e:
            st.error(f"Error al generar el gráfico de tendencia. Verifique el formato de fechas: {e}")


    # --- ANÁLISIS DE ASISTENCIA POR PROGRAMA ---

    st.subheader("Rendimiento: Tasa de Asistencia por Programa")

    if total_inscritos == 0:
        st.info("No hay datos de participación para analizar la asistencia por programa.")
    else:
        try:
            sesiones_df = pd.DataFrame(sesiones_empresa)
            participantes_df = pd.DataFrame(participantes_empresa)
            
            # Combinar datos: Participantes -> Sesiones (para obtener programa_id)
            df_merged = pd.merge(participantes_df, 
                                 sesiones_df[['id', 'programa_id', 'titulo']], 
                                 left_on='sesion_id', 
                                 right_on='id', 
                                 how='inner')

            # Calcular métricas (Inscritos, Asistentes) por programa
            analisis_programa = df_merged.groupby('programa_id').agg(
                Inscritos=('usuario_id', 'count'),
                # Contar True en la columna 'asistio'
                Asistentes=('asistio', lambda x: (x == True).sum()) 
            ).reset_index()

            # Calcular Tasa de Asistencia y mapear el nombre del programa
            analisis_programa['Tasa de Asistencia (%)'] = (analisis_programa['Asistentes'] / analisis_programa['Inscritos'] * 100).round(1)
            analisis_programa['Programa'] = analisis_programa['programa_id'].map(lambda x: programa_map.get(x, {}).get('nombre', 'Desconocido'))
            
            # Mostrar tabla y gráfico
            st.dataframe(
                analisis_programa[['Programa', 'Inscritos', 'Asistentes', 'Tasa de Asistencia (%)']].sort_values(by='Tasa de Asistencia (%)', ascending=False),
                hide_index=True,
                use_container_width=True
            )
            
            st.bar_chart(
                analisis_programa.set_index('Programa')['Tasa de Asistencia (%)'],
                use_container_width=True
            )
        except Exception as e:
            st.error(f"Error al generar el análisis de asistencia por programa: {e}")