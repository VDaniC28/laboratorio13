import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
from database.supabase_client import SupabaseClient

def show_epp():
    """Módulo completo de Gestión de EPP"""
    # 1. Validación de sesión y obtención del ID de la empresa (CRÍTICO)
    if 'user_data' not in st.session_state or 'empresa_id' not in st.session_state.user_data:
        st.warning("Información de usuario o empresa no disponible. Inicie sesión para gestionar el EPP.")
        return
        
    st.title("🛡️ Gestión de Equipos de Protección Personal")
    
    tab1, tab2, tab3, tab4 = st.tabs([
        "📦 Inventario EPP", 
        "👤 Asignaciones", 
        "⚠️ Alertas y Vencimientos",
        "📈 Reportes"
    ])
    
    with tab1:
        show_inventario_epp()
    
    with tab2:
        show_asignaciones_epp()
    
    with tab3:
        show_alertas_vencimientos()
    
    with tab4:
        show_reportes_epp()

def get_epp_data(db_client, empresa_id):
    """Función auxiliar para obtener usuarios y asignaciones filtradas por empresa (Multi-Tenancy)"""
    
    # 1. Obtener todos los usuarios de la empresa
    usuarios_empresa = db_client.get_data('usuarios', {'empresa_id': empresa_id})
    usuario_ids = {u['id'] for u in usuarios_empresa}

    # 2. Obtener todas las asignaciones y filtrar por usuario_id (indirectamente por empresa_id)
    # Se filtra asignaciones basándose en los usuarios de la empresa.
    all_asignaciones = db_client.get_data('asignaciones_epp') 
    asignaciones_empresa = [
        a for a in all_asignaciones if a.get('usuario_id') in usuario_ids
    ]
    
    # 3. Mapear usuarios para fácil acceso
    usuario_map = {u['id']: u for u in usuarios_empresa}
    
    return asignaciones_empresa, usuario_map, usuarios_empresa

def show_inventario_epp():
    """Gestión del inventario de EPP"""
    st.subheader("📦 Inventario de EPP")

    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']

    # Agregar nuevo EPP al inventario
    with st.expander("➕ Agregar Nuevo EPP al Inventario", expanded=False):
        with st.form("nuevo_epp_form"):
            col1, col2 = st.columns(2)

            # Obtener tipos EPP y mapear
            tipos_epp = db_client.get_data('tipos_epp')
            tipo_map = {t['id']: t['nombre'] for t in tipos_epp}

            with col1:
                nombre = st.text_input("Nombre del EPP*")
                if not tipos_epp:
                    st.warning("No hay Tipos de EPP definidos en la base de datos.")
                    tipo_epp_id = None
                else:
                    tipo_epp_id = st.selectbox(
                        "Tipo de EPP*",
                        options=[t['id'] for t in tipos_epp],
                        format_func=lambda x: tipo_map.get(x, 'Desconocido')
                    )
                marca = st.text_input("Marca")

            with col2:
                modelo = st.text_input("Modelo")
                stock_inicial = st.number_input("Stock Inicial*", min_value=0, value=10)
                stock_minimo = st.number_input("Stock Mínimo*", min_value=0, value=5)

            if st.form_submit_button("💾 Agregar al Inventario"):
                if not nombre or not tipo_epp_id:
                    st.error("Nombre y Tipo de EPP son obligatorios.")
                else:
                    inventario_data = {
                        'empresa_id': empresa_id,
                        'tipo_epp_id': tipo_epp_id,
                        'nombre': nombre,
                        'marca': marca,
                        'modelo': modelo,
                        'stock_actual': int(stock_inicial),
                        'stock_minimo': int(stock_minimo),
                    }
                    if db_client.insert_data('inventario_epp', inventario_data):
                        st.success("✅ EPP agregado al inventario exitosamente")
                        st.rerun()

    # Mostrar inventario actual
    st.subheader("Inventario Actual")
    inventario = db_client.get_data('inventario_epp', {'empresa_id': empresa_id})
    tipos_epp = db_client.get_data('tipos_epp')
    tipo_map_full = {t['id']: t for t in tipos_epp}

    if inventario:
        df_inventario = pd.DataFrame(inventario)

        # Mapear nombre del tipo
        df_inventario['Tipo'] = df_inventario['tipo_epp_id'].map(
            lambda x: tipo_map_full.get(x, {}).get('nombre', 'Desconocido')
        )

        # AGRUPAR POR PRODUCTO ÚNICO (nombre, marca, modelo, tipo)
        # Sumar stock_actual y tomar el primer stock_minimo
        df_agrupado = df_inventario.groupby(['nombre', 'marca', 'modelo', 'Tipo'], dropna=False).agg({
            'stock_actual': 'sum',
            'stock_minimo': 'first',
            'created_at': 'first',
            'id': 'first'  # Guardar un ID representativo
        }).reset_index()

        # Asegurar tipos nativos para columnas numéricas
        for col in ['stock_actual', 'stock_minimo']:
            if col in df_agrupado.columns:
                df_agrupado[col] = df_agrupado[col].astype(int)

        # Calcular max_value como int nativo
        if not df_agrupado.empty:
            max_stock = int(df_agrupado['stock_actual'].max())
        else:
            max_stock = 0
        max_value_progress = max_stock + 5 if max_stock > 0 else 10

        st.dataframe(
            df_agrupado[['nombre', 'Tipo', 'marca', 'modelo', 'stock_actual', 'stock_minimo', 'created_at']],
            column_config={
                "nombre": "Nombre EPP",
                "stock_actual": st.column_config.ProgressColumn(
                    "Stock Actual",
                    help="Stock disponible vs. Stock Mínimo",
                    format="%d",
                    min_value=0,
                    max_value=max_value_progress,
                ),
                "created_at": "Fecha Creación",
            },
            hide_index=True,
            use_container_width=True,
        )

        st.markdown("---")
        st.caption("Ajustar Stock")

        col_select, col_update = st.columns([3, 1])

        # Crear opciones del selectbox basadas en df_agrupado
        epp_agrupado_options = [
            f"{row['nombre']} - {row['marca']} {row['modelo']}"
            for _, row in df_agrupado.iterrows()
        ]
        
        epp_seleccionado_idx = col_select.selectbox(
            "Seleccione EPP para actualizar stock",
            options=range(len(df_agrupado)),
            format_func=lambda x: f"{epp_agrupado_options[x]} (Stock: {int(df_agrupado.iloc[x]['stock_actual'])})",
            key="epp_mod_select",
        )

        if epp_seleccionado_idx is not None:
            row_seleccionada = df_agrupado.iloc[epp_seleccionado_idx]
            
            # Identificar todos los registros de este EPP en inventario original
            registros_epp = [
                item for item in inventario
                if item['nombre'] == row_seleccionada['nombre']
                and item['marca'] == row_seleccionada['marca']
                and item['modelo'] == row_seleccionada['modelo']
            ]

            nuevo_stock_total = col_select.number_input(
                "Nuevo Stock Total",
                min_value=0,
                value=int(row_seleccionada['stock_actual']),
                key=f"stock_update_input_{epp_seleccionado_idx}",
            )

            if col_update.button("💾 Actualizar", key=f"upd_stock_{epp_seleccionado_idx}"):
                # Actualizar todos los registros proporcionalmente o el primero con todo el stock
                # Opción simple: actualizar solo el primer registro
                if registros_epp:
                    primer_registro = registros_epp[0]
                    db_client.update_data(
                        'inventario_epp',
                        {'stock_actual': int(nuevo_stock_total)},
                        primer_registro['id'],
                    )
                    
                    # Si hay más registros del mismo EPP, ponerlos en 0
                    for reg in registros_epp[1:]:
                        db_client.update_data(
                            'inventario_epp',
                            {'stock_actual': 0},
                            reg['id'],
                        )
                    
                    st.success(f"Stock de {row_seleccionada['nombre']} actualizado a {nuevo_stock_total}.")
                    st.rerun()


def show_asignaciones_epp():
    """Gestión de asignaciones de EPP a trabajadores"""
    st.subheader("👤 Asignaciones de EPP")

    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']

    # Obtener datos filtrados
    asignaciones, usuario_map, usuarios = get_epp_data(db_client, empresa_id)
    inventario = db_client.get_data('inventario_epp', {'empresa_id': empresa_id})
    tipos_epp = db_client.get_data('tipos_epp')
    tipo_epp_map = {t['id']: t for t in tipos_epp}

    if not usuarios or not inventario:
        st.warning("Debe tener al menos un trabajador y un EPP en inventario para hacer asignaciones.")
        return

    # ============================
    # NUEVA ASIGNACIÓN DE EPP
    # ============================


    with st.expander("➕ Nueva Asignación de EPP", expanded=True):
        with st.form("asignacion_epp_form"):
            col1, col2 = st.columns(2)

            # EPP disponibles (stock > 0) - AGRUPAR POR PRODUCTO ÚNICO
            epp_inventario_disponible_raw = [i for i in inventario if i['stock_actual'] > 0]
            
            if not epp_inventario_disponible_raw:
                st.warning("No hay EPP con stock disponible para asignar.")
                return
            
            # Agrupar por nombre, marca, modelo y sumar stock
            df_epp_disp = pd.DataFrame(epp_inventario_disponible_raw)
            df_epp_agrupado = df_epp_disp.groupby(['nombre', 'marca', 'modelo', 'tipo_epp_id'], dropna=False).agg({
                'stock_actual': 'sum',
                'id': 'first'  # Guardar un ID representativo
            }).reset_index()

            with col1:
                # Seleccionar usuario
                usuario_id = st.selectbox(
                    "Trabajador*",
                    options=[u['id'] for u in usuarios],
                    format_func=lambda x: f"{usuario_map.get(x, {}).get('nombres', 'N/A')} "
                                          f"{usuario_map.get(x, {}).get('apellidos', '')}",
                    key="user_assign_select"
                )

                # Seleccionar EPP usando índice del DataFrame agrupado
                epp_idx = st.selectbox(
                    "EPP a Asignar*",
                    options=range(len(df_epp_agrupado)),
                    format_func=lambda x: (
                        f"{df_epp_agrupado.iloc[x]['nombre']} "
                        f"({tipo_epp_map.get(df_epp_agrupado.iloc[x]['tipo_epp_id'], {}).get('nombre', 'Tipo?')}) "
                        f"- Stock: {int(df_epp_agrupado.iloc[x]['stock_actual'])}"
                    ),
                    key="epp_inv_assign_select"
                )

            with col2:
                fecha_entrega = st.date_input(
                    "Fecha de Entrega*",
                    value=datetime.now().date(),
                    key="fecha_entrega_input"
                )

                # Obtener info del EPP seleccionado
                if epp_idx is not None:
                    epp_seleccionado_row = df_epp_agrupado.iloc[epp_idx]
                    tipo_seleccionado = tipo_epp_map.get(
                        epp_seleccionado_row['tipo_epp_id'],
                        {'frecuencia_entrega_meses': 0}
                    )
                    frecuencia = tipo_seleccionado.get('frecuencia_entrega_meses', 0)

                    fecha_vencimiento = None
                    if frecuencia and frecuencia > 0:
                        fecha_vencimiento = fecha_entrega + timedelta(days=frecuencia * 30)
                        st.info(f"**Fecha de Vencimiento estimada:** {fecha_vencimiento}")
                    else:
                        st.write("**:gray[EPP de uso permanente / sin vencimiento programado]**")
                else:
                    st.error("No se pudo obtener la información del EPP seleccionado.")

                observaciones = st.text_area("Observaciones", key="obs_assign")

            if st.form_submit_button("📋 Asignar EPP"):
                if epp_idx is None or not usuario_id:
                    st.error("Por favor, seleccione un trabajador y un EPP.")
                else:
                    epp_seleccionado_row = df_epp_agrupado.iloc[epp_idx]
                    
                    # Buscar el primer registro con stock > 0 de este producto
                    epp_inventario_item = next(
                        (i for i in inventario 
                         if i['nombre'] == epp_seleccionado_row['nombre']
                         and i['marca'] == epp_seleccionado_row['marca']
                         and i['modelo'] == epp_seleccionado_row['modelo']
                         and i['stock_actual'] > 0),
                        None
                    )

                    if epp_inventario_item and epp_inventario_item['stock_actual'] > 0:
                        asignacion_data = {
                            'usuario_id': usuario_id,
                            'tipo_epp_id': epp_inventario_item['tipo_epp_id'],
                            'fecha_entrega': fecha_entrega.isoformat(),
                            'fecha_vencimiento': fecha_vencimiento.isoformat() if fecha_vencimiento else None,
                            'entregado_por': st.session_state.user_data.get('id', 'SYSTEM'),
                            'observaciones': observaciones,
                            'estado': 'activo'
                        }

                        if db_client.insert_data('asignaciones_epp', asignacion_data):
                            # Restar exactamente 1 del stock de ese ítem
                            nuevo_stock = int(epp_inventario_item['stock_actual']) - 1
                            db_client.update_data(
                                'inventario_epp',
                                {'stock_actual': nuevo_stock},
                                epp_inventario_item['id']
                            )
                            st.success(
                                f"✅ EPP '{epp_inventario_item['nombre']}' asignado y "
                                f"stock actualizado a {nuevo_stock}."
                            )
                            st.rerun()
                        else:
                            st.error("❌ Error al registrar la asignación.")
                    else:
                        st.error("❌ Stock insuficiente para realizar la asignación")

    # ============================
    # ASIGNACIONES ACTIVAS
    # ============================

    st.subheader("Asignaciones Activas")

    if asignaciones:
        df_asignaciones = []
        for asignacion in asignaciones:
            usuario = usuario_map.get(asignacion['usuario_id'])
            tipo_epp = tipo_epp_map.get(asignacion['tipo_epp_id'])

            if not usuario or not tipo_epp:
                continue  # Saltar asignaciones con datos inconsistentes

            nombre_completo = f"{usuario['nombres']} {usuario['apellidos']}"
            nombre_epp = tipo_epp['nombre']

            fecha_vencimiento_str = asignacion['fecha_vencimiento']
            alerta = "Vigente"

            if fecha_vencimiento_str:
                try:
                    fecha_venc = datetime.fromisoformat(fecha_vencimiento_str).date()
                    dias_restantes = (fecha_venc - datetime.now().date()).days

                    if asignacion['estado'] == 'activo':
                        if dias_restantes < 0:
                            alerta = f"Vencido ({abs(dias_restantes)} días)"
                        elif dias_restantes <= 30:
                            alerta = f"Por vencer ({dias_restantes} días)"
                except ValueError:
                    fecha_vencimiento_str = "Error de Fecha"
                    alerta = "Error de Fecha"

            df_asignaciones.append({
                'ID Asignación': asignacion['id'],
                'Trabajador': nombre_completo,
                'EPP': nombre_epp,
                'Fecha Entrega': asignacion['fecha_entrega'][:10],
                'Vencimiento': fecha_vencimiento_str[:10] if fecha_vencimiento_str else 'N/A',
                'Estado Actual': asignacion['estado'].capitalize(),
                'Alerta': alerta
            })

        df_display = pd.DataFrame(df_asignaciones)

        edited_df = st.data_editor(
            df_display,
            column_config={
                "Estado Actual": st.column_config.SelectboxColumn(
                    "Estado Actual",
                    options=['Activo', 'Vencido', 'Danado', 'Perdido', 'Devuelto'],
                    required=True,
                ),
                "ID Asignación": None
            },
            hide_index=True,
            use_container_width=True,
            num_rows="dynamic"
        )

        if 'last_edited_df_epp' not in st.session_state:
            st.session_state.last_edited_df_epp = df_display.copy()

        try:
            original_df = st.session_state.last_edited_df_epp

            for index in edited_df.index:
                if index not in original_df.index:
                    continue

                original_estado = original_df.loc[index, 'Estado Actual']
                nuevo_estado = edited_df.loc[index, 'Estado Actual']

                if nuevo_estado != original_estado:
                    asignacion_id = original_df.loc[index, 'ID Asignación']

                    db_client.update_data(
                        'asignaciones_epp',
                        {'estado': nuevo_estado.lower()},
                        asignacion_id
                    )
                    st.success(f"Estado de la asignación {asignacion_id} actualizado a {nuevo_estado}.")
                    st.session_state.last_edited_df_epp = edited_df.copy()
                    st.rerun()

        except Exception as e:
            st.error(f"Error al actualizar la asignación: {e}")
            st.session_state.last_edited_df_epp = df_display.copy()
    else:
        st.info("No hay asignaciones de EPP activas para los trabajadores de su empresa.")


def show_alertas_vencimientos():
    """Sistema de alertas para EPP"""
    st.subheader("⚠️ Alertas y Vencimientos")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']

    # Obtener datos para alertas
    inventario = db_client.get_data('inventario_epp', {'empresa_id': empresa_id})
    tipos_epp = db_client.get_data('tipos_epp')
    tipo_epp_map = {t['id']: t for t in tipos_epp}
    
    # Alertas de stock bajo
    st.markdown("### 📦 Alertas de Stock")
    alertas_stock = [item for item in inventario if item['stock_actual'] <= item['stock_minimo']]
    
    if alertas_stock:
        for item in alertas_stock:
            tipo_epp = tipo_epp_map.get(item['tipo_epp_id'], {'nombre': 'N/A'})
            
            if item['stock_actual'] == 0:
                st.error(f"🔴 **{item['nombre']}** ({tipo_epp['nombre']}) - STOCK AGOTADO")
            else:
                st.warning(f"🟡 **{item['nombre']}** ({tipo_epp['nombre']}) - Stock bajo: {item['stock_actual']} unidades (Mínimo: {item['stock_minimo']})")
    else:
        st.success("✅ Todos los EPP tienen stock suficiente")
    
    # Alertas de vencimiento
    st.markdown("### 📅 Alertas de Vencimiento")
    
    asignaciones, usuario_map, _ = get_epp_data(db_client, empresa_id)
    hoy = datetime.now().date()
    
    alertas_vencimiento = []
    
    for asignacion in asignaciones:
        if asignacion['fecha_vencimiento'] and asignacion['estado'] == 'activo':
            try:
                fecha_venc = datetime.fromisoformat(asignacion['fecha_vencimiento']).date()
                dias_restantes = (fecha_venc - hoy).days
                
                if dias_restantes <= 30:  # Alertar 30 días antes o si ya venció
                    usuario = usuario_map.get(asignacion['usuario_id'])
                    tipo_epp = tipo_epp_map.get(asignacion['tipo_epp_id'])

                    if usuario and tipo_epp:
                        alertas_vencimiento.append({
                            'usuario': usuario,
                            'tipo_epp': tipo_epp,
                            'fecha_vencimiento': fecha_venc,
                            'dias_restantes': dias_restantes
                        })
            except ValueError:
                st.error(f"Error de formato de fecha en asignación {asignacion.get('id', 'N/A')} de {usuario_map.get(asignacion['usuario_id'], {}).get('nombres', 'un usuario')}")
                continue

    if alertas_vencimiento:
        # Ordenar por los más urgentes (menos días restantes)
        for alerta in sorted(alertas_vencimiento, key=lambda x: x['dias_restantes']):
            usuario = alerta['usuario']
            tipo_epp = alerta['tipo_epp']
            
            if alerta['dias_restantes'] < 0:
                st.error(
                    f"🔴 **{usuario['nombres']} {usuario['apellidos']}** - "
                    f"{tipo_epp['nombre']} VENCIDO hace {abs(alerta['dias_restantes'])} días"
                )
            else:
                st.warning(
                    f"🟡 **{usuario['nombres']} {usuario['apellidos']}** - "
                    f"{tipo_epp['nombre']} por vencer en {alerta['dias_restantes']} días"
                )
    else:
        st.success("✅ No hay EPP próximos a vencer")

def show_reportes_epp():
    """Reportes de gestión de EPP"""
    st.subheader("📈 Reportes de EPP")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    # 1. Obtener datos filtrados por la empresa
    asignaciones, usuario_map, usuarios = get_epp_data(db_client, empresa_id)
    inventario = db_client.get_data('inventario_epp', {'empresa_id': empresa_id})
    
    # 2. Métricas generales
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Tipos de EPP", len(inventario))
    with col2:
        st.metric("Total Asignaciones", len(asignaciones))
    with col3:
        activas = len([a for a in asignaciones if a['estado'] == 'activo'])
        st.metric("Asignaciones Activas", activas)
    with col4:
        # Contar asignaciones que no están activas (vencido, dañado, perdido, devuelto)
        inactivas = len([a for a in asignaciones if a['estado'] != 'activo'])
        st.metric("EPP Desactivados", inactivas)
    
    # 3. Distribución de EPP por área
    st.subheader("Distribución de EPP por Área")
    
    distribucion = {}
    for asignacion in asignaciones:
        if asignacion['estado'] == 'activo':
            usuario = usuario_map.get(asignacion['usuario_id'])
            
            if usuario:
                area_id = usuario.get('area_id')
                
                if area_id:
                    if area_id not in distribucion:
                        distribucion[area_id] = 0
                    distribucion[area_id] += 1
    
    if distribucion:
        # Obtener nombres de área
        areas_data = db_client.get_data('areas', {'empresa_id': empresa_id})
        area_names = {a['id']: a['nombre'] for a in areas_data}
        
        df_distribucion = pd.DataFrame([
            {'Área': area_names.get(area_id, f'ID {area_id}'), 'Asignaciones': count}
            for area_id, count in distribucion.items()
        ])
        
        if not df_distribucion.empty:
            df_distribucion = df_distribucion.sort_values(by='Asignaciones', ascending=False)
            st.bar_chart(df_distribucion.set_index('Área'))
        else:
             st.info("No hay asignaciones activas con áreas de trabajo definidas para generar el gráfico.")
    else:
        st.info("No hay asignaciones activas para generar el reporte de distribución por área.")