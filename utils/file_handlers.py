# utils/file_handlers.py
import streamlit as st
import pandas as pd
from datetime import datetime

def validate_file_upload(file, allowed_types=None, max_size_mb=10):
    """Validar archivo subido"""
    if allowed_types is None:
        allowed_types = ['png', 'jpg', 'jpeg', 'pdf', 'doc', 'docx']
    
    if file is None:
        return True, "No file uploaded"
    
    # Validar tipo de archivo
    file_extension = file.name.split('.')[-1].lower()
    if file_extension not in allowed_types:
        return False, f"Tipo de archivo no permitido. Permitidos: {', '.join(allowed_types)}"
    
    # Validar tamaño
    file_size = len(file.getvalue()) / (1024 * 1024)  # Convertir a MB
    if file_size > max_size_mb:
        return False, f"Archivo demasiado grande. Máximo: {max_size_mb}MB"
    
    return True, "Archivo válido"

def generate_filename(prefix, extension):
    """Generar nombre de archivo único"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{timestamp}.{extension}"

def read_csv_to_dataframe(uploaded_file):
    """Leer archivo CSV a DataFrame"""
    try:
        return pd.read_csv(uploaded_file)
    except Exception as e:
        st.error(f"Error leyendo CSV: {e}")
        return None

def read_excel_to_dataframe(uploaded_file):
    """Leer archivo Excel a DataFrame"""
    try:
        return pd.read_excel(uploaded_file)
    except Exception as e:
        st.error(f"Error leyendo Excel: {e}")
        return None