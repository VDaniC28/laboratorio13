import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from database.supabase_client import SupabaseClient

def show_dashboard():
    """Mostrar dashboard principal"""
    st.title("📊 Dashboard Principal - SST")
    
    # Obtener datos para el dashboard
    db_client = SupabaseClient()
    empresa_id = st.session_state.user_data['empresa_id']
    
    # Métricas principales
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        incidentes = db_client.get_data('incidentes', {'empresa_id': empresa_id})
        st.metric(
            label="Incidentes Reportados", 
            value=len(incidentes),
            delta=f"{len([i for i in incidentes if i['estado'] == 'reportado'])} pendientes"
        )
    
    with col2:
        riesgos = db_client.get_data('riesgos_identificados')
        st.metric(
            label="Riesgos Identificados", 
            value=len(riesgos),
            delta=f"{len([r for r in riesgos if r['categoria_riesgo'] == 'Alto'])} altos"
        )
    
    with col3:
        # 1. Obtener todas las áreas de la empresa
        areas_empresa = db_client.get_data('areas', {'empresa_id': empresa_id})
        areas_ids = [a['id'] for a in areas_empresa]

        # 2. Obtener inspecciones relacionadas con esas áreas
        if areas_ids:
            inspecciones = db_client.get_data_in('inspecciones_programadas', 'area_id', areas_ids)
        else:
            inspecciones = []
        st.metric(
            label="Inspecciones Programadas", 
            value=len(inspecciones),
            delta=f"{len([i for i in inspecciones if i['estado'] == 'pendiente'])} pendientes"
        )
    
    with col4:
        # 1. Obtener todos los incidentes de la empresa
        incidentes_empresa = db_client.get_data('incidentes', {'empresa_id': empresa_id})
        incidentes_ids = [i['id'] for i in incidentes_empresa]

        # 2. Obtener acciones correctivas relacionadas con esos incidentes
        if incidentes_ids:
            # Supabase puede filtrar por múltiples valores usando 'in'
            acciones = db_client.get_data_in('acciones_correctivas', 'incidente_id', incidentes_ids)
        else:
            acciones = []
        st.metric(
            label="Acciones Correctivas", 
            value=len(acciones),
            delta=f"{len([a for a in acciones if a['estado'] == 'pendiente'])} pendientes"
        )
    
    st.markdown("---")
    
    # Gráficos
    col1, col2 = st.columns(2)
    
    with col1:
        # Gráfico de incidentes por tipo
        if incidentes:
            df_incidentes = pd.DataFrame(incidentes)
            tipo_counts = df_incidentes['tipo_incidente_id'].value_counts()
            fig = px.pie(
                values=tipo_counts.values, 
                names=tipo_counts.index,
                title="Distribución de Incidentes por Tipo"
            )
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Gráfico de riesgos por categoría
        if riesgos:
            df_riesgos = pd.DataFrame(riesgos)
            riesgo_counts = df_riesgos['categoria_riesgo'].value_counts()
            fig = px.bar(
                x=riesgo_counts.index, 
                y=riesgo_counts.values,
                title="Riesgos por Categoría",
                color=riesgo_counts.index
            )
            st.plotly_chart(fig, use_container_width=True)
    
    # Últimos incidentes
    st.subheader("📋 Últimos Incidentes Reportados")
    if incidentes:
        df_recent = pd.DataFrame(incidentes).head(5)
        st.dataframe(df_recent[['titulo', 'fecha_incidente', 'severidad', 'estado']])
    
    # Indicadores clave
    st.subheader("📈 Indicadores Clave de SST")
    calcular_indicadores_sst(empresa_id)

def calcular_indicadores_sst(empresa_id):
    """Calcular indicadores SST clave"""
    db_client = SupabaseClient()
    
    # Obtener datos necesarios
    incidentes = db_client.get_data('incidentes', {'empresa_id': empresa_id})
    usuarios = db_client.get_data('usuarios', {'empresa_id': empresa_id})
    
    if incidentes and usuarios:
        total_trabajadores = len(usuarios)
        total_incidentes = len(incidentes)
        accidentes_graves = len([i for i in incidentes if i['severidad'] in ['Grave', 'Fatal']])
        
        # Tasa de frecuencia (por 200,000 horas trabajadas)
        horas_trabajadas = total_trabajadores * 2000 * 12  # Estimación
        tasa_frecuencia = (total_incidentes / horas_trabajadas) * 200000 if horas_trabajadas > 0 else 0
        
        # Tasa de severidad
        dias_perdidos = sum([i.get('dias_perdidos', 0) for i in incidentes])
        tasa_severidad = (dias_perdidos / horas_trabajadas) * 200000 if horas_trabajadas > 0 else 0
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Tasa de Frecuencia", f"{tasa_frecuencia:.2f}")
        with col2:
            st.metric("Tasa de Severidad", f"{tasa_severidad:.2f}")
        with col3:
            st.metric("Accidentes Graves", accidentes_graves)
        with col4:
            st.metric("Total Trabajadores", total_trabajadores)