import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from database.supabase_client import SupabaseClient

def show_documentos():
    """Módulo completo de Gestión Documental"""
    # 1. Validación de sesión
    if 'user_data' not in st.session_state or 'empresa_id' not in st.session_state.user_data:
        st.warning("Información de usuario o empresa no disponible. Inicie sesión para gestionar documentos.")
        return
        
    st.title("📋 Gestión Documental SST")
    
    tab1, tab2, tab3, tab4 = st.tabs([
        "📚 Repositorio", 
        "🔄 Control de Versiones", 
        "⏰ Revisiones",
        "📈 Reportes"
    ])
    
    with tab1:
        show_repositorio_documentos()
    
    with tab2:
        show_control_versiones()
    
    with tab3:
        show_revisiones_periodicas()
    
    with tab4:
        show_reportes_documentales()

def show_repositorio_documentos():
    """Repositorio centralizado de documentos"""
    st.subheader("📚 Repositorio de Documentos SST")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    hoy = datetime.now().date()
    
    # Subir nuevo documento
    with st.expander("📤 Subir Nuevo Documento", expanded=False):
        with st.form("nuevo_documento_form"):
            col1, col2 = st.columns(2)
            
            # Obtener datos de apoyo
            tipos_documento = db_client.get_data('tipos_documento')
            usuarios = db_client.get_data('usuarios', {'empresa_id': empresa_id})
            
            # Mapeo seguro de tipo de documento
            tipo_doc_map = {t['id']: t['nombre'] for t in tipos_documento}
            
            with col1:
                nombre = st.text_input("Nombre del Documento*")
                # FIX: Uso de next(..., default) para evitar StopIteration si el ID no existe
                tipo_documento_id = st.selectbox(
                    "Tipo de Documento*",
                    options=[t['id'] for t in tipos_documento],
                    format_func=lambda x: tipo_doc_map.get(x, 'N/A')
                )
                codigo = st.text_input("Código del Documento")
            
            with col2:
                version = st.text_input("Versión*", value="1.0")
                fecha_emision = st.date_input("Fecha de Emisión*", value=hoy)
                
                # FIX 1: Hacer el date_input robusto, asegurando que value >= min_value
                fecha_revision_default = hoy + timedelta(days=365)
                fecha_revision = st.date_input("Próxima Revisión*", 
                                             value=fecha_revision_default,
                                             min_value=hoy)
            
            # Responsables
            st.markdown("### 👥 Responsables")
            
            usuario_map_func = lambda x: next((f"{u['nombres']} {u['apellidos']}" 
                                               for u in usuarios if u['id'] == x), 
                                              'Seleccione Usuario')
            
            usuario_options = [u['id'] for u in usuarios]
            
            col1, col2, col3 = st.columns(3)
            with col1:
                elaborado_por = st.selectbox(
                    "Elaborado por",
                    options=[None] + usuario_options, # Opción None para no seleccionado
                    format_func=lambda x: usuario_map_func(x) if x else 'Seleccione Usuario'
                )
            with col2:
                revisado_por = st.selectbox(
                    "Revisado por",
                    options=[None] + usuario_options,
                    format_func=lambda x: usuario_map_func(x) if x else 'Seleccione Usuario'
                )
            with col3:
                aprobado_por = st.selectbox(
                    "Aprobado por",
                    options=[None] + usuario_options,
                    format_func=lambda x: usuario_map_func(x) if x else 'Seleccione Usuario'
                )
            
            # Archivo del documento
            archivo = st.file_uploader("Subir documento*", 
                                     type=['pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx'])
            
            if st.form_submit_button("📤 Subir Documento"):
                if nombre and archivo:
                    documento_data = {
                        'empresa_id': empresa_id,
                        'tipo_documento_id': tipo_documento_id,
                        'nombre': nombre,
                        'codigo': codigo,
                        'version': version,
                        'fecha_emision': fecha_emision.isoformat(),
                        'fecha_revision': fecha_revision.isoformat(),
                        'estado': 'vigente',
                        'elaborado_por': elaborado_por,
                        'revisado_por': revisado_por,
                        'aprobado_por': aprobado_por
                    }
                    
                    # Aquí iría la lógica para subir el archivo a Supabase Storage
                    # y obtener la URL (omitiendo por ahora la URL real)
                    
                    documento = db_client.insert_data('documentos_sst', documento_data)
                    if documento:
                        st.success("✅ Documento subido exitosamente al repositorio")
                        st.rerun()
                else:
                    st.error("Por favor, complete el nombre y suba un archivo.")

    # Listar documentos existentes
    st.subheader("Documentos en el Repositorio")
    documentos = db_client.get_data('documentos_sst', {'empresa_id': empresa_id})
    tipos_documento = db_client.get_data('tipos_documento')
    tipo_map_full = {t['id']: t for t in tipos_documento}
    
    # Mapeo de usuarios para mostrar responsables
    usuarios = db_client.get_data('usuarios', {'empresa_id': empresa_id})
    usuario_map = {u['id']: u for u in usuarios}
    
    # Filtros
    col1, col2, col3 = st.columns(3)
    with col1:
        filtro_tipo = st.selectbox("Filtrar por Tipo", 
                                 ['Todos'] + [t['nombre'] for t in tipos_documento],
                                 key="filtro_tipo_repo")
    with col2:
        filtro_estado = st.selectbox("Filtrar por Estado", 
                                     ['Todos', 'vigente', 'obsoleto', 'revision'],
                                     key="filtro_estado_repo")
    with col3:
        filtro_busqueda = st.text_input("Buscar por nombre o código", key="filtro_busqueda_repo")
    
    documentos_filtrados = []
    
    for documento in documentos:
        tipo_documento = tipo_map_full.get(documento['tipo_documento_id'])
        if not tipo_documento:
             continue # Documento con tipo_id inválido

        # Aplicar filtros
        if filtro_tipo != 'Todos' and tipo_documento['nombre'] != filtro_tipo:
            continue
        if filtro_estado != 'Todos' and documento['estado'] != filtro_estado:
            continue
        if filtro_busqueda and filtro_busqueda.lower() not in documento['nombre'].lower() and \
           (documento['codigo'] and filtro_busqueda.lower() not in documento['codigo'].lower()):
            continue
        
        documentos_filtrados.append(documento)
        
    if not documentos_filtrados:
        st.info("No se encontraron documentos con los criterios de filtrado.")
        return

    for documento in documentos_filtrados:
        tipo_documento = tipo_map_full.get(documento['tipo_documento_id'])
        
        # Determinar color según estado
        if documento['estado'] == 'vigente':
            icono = "✅"
        elif documento['estado'] == 'obsoleto':
            icono = "❌"
        else:
            icono = "🔄"
        
        with st.expander(f"{icono} {documento['nombre']} v{documento['version']}"):
            col1, col2 = st.columns(2)
            
            with col1:
                st.write(f"**Tipo:** {tipo_documento['nombre']}")
                st.write(f"**Código:** {documento['codigo'] if documento['codigo'] else 'N/A'}")
                st.write(f"**Estado:** {documento['estado'].capitalize()}")
                st.write(f"**Fecha Emisión:** {documento['fecha_emision'][:10]}")
                st.write(f"**Próxima Revisión:** {documento['fecha_revision'][:10]}")
            
            with col2:
                # Obtener responsables de manera segura
                def get_responsible_name(user_id):
                    user = usuario_map.get(user_id)
                    return f"{user['nombres']} {user['apellidos']}" if user else 'N/A'
                    
                st.write("**Responsables:**")
                elaborador = get_responsible_name(documento['elaborado_por'])
                revisor = get_responsible_name(documento['revisado_por'])
                aprobador = get_responsible_name(documento['aprobado_por'])
                
                st.write(f"- Elaborado: {elaborador}")
                st.write(f"- Revisado: {revisor}")
                st.write(f"- Aprobado: {aprobador}")
            
            # Acciones
            col_down, col_hist, col_newv, col_del = st.columns(4)
            with col_down:
                if col_down.button("📥 Descargar", key=f"down_{documento['id']}"):
                    st.info("Funcionalidad de descarga en desarrollo")
            with col_hist:
                if col_hist.button("👀 Ver Historial", key=f"hist_{documento['id']}"):
                    st.session_state.doc_version_selected = documento['id']
                    st.session_state.active_tab = "🔄 Control de Versiones"
            with col_newv:
                if documento['estado'] == 'vigente' and col_newv.button("🔄 Nueva Versión", key=f"newv_{documento['id']}"):
                    st.session_state.doc_new_version = documento['id']
                    st.session_state.active_tab = "🔄 Control de Versiones"
            with col_del:
                 if col_del.button("🗑️ Eliminar", key=f"del_{documento['id']}"):
                    if db_client.delete_data('documentos_sst', documento['id']):
                         st.success(f"Documento {documento['nombre']} eliminado.")
                         st.rerun()


def show_control_versiones():
    """Control de versiones de documentos"""
    st.subheader("🔄 Control de Versiones")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    hoy = datetime.now().date()
    
    # Seleccionar documento para ver historial
    documentos = db_client.get_data('documentos_sst', {'empresa_id': empresa_id})
    
    if not documentos:
        st.info("No hay documentos en el repositorio")
        return
    
    # Ordenar y agrupar por nombre/código para tener una lista limpia de "Documentos"
    documentos_unicos = {}
    for d in documentos:
        key = d['codigo'] if d['codigo'] else d['nombre']
        if key not in documentos_unicos:
            documentos_unicos[key] = d['id'] # Usar el ID del documento para la selección
    
    documento_seleccionado_key = st.selectbox(
        "Seleccionar Documento (código o nombre)",
        options=list(documentos_unicos.keys()),
        key="doc_select_version"
    )
    
    if documento_seleccionado_key:
        # Obtener todas las versiones de este documento
        doc_principal = next(d for d in documentos if (d['codigo'] or d['nombre']) == documento_seleccionado_key)
        
        # Filtramos todas las versiones por nombre/código
        versiones = [d for d in documentos if (d['codigo'] or d['nombre']) == documento_seleccionado_key]
        
        st.write(f"**Documento:** {doc_principal['nombre']}")
        
        # Historial de versiones
        st.markdown("### Historial Completo")
        
        df_versiones = pd.DataFrame(versiones)
        df_versiones = df_versiones.sort_values(by='fecha_emision', ascending=False)
        
        st.dataframe(
            df_versiones[['version', 'fecha_emision', 'estado', 'created_at']],
            column_config={
                "version": "Versión",
                "fecha_emision": "Fecha Emisión",
                "estado": "Estado",
                "created_at": "Fecha Carga"
            },
            hide_index=True,
            use_container_width=True
        )
        
        # Crear nueva versión
        if doc_principal['estado'] == 'vigente':
            st.markdown("---")
            with st.expander("🆕 Crear Nueva Versión", expanded=True):
                with st.form("nueva_version_form"):
                    
                    # Generar nueva versión automáticamente
                    try:
                        nueva_version_default = f"{float(doc_principal['version']) + 0.1:.1f}"
                    except:
                        nueva_version_default = f"{doc_principal['version']}-new"

                    nueva_version = st.text_input("Nueva Versión*", 
                                                value=nueva_version_default)
                    cambios = st.text_area("Descripción de Cambios*")
                    
                    # FIX 2: Asegurar que value >= min_value
                    fecha_revision_default = hoy + timedelta(days=365)
                    fecha_revision = st.date_input("Nueva Fecha de Revisión*",
                                                 value=fecha_revision_default,
                                                 min_value=hoy)
                    
                    if st.form_submit_button("🔄 Crear Nueva Versión"):
                        if cambios and nueva_version:
                            # 1. Marcar versión actual como obsoleta
                            db_client.update_data('documentos_sst', {'estado': 'obsoleto'}, doc_principal['id'])
                            
                            # 2. Crear nueva versión (copiando metadatos importantes)
                            nueva_version_data = {
                                'empresa_id': empresa_id,
                                'tipo_documento_id': doc_principal['tipo_documento_id'],
                                'nombre': doc_principal['nombre'],
                                'codigo': doc_principal['codigo'],
                                'version': nueva_version,
                                'fecha_emision': hoy.isoformat(),
                                'fecha_revision': fecha_revision.isoformat(),
                                'estado': 'vigente',
                                'elaborado_por': doc_principal['elaborado_por'],
                                'revisado_por': doc_principal['revisado_por'],
                                'aprobado_por': doc_principal['aprobado_por'],
                                'url_archivo': doc_principal.get('url_archivo', 'N/A'), # Asumimos que se subirá un nuevo archivo
                                'notas_cambio': cambios
                            }
                            
                            if db_client.insert_data('documentos_sst', nueva_version_data):
                                st.success("✅ Nueva versión creada exitosamente")
                                st.rerun()
                        else:
                            st.error("Por favor, ingrese la descripción de cambios y la nueva versión.")
        else:
            st.info("La versión actual no está vigente. No se pueden crear nuevas versiones hasta que se active una.")


def show_revisiones_periodicas():
    """Sistema de alertas para revisiones periódicas"""
    st.subheader("⏰ Revisiones Periódicas")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    hoy = datetime.now().date()
    
    # Documentos próximos a revisión
    documentos = db_client.get_data('documentos_sst', {'empresa_id': empresa_id, 'estado': 'vigente'})
    tipos_documento = db_client.get_data('tipos_documento')
    tipo_map_full = {t['id']: t for t in tipos_documento}
    
    documentos_proximos = []
    documentos_vencidos = []
    
    for documento in documentos:
        try:
            fecha_revision = datetime.fromisoformat(documento['fecha_revision']).date()
            dias_restantes = (fecha_revision - hoy).days
        except (TypeError, ValueError):
            # Ignorar documentos con fecha inválida
            continue
        
        if dias_restantes < 0:
            documentos_vencidos.append((documento, dias_restantes))
        elif dias_restantes <= 30:
            documentos_proximos.append((documento, dias_restantes))
    
    # Alertas de documentos vencidos
    if documentos_vencidos:
        st.markdown("### 🔴 Documentos con Revisión Vencida")
        for documento, dias in documentos_vencidos:
            tipo_documento = tipo_map_full.get(documento['tipo_documento_id'], {'nombre': 'N/A'})
            
            st.error(
                f"**{documento['nombre']} v{documento['version']}** - "
                f"{tipo_documento['nombre']} - "
                f"Revisión vencida hace {abs(dias)} días"
            )
    
    # Alertas de documentos próximos a vencer
    if documentos_proximos:
        st.markdown("### 🟡 Documentos Próximos a Revisión")
        for documento, dias in sorted(documentos_proximos, key=lambda x: x[1]):
            tipo_documento = tipo_map_full.get(documento['tipo_documento_id'], {'nombre': 'N/A'})
            
            st.warning(
                f"**{documento['nombre']} v{documento['version']}** - "
                f"{tipo_documento['nombre']} - "
                f"Revisión en {dias} días (Fecha límite: {documento['fecha_revision'][:10]})"
            )
    
    if not documentos_vencidos and not documentos_proximos:
        st.success("✅ No hay documentos próximos a revisión")
    
    # Programar revisión
    st.markdown("### 📅 Reprogramar Revisión")
    
    if not documentos:
        st.info("No hay documentos vigentes para reprogramar.")
        return

    with st.form("programar_revision_form"):
        documento_id = st.selectbox(
            "Documento a Reprogramar",
            options=[d['id'] for d in documentos],
            format_func=lambda x: next((f"{d['nombre']} v{d['version']}" for d in documentos if d['id'] == x), 'Seleccionar Documento')
        )
        
        # FIX 3: Asegurar que value >= min_value para evitar StreamlitAPIException
        min_date = hoy + timedelta(days=1)
        nueva_fecha = st.date_input("Nueva Fecha de Revisión", 
                                     value=min_date, # Usamos la fecha mínima como valor por defecto
                                     min_value=min_date)
        
        if st.form_submit_button("📅 Reprogramar Revisión"):
            db_client.update_data('documentos_sst', {'fecha_revision': nueva_fecha.isoformat()}, documento_id)
            st.success("✅ Revisión reprogramada exitosamente")
            st.rerun()

def show_reportes_documentales():
    """Reportes del módulo documental"""
    st.subheader("📈 Reportes Documentales")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    documentos = db_client.get_data('documentos_sst', {'empresa_id': empresa_id})
    tipos_documento = db_client.get_data('tipos_documento')
    
    # Métricas
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Documentos", len(documentos))
    with col2:
        vigentes = len([d for d in documentos if d['estado'] == 'vigente'])
        st.metric("Documentos Vigentes", vigentes)
    with col3:
        obsoletos = len([d for d in documentos if d['estado'] == 'obsoleto'])
        st.metric("Documentos Obsoletos", obsoletos)
    with col4:
        en_revision = len([d for d in documentos if d['estado'] == 'revision'])
        st.metric("En Revisión", en_revision)
    
    # Distribución por tipo
    st.subheader("Distribución por Tipo de Documento")
    
    distribucion = {}
    for documento in documentos:
        tipo_id = documento.get('tipo_documento_id')
        if tipo_id:
            if tipo_id not in distribucion:
                distribucion[tipo_id] = 0
            distribucion[tipo_id] += 1
    
    if distribucion:
        tipo_names = {t['id']: t['nombre'] for t in tipos_documento}
        
        df_distribucion = pd.DataFrame([
            {'Tipo Documento': tipo_names.get(tipo_id, 'Tipo Desconocido'), 'Cantidad': count}
            for tipo_id, count in distribucion.items()
        ])
        
        st.bar_chart(df_distribucion.set_index('Tipo Documento'))
    else:
        st.info("No hay documentos para generar el reporte de distribución.")