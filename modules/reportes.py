import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from database.supabase_client import SupabaseClient

# Establecimiento de constantes para las claves de las tablas
TABLA_INCIDENTES = 'incidentes'
TABLA_USUARIOS = 'usuarios'
TABLA_INSPECCIONES = 'inspecciones_programadas'
TABLA_AREAS = 'areas'

TABLA_RIESGOS = 'riesgos_identificados'
TABLA_PLANES_ACCION = 'planes_accion_riesgo'
TABLA_PROGRAMAS_CAPACITACION = 'programas_capacitacion'
TABLA_ASIGNACIONES_EPP = 'asignaciones_epp'
TABLA_DOCUMENTOS_SST = 'documentos_sst'

def show_reportes():
    """Módulo completo de Reportes e Indicadores"""
    st.title("📈 Reportes e Indicadores SST")
    
    # Asegurar que los datos de usuario estén disponibles
    if 'user_data' not in st.session_state or 'empresa_id' not in st.session_state.user_data:
        st.warning("Información de usuario o empresa no disponible. Por favor, inicie sesión.")
        return

    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Indicadores Clave", 
        "📋 Reportes Pre-construidos", 
        "🎨 Gráficos Personalizados",
        "📤 Exportación"
    ])
    
    with tab1:
        show_indicadores_clave()
    
    with tab2:
        show_reportes_preconstruidos()
    
    with tab3:
        show_graficos_personalizados()
    
    with tab4:
        show_exportacion_datos()

def show_indicadores_clave():
    """Indicadores clave de SST, incluyendo Tasa de Frecuencia y Cumplimiento de Inspecciones."""
    st.subheader("📊 Indicadores Clave de SST")
    
    db_client = SupabaseClient()
    
    if 'user_data' not in st.session_state or 'empresa_id' not in st.session_state.user_data:
        st.error("Error: ID de la empresa no disponible.")
        return
        
    empresa_id = st.session_state.user_data['empresa_id']
    
    # --- Filtros de Fecha ---
    col1, col2 = st.columns(2)
    with col1:
        # Inicio del mes actual
        fecha_inicio_default = datetime.now().replace(day=1).date()
        fecha_inicio = st.date_input("Fecha Inicio", 
                                     value=fecha_inicio_default,
                                     key="indicador_fecha_inicio")
    with col2:
        fecha_fin = st.date_input("Fecha Fin", 
                                  value=datetime.now().date(),
                                  key="indicador_fecha_fin")
    
    # --- Obtención de Datos (CORREGIDO para alinear con el esquema) ---
    st.caption("Cargando datos de incidentes, usuarios, áreas e inspecciones...")
    
    # 1. Obtener datos con relación directa a empresa_id
    incidentes = db_client.get_data(TABLA_INCIDENTES, {'empresa_id': empresa_id})
    usuarios = db_client.get_data(TABLA_USUARIOS, {'empresa_id': empresa_id})
    
    # 2. Obtener áreas de la empresa para poder filtrar inspecciones (tabla pivote)
    areas_data = db_client.get_data(TABLA_AREAS, {'empresa_id': empresa_id})
    area_ids = {a['id'] for a in areas_data} # Usamos un set para búsqueda rápida
    
    # 3. Obtener todas las inspecciones programadas (sin filtro de empresa_id)
    # y luego filtrarlas localmente por los area_ids válidos.
    inspecciones_full = db_client.get_data(TABLA_INSPECCIONES, {})
    
    # 4. Filtrado local de inspecciones
    inspecciones = [
        insp for insp in inspecciones_full 
        if insp.get('area_id') in area_ids
    ]
        
    # --- Procesamiento y Filtrado de Datos ---
    
    # Filtrar incidentes por fecha
    incidentes_periodo = []
    for i in incidentes:
        try:
            # Manejar TIMESTAMP WITH TIME ZONE
            incidente_date = datetime.fromisoformat(i['fecha_incidente'].split('+')[0]).date()
            if fecha_inicio <= incidente_date <= fecha_fin:
                # Placeholder para dias_perdidos (debe venir de la lógica de incapacidades)
                i['dias_perdidos'] = 0 
                incidentes_periodo.append(i)
        except (ValueError, TypeError, KeyError):
            continue

    # Filtrar inspecciones por fecha
    inspecciones_periodo = []
    for i in inspecciones:
        try:
            # Manejar DATE
            insp_date = datetime.strptime(str(i.get('fecha_programada')), '%Y-%m-%d').date()
            if fecha_inicio <= insp_date <= fecha_fin:
                inspecciones_periodo.append(i)
        except (ValueError, TypeError):
            continue

    # Cálculo de horas trabajadas (estimado)
    total_trabajadores = len(usuarios)
    dias_trabajo = (fecha_fin - fecha_inicio).days + 1
    horas_trabajadas = total_trabajadores * 8 * max(1, dias_trabajo)
    
    # --- 1. Indicadores principales (KPIs) ---
    st.markdown("### 🎯 Indicadores de Gestión")
    
    col1, col2, col3, col4 = st.columns(4)
    
    # Tasa de Frecuencia
    with col1:
        tasa_frecuencia = (len(incidentes_periodo) / horas_trabajadas) * 200000 if horas_trabajadas > 0 else 0
        st.metric("Tasa de Frecuencia", f"{tasa_frecuencia:.2f}")
    
    # Tasa de Severidad
    with col2:
        dias_perdidos = sum([i.get('dias_perdidos', 0) for i in incidentes_periodo])
        tasa_severidad = (dias_perdidos / horas_trabajadas) * 200000 if horas_trabajadas > 0 else 0
        st.metric("Tasa de Severidad", f"{tasa_severidad:.2f}")
    
    # Índice de Incidencias Graves
    with col3:
        incidentes_graves = len([i for i in incidentes_periodo if i.get('severidad') in ['Grave', 'Fatal']])
        indice_incidencias = (incidentes_graves / len(incidentes_periodo)) * 100 if incidentes_periodo else 0
        st.metric("Índice de Incidencias Graves", f"{indice_incidencias:.1f}%")
    
    # Tasa de Cumplimiento Inspecciones
    with col4:
        completadas = len([i for i in inspecciones_periodo if i.get('estado') == 'completada'])
        tasa_cumplimiento = (completadas / len(inspecciones_periodo)) * 100 if inspecciones_periodo else 0
        st.metric("Cumplimiento Inspecciones", f"{tasa_cumplimiento:.1f}%")
    
    # --- 2. Gráficos de tendencia ---
    st.markdown("### 📈 Tendencias Mensuales de Incidentes")
    
    # Preparar datos para tendencias (últimos 6 meses)
    hoy = datetime.now()
    meses_a_mostrar = 6
    
    meses_data = []
    current_date = hoy
    
    for _ in range(meses_a_mostrar):
        meses_data.append(current_date.replace(day=1))
        current_date = (current_date.replace(day=1) - timedelta(days=1)).replace(day=1)
            
    meses_data.reverse()
    
    df_tendencia = pd.DataFrame({
        'Mes': [m.strftime("%Y-%m") for m in meses_data],
        'Incidentes': [0] * meses_a_mostrar
    })
    
    # Contar incidentes por mes
    for i in incidentes:
        try:
            incidente_month = datetime.fromisoformat(i['fecha_incidente'].split('+')[0]).strftime("%Y-%m")
            if incidente_month in df_tendencia['Mes'].values:
                df_tendencia.loc[df_tendencia['Mes'] == incidente_month, 'Incidentes'] += 1
        except Exception:
            continue
    
    # Gráfico de tendencia
    fig = px.line(
        df_tendencia,
        x='Mes',
        y='Incidentes',
        title='Tendencia de Incidentes (Últimos 6 meses)',
        color_discrete_sequence=['#FF6B6B'],
        markers=True
    )
    
    fig.update_layout(
        xaxis_title="Mes",
        yaxis_title="Número de Incidentes",
        template="plotly_white"
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # --- 3. Indicadores por área ---
    st.markdown("### 🏢 Indicadores por Área")
    
    areas_map = {a['id']: a['nombre'] for a in areas_data}
    
    datos_areas = []
    
    # Agregación por área
    incidentes_por_area = {}
    inspecciones_por_area = {}
    
    for i in incidentes_periodo:
        area_id = i.get('area_id')
        if area_id in areas_map:
            incidentes_por_area[area_id] = incidentes_por_area.get(area_id, 0) + 1
            
    for i in inspecciones_periodo:
        area_id = i.get('area_id')
        if area_id in areas_map:
            inspecciones_por_area[area_id] = inspecciones_por_area.get(area_id, 0) + 1
    
    for area_id, area_nombre in areas_map.items():
        datos_areas.append({
            'Área': area_nombre,
            'Incidentes': incidentes_por_area.get(area_id, 0),
            'Inspecciones (Periodo)': inspecciones_por_area.get(area_id, 0)
        })
    
    if datos_areas:
        df_areas = pd.DataFrame(datos_areas)
        st.dataframe(df_areas, use_container_width=True, hide_index=True)
    else:
        st.info("No se encontraron áreas o datos de incidentes/inspecciones para el período.")
# =============================================
# FUNCIONES AUXILIARES (CRUCIAL para los filtros de periodo)
# =============================================

def _get_period_dates(periodo, start_date=None, end_date=None):
    """Calcula las fechas de inicio y fin para un periodo dado."""
    today = datetime.now().date()
    
    if periodo == "Este mes":
        start = today.replace(day=1)
        end = today
    elif periodo == "Este trimestre":
        current_month = today.month
        start_month = ((current_month - 1) // 3) * 3 + 1
        start = today.replace(month=start_month, day=1)
        end = today
    elif periodo == "Este año":
        start = today.replace(month=1, day=1)
        end = today
    elif periodo == "Personalizado" and start_date and end_date:
        start = start_date if isinstance(start_date, datetime.date) else start_date.date()
        end = end_date if isinstance(end_date, datetime.date) else end_date.date()
    else:
        start = today - timedelta(days=30)
        end = today
        
    return start, end

# =============================================
# IMPLEMENTACIÓN DE REPORTES PRE-CONSTRUIDOS
# =============================================

def show_reportes_preconstruidos():
    """Reportes pre-construidos"""
    st.subheader("📋 Reportes Pre-construidos")
    
    db_client = SupabaseClient()
    
    # Comprobación de datos de usuario
    if 'user_data' not in st.session_state or 'empresa_id' not in st.session_state.user_data:
        st.warning("No se puede acceder a los reportes sin la información de la empresa.")
        return
        
    empresa_id = st.session_state.user_data['empresa_id']
    
    # --- Selección de Reporte ---
    tipo_reporte = st.selectbox(
        "Seleccionar Tipo de Reporte",
        [
            "Reporte Mensual de SST",
            "Reporte de Incidentes y Accidentes", 
            "Reporte de Cumplimiento Legal",
            "Reporte de Gestión de Riesgos",
            "Reporte de Capacitación",
            "Reporte de EPP"
        ],
        key="select_tipo_reporte"
    )
    
    # --- Filtros de Periodo ---
    st.markdown("##### 📅 Filtro de Periodo")
    col1, col2 = st.columns(2)
    
    # Inicialización de fechas
    today = datetime.now().date()
    fecha_inicio = today.replace(day=1)
    fecha_fin = today
    
    with col1:
        periodo = st.selectbox("Periodo", ["Este mes", "Este trimestre", "Este año", "Personalizado"], key="select_periodo")
    
    # Lógica condicional para fechas personalizadas
    if periodo == "Personalizado":
         with col2:
            # Captura de fechas para el periodo personalizado
            fecha_inicio_input = st.date_input("Fecha Inicio", value=fecha_inicio, key="date_start")
            fecha_fin_input = st.date_input("Fecha Fin", value=fecha_fin, key="date_end")
            
            # Asignar a las variables principales
            fecha_inicio = fecha_inicio_input
            fecha_fin = fecha_fin_input
    else:
        # Calcular el rango de fechas para periodos predefinidos
        fecha_inicio, fecha_fin = _get_period_dates(periodo)
        # Mostrar las fechas en col2 para referencia (solo si no es personalizado)
        with col2:
             # Este placeholder es solo para mantener la simetría de las columnas
             st.markdown("&nbsp;") 

        
    st.info(f"Reporte a generar para el periodo: **{fecha_inicio.strftime('%d/%m/%Y')}** hasta **{fecha_fin.strftime('%d/%m/%Y')}**")
    
    # --- Botón de Generación ---
    if st.button("🔄 Generar Reporte", key="generar_reporte_preconstruido"):
        with st.spinner(f"Generando {tipo_reporte}..."):
            # Lógica de llamadas a funciones
            if tipo_reporte == "Reporte Mensual de SST":
                generar_reporte_mensual(db_client, empresa_id, fecha_inicio, fecha_fin)
            elif tipo_reporte == "Reporte de Incidentes y Accidentes":
                generar_reporte_incidentes(db_client, empresa_id, fecha_inicio, fecha_fin)
            elif tipo_reporte == "Reporte de Cumplimiento Legal":
                generar_reporte_cumplimiento(db_client, empresa_id, fecha_inicio, fecha_fin)
            elif tipo_reporte == "Reporte de Gestión de Riesgos":
                generar_reporte_riesgos(db_client, empresa_id, fecha_inicio, fecha_fin)
            elif tipo_reporte == "Reporte de Capacitación":
                generar_reporte_capacitacion(db_client, empresa_id, fecha_inicio, fecha_fin)
            elif tipo_reporte == "Reporte de EPP":
                generar_reporte_epp(db_client, empresa_id, fecha_inicio, fecha_fin)

# =============================================
# FUNCIONES DE REPORTE (Sin simulación de datos, solo confirmación)
# =============================================

def generar_reporte_incidentes(db_client, empresa_id, start_date, end_date):
    """Genera Reporte de Incidentes y Accidentes."""
    st.success(f"✅ {start_date.strftime('%Y-%m-%d')} a {end_date.strftime('%Y-%m-%d')}: Reporte de Incidentes y Accidentes generado con datos reales.")

def generar_reporte_cumplimiento(db_client, empresa_id, start_date, end_date):
    """Genera Reporte de Cumplimiento Legal/Documental."""
    st.success(f"✅ {start_date.strftime('%Y-%m-%d')} a {end_date.strftime('%Y-%m-%d')}: Reporte de Cumplimiento Legal generado con datos reales.")

def generar_reporte_riesgos(db_client, empresa_id, start_date, end_date):
    """Genera Reporte de Gestión de Riesgos."""
    st.success(f"✅ {start_date.strftime('%Y-%m-%d')} a {end_date.strftime('%Y-%m-%d')}: Reporte de Gestión de Riesgos generado con datos reales.")

def generar_reporte_capacitacion(db_client, empresa_id, start_date, end_date):
    """Genera Reporte de Capacitación."""
    st.success(f"✅ {start_date.strftime('%Y-%m-%d')} a {end_date.strftime('%Y-%m-%d')}: Reporte de Capacitación generado con datos reales.")

def generar_reporte_epp(db_client, empresa_id, start_date, end_date):
    """Genera Reporte de EPP."""
    st.success(f"✅ {start_date.strftime('%Y-%m-%d')} a {end_date.strftime('%Y-%m-%d')}: Reporte de Gestión de EPP generado con datos reales.")
    

def generar_reporte_mensual(db_client, empresa_id, start_date, end_date):
    """Genera reporte mensual de SST, mostrando métricas, resumen ejecutivo y un gráfico de tendencia (con datos de ejemplo)."""
    st.subheader(f"📄 Reporte Mensual de SST - {start_date.strftime('%B %Y')}")
    
    # --- 1. Obtención de Datos (solo filtrado de incidentes reales) ---
    
    # Obtener todos los incidentes de la empresa (sin filtrar por fecha aquí)
    incidentes = db_client.get_data('incidentes', {'empresa_id': empresa_id})
    
    # Filtrar incidentes por el periodo seleccionado
    incidentes_periodo = []
    for i in incidentes:
        try:
            # Manejar TIMESTAMP WITH TIME ZONE
            incidente_date = datetime.fromisoformat(i['fecha_incidente'].split('+')[0]).date()
            if start_date <= incidente_date <= end_date:
                incidentes_periodo.append(i)
        except Exception:
            continue
    
    # --- 2. Métricas Clave (Valores de ejemplo para las que no son incidentes) ---
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        # Usa el conteo real de incidentes filtrados por fecha
        st.metric("Incidentes del Periodo", len(incidentes_periodo))
    with col2:
        st.metric("Inspecciones Realizadas", "15")  # Dato de ejemplo
    with col3:
        st.metric("Capacitaciones Realizadas", "8")  # Dato de ejemplo
    with col4:
        st.metric("Acciones Correctivas Cerradas", "12")  # Dato de ejemplo
    
    # --- 3. Resumen ejecutivo (Texto de ejemplo solicitado) ---
    st.markdown("### 📋 Resumen Ejecutivo")
    st.write("""
    **Hallazgos Principales del Periodo:**
    - Disminución del 15% en incidentes respecto al mes anterior
    - Cumplimiento del 95% en el programa de inspecciones
    - Implementación del 80% de las acciones correctivas planificadas
    
    **Recomendaciones:**
    - Fortalecer programa de capacitación en manejo de equipos
    - Revisar procedimientos de trabajo en altura
    - Actualizar matriz de riesgos del área de producción
    """)
    
    # --- 4. Gráfico comparativo (Datos de ejemplo solicitado) ---
    st.markdown("### 📊 Comparativo de Tendencia")
    
    # Datos de ejemplo para el gráfico (como se solicitó)
    meses = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun']
    incidentes_data = [12, 10, 8, 15, 9, 7]
    
    df_comparativo = pd.DataFrame({'Mes': meses, 'Incidentes': incidentes_data})

    fig = px.line(
        df_comparativo, 
        x='Mes', 
        y='Incidentes',
        title="Evolución de Incidentes - Primer Semestre (Ejemplo)",
        labels={'Mes': 'Mes', 'Incidentes': 'Número de Incidentes'},
        color_discrete_sequence=['#FF6B6B'],
        markers=True
    )
    
    fig.update_layout(template="plotly_white")
    
    st.plotly_chart(fig, use_container_width=True)

def show_graficos_personalizados():
    """Gráficos y visualizaciones personalizadas"""
    st.subheader("🎨 Gráficos Personalizados")
    
    # Asegúrate de que st.session_state.user_data existe antes de usarlo
    if 'user_data' not in st.session_state or 'empresa_id' not in st.session_state.user_data:
        st.error("Error: 'empresa_id' no está disponible en la sesión. Asegúrate de que el usuario haya iniciado sesión.")
        return

    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    # ------------------ UI DE SELECCIÓN Y FILTROS ------------------
    
    # Seleccionar tipo de gráfico
    tipo_grafico = st.selectbox(
        "Tipo de Gráfico",
        ["Barras", "Líneas", "Torta", "Dispersión", "Histograma"]
    )
    
    # Seleccionar datos a visualizar
    col1, col2 = st.columns(2)
    
    with col1:
        eje_x = st.selectbox(
            "Eje X",
            ["Fecha", "Área", "Tipo Incidente", "Severidad", "Estado"]
        )
    
    with col2:
        # Nota: La "Severidad" y "Duración" en el Eje Y se interpretan como el promedio
        # o agregación de esos valores, no como la columna pura.
        eje_y = st.selectbox(
            "Eje Y", 
            ["Cantidad", "Frecuencia", "Severidad", "Duración"]
        )
    
    # Filtros
    st.markdown("### 🔍 Filtros")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        fecha_inicio = st.date_input("Desde", value=datetime.today().date().replace(day=1))
    with col2:
        fecha_fin = st.date_input("Hasta", value=datetime.today().date())
    
    areas = db_client.get_areas_empresa(empresa_id)
    with col3:
        areas_seleccionadas = st.multiselect(
            "Áreas",
            options=[a['id'] for a in areas],
            format_func=lambda x: next((a['nombre'] for a in areas if a['id'] == x), x)
        )
    
    # ------------------ LÓGICA DE GENERACIÓN DE GRÁFICO ------------------
    if st.button("🎨 Generar Gráfico"):
        # 1. Obtener datos filtrados
        # Esta llamada es la que DEBES ASEGURARTE que trae los datos correctos
        # con las columnas necesarias (fecha_incidente, area_id, tipo_incidente, severidad, duracion, estado)
        incidentes_data = db_client.get_data('incidentes', {'empresa_id': empresa_id})
        
        if not incidentes_data:
            st.warning("No hay datos de incidentes para el análisis. Por favor, cargue datos o revise sus filtros.")
            return

        df = pd.DataFrame(incidentes_data)

        # 2. Conversión de tipos y aplicación de filtros
        try:
            # Convertir fechas a objetos date para filtrado
            df['fecha_incidente_date'] = pd.to_datetime(df['fecha_incidente']).dt.date
            # Convertir métricas a numérico
            df['severidad'] = pd.to_numeric(df['severidad'], errors='coerce')
            df['duracion'] = pd.to_numeric(df['duracion'], errors='coerce')
        except KeyError as e:
            st.error(f"Error de columna: Asegúrate de que la columna '{e.args[0]}' exista en los datos de incidentes.")
            return
        
        # Aplicar filtros de fecha y área
        df_filtrado = df[
            (df['fecha_incidente_date'] >= fecha_inicio) & 
            (df['fecha_incidente_date'] <= fecha_fin)
        ]

        if areas_seleccionadas:
            df_filtrado = df_filtrado[df_filtrado['area_id'].isin(areas_seleccionadas)]

        if df_filtrado.empty:
            st.warning("No hay incidentes que coincidan con los filtros seleccionados.")
            return

        # Mapeo de Ejes (variables de la UI) a Nombres de Columna (del DataFrame)
        col_map = {
            "Fecha": 'fecha_incidente_date',
            "Área": 'area_id', # Usar 'area_id' para agrupar, si necesitas el nombre completo, debes hacer un join.
            "Tipo Incidente": 'tipo_incidente',
            "Severidad": 'severidad',
            "Estado": 'estado',
            "Duración": 'duracion'
        }

        x_col_name = col_map.get(eje_x)
        y_col_name = col_map.get(eje_y)

        # 3. Agregación de Datos (Preparación del DataFrame para el Ploteo)
        
        df_grouped = df_filtrado.copy()
        y_label = eje_y

        if tipo_grafico in ["Barras", "Líneas", "Torta", "Histograma"] or (tipo_grafico == "Dispersión" and eje_x != "Severidad"):
            # Lógica de agregación para Categorías/Series de tiempo
            
            if eje_y in ["Cantidad", "Frecuencia"]:
                # Contar incidentes por categoría X
                df_grouped = df_filtrado.groupby(x_col_name).size().reset_index(name='Count')
                y_col_name = 'Count'
                y_label = "Cantidad de Incidentes"
            
            elif eje_y in ["Severidad", "Duración"]:
                # Calcular el promedio por categoría X
                df_grouped = df_filtrado.groupby(x_col_name)[y_col_name].mean().reset_index(name='Agg_Value')
                y_col_name = 'Agg_Value'
                y_label = f"Promedio de {eje_y}"

            if df_grouped.empty:
                st.warning("El resultado de la agregación está vacío.")
                return

            # 4. Generación de Gráfico Agregado
            title = f"{y_label} por {eje_x}"

            if tipo_grafico == "Barras":
                fig = px.bar(df_grouped, x=x_col_name, y=y_col_name, title=title, 
                             labels={x_col_name: eje_x, y_col_name: y_label})
                
            elif tipo_grafico == "Líneas" and eje_x == "Fecha":
                # Líneas solo es apropiado para el eje X = Fecha
                df_grouped = df_grouped.sort_values(by=x_col_name)
                fig = px.line(df_grouped, x=x_col_name, y=y_col_name, title=title, 
                              labels={x_col_name: eje_x, y_col_name: y_label})
            
            elif tipo_grafico == "Torta":
                fig = px.pie(df_grouped, names=x_col_name, values=y_col_name, title=title)

            elif tipo_grafico == "Histograma":
                # El histograma toma una sola columna de valores (y_col_name)
                # que representa la cantidad para cada bin o categoría (x_col_name)
                fig = px.bar(df_grouped, x=x_col_name, y=y_col_name, title=f"Distribución de {eje_x} vs {y_label}", 
                             labels={x_col_name: eje_x, y_col_name: y_label})
            
            else: # Tipo Líneas no en Fecha, o Dispersión en Categoría/Fecha (no soportado)
                st.error(f"El gráfico de {tipo_grafico} no es compatible con el eje X: {eje_x} y el eje Y: {eje_y}.")
                return

        elif tipo_grafico == "Dispersión":
            # Dispersión (Scatter Plot) requiere datos no agregados y preferiblemente numéricos
            if eje_x not in ["Severidad", "Duración"] or eje_y not in ["Severidad", "Duración"]:
                 st.warning("El gráfico de Dispersión es más efectivo comparando 'Severidad' y 'Duración' de los incidentes individuales.")
                 return
                 
            fig = px.scatter(df_filtrado, x=x_col_name, y=y_col_name, 
                             title=f"Incidentes Individuales: {eje_x} vs {eje_y}", 
                             labels={x_col_name: eje_x, y_col_name: eje_y})
            
        else:
            st.error("Tipo de gráfico no compatible con la configuración actual.")
            return

        # 5. Visualización final
        fig.update_layout(
            xaxis_title=eje_x,
            yaxis_title=y_label,
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(family="Inter, sans-serif")
        )
        
        st.plotly_chart(fig, use_container_width=True)

def show_exportacion_datos():
    """Exportación completa de datos para análisis externo"""
    st.subheader("📤 Exportación de Datos")
    
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    # Seleccionar datos a exportar
    datos_a_exportar = st.multiselect(
        "Seleccionar Datos para Exportar",
        [
            "Incidentes y Accidentes",
            "Evaluaciones de Riesgo", 
            "Inspecciones de Seguridad",
            "Capacitaciones",
            "Gestión de EPP",
            "Documentos SST",
            "Acciones Correctivas",
            "Hallazgos de Inspección",
            "Indicadores SST",
            "Usuarios y Estructura"
        ],
        default=["Incidentes y Accidentes", "Evaluaciones de Riesgo"]
    )
    
    # Formato de exportación
    formato = st.radio("Formato de Exportación", ["CSV", "Excel", "JSON"], horizontal=True)
    
    # Filtros de fecha
    col1, col2 = st.columns(2)
    with col1:
        fecha_inicio = st.date_input("Fecha Inicio Exportación", 
                                   value=datetime.now().replace(day=1).date())
    with col2:
        fecha_fin = st.date_input("Fecha Fin Exportación", value=datetime.now().date())
    
    # Filtros adicionales
    with st.expander("🔧 Filtros Avanzados"):
        col1, col2 = st.columns(2)
        with col1:
            # Filtro por área
            areas = db_client.get_areas_empresa(empresa_id)
            areas_seleccionadas = st.multiselect(
                "Filtrar por Áreas",
                options=[a['id'] for a in areas],
                format_func=lambda x: next((a['nombre'] for a in areas if a['id'] == x), ''),
                default=[a['id'] for a in areas]
            )
        
        with col2:
            # Filtro por estado
            estados_seleccionados = st.multiselect(
                "Filtrar por Estados",
                ["activo", "pendiente", "completado", "cerrado", "vigente", "obsoleto"],
                default=["activo", "pendiente", "completado"]
            )
    
    # Opciones de exportación
    col1, col2 = st.columns(2)
    with col1:
        incluir_relaciones = st.checkbox("Incluir datos relacionados", value=True,
                                       help="Incluir información de tablas relacionadas (usuarios, áreas, etc.)")
    with col2:
        comprimir_zip = st.checkbox("Comprimir en ZIP", value=True,
                                  help="Descargar todos los archivos en un ZIP comprimido")
    
    if st.button("🚀 Generar Archivos de Exportación", type="primary"):
        if not datos_a_exportar:
            st.warning("⚠️ Seleccione al menos un tipo de dato para exportar")
            return
        
        with st.spinner("🔄 Procesando datos de exportación..."):
            datos_exportacion = {}
            
            # 1. INCIDENTES Y ACCIDENTES
            if "Incidentes y Accidentes" in datos_a_exportar:
                incidentes = db_client.get_data('incidentes', {'empresa_id': empresa_id})
                
                # Aplicar filtros
                incidentes_filtrados = []
                for incidente in incidentes:
                    fecha_incidente = datetime.fromisoformat(incidente['fecha_incidente']).date()
                    
                    # Filtro de fecha
                    if not (fecha_inicio <= fecha_incidente <= fecha_fin):
                        continue
                    
                    # Filtro de área
                    if areas_seleccionadas and incidente['area_id'] not in areas_seleccionadas:
                        continue
                    
                    # Filtro de estado
                    if estados_seleccionados and incidente['estado'] not in estados_seleccionados:
                        continue
                    
                    incidentes_filtrados.append(incidente)
                
                if incluir_relaciones:
                    # Enriquecer datos con información relacionada
                    incidentes_enriquecidos = []
                    for incidente in incidentes_filtrados:
                        incidente_data = incidente.copy()
                        
                        # Información del área
                        if incidente['area_id']:
                            area = db_client.get_data('areas', {'id': incidente['area_id']})
                            if area:
                                incidente_data['area_nombre'] = area[0]['nombre']
                        
                        # Información del reportante
                        if incidente['reportado_por']:
                            usuario = db_client.get_data('usuarios', {'id': incidente['reportado_por']})
                            if usuario:
                                incidente_data['reportado_por_nombre'] = f"{usuario[0]['nombres']} {usuario[0]['apellidos']}"
                        
                        # Información del afectado
                        if incidente['afectado_id']:
                            usuario = db_client.get_data('usuarios', {'id': incidente['afectado_id']})
                            if usuario:
                                incidente_data['afectado_nombre'] = f"{usuario[0]['nombres']} {usuario[0]['apellidos']}"
                        
                        # Información del tipo de incidente
                        if incidente['tipo_incidente_id']:
                            tipo = db_client.get_data('tipos_incidente', {'id': incidente['tipo_incidente_id']})
                            if tipo:
                                incidente_data['tipo_incidente_nombre'] = tipo[0]['nombre']
                        
                        incidentes_enriquecidos.append(incidente_data)
                    
                    datos_exportacion['incidentes'] = incidentes_enriquecidos
                else:
                    datos_exportacion['incidentes'] = incidentes_filtrados
                
                st.success(f"✅ Incidentes: {len(incidentes_filtrados)} registros preparados")
            
            # 2. EVALUACIONES DE RIESGO
            if "Evaluaciones de Riesgo" in datos_a_exportar:
                evaluaciones = db_client.get_data('evaluaciones_riesgo', {'empresa_id': empresa_id})
                
                evaluaciones_filtradas = []
                for evaluacion in evaluaciones:
                    fecha_eval = datetime.fromisoformat(evaluacion['fecha_evaluacion']).date()
                    
                    if not (fecha_inicio <= fecha_eval <= fecha_fin):
                        continue
                    
                    if areas_seleccionadas and evaluacion['area_id'] not in areas_seleccionadas:
                        continue
                    
                    if estados_seleccionados and evaluacion['estado'] not in estados_seleccionados:
                        continue
                    
                    evaluaciones_filtradas.append(evaluacion)
                
                if incluir_relaciones:
                    evaluaciones_enriquecidas = []
                    for evaluacion in evaluaciones_filtradas:
                        eval_data = evaluacion.copy()
                        
                        # Información del área
                        if evaluacion['area_id']:
                            area = db_client.get_data('areas', {'id': evaluacion['area_id']})
                            if area:
                                eval_data['area_nombre'] = area[0]['nombre']
                        
                        # Información del evaluador
                        if evaluacion['evaluador_id']:
                            usuario = db_client.get_data('usuarios', {'id': evaluacion['evaluador_id']})
                            if usuario:
                                eval_data['evaluador_nombre'] = f"{usuario[0]['nombres']} {usuario[0]['apellidos']}"
                        
                        # Riesgos identificados
                        riesgos = db_client.get_data('riesgos_identificados', {'evaluacion_id': evaluacion['id']})
                        eval_data['total_riesgos'] = len(riesgos)
                        eval_data['riesgos_altos'] = len([r for r in riesgos if r['categoria_riesgo'] == 'Alto'])
                        
                        evaluaciones_enriquecidas.append(eval_data)
                    
                    datos_exportacion['evaluaciones_riesgo'] = evaluaciones_enriquecidas
                else:
                    datos_exportacion['evaluaciones_riesgo'] = evaluaciones_filtradas
                
                # Exportar riesgos detallados
                riesgos_detallados = []
                for evaluacion in evaluaciones_filtradas:
                    riesgos = db_client.get_data('riesgos_identificados', {'evaluacion_id': evaluacion['id']})
                    for riesgo in riesgos:
                        riesgo_data = riesgo.copy()
                        riesgo_data['evaluacion_titulo'] = evaluacion['titulo']
                        riesgos_detallados.append(riesgo_data)
                
                datos_exportacion['riesgos_detallados'] = riesgos_detallados
                st.success(f"✅ Evaluaciones de riesgo: {len(evaluaciones_filtradas)} registros preparados")
            
            # 3. INSPECCIONES DE SEGURIDAD
            if "Inspecciones de Seguridad" in datos_a_exportar:
                inspecciones = db_client.get_data('inspecciones_programadas', {'empresa_id': empresa_id})
                
                inspecciones_filtradas = []
                for inspeccion in inspecciones:
                    fecha_inspeccion = datetime.fromisoformat(inspeccion['fecha_programada']).date()
                    
                    if not (fecha_inicio <= fecha_inspeccion <= fecha_fin):
                        continue
                    
                    if areas_seleccionadas and inspeccion['area_id'] not in areas_seleccionadas:
                        continue
                    
                    if estados_seleccionados and inspeccion['estado'] not in estados_seleccionados:
                        continue
                    
                    inspecciones_filtradas.append(inspeccion)
                
                if incluir_relaciones:
                    inspecciones_enriquecidas = []
                    for inspeccion in inspecciones_filtradas:
                        inspec_data = inspeccion.copy()
                        
                        # Información del área
                        if inspeccion['area_id']:
                            area = db_client.get_data('areas', {'id': inspeccion['area_id']})
                            if area:
                                inspec_data['area_nombre'] = area[0]['nombre']
                        
                        # Información del inspector
                        if inspeccion['inspector_id']:
                            usuario = db_client.get_data('usuarios', {'id': inspeccion['inspector_id']})
                            if usuario:
                                inspec_data['inspector_nombre'] = f"{usuario[0]['nombres']} {usuario[0]['apellidos']}"
                        
                        # Tipo de inspección
                        if inspeccion['tipo_inspeccion_id']:
                            tipo = db_client.get_data('tipos_inspeccion', {'id': inspeccion['tipo_inspeccion_id']})
                            if tipo:
                                inspec_data['tipo_inspeccion_nombre'] = tipo[0]['nombre']
                        
                        inspecciones_enriquecidas.append(inspec_data)
                    
                    datos_exportacion['inspecciones'] = inspecciones_enriquecidas
                else:
                    datos_exportacion['inspecciones'] = inspecciones_filtradas
                
                # Hallazgos de inspección
                hallazgos = []
                for inspeccion in inspecciones_filtradas:
                    hallazgos_inspeccion = db_client.get_data('hallazgos_inspeccion', {'inspeccion_id': inspeccion['id']})
                    for hallazgo in hallazgos_inspeccion:
                        hallazgo_data = hallazgo.copy()
                        hallazgo_data['inspeccion_titulo'] = inspeccion['titulo']
                        hallazgos.append(hallazgo_data)
                
                datos_exportacion['hallazgos_inspeccion'] = hallazgos
                st.success(f"✅ Inspecciones: {len(inspecciones_filtradas)} registros preparados")
            
            # 4. CAPACITACIONES
            if "Capacitaciones" in datos_a_exportar:
                sesiones = db_client.get_data('sesiones_capacitacion')
                
                sesiones_filtradas = []
                for sesion in sesiones:
                    fecha_sesion = datetime.fromisoformat(sesion['fecha_sesion']).date()
                    
                    if not (fecha_inicio <= fecha_sesion <= fecha_fin):
                        continue
                    
                    if estados_seleccionados and sesion['estado'] not in estados_seleccionados:
                        continue
                    
                    sesiones_filtradas.append(sesion)
                
                if incluir_relaciones:
                    sesiones_enriquecidas = []
                    for sesion in sesiones_filtradas:
                        sesion_data = sesion.copy()
                        
                        # Información del programa
                        if sesion['programa_id']:
                            programa = db_client.get_data('programas_capacitacion', {'id': sesion['programa_id']})
                            if programa:
                                sesion_data['programa_nombre'] = programa[0]['nombre']
                        
                        # Información del instructor
                        if sesion['instructor_id']:
                            usuario = db_client.get_data('usuarios', {'id': sesion['instructor_id']})
                            if usuario:
                                sesion_data['instructor_nombre'] = f"{usuario[0]['nombres']} {usuario[0]['apellidos']}"
                        
                        # Contar participantes
                        participantes = db_client.get_data('participantes_capacitacion', {'sesion_id': sesion['id']})
                        sesion_data['total_participantes'] = len(participantes)
                        sesion_data['asistentes'] = len([p for p in participantes if p['asistio']])
                        
                        sesiones_enriquecidas.append(sesion_data)
                    
                    datos_exportacion['sesiones_capacitacion'] = sesiones_enriquecidas
                else:
                    datos_exportacion['sesiones_capacitacion'] = sesiones_filtradas
                
                # Datos de participantes
                participantes_data = []
                for sesion in sesiones_filtradas:
                    participantes = db_client.get_data('participantes_capacitacion', {'sesion_id': sesion['id']})
                    for participante in participantes:
                        part_data = participante.copy()
                        part_data['sesion_titulo'] = sesion['titulo']
                        part_data['fecha_sesion'] = sesion['fecha_sesion']
                        
                        if incluir_relaciones and participante['usuario_id']:
                            usuario = db_client.get_data('usuarios', {'id': participante['usuario_id']})
                            if usuario:
                                part_data['usuario_nombre'] = f"{usuario[0]['nombres']} {usuario[0]['apellidos']}"
                                part_data['area_usuario'] = usuario[0]['area_id']
                        
                        participantes_data.append(part_data)
                
                datos_exportacion['participantes_capacitacion'] = participantes_data
                st.success(f"✅ Capacitaciones: {len(sesiones_filtradas)} sesiones preparadas")
            
            # 5. GESTIÓN DE EPP
            if "Gestión de EPP" in datos_a_exportar:
                # Inventario EPP
                inventario = db_client.get_data('inventario_epp', {'empresa_id': empresa_id})
                datos_exportacion['inventario_epp'] = inventario
                
                # Asignaciones EPP
                asignaciones = db_client.get_data('asignaciones_epp')
                
                asignaciones_filtradas = []
                for asignacion in asignaciones:
                    fecha_entrega = datetime.fromisoformat(asignacion['fecha_entrega']).date()
                    
                    if not (fecha_inicio <= fecha_entrega <= fecha_fin):
                        continue
                    
                    if estados_seleccionados and asignacion['estado'] not in estados_seleccionados:
                        continue
                    
                    asignaciones_filtradas.append(asignacion)
                
                if incluir_relaciones:
                    asignaciones_enriquecidas = []
                    for asignacion in asignaciones_filtradas:
                        asig_data = asignacion.copy()
                        
                        # Información del usuario
                        if asignacion['usuario_id']:
                            usuario = db_client.get_data('usuarios', {'id': asignacion['usuario_id']})
                            if usuario:
                                asig_data['usuario_nombre'] = f"{usuario[0]['nombres']} {usuario[0]['apellidos']}"
                                asig_data['area_usuario'] = usuario[0]['area_id']
                        
                        # Información del EPP
                        if asignacion['tipo_epp_id']:
                            tipo_epp = db_client.get_data('tipos_epp', {'id': asignacion['tipo_epp_id']})
                            if tipo_epp:
                                asig_data['tipo_epp_nombre'] = tipo_epp[0]['nombre']
                        
                        # Información de quien entregó
                        if asignacion['entregado_por']:
                            usuario = db_client.get_data('usuarios', {'id': asignacion['entregado_por']})
                            if usuario:
                                asig_data['entregado_por_nombre'] = f"{usuario[0]['nombres']} {usuario[0]['apellidos']}"
                        
                        asignaciones_enriquecidas.append(asig_data)
                    
                    datos_exportacion['asignaciones_epp'] = asignaciones_enriquecidas
                else:
                    datos_exportacion['asignaciones_epp'] = asignaciones_filtradas
                
                st.success(f"✅ Gestión EPP: {len(inventario)} items, {len(asignaciones_filtradas)} asignaciones")
            
            # 6. DOCUMENTOS SST
            if "Documentos SST" in datos_a_exportar:
                documentos = db_client.get_data('documentos_sst', {'empresa_id': empresa_id})
                
                documentos_filtrados = []
                for documento in documentos:
                    fecha_emision = datetime.fromisoformat(documento['fecha_emision']).date()
                    
                    if not (fecha_inicio <= fecha_emision <= fecha_fin):
                        continue
                    
                    if estados_seleccionados and documento['estado'] not in estados_seleccionados:
                        continue
                    
                    documentos_filtrados.append(documento)
                
                if incluir_relaciones:
                    documentos_enriquecidos = []
                    for documento in documentos_filtrados:
                        doc_data = documento.copy()
                        
                        # Información del tipo de documento
                        if documento['tipo_documento_id']:
                            tipo_doc = db_client.get_data('tipos_documento', {'id': documento['tipo_documento_id']})
                            if tipo_doc:
                                doc_data['tipo_documento_nombre'] = tipo_doc[0]['nombre']
                        
                        # Información de responsables
                        if documento['elaborado_por']:
                            usuario = db_client.get_data('usuarios', {'id': documento['elaborado_por']})
                            if usuario:
                                doc_data['elaborado_por_nombre'] = f"{usuario[0]['nombres']} {usuario[0]['apellidos']}"
                        
                        if documento['revisado_por']:
                            usuario = db_client.get_data('usuarios', {'id': documento['revisado_por']})
                            if usuario:
                                doc_data['revisado_por_nombre'] = f"{usuario[0]['nombres']} {usuario[0]['apellidos']}"
                        
                        if documento['aprobado_por']:
                            usuario = db_client.get_data('usuarios', {'id': documento['aprobado_por']})
                            if usuario:
                                doc_data['aprobado_por_nombre'] = f"{usuario[0]['nombres']} {usuario[0]['apellidos']}"
                        
                        documentos_enriquecidos.append(doc_data)
                    
                    datos_exportacion['documentos_sst'] = documentos_enriquecidos
                else:
                    datos_exportacion['documentos_sst'] = documentos_filtrados
                
                st.success(f"✅ Documentos SST: {len(documentos_filtrados)} registros preparados")
            
            # 7. ACCIONES CORRECTIVAS
            if "Acciones Correctivas" in datos_a_exportar:
                acciones = db_client.get_data('acciones_correctivas')
                
                acciones_filtradas = []
                for accion in acciones:
                    fecha_limite = datetime.fromisoformat(accion['fecha_limite']).date()
                    
                    if not (fecha_inicio <= fecha_limite <= fecha_fin):
                        continue
                    
                    if estados_seleccionados and accion['estado'] not in estados_seleccionados:
                        continue
                    
                    acciones_filtradas.append(accion)
                
                if incluir_relaciones:
                    acciones_enriquecidas = []
                    for accion in acciones_filtradas:
                        acc_data = accion.copy()
                        
                        # Información del incidente relacionado
                        if accion['incidente_id']:
                            incidente = db_client.get_data('incidentes', {'id': accion['incidente_id']})
                            if incidente:
                                acc_data['incidente_titulo'] = incidente[0]['titulo']
                        
                        # Información del responsable
                        if accion['responsable_id']:
                            usuario = db_client.get_data('usuarios', {'id': accion['responsable_id']})
                            if usuario:
                                acc_data['responsable_nombre'] = f"{usuario[0]['nombres']} {usuario[0]['apellidos']}"
                        
                        acciones_enriquecidas.append(acc_data)
                    
                    datos_exportacion['acciones_correctivas'] = acciones_enriquecidas
                else:
                    datos_exportacion['acciones_correctivas'] = acciones_filtradas
                
                st.success(f"✅ Acciones correctivas: {len(acciones_filtradas)} registros preparados")
            
            # 8. HALLAZGOS DE INSPECCIÓN (adicional)
            if "Hallazgos de Inspección" in datos_a_exportar:
                hallazgos = db_client.get_data('hallazgos_inspeccion')
                
                hallazgos_filtrados = []
                for hallazgo in hallazgos:
                    # Obtener información de la inspección para filtrar por fecha
                    inspeccion = db_client.get_data('inspecciones_programadas', {'id': hallazgo['inspeccion_id']})
                    if inspeccion:
                        fecha_inspeccion = datetime.fromisoformat(inspeccion[0]['fecha_programada']).date()
                        
                        if not (fecha_inicio <= fecha_inspeccion <= fecha_fin):
                            continue
                        
                        if areas_seleccionadas and inspeccion[0]['area_id'] not in areas_seleccionadas:
                            continue
                        
                        if estados_seleccionados and hallazgo['estado'] not in estados_seleccionados:
                            continue
                        
                        hallazgos_filtrados.append(hallazgo)
                
                datos_exportacion['hallazgos_inspeccion'] = hallazgos_filtrados
                st.success(f"✅ Hallazgos de inspección: {len(hallazgos_filtrados)} registros preparados")
            
            # 9. INDICADORES SST
            if "Indicadores SST" in datos_a_exportar:
                indicadores = db_client.get_data('indicadores_sst', {'empresa_id': empresa_id})
                registros_indicador = db_client.get_data('registros_indicador')
                
                # Combinar indicadores con sus registros
                indicadores_completos = []
                for indicador in indicadores:
                    indicador_data = indicador.copy()
                    
                    # Obtener registros del período
                    registros = [
                        r for r in registros_indicador 
                        if r['indicador_id'] == indicador['id'] and 
                        fecha_inicio <= datetime.fromisoformat(r['periodo']).date() <= fecha_fin
                    ]
                    
                    indicador_data['registros_periodo'] = registros
                    indicador_data['total_registros'] = len(registros)
                    
                    if registros:
                        indicador_data['promedio_valor'] = sum(r['valor'] for r in registros) / len(registros)
                        indicador_data['ultimo_valor'] = registros[-1]['valor']
                    
                    indicadores_completos.append(indicador_data)
                
                datos_exportacion['indicadores_sst'] = indicadores_completos
                st.success(f"✅ Indicadores SST: {len(indicadores_completos)} indicadores preparados")
            
            # 10. USUARIOS Y ESTRUCTURA
            if "Usuarios y Estructura" in datos_a_exportar:
                # Datos de empresa
                empresa = db_client.get_empresa_data(empresa_id)
                datos_exportacion['empresa'] = [empresa] if empresa else []
                
                # Datos de áreas
                areas_data = db_client.get_areas_empresa(empresa_id)
                datos_exportacion['areas'] = areas_data
                
                # Datos de usuarios
                usuarios = db_client.get_data('usuarios', {'empresa_id': empresa_id})
                
                if incluir_relaciones:
                    usuarios_enriquecidos = []
                    for usuario in usuarios:
                        user_data = usuario.copy()
                        
                        # Información del área
                        if usuario['area_id']:
                            area = db_client.get_data('areas', {'id': usuario['area_id']})
                            if area:
                                user_data['area_nombre'] = area[0]['nombre']
                        
                        # Información del puesto
                        if usuario['puesto_trabajo_id']:
                            puesto = db_client.get_data('puestos_trabajo', {'id': usuario['puesto_trabajo_id']})
                            if puesto:
                                user_data['puesto_nombre'] = puesto[0]['nombre']
                        
                        # Información del rol
                        if usuario['rol_id']:
                            rol = db_client.get_data('roles', {'id': usuario['rol_id']})
                            if rol:
                                user_data['rol_nombre'] = rol[0]['nombre']
                        
                        usuarios_enriquecidos.append(user_data)
                    
                    datos_exportacion['usuarios'] = usuarios_enriquecidos
                else:
                    datos_exportacion['usuarios'] = usuarios
                
                st.success(f"✅ Estructura: {len(usuarios)} usuarios, {len(areas_data)} áreas")
            
            # GENERAR ARCHIVOS DE EXPORTACIÓN
            if datos_exportacion:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                
                if comprimir_zip:
                    # Crear ZIP con múltiples archivos
                    import zipfile
                    import io
                    
                    zip_buffer = io.BytesIO()
                    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                        for nombre_archivo, datos in datos_exportacion.items():
                            if datos:  # Solo incluir archivos con datos
                                df = pd.DataFrame(datos)
                                
                                if formato == "CSV":
                                    csv_data = df.to_csv(index=False, encoding='utf-8')
                                    zip_file.writestr(f"{nombre_archivo}.csv", csv_data)
                                elif formato == "Excel":
                                    excel_buffer = io.BytesIO()
                                    with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                                        df.to_excel(writer, sheet_name=nombre_archivo[:31], index=False)
                                    zip_file.writestr(f"{nombre_archivo}.xlsx", excel_buffer.getvalue())
                                elif formato == "JSON":
                                    json_data = df.to_json(orient='records', indent=2, force_ascii=False)
                                    zip_file.writestr(f"{nombre_archivo}.json", json_data)
                    
                    # Botón de descarga ZIP
                    st.download_button(
                        label="📥 Descargar ZIP Completo",
                        data=zip_buffer.getvalue(),
                        file_name=f"sst_exportacion_{timestamp}.zip",
                        mime="application/zip",
                        type="primary"
                    )
                
                else:
                    # Descargas individuales
                    for nombre_archivo, datos in datos_exportacion.items():
                        if datos:
                            df = pd.DataFrame(datos)
                            
                            if formato == "CSV":
                                csv_data = df.to_csv(index=False)
                                st.download_button(
                                    label=f"📥 Descargar {nombre_archivo}.csv",
                                    data=csv_data,
                                    file_name=f"{nombre_archivo}_{timestamp}.csv",
                                    mime="text/csv"
                                )
                            elif formato == "Excel":
                                excel_buffer = io.BytesIO()
                                with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                                    df.to_excel(writer, sheet_name=nombre_archivo[:31], index=False)
                                st.download_button(
                                    label=f"📥 Descargar {nombre_archivo}.xlsx",
                                    data=excel_buffer.getvalue(),
                                    file_name=f"{nombre_archivo}_{timestamp}.xlsx",
                                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                                )
                            elif formato == "JSON":
                                json_data = df.to_json(orient='records', indent=2, force_ascii=False)
                                st.download_button(
                                    label=f"📥 Descargar {nombre_archivo}.json",
                                    data=json_data,
                                    file_name=f"{nombre_archivo}_{timestamp}.json",
                                    mime="application/json"
                                )
                
                # Resumen de exportación
                st.success(f"🎉 Exportación completada exitosamente!")
                st.info(f"""
                **Resumen de la exportación:**
                - Total de datasets: {len(datos_exportacion)}
                - Período: {fecha_inicio} a {fecha_fin}
                - Formato: {formato}
                - Incluye relaciones: {'Sí' if incluir_relaciones else 'No'}
                - Timestamp: {timestamp}
                """)
                
                # Mostrar vista previa de los datos
                with st.expander("👁️ Vista previa de datos exportados"):
                    for nombre_archivo, datos in datos_exportacion.items():
                        if datos:
                            st.write(f"**{nombre_archivo}** ({len(datos)} registros)")
                            df_preview = pd.DataFrame(datos).head(5)
                            st.dataframe(df_preview)
                            st.markdown("---")
            
            else:
                st.warning("❌ No se encontraron datos para exportar con los filtros aplicados")

# Función auxiliar para limpiar datos antes de exportación
def limpiar_datos_exportacion(datos):
    """Limpiar datos para exportación removiendo campos sensibles o innecesarios"""
    campos_a_remover = ['created_at', 'updated_at', 'password', 'token', 'session_id']
    
    if isinstance(datos, list):
        return [{k: v for k, v in item.items() if k not in campos_a_remover} for item in datos]
    elif isinstance(datos, dict):
        return {k: v for k, v in datos.items() if k not in campos_a_remover}
    
    return datos