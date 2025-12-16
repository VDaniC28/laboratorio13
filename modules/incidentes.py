# modules/incidentes.py
import streamlit as st
import pandas as pd
from datetime import datetime
import json
from database.supabase_client import SupabaseClient
import requests
import config
def show_incidentes():
    """Módulo completo de Incidentes y Accidentes"""
    st.title("🚨 Incidentes y Accidentes")
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📝 Reportar Incidente", 
        "🔍 Investigaciones", 
        "✅ Acciones Correctivas",
        "📊 Análisis Causa Raíz",
        "📈 Reportes"
    ])
    
    with tab1:
        show_reporte_incidente()
    
    with tab2:
        show_investigaciones()
    
    with tab3:
        show_acciones_correctivas()
    
    with tab4:
        show_analisis_causa_raiz()
    
    with tab5:
        show_reportes_incidentes()

def show_reporte_incidente():
    """Formulario rápido para reportar incidentes"""
    st.subheader("📝 Reportar Incidente en Tiempo Real")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    with st.form("reporte_incidente_form", clear_on_submit=True):
        st.markdown("**Complete este formulario en menos de 2 minutos**")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Información básica
            titulo = st.text_input("Título del Incidente*", 
                                 placeholder="Ej: Caída de objeto en área de producción")
            
            tipos_incidente = db_client.get_data('tipos_incidente')
            tipo_incidente_id = st.selectbox(
                "Tipo de Incidente*",
                options=[t['id'] for t in tipos_incidente],
                format_func=lambda x: next((t['nombre'] for t in tipos_incidente if t['id'] == x), '')
            )
            
            areas = db_client.get_areas_empresa(empresa_id)
            area_id = st.selectbox(
                "Área donde ocurrió*",
                options=[a['id'] for a in areas],
                format_func=lambda x: next((a['nombre'] for a in areas if a['id'] == x), '')
            )
        
        with col2:
            fecha_incidente = st.date_input("Fecha del Incidente*", value=datetime.now().date())
            hora_incidente = st.time_input("Hora del Incidente*", value=datetime.now().time())
            severidad = st.selectbox("Severidad*", ["Leve", "Moderado", "Grave", "Fatal"])
        
        # Descripción detallada
        descripcion = st.text_area("Descripción detallada del incidente*", 
                                 height=100,
                                 placeholder="Describa qué ocurrió, cómo ocurrió y las circunstancias...")
        
        # Evidencia multimedia
        st.markdown("### 📷 Evidencia Multimedia")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            imagenes = st.file_uploader("Subir imágenes", 
                                      type=['png', 'jpg', 'jpeg'],
                                      accept_multiple_files=True,
                                      key="imagenes_incidente")
        with col2:
            videos = st.file_uploader("Subir videos", 
                                    type=['mp4', 'avi', 'mov'],
                                    accept_multiple_files=True,
                                    key="videos_incidente")
        with col3:
            audios = st.file_uploader("Subir audios", 
                                    type=['mp3', 'wav'],
                                    accept_multiple_files=True,
                                    key="audios_incidente")
        
        # Información de personas involucradas
        st.markdown("### 👥 Personas Involucradas")
        usuarios = db_client.get_data('usuarios', {'empresa_id': empresa_id})
        afectado_id = st.selectbox(
            "Persona afectada (si aplica)",
            options=[''] + [u['id'] for u in usuarios],
            format_func=lambda x: next((f"{u['nombres']} {u['apellidos']}" for u in usuarios if u['id'] == x), 'Seleccionar')
        )
        
        testigos = st.multiselect(
            "Testigos (opcional)",
            options=[u['id'] for u in usuarios],
            format_func=lambda x: next((f"{u['nombres']} {u['apellidos']}" for u in usuarios if u['id'] == x), '')
        )
        
        if st.form_submit_button("🚨 Reportar Incidente"):
            if not titulo or not descripcion:
                st.error("⚠️ Por favor complete los campos obligatorios: Título y Descripción")
                return
            
            # Crear el incidente
            fecha_completa = datetime.combine(fecha_incidente, hora_incidente)
            user_data = st.session_state.get('user_data') or {}
            reportado_por_id = user_data.get('id')  # UUID del usuario logueado

            if not reportado_por_id:
                st.error("No se pudo obtener el usuario que reporta el incidente. Vuelva a iniciar sesión.")
                return
            
            incidente_data = {
                'empresa_id': empresa_id,
                'tipo_incidente_id': tipo_incidente_id,
                'area_id': area_id,
                'titulo': titulo,
                'descripcion': descripcion,
                'fecha_incidente': fecha_completa.isoformat(),
                'reportado_por': reportado_por_id,
                'afectado_id': afectado_id if afectado_id else None,
                'severidad': severidad,
                'estado': 'reportado'
            }
            
            incidente = db_client.insert_data('incidentes', incidente_data)
            
            if incidente:
                incidente_id = incidente['id']
                
                # ========================================
                # GUARDAR EVIDENCIA MULTIMEDIA
                # ========================================
                evidencias_guardadas = 0
                
                # Subir imágenes
                if imagenes:
                    for imagen in imagenes:
                        try:
                            # Subir a Supabase Storage
                            file_path = f"incidentes/{incidente_id}/imagenes/{imagen.name}"
                            url_archivo = db_client.upload_file('evidencias', file_path, imagen)
                            
                            if url_archivo:
                                # Guardar referencia en la tabla evidencias_incidente
                                evidencia_data = {
                                    'incidente_id': incidente_id,
                                    'tipo_archivo': 'imagen',
                                    'url_archivo': url_archivo,
                                    'descripcion': f'Imagen: {imagen.name}'
                                }
                                db_client.insert_data('evidencias_incidente', evidencia_data)
                                evidencias_guardadas += 1
                        except Exception as e:
                            st.warning(f"⚠️ No se pudo subir la imagen {imagen.name}: {e}")
                
                # Subir videos
                if videos:
                    for video in videos:
                        try:
                            file_path = f"incidentes/{incidente_id}/videos/{video.name}"
                            url_archivo = db_client.upload_file('evidencias', file_path, video)
                            
                            if url_archivo:
                                evidencia_data = {
                                    'incidente_id': incidente_id,
                                    'tipo_archivo': 'video',
                                    'url_archivo': url_archivo,
                                    'descripcion': f'Video: {video.name}'
                                }
                                db_client.insert_data('evidencias_incidente', evidencia_data)
                                evidencias_guardadas += 1
                        except Exception as e:
                            st.warning(f"⚠️ No se pudo subir el video {video.name}: {e}")
                
                # Subir audios
                if audios:
                    for audio in audios:
                        try:
                            file_path = f"incidentes/{incidente_id}/audios/{audio.name}"
                            url_archivo = db_client.upload_file('evidencias', file_path, audio)
                            
                            if url_archivo:
                                evidencia_data = {
                                    'incidente_id': incidente_id,
                                    'tipo_archivo': 'audio',
                                    'url_archivo': url_archivo,
                                    'descripcion': f'Audio: {audio.name}'
                                }
                                db_client.insert_data('evidencias_incidente', evidencia_data)
                                evidencias_guardadas += 1
                        except Exception as e:
                            st.warning(f"⚠️ No se pudo subir el audio {audio.name}: {e}")
                
                # ========================================
                # CREAR INVESTIGACIÓN AUTOMÁTICA
                # ========================================
                tipo_incidente = next(t for t in tipos_incidente if t['id'] == tipo_incidente_id)
                if tipo_incidente.get('requiere_investigacion', False):
                    investigacion_data = {
                        'incidente_id': incidente_id,
                        'investigador_id': st.session_state.user.id,  # Temporal, luego se asigna al supervisor
                        'estado': 'pendiente',
                        'fecha_investigacion': datetime.now().date().isoformat()
                    }
                    db_client.insert_data('investigaciones_incidente', investigacion_data)
                
                # ========================================
                # ACTIVAR WEBHOOK n8n PARA NOTIFICACIONES
                # =======================================
                
                # URL del webhook de n8n (ajustar según tu instalación)
                N8N_WEBHOOK_URL = "https://dajo06.app.n8n.cloud/webhook/incidente-reportado"
                # Para n8n local: "http://localhost:5678/webhook/incidente-reportado"
                
                notificacion_enviada = False
                
                if config.N8N_ENABLED:
                    
                    try:
                        response = requests.post(
                            config.N8N_WEBHOOK_URL,
                            json={
                                'incidente_id': incidente_id,
                                'titulo': titulo,
                                'severidad': severidad,
                                'empresa_id': empresa_id,
                                'reportado_por': st.session_state.user.id
                            },
                            timeout=config.NOTIFICATION_CONFIG['timeout_seconds']
                        )
                        
                        if response.status_code == 200:
                            notificacion_enviada = True
                            st.info("🔔 Notificaciones automáticas enviadas al equipo SST")
                        else:
                            st.warning(f"⚠️ Error al enviar notificaciones: Status {response.status_code}")
                            
                    except requests.exceptions.Timeout:
                        st.warning("⚠️ Timeout al enviar notificaciones. El incidente fue registrado correctamente.")
                    except requests.exceptions.ConnectionError:
                        st.warning("⚠️ No se pudo conectar con el servidor de notificaciones. Verifique que n8n esté activo.")
                    except Exception as e:
                        st.warning(f"⚠️ Error al enviar notificaciones automáticas: {e}")
                else:
                    st.info("ℹ️ Notificaciones automáticas deshabilitadas en configuración")
                
                # ========================================
                # CREAR NOTIFICACIÓN MANUAL SI FALLÓ EL WEBHOOK
                # ========================================
                if not notificacion_enviada:
                    # Crear notificación en la base de datos para el reportante
                    notificacion_data = {
                        'usuario_id': reportado_por_id,
                        'titulo': f'✅ Incidente Reportado: {titulo}',
                        'mensaje': f'Su reporte de incidente ha sido registrado. ID: {incidente_id}',
                        'tipo': 'sistema',
                        'estado': 'pendiente',
                        'url_accion': '/incidentes'
                    }
                    db_client.insert_data('notificaciones', notificacion_data)
                
                # ========================================
                # MENSAJE DE ÉXITO
                # ========================================
                st.success(f"""
                ✅ **Incidente reportado exitosamente**
                
                **ID del Incidente:** `{incidente_id}`
                
                **Resumen:**
                - 📝 Título: {titulo}
                - 🚨 Severidad: {severidad}
                - 📅 Fecha: {fecha_completa.strftime('%d/%m/%Y %H:%M')}
                - 📂 Evidencias guardadas: {evidencias_guardadas}
                {f"- 🔍 Investigación creada automáticamente" if tipo_incidente.get('requiere_investigacion') else ""}
                
                **Próximos pasos:**
                1. {"✅" if notificacion_enviada else "⏳"} El sistema notificará al supervisor de SST
                2. {"✅" if tipo_incidente.get('requiere_investigacion') else "⏳"} Se {"creó" if tipo_incidente.get('requiere_investigacion') else "evaluará"} una investigación
                3. ⏳ Se asignarán acciones correctivas
                4. ✅ Puede seguir el estado en la pestaña de investigaciones
                """)
                
                # Botón para ver el incidente recién creado
                if st.button("📄 Ver Incidente Completo"):
                    st.session_state.ver_incidente_id = incidente_id
                    st.rerun()
            else:
                st.error("❌ Error al reportar el incidente. Por favor, intente nuevamente.")


def show_investigaciones():
    """Gestión de investigaciones de incidentes"""
    st.subheader("🔍 Investigaciones de Incidentes")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    # Filtros
    col1, col2 = st.columns(2)
    with col1:
        filtro_estado = st.selectbox("Filtrar por Estado", 
                                   ['Todas', 'pendiente', 'en_progreso', 'completada'])
    with col2:
        filtro_gravedad = st.selectbox("Filtrar por Gravedad", 
                                     ['Todas', 'Leve', 'Moderado', 'Grave', 'Fatal'])
    
    # Obtener investigaciones
    incidentes = db_client.get_data('incidentes', {'empresa_id': empresa_id})
    investigaciones_data = []
    
    for incidente in incidentes:
        investigaciones = db_client.get_data('investigaciones_incidente', {'incidente_id': incidente['id']})
        for investigacion in investigaciones:
            investigaciones_data.append({
                'ID': investigacion['id'],
                'Incidente': incidente['titulo'],
                'Severidad': incidente['severidad'],
                'Fecha': incidente['fecha_incidente'][:10],
                'Estado Investigación': investigacion['estado'],
                'Método': investigacion.get('metodo_causa_raiz', 'No asignado')
            })
    
    if investigaciones_data:
        df = pd.DataFrame(investigaciones_data)
        
        # Aplicar filtros
        if filtro_estado != 'Todas':
            df = df[df['Estado Investigación'] == filtro_estado]
        if filtro_gravedad != 'Todas':
            df = df[df['Severidad'] == filtro_gravedad]
        
        for _, inv in df.iterrows():
            with st.expander(f"🔍 {inv['Incidente']} - {inv['Estado Investigación']}"):
                investigacion = next(i for i in db_client.get_data('investigaciones_incidente') if i['id'] == inv['ID'])
                incidente = next(i for i in incidentes if i['titulo'] == inv['Incidente'])
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write(f"**Severidad:** {inv['Severidad']}")
                    st.write(f"**Fecha Incidente:** {inv['Fecha']}")
                    st.write(f"**Método Análisis:** {inv['Método']}")
                    
                    # Asignar investigador
                    usuarios = db_client.get_data('usuarios', {'empresa_id': empresa_id})
                    investigador_actual = investigacion.get('investigador_id')
                    
                    nuevo_investigador = st.selectbox(
                        "Asignar Investigador",
                        options=[u['id'] for u in usuarios],
                        index=next((i for i, u in enumerate(usuarios) if u['id'] == investigador_actual), 0),
                        key=f"invest_{inv['ID']}"
                    )
                
                with col2:
                    estado = st.selectbox(
                        "Estado Investigación",
                        ['pendiente', 'en_progreso', 'completada'],
                        index=['pendiente', 'en_progreso', 'completada'].index(inv['Estado Investigación']),
                        key=f"estado_{inv['ID']}"
                    )
                    
                    metodo = st.selectbox(
                        "Método Causa Raíz",
                        ['5_porques', 'arbol_causas', 'diagrama_ishikawa', 'otro'],
                        key=f"metodo_{inv['ID']}"
                    )
                
                # Conclusiones y recomendaciones
                conclusiones = st.text_area("Conclusiones de la investigación",
                                          value=investigacion.get('conclusiones', ''),
                                          key=f"conc_{inv['ID']}")
                
                recomendaciones = st.text_area("Recomendaciones",
                                             value=investigacion.get('recomendaciones', ''),
                                             key=f"recom_{inv['ID']}")
                
                if st.button("💾 Guardar Investigación", key=f"save_{inv['ID']}"):
                    update_data = {
                        'investigador_id': nuevo_investigador,
                        'estado': estado,
                        'metodo_causa_raiz': metodo,
                        'conclusiones': conclusiones,
                        'recomendaciones': recomendaciones
                    }
                    db_client.update_data('investigaciones_incidente', update_data, inv['ID'])
                    st.success("✅ Investigación actualizada")

def show_acciones_correctivas():
    """Gestión de acciones correctivas y preventivas"""
    st.subheader("✅ Acciones Correctivas y Preventivas")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    # Crear nueva acción
    with st.expander("➕ Crear Nueva Acción", expanded=False):
        incidentes = db_client.get_data('incidentes', {'empresa_id': empresa_id})
        
        with st.form("accion_correctiva_form"):
            incidente_id = st.selectbox(
                "Incidente Relacionado",
                options=[i['id'] for i in incidentes],
                format_func=lambda x: next((i['titulo'] for i in incidentes if i['id'] == x), '')
            )
            
            descripcion = st.text_area("Descripción de la Acción*")
            tipo_accion = st.selectbox("Tipo de Acción*", ["Correctiva", "Preventiva"])
            
            usuarios = db_client.get_data('usuarios', {'empresa_id': empresa_id})
            responsable_id = st.selectbox(
                "Responsable*",
                options=[u['id'] for u in usuarios],
                format_func=lambda x: next((f"{u['nombres']} {u['apellidos']}" for u in usuarios if u['id'] == x), '')
            )
            
            fecha_limite = st.date_input("Fecha Límite*", min_value=datetime.now().date())
            
            if st.form_submit_button("💾 Crear Acción"):
                accion_data = {
                    'incidente_id': incidente_id,
                    'descripcion': descripcion,
                    'responsable_id': responsable_id,
                    'fecha_limite': fecha_limite.isoformat(),
                    'tipo_accion': tipo_accion.lower(),
                    'estado': 'pendiente'
                }
                
                if db_client.insert_data('acciones_correctivas', accion_data):
                    st.success("✅ Acción creada exitosamente")
    
    # Listar y gestionar acciones
    st.subheader("Acciones en Seguimiento")
    acciones = db_client.get_data('acciones_correctivas')
    
    for accion in acciones:
        incidente = db_client.get_data('incidentes', {'id': accion['incidente_id']})[0]
        responsable = db_client.get_data('usuarios', {'id': accion['responsable_id']})[0]
        
        # Determinar color según estado y fecha
        fecha_limite = datetime.fromisoformat(accion['fecha_limite']).date()
        hoy = datetime.now().date()
        esta_vencida = fecha_limite < hoy and accion['estado'] != 'completada'
        
        with st.expander(f"{'🔴' if esta_vencida else '🟡' if accion['estado'] == 'en_progreso' else '🟢'} {accion['descripcion'][:50]}...", 
                        expanded=esta_vencida):
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.write(f"**Incidente:** {incidente['titulo']}")
                st.write(f"**Tipo:** {accion['tipo_accion']}")
                st.write(f"**Responsable:** {responsable['nombres']} {responsable['apellidos']}")
            
            with col2:
                st.write(f"**Fecha Límite:** {accion['fecha_limite'][:10]}")
                st.write(f"**Estado:** {accion['estado']}")
                
                if esta_vencida:
                    st.error("⚠️ ACCIÓN VENCIDA")
            
            # Actualizar estado
            nuevo_estado = st.selectbox(
                "Actualizar Estado",
                ['pendiente', 'en_progreso', 'completada'],
                index=['pendiente', 'en_progreso', 'completada'].index(accion['estado']),
                key=f"estado_acc_{accion['id']}"
            )
            
            evidencia = st.file_uploader("Subir evidencia de cumplimiento", 
                                       type=['png', 'jpg', 'jpeg', 'pdf'],
                                       key=f"evid_{accion['id']}")
            
            if st.button("💾 Actualizar", key=f"upd_{accion['id']}"):
                update_data = {'estado': nuevo_estado}
                db_client.update_data('acciones_correctivas', update_data, accion['id'])
                st.rerun()

def show_analisis_causa_raiz():
    """Análisis de causa raíz con método de los 5 porqués"""
    st.subheader("📊 Análisis de Causa Raíz")
    
    db_client = SupabaseClient()
    
    # Seleccionar investigación
    investigaciones = db_client.get_data('investigaciones_incidente', {'metodo_causa_raiz': '5_porques'})
    
    if not investigaciones:
        st.info("No hay investigaciones con método de 5 porqués")
        return
    
    investigacion_seleccionada = st.selectbox(
        "Seleccionar Investigación",
        options=[i['id'] for i in investigaciones],
        format_func=lambda x: next(
            f"{db_client.get_data('incidentes', {'id': i['incidente_id']})[0]['titulo']} - {i['metodo_causa_raiz']}" 
            for i in investigaciones if i['id'] == x
        )
    )
    
    if investigacion_seleccionada:
        st.markdown("### 🎯 Método de los 5 Porqués")
        
        # Obtener causas existentes o crear nuevas
        causas = db_client.get_data('causas_raiz', {'investigacion_id': investigacion_seleccionada})
        
        if not causas:
            # Inicializar 5 porqués
            niveles = [
                "¿Por qué ocurrió el incidente?",
                "¿Por qué ocurrió eso?",
                "¿Por qué sucedió eso?",
                "¿Por qué pasó eso?",
                "¿Por qué existe esa condición?"
            ]
            
            for i, nivel in enumerate(niveles):
                causa_data = {
                    'investigacion_id': investigacion_seleccionada,
                    'descripcion': '',
                    'tipo_causa': 'raiz' if i == 4 else 'intermedia',
                    'nivel': i + 1
                }
                db_client.insert_data('causas_raiz', causa_data)
            
            causas = db_client.get_data('causas_raiz', {'investigacion_id': investigacion_seleccionada})
        
        # Mostrar formulario de 5 porqués
        with st.form("5_porques_form"):
            st.info("Complete cada nivel del análisis, donde cada respuesta lleva a la siguiente pregunta")
            
            for causa in sorted(causas, key=lambda x: x['nivel']):
                respuesta = st.text_input(
                    f"**Nivel {causa['nivel']}:** {causa['descripcion'] or '¿Por qué...?'}",
                    value=causa['descripcion'],
                    key=f"causa_{causa['id']}"
                )
                
                if respuesta != causa['descripcion']:
                    db_client.update_data('causas_raiz', {'descripcion': respuesta}, causa['id'])
            
            if st.form_submit_button("💾 Guardar Análisis"):
                st.success("✅ Análisis de causa raíz guardado")

def show_reportes_incidentes():
    """Reportes e indicadores de incidentes"""
    st.subheader("📈 Reportes e Indicadores")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    # Filtros de fecha
    col1, col2 = st.columns(2)
    with col1:
        fecha_inicio = st.date_input("Fecha Inicio", value=datetime.now().replace(day=1).date())
    with col2:
        fecha_fin = st.date_input("Fecha Fin", value=datetime.now().date())
    
    if st.button("Generar Reporte"):
        incidentes = db_client.get_data('incidentes', {'empresa_id': empresa_id})
        
        # Filtrar por fecha
        incidentes_filtrados = [
            i for i in incidentes 
            if fecha_inicio <= datetime.fromisoformat(i['fecha_incidente']).date() <= fecha_fin
        ]
        
        # Métricas clave
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Incidentes", len(incidentes_filtrados))
        with col2:
            graves = len([i for i in incidentes_filtrados if i['severidad'] in ['Grave', 'Fatal']])
            st.metric("Incidentes Graves", graves)
        with col3:
            investigados = len([i for i in incidentes_filtrados if db_client.get_data('investigaciones_incidente', {'incidente_id': i['id']})])
            st.metric("Con Investigación", investigados)
        with col4:
            completados = len([i for i in incidentes_filtrados if i['estado'] == 'cerrado'])
            st.metric("Cerrados", completados)
        
        # Gráfico de incidentes por tipo
        st.subheader("Incidentes por Tipo")
        if incidentes_filtrados:
            df = pd.DataFrame(incidentes_filtrados)
            tipo_counts = df['tipo_incidente_id'].value_counts()
            
            # Convertir IDs a nombres
            tipos_incidente = db_client.get_data('tipos_incidente')
            tipo_names = {}
            for tipo in tipos_incidente:
                tipo_names[tipo['id']] = tipo['nombre']
            
            tipo_counts.index = tipo_counts.index.map(tipo_names)
            
            st.bar_chart(tipo_counts)
        
        # Tasa de frecuencia y severidad
        st.subheader("Indicadores SST")
        
        # Cálculo de horas trabajadas (estimado)
        usuarios = db_client.get_data('usuarios', {'empresa_id': empresa_id})
        total_trabajadores = len(usuarios)
        horas_trabajadas = total_trabajadores * 8 * 20 * (fecha_fin - fecha_inicio).days / 30  # Estimación
        
        if horas_trabajadas > 0:
            tasa_frecuencia = (len(incidentes_filtrados) / horas_trabajadas) * 200000
            st.metric("Tasa de Frecuencia", f"{tasa_frecuencia:.2f}")