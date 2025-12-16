import streamlit as st
from database.supabase_client import SupabaseClient

def initialize_session_state():
    """Inicializar estado de la sesión, incluyendo el modo de vista."""
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    if 'user' not in st.session_state:
        st.session_state.user = None
    if 'user_data' not in st.session_state:
        st.session_state.user_data = None
    if 'empresa_data' not in st.session_state:
        st.session_state.empresa_data = None
        
    # **ESTO ES LO CLAVE PARA EL ERROR:**
    if 'auth_mode' not in st.session_state:
        st.session_state.auth_mode = 'login' # Se inicializa si no existe

def login_form():
    """Formulario de login seguro con Email y Contraseña"""
    st.title("🔐 Sistema de Gestión SST - Perú")
    st.markdown("---")
    
    with st.form("login_form"):
        email = st.text_input("📧 Correo Electrónico") 
        password = st.text_input("🔒 Contraseña", type="password") # Esencial para ocultar la entrada
        submit = st.form_submit_button("Iniciar Sesión")
        
        if submit:
            # Llamar a la función de autenticación segura
            if authenticate_user(email, password): 
                st.success("✅ ¡Inicio de sesión exitoso!")
                st.rerun()
            else:
                # El error ya es manejado en authenticate_user
                st.error("❌ Credenciales incorrectas. Inténtalo de nuevo.")
    # 2. BOTÓN DE REGISTRO (Fuera del formulario de login, para evitar problemas de submit)
    st.markdown("---")
    st.subheader("¿Aún no tienes cuenta?")
    
    # Este es el botón clave que cambia el modo de la aplicación
    if st.button("Crear una cuenta (Registrarse)", key="btn_to_register"):
        st.session_state.auth_mode = 'register'
        st.rerun()

def authenticate_user(email, password):
    """Autenticar usuario usando Supabase Auth y cargar datos extendidos."""
    try:
        db_client = SupabaseClient()
        
        # PASO 1: Autenticación segura (Email/Contraseña)
        supabase_user = db_client.sign_in_with_credentials(email, password)
        
        if supabase_user:
            user_uuid = supabase_user.id
            
            # PASO 2: Obtener datos extendidos desde la tabla 'usuarios'
            user_data = db_client.get_user_data_by_uuid(user_uuid)
            
            if user_data:
                st.session_state.authenticated = True
                st.session_state.user_data = user_data
                
                # Obtener datos de la empresa
                empresa_data = db_client.get_empresa_data(user_data['empresa_id'])
                st.session_state.empresa_data = empresa_data
                
                return True
        return False
    except Exception as e:
        # Esto captura cualquier error que no maneje el sign_in_with_credentials
        st.error(f"Error inesperado durante la autenticación: {e}")
        return False
def registration_form():
    """Formulario de registro de nuevo usuario."""
    st.title("➕ Registro de Nuevo Usuario")
    st.markdown("---")

    db_client = SupabaseClient()
    
    # 1. Obtener y preparar datos para los selectbox
    # Asegúrate de manejar el caso donde las listas pueden estar vacías
    empresas = db_client.get_data('empresas')
    areas = db_client.get_data('areas')
    puestos = db_client.get_data('puestos_trabajo')
    roles = db_client.get_data('roles')
    
    opciones_empresa = {e['razon_social']: e['id'] for e in empresas}
    opciones_area = {a['nombre']: a['id'] for a in areas}
    opciones_puesto = {p['nombre']: p['id'] for p in puestos}
    opciones_rol = {r['nombre']: r['id'] for r in roles}

    # -----------------------------------------------------------------
    # VALIDACIÓN PREVIA: Asegurarse de que haya datos para seleccionar
    # -----------------------------------------------------------------
    if not empresas or not areas or not puestos or not roles:
        st.error("🚨 Error: Faltan datos maestros (Empresas, Áreas, Puestos o Roles) en la base de datos para registrar un usuario.")
        st.info("Por favor, ingrese los datos iniciales necesarios en las tablas maestras (Empresas, Áreas, Puestos o Roles) en su base de datos Supabase.")
        st.markdown("---")
        # Mostrar el botón de regreso incluso si hay error
        if st.button("⬅️ Volver al Inicio de Sesión", key="btn_to_login_error"):
            st.session_state.auth_mode = 'login'
            st.rerun()
        return


    with st.form("registration_form"):
        st.subheader("Datos de Acceso")
        email = st.text_input("📧 Correo Electrónico (Login)", key="reg_email")
        password = st.text_input("🔒 Contraseña", type="password", key="reg_password")
        
        st.subheader("Datos Personales y Laborales")
        col1, col2 = st.columns(2)
        nombres = col1.text_input("Nombre(s)")
        apellidos = col2.text_input("Apellido(s)")

        col3, col4 = st.columns(2)
        numero_documento = col3.text_input("Número de Documento (DNI)")
        telefono = col4.text_input("Teléfono")
        
        # Selectbox (usando los IDs mapeados)
        empresa_select = st.selectbox("Empresa", list(opciones_empresa.keys()))
        area_select = st.selectbox("Área", list(opciones_area.keys()))
        puesto_select = st.selectbox("Puesto de Trabajo", list(opciones_puesto.keys()))
        rol_select = st.selectbox("Rol", list(opciones_rol.keys()))
        
        fecha_ingreso = st.date_input("Fecha de Ingreso")

        submit = st.form_submit_button("✅ Registrar Usuario")

        if submit:
            # Validación simple
            if not all([email, password, nombres, numero_documento]):
                st.error("Por favor, complete todos los campos obligatorios.")
                return

            # Mapear los nombres seleccionados a sus UUIDs
            empresa_id = opciones_empresa[empresa_select]
            area_id = opciones_area[area_select]
            puesto_id = opciones_puesto[puesto_select]
            rol_id = opciones_rol[rol_select]
            
            new_user_data = {
                'empresa_id': empresa_id,
                'rol_id': rol_id,
                'numero_documento': numero_documento,
                'nombres': nombres,
                'apellidos': apellidos,
                'telefono': telefono,
                'area_id': area_id,
                'puesto_trabajo_id': puesto_id,
                'fecha_ingreso': fecha_ingreso.isoformat(),
                'estado': 'activo',
            }

            # Llama al método que registra en Auth y en tu tabla
            registro_exitoso = db_client.sign_up_and_insert_user(email, password, new_user_data)

            if registro_exitoso:
                st.success(f"Usuario {nombres} {apellidos} registrado exitosamente. Ahora puede iniciar sesión.")
            else:
                st.error("No se pudo completar el registro. Verifique el log de errores.")

    # ----------------------------------------------------
    # BOTÓN DE REGRESO AL LOGIN (Fuera del formulario)
    # ----------------------------------------------------
    st.markdown("---")
    if st.button("⬅️ Volver al Inicio de Sesión", key="btn_to_login_from_reg"):
        st.session_state.auth_mode = 'login'
        st.rerun()
def logout():
    """Cerrar sesión"""
    st.session_state.authenticated = False
    st.session_state.user_data = None
    st.session_state.empresa_data = None
    st.rerun()

def show_user_info():
    """Mostrar información del usuario en sidebar"""
    if st.session_state.authenticated and st.session_state.user_data:
        user_data = st.session_state.user_data
        empresa_data = st.session_state.empresa_data
        
        st.sidebar.markdown("---")
        st.sidebar.markdown("### 👤 Información del Usuario")
        st.sidebar.write(f"**Nombre:** {user_data.get('nombres', '')} {user_data.get('apellidos', '')}")
        st.sidebar.write(f"**Empresa:** {empresa_data.get('razon_social', '') if empresa_data else 'N/A'}")
        st.sidebar.write(f"**Área:** {user_data.get('area_id', 'N/A')}")
        
        if st.sidebar.button("🚪 Cerrar Sesión"):
            logout()
