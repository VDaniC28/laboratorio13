# utils/helpers.py
import streamlit as st
from datetime import datetime, timedelta

def format_date(date_string):
    """Formatear fecha para mostrar en la UI"""
    if not date_string:
        return "N/A"
    try:
        date_obj = datetime.fromisoformat(date_string.replace('Z', '+00:00'))
        return date_obj.strftime("%d/%m/%Y %H:%M")
    except:
        return date_string

def calculate_days_remaining(target_date):
    """Calcular días restantes hasta una fecha"""
    if not target_date:
        return None
    try:
        target = datetime.fromisoformat(target_date.replace('Z', '+00:00')).date()
        today = datetime.now().date()
        return (target - today).days
    except:
        return None

def get_risk_color(risk_level):
    """Obtener color según nivel de riesgo"""
    colors = {
        'Alto': '#FF6B6B',
        'Medio': '#FFE66D', 
        'Bajo': '#6BCF7F'
    }
    return colors.get(risk_level, '#CCCCCC')

def show_success_message(message):
    """Mostrar mensaje de éxito"""
    st.success(f"✅ {message}")

def show_error_message(message):
    """Mostrar mensaje de error"""
    st.error(f"❌ {message}")

def show_warning_message(message):
    """Mostrar mensaje de advertencia"""
    st.warning(f"⚠️ {message}")