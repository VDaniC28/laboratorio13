import streamlit as st
from streamlit_option_menu import option_menu
import modules.auth as auth
import modules.dashboard as dashboard
import modules.gestion_riesgos as gestion_riesgos
import modules.inspecciones as inspecciones
import modules.capacitacion as capacitacion
import modules.incidentes as incidentes
import modules.epp as epp
import modules.documentos as documentos
import modules.reportes as reportes

# Configurar página
st.set_page_config(
    page_title="Sistema SST Perú",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inicializar estado de sesión
auth.initialize_session_state()

def main():
    """Aplicación principal"""
    
    if not st.session_state.authenticated:
        # Lógica para mostrar Login o Registro
        if st.session_state.auth_mode == 'login':
            auth.login_form()
        elif st.session_state.auth_mode == 'register':
            auth.registration_form()
            
        return
    # Mostrar información del usuario
    auth.show_user_info()
    
    # Menú principal
    with st.sidebar:
        st.image("https://via.placeholder.com/150x50/1E3A8A/FFFFFF?text=SST+PERU", use_column_width=True)
        st.markdown("---")
        
        selected = option_menu(
            menu_title="Menú Principal",
            options=[
                "📊 Dashboard",
                "⚠️ Gestión de Riesgos", 
                "🔍 Inspecciones",
                "📚 Capacitación",
                "🚨 Incidentes",
                "🛡️ EPP",
                "📋 Documentos",
                "📈 Reportes"
            ],
            icons=[
                "speedometer2",
                "exclamation-triangle", 
                "search",
                "book",
                "exclamation-circle",
                "shield-check",
                "folder",
                "graph-up"
            ],
            menu_icon="cast",
            default_index=0,
            styles={
                "container": {"padding": "5px", "background-color": "#f0f2f6"},
                "icon": {"color": "#1E3A8A", "font-size": "18px"}, 
                "nav-link": {"font-size": "16px", "text-align": "left", "margin":"0px"},
                "nav-link-selected": {"background-color": "#1E3A8A"},
            }
        )
    
    # Navegación entre módulos
    if selected == "📊 Dashboard":
        dashboard.show_dashboard()
    
    elif selected == "⚠️ Gestión de Riesgos":
        gestion_riesgos.show_gestion_riesgos()
    
    elif selected == "🔍 Inspecciones":
        inspecciones.show_inspecciones()
    
    elif selected == "📚 Capacitación":
        capacitacion.show_capacitacion()
    
    elif selected == "🚨 Incidentes":
        incidentes.show_incidentes()
    
    elif selected == "🛡️ EPP":
        epp.show_epp()
    
    elif selected == "📋 Documentos":
        documentos.show_documentos()
    
    elif selected == "📈 Reportes":
        reportes.show_reportes()

if __name__ == "__main__":
    main()