import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from database.supabase_client import SupabaseClient

def show_inspecciones():
    """Módulo completo de Inspecciones de Seguridad"""
    st.title("🔍 Inspecciones de Seguridad")
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📋 Listas de Verificación", 
        "📅 Programar Inspección", 
        "📝 Realizar Inspección",
        "📊 Hallazgos",
        "📈 Reportes"
    ])
    
    with tab1:
        show_listas_verificacion()
    
    with tab2:
        show_programar_inspeccion()
    
    with tab3:
        show_realizar_inspeccion()
    
    with tab4:
        show_gestion_hallazgos()
    
    with tab5:
        show_reportes_inspecciones()

def show_listas_verificacion():
    """Gestión de listas de verificación"""
    st.subheader("📋 Listas de Verificación Digitales")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    # Crear nueva lista de verificación
    with st.expander("➕ Crear Nueva Lista de Verificación", expanded=False):
        with st.form("lista_verificacion_form"):
            col1, col2 = st.columns(2)
            
            with col1:
                nombre = st.text_input("Nombre de la Lista*")
                descripcion = st.text_area("Descripción")
                frecuencia = st.number_input("Frecuencia (días)", min_value=1, value=30)
            
            with col2:
                # Obtener áreas para multiselect
                try:
                    areas = db_client.get_areas_empresa(empresa_id)
                except Exception as e:
                    st.error(f"Error al cargar áreas: {e}")
                    areas = []
                    
                areas_aplicables = st.multiselect(
                    "Áreas Aplicables",
                    options=[a['id'] for a in areas],
                    format_func=lambda x: next((a['nombre'] for a in areas if a['id'] == x), '')
                )
            
            st.markdown("### Preguntas de la Lista")
            
            # Preguntas dinámicas
            num_preguntas = st.number_input("Número de preguntas", min_value=1, max_value=50, value=5)
            preguntas = []
            
            for i in range(num_preguntas):
                col1, col2, col3 = st.columns([3, 1, 1])
                with col1:
                    pregunta = st.text_input(f"Pregunta {i+1}*", key=f"pregunta_{i}")
                with col2:
                    tipo_respuesta = st.selectbox(
                        "Tipo", 
                        ["si_no", "escala", "texto"],
                        key=f"tipo_{i}"
                    )
                with col3:
                    criterio = st.text_input("Criterio", key=f"criterio_{i}")
                
                if pregunta:
                    preguntas.append({
                        'pregunta': pregunta,
                        'tipo_respuesta': tipo_respuesta,
                        'criterio_aceptacion': criterio,
                        'orden': i
                    })
            
            if st.form_submit_button("💾 Guardar Lista de Verificación"):
                if nombre and preguntas:
                    # Guardar tipo de inspección
                    tipo_data = {
                        'nombre': nombre,
                        'descripcion': descripcion,
                        'frecuencia_dias': frecuencia,
                        'empresa_id': empresa_id
                    }
                    
                    tipo_inspeccion = db_client.insert_data('tipos_inspeccion', tipo_data)
                    
                    if tipo_inspeccion:
                        # Guardar preguntas
                        for pregunta in preguntas:
                            pregunta_data = {
                                'tipo_inspeccion_id': tipo_inspeccion['id'],
                                'pregunta': pregunta['pregunta'],
                                'tipo_respuesta': pregunta['tipo_respuesta'],
                                'criterio_aceptacion': pregunta['criterio_aceptacion'],
                                'orden': pregunta['orden']
                            }
                            db_client.insert_data('checklist_inspeccion', pregunta_data)
                        
                        st.success("✅ Lista de verificación creada exitosamente")
    
    # Mostrar listas existentes
    st.subheader("Listas de Verificación Existentes")
    tipos_inspeccion = db_client.get_data('tipos_inspeccion', {'empresa_id': empresa_id})
    
    for tipo in tipos_inspeccion:
        with st.expander(f"📋 {tipo['nombre']}"):
            col1, col2, col3 = st.columns([3, 1, 1])
            
            with col1:
                st.write(f"**Descripción:** {tipo['descripcion']}")
                st.write(f"**Frecuencia:** Cada {tipo['frecuencia_dias']} días")
            
            with col2:
                if st.button("✏️ Editar", key=f"edit_{tipo['id']}"):
                    st.session_state.editing_lista = tipo['id']
            
            with col3:
                # Nota: Una eliminación más segura debe incluir la eliminación de elementos dependientes (preguntas)
                if st.button("🗑️ Eliminar", key=f"del_{tipo['id']}"):
                    if db_client.client.table('tipos_inspeccion').delete().eq('id', tipo['id']).execute():
                        st.rerun()
            
            # Mostrar preguntas
            preguntas = db_client.get_data('checklist_inspeccion', {'tipo_inspeccion_id': tipo['id']})
            st.write("**Preguntas:**")
            for i, pregunta in enumerate(preguntas):
                st.write(f"{i+1}. {pregunta['pregunta']} ({pregunta['tipo_respuesta']})")

def show_programar_inspeccion():
    """Programación de inspecciones recurrentes"""
    st.subheader("📅 Programar Inspección")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    with st.form("programar_inspeccion_form"):
        col1, col2 = st.columns(2)
        
        # Obtener datos de la empresa
        tipos_inspeccion = db_client.get_data('tipos_inspeccion', {'empresa_id': empresa_id})
        areas = db_client.get_areas_empresa(empresa_id)
        usuarios = db_client.get_data('usuarios', {'empresa_id': empresa_id})

        # Preparar opciones para SelectBox
        tipo_options = [(t['id'], t['nombre']) for t in tipos_inspeccion]
        area_options = [(a['id'], a['nombre']) for a in areas]
        inspector_options = [(u['id'], f"{u['nombres']} {u['apellidos']}") for u in usuarios]
        
        with col1:
            if tipo_options:
                tipo_inspeccion_id = st.selectbox(
                    "Tipo de Inspección*",
                    options=[t[0] for t in tipo_options],
                    format_func=lambda x: next((t[1] for t in tipo_options if t[0] == x), 'Seleccionar')
                )
            else:
                st.warning("No hay tipos de inspección. Cree una lista primero.")
                tipo_inspeccion_id = None
            
            if area_options:
                area_id = st.selectbox(
                    "Área*",
                    options=[a[0] for a in area_options],
                    format_func=lambda x: next((a[1] for a in area_options if a[0] == x), 'Seleccionar')
                )
            else:
                st.warning("No hay áreas disponibles.")
                area_id = None
            
            titulo = st.text_input("Título de la Inspección*")
        
        with col2:
            fecha_programada = st.date_input("Fecha Programada*", min_value=datetime.now().date())
            
            if inspector_options:
                inspector_id = st.selectbox(
                    "Inspector*",
                    options=[u[0] for u in inspector_options],
                    format_func=lambda x: next((u[1] for u in inspector_options if u[0] == x), 'Seleccionar')
                )
            else:
                st.warning("No hay usuarios disponibles.")
                inspector_id = None
            
            # Configurar recurrencia
            recurrente = st.checkbox("Inspección Recurrente")
            if recurrente:
                frecuencia = st.selectbox("Frecuencia", ["Semanal", "Quincenal", "Mensual", "Trimestral"])
        
        if st.form_submit_button("📅 Programar Inspección"):
            if tipo_inspeccion_id and area_id and inspector_id and titulo:
                inspeccion_data = {
                    'tipo_inspeccion_id': tipo_inspeccion_id,
                    'area_id': area_id,
                    'titulo': titulo,
                    'fecha_programada': fecha_programada.isoformat(),
                    'inspector_id': inspector_id,
                    'estado': 'programada'
                }
                
                if db_client.insert_data('inspecciones_programadas', inspeccion_data):
                    st.success("✅ Inspección programada exitosamente")
                else:
                    st.error("❌ Error al guardar la inspección.")
            else:
                st.error("Por favor, complete todos los campos obligatorios (*).")


def show_realizar_inspeccion():
    """Realizar inspección con evidencia fotográfica"""
    st.subheader("📝 Realizar Inspección")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']

    # --- INICIO DE LA CORRECCIÓN ---
    # La tabla 'inspecciones_programadas' no tiene 'empresa_id'. Filtramos indirectamente.
    try:
        # 1. Obtener los IDs de los tipos de inspección de la empresa
        tipos_inspeccion_empresa = db_client.get_data('tipos_inspeccion', {'empresa_id': empresa_id})
        tipo_ids = {t['id'] for t in tipos_inspeccion_empresa}
        
        if not tipo_ids:
            st.info("No hay tipos de inspección definidos para esta empresa. Cree una lista en 'Listas de Verificación'.")
            return
            
        # 2. Obtener todas las inspecciones programadas y filtrar en memoria por tipo_inspeccion_id
        all_programadas = db_client.get_data('inspecciones_programadas', {'estado': 'programada'})
        
        # Filtrar solo aquellas inspecciones cuyo tipo_inspeccion_id pertenezca a la empresa
        inspecciones_pendientes = [
            i for i in all_programadas
            if i.get('tipo_inspeccion_id') in tipo_ids
        ]
        
    except Exception as e:
        st.error(f"Error al cargar inspecciones: {e}")
        return
    # --- FIN DE LA CORRECCIÓN ---

    if not inspecciones_pendientes:
        st.info("No hay inspecciones pendientes para realizar.")
        return
    
    inspeccion_seleccionada = st.selectbox(
        "Seleccionar Inspección",
        options=[i['id'] for i in inspecciones_pendientes],
        format_func=lambda x: next((f"{i['titulo']} - {i['fecha_programada']}" for i in inspecciones_pendientes if i['id'] == x), '')
    )
    
    if inspeccion_seleccionada:
        inspeccion = next(i for i in inspecciones_pendientes if i['id'] == inspeccion_seleccionada)
        
        # Obtener nombre del área para mostrar
        areas = db_client.get_areas_empresa(empresa_id)
        area_nombre = next((a['nombre'] for a in areas if a['id'] == inspeccion['area_id']), 'N/A')

        st.write(f"**Inspección:** {inspeccion['titulo']}")
        st.write(f"**Área:** {area_nombre}")
        
        # Obtener checklist
        preguntas = db_client.get_data('checklist_inspeccion', {
            'tipo_inspeccion_id': inspeccion['tipo_inspeccion_id']
        })
        
        with st.form("realizar_inspeccion_form"):
            st.markdown("### Checklist de Inspección")
            
            respuestas = []
            for i, pregunta in enumerate(preguntas):
                st.write(f"**{i+1}. {pregunta['pregunta']}**")
                if pregunta['criterio_aceptacion']:
                    st.caption(f"Criterio: {pregunta['criterio_aceptacion']}")
                
                col1, col2 = st.columns([3, 1])
                with col1:
                    if pregunta['tipo_respuesta'] == 'si_no':
                        respuesta = st.radio(
                            "Respuesta",
                            ["Sí", "No", "No Aplica"],
                            key=f"resp_{pregunta['id']}",
                            horizontal=True
                        )
                    elif pregunta['tipo_respuesta'] == 'escala':
                        respuesta = st.slider("Calificación", 1, 5, 3, key=f"resp_{pregunta['id']}")
                    else:
                        respuesta = st.text_area("Observaciones", key=f"resp_{pregunta['id']}")
                
                with col2:
                    # Carga de evidencia fotográfica (Nota: La lógica de SupabaseClient debe manejar la subida a Storage)
                    evidencia = st.file_uploader(
                        "📷 Evidencia",
                        type=['png', 'jpg', 'jpeg'],
                        key=f"evid_{pregunta['id']}"
                    )
                
                respuestas.append({
                    'pregunta_id': pregunta['id'],
                    'respuesta': respuesta,
                    'evidencia': evidencia # Evidencia necesita ser manejada para la subida
                })
            
            # Hallazgos adicionales
            st.markdown("### Hallazgos Adicionales")
            hallazgo_desc = st.text_area("Descripción de hallazgo adicional")
            tipo_hallazgo = st.selectbox("Tipo de hallazgo", ["Conformidad", "No Conformidad", "Observación"])
            
            if st.form_submit_button("✅ Finalizar Inspección"):
                # Guardar resultados
                for respuesta in respuestas:
                    # Lógica para subir evidencia (si existe) y obtener el path/URL
                    evidencia_url = None
                    # Aquí faltaría la lógica de subida a Supabase Storage con db_client
                    
                    resultado_data = {
                        'inspeccion_id': inspeccion_seleccionada,
                        'checklist_id': respuesta['pregunta_id'],
                        'respuesta': str(respuesta['respuesta']),
                        'evidencia_url': evidencia_url # Si se implementa la subida de archivos
                    }
                    db_client.insert_data('resultados_inspeccion', resultado_data)
                
                # Guardar hallazgo si existe
                if hallazgo_desc:
                    hallazgo_data = {
                        'inspeccion_id': inspeccion_seleccionada,
                        'descripcion': hallazgo_desc,
                        'tipo_hallazgo': tipo_hallazgo.lower().replace(' ', '_'), # Normalizar el tipo
                        'estado': 'abierto'
                    }
                    db_client.insert_data('hallazgos_inspeccion', hallazgo_data)
                
                # Actualizar estado de inspección
                db_client.update_data('inspecciones_programadas', {'estado': 'completada', 'fecha_realizada': datetime.now().isoformat()}, inspeccion_seleccionada)
                
                st.success("✅ Inspección completada exitosamente")


def show_gestion_hallazgos():
    """Seguimiento de hallazgos de inspecciones"""
    st.subheader("📊 Gestión de Hallazgos")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    # --- INICIO DE LA CORRECCIÓN ---
    # La tabla 'inspecciones_programadas' no tiene 'empresa_id'. Filtramos indirectamente.
    try:
        # 1. Obtener los IDs de los tipos de inspección de la empresa
        tipos_inspeccion_empresa = db_client.get_data('tipos_inspeccion', {'empresa_id': empresa_id})
        tipo_ids = {t['id'] for t in tipos_inspeccion_empresa}
        
        if not tipo_ids:
            st.info("No hay hallazgos asociados a inspecciones de esta empresa.")
            return

        # 2. Obtener todas las inspecciones de la empresa (completadas, programadas, etc.)
        all_inspecciones = db_client.get_data('inspecciones_programadas', {})
        inspecciones = [
            i for i in all_inspecciones
            if i.get('tipo_inspeccion_id') in tipo_ids
        ]
        inspeccion_ids = {i['id'] for i in inspecciones}
        
    except Exception as e:
        st.error(f"Error al cargar inspecciones: {e}")
        return
    # --- FIN DE LA CORRECCIÓN ---

    # Cargar áreas (necesarias para el filtro)
    areas_empresa = db_client.get_areas_empresa(empresa_id)
    area_map = {a['id']: a['nombre'] for a in areas_empresa}
    area_names = ['Todas'] + list(area_map.values())

    # Filtros
    col1, col2, col3 = st.columns(3)
    with col1:
        filtro_estado = st.selectbox("Filtrar por Estado", 
                                     ['Todos', 'abierto', 'en_correccion', 'cerrado'])
    with col2:
        filtro_tipo = st.selectbox("Filtrar por Tipo", 
                                   ['Todos', 'conformidad', 'no_conformidad', 'observacion'])
    with col3:
        filtro_area = st.selectbox("Filtrar por Área", area_names)
    
    # Obtener hallazgos
    hallazgos_data = []
    
    for inspeccion in inspecciones:
        # Solo procesar si la inspección pertenece a la lista filtrada
        if inspeccion['id'] in inspeccion_ids: 
            hallazgos = db_client.get_data('hallazgos_inspeccion', {'inspeccion_id': inspeccion['id']})
            for hallazgo in hallazgos:
                area_nombre = area_map.get(inspeccion['area_id'], 'N/A')
                
                hallazgos_data.append({
                    'ID': hallazgo['id'],
                    'Inspección': inspeccion['titulo'],
                    'Área': area_nombre,
                    'Descripción': hallazgo['descripcion'],
                    # Se asegura que el tipo sea minúsculas para el filtro
                    'Tipo': hallazgo['tipo_hallazgo'].lower().replace(' ', '_'), 
                    'Estado': hallazgo['estado'],
                    'Fecha Limite': hallazgo.get('fecha_limite', 'N/A'),
                    'Acción Correctiva': hallazgo.get('accion_correctiva', '')
                })
    
    if hallazgos_data:
        df = pd.DataFrame(hallazgos_data)
        
        # Aplicar filtros
        df_filtered = df.copy()
        if filtro_estado != 'Todos':
            df_filtered = df_filtered[df_filtered['Estado'] == filtro_estado]
        if filtro_tipo != 'Todos':
            df_filtered = df_filtered[df_filtered['Tipo'] == filtro_tipo]
        if filtro_area != 'Todas':
            df_filtered = df_filtered[df_filtered['Área'] == filtro_area]
        
        st.write(f"Mostrando {len(df_filtered)} de {len(df)} hallazgos.")

        if df_filtered.empty:
            st.info("No se encontraron hallazgos con los filtros seleccionados.")
            return

        # Mostrar tabla
        for _, hallazgo in df_filtered.iterrows():
            with st.expander(f"[{hallazgo['Tipo'].upper()}] - {hallazgo['Descripción'][:50]}... ({hallazgo['Área']})"):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Inspección:** {hallazgo['Inspección']}")
                    st.write(f"**Área:** {hallazgo['Área']}")
                    st.write(f"**Estado Actual:** {hallazgo['Estado'].capitalize()}")
                
                with col2:
                    st.write(f"**Fecha Límite:** {hallazgo['Fecha Limite']}")
                    # Formulario para actualizar el hallazgo
                    with st.form(f"form_hallazgo_{hallazgo['ID']}"):
                        st.text_area("Acción Correctiva", value=hallazgo['Acción Correctiva'], key=f"ac_{hallazgo['ID']}")
                        
                        nuevo_estado = st.selectbox(
                            "Actualizar Estado",
                            ['abierto', 'en_correccion', 'cerrado'],
                            index=['abierto', 'en_correccion', 'cerrado'].index(hallazgo['Estado']),
                            key=f"estado_update_{hallazgo['ID']}"
                        )

                        if st.form_submit_button("Actualizar Hallazgo"):
                            updated_ac = st.session_state[f"ac_{hallazgo['ID']}"]
                            db_client.update_data('hallazgos_inspeccion', {
                                'estado': nuevo_estado,
                                'accion_correctiva': updated_ac
                            }, hallazgo['ID'])
                            st.success(f"Hallazgo {hallazgo['ID']} actualizado.")
                            st.rerun()

    else:
        st.info("No se encontraron hallazgos de inspecciones para esta empresa.")

def show_reportes_inspecciones():
    """Reportes de inspecciones"""
    st.subheader("📈 Reportes de Inspecciones")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    # Filtros de fecha
    col1, col2 = st.columns(2)
    with col1:
        fecha_inicio = st.date_input("Fecha Inicio", value=datetime.now().date() - timedelta(days=30))
    with col2:
        fecha_fin = st.date_input("Fecha Fin")
    
    if st.button("Generar Reporte"):
        # --- INICIO DE LA CORRECCIÓN ---
        try:
            # 1. Obtener los IDs de los tipos de inspección de la empresa
            tipos_inspeccion_empresa = db_client.get_data('tipos_inspeccion', {'empresa_id': empresa_id})
            tipo_ids = {t['id'] for t in tipos_inspeccion_empresa}
            
            if not tipo_ids:
                st.warning("No hay datos para reportes. La empresa no tiene tipos de inspección definidos.")
                return

            # 2. Obtener TODAS las inspecciones programadas y filtrar en memoria
            all_inspecciones = db_client.get_data('inspecciones_programadas', {})
            # Filtrar por los tipos de inspección de la empresa
            inspecciones = [
                i for i in all_inspecciones
                if i.get('tipo_inspeccion_id') in tipo_ids
            ]
        except Exception as e:
            st.error(f"Error al cargar inspecciones para reporte: {e}")
            return
        # --- FIN DE LA CORRECCIÓN ---

        # Filtrar por rango de fechas (usando la fecha de la inspección o fecha programada)
        inspecciones_filtradas = [
            i for i in inspecciones
            if 'fecha_programada' in i and fecha_inicio.isoformat() <= i['fecha_programada'] <= fecha_fin.isoformat()
        ]
        
        # Métricas
        total_inspecciones = len(inspecciones_filtradas)
        completadas = len([i for i in inspecciones_filtradas if i['estado'] == 'completada'])
        pendientes = len([i for i in inspecciones_filtradas if i['estado'] == 'programada'])
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Inspecciones", total_inspecciones)
        with col2:
            st.metric("Completadas", completadas)
        with col3:
            st.metric("Pendientes", pendientes)
        
        if total_inspecciones == 0:
            st.info("No se encontraron inspecciones en el rango de fechas seleccionado.")
            return

        # Gráfico de cumplimiento
        st.subheader("Cumplimiento de Inspecciones")
        data = {
            'Estado': ['Completadas', 'Pendientes'],
            'Cantidad': [completadas, pendientes]
        }
        df = pd.DataFrame(data)
        st.bar_chart(df.set_index('Estado'))

        # Tasa de hallazgos
        hallazgos_totales = 0
        hallazgos_abiertos = 0
        for inspeccion in inspecciones_filtradas:
            if inspeccion['estado'] == 'completada':
                hallazgos = db_client.get_data('hallazgos_inspeccion', {'inspeccion_id': inspeccion['id']})
                hallazgos_totales += len(hallazgos)
                hallazgos_abiertos += len([h for h in hallazgos if h['estado'] != 'cerrado'])

        st.subheader("Análisis de Hallazgos")
        colA, colB = st.columns(2)
        with colA:
            st.metric("Total Hallazgos Registrados", hallazgos_totales)
        with colB:
            st.metric("Hallazgos Pendientes de Cierre", hallazgos_abiertos)