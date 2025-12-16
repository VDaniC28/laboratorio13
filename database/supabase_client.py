import streamlit as st
from supabase import create_client, Client
import config

@st.cache_resource
def init_connection():
    """Inicializar conexión con Supabase"""
    try:
        supabase = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)
        return supabase
    except Exception as e:
        st.error(f"Error conectando a Supabase: {e}")
        return None

class SupabaseClient:
    def __init__(self):
        self.client = init_connection()
    
    def get_user_data(self, user_id):
        """Obtener datos del usuario"""
        try:
            response = self.client.table('usuarios').select('*').eq('id', user_id).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            st.error(f"Error obteniendo datos del usuario: {e}")
            return None
    
    def get_empresa_data(self, empresa_id):
        """Obtener datos de la empresa"""
        try:
            response = self.client.table('empresas').select('*').eq('id', empresa_id).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            st.error(f"Error obteniendo datos de la empresa: {e}")
            return None
    
    def get_areas_empresa(self, empresa_id):
        """Obtener áreas de la empresa"""
        try:
            response = self.client.table('areas').select('*').eq('empresa_id', empresa_id).execute()
            return response.data
        except Exception as e:
            st.error(f"Error obteniendo áreas: {e}")
            return []
    
    def get_puestos_trabajo(self, area_id):
        """Obtener puestos de trabajo por área"""
        try:
            response = self.client.table('puestos_trabajo').select('*').eq('area_id', area_id).execute()
            return response.data
        except Exception as e:
            st.error(f"Error obteniendo puestos de trabajo: {e}")
            return []
    
    # Métodos genéricos para CRUD
    def insert_data(self, table_name, data):
        """Insertar datos en cualquier tabla"""
        try:
            response = self.client.table(table_name).insert(data).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            st.error(f"Error insertando datos en {table_name}: {e}")
            return None
    
    def update_data(self, table_name, data, record_id):
        """Actualizar datos en cualquier tabla"""
        try:
            response = self.client.table(table_name).update(data).eq('id', record_id).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            st.error(f"Error actualizando datos en {table_name}: {e}")
            return None

    # Agregar este método a la clase SupabaseClient

    def upload_file(self, bucket_name, file_path, file_data):
        """
        Sube un archivo a Supabase Storage
        
        Args:
            bucket_name: Nombre del bucket (ej: 'evidencias')
            file_path: Ruta del archivo en el bucket (ej: 'incidentes/123/imagen.jpg')
            file_data: Datos del archivo (objeto UploadedFile de Streamlit)
        
        Returns:
            URL pública del archivo o None si hay error
        """
        try:
            # Leer los bytes del archivo
            file_bytes = file_data.read()
            
            # Subir a Supabase Storage
            response = self.client.storage.from_(bucket_name).upload(
                file_path,
                file_bytes,
                file_options={"content-type": file_data.type}
            )
            
            # Obtener URL pública
            public_url = self.client.storage.from_(bucket_name).get_public_url(file_path)
            
            return public_url
        except Exception as e:
            print(f"Error al subir archivo: {e}")
            return None
    
    def get_data(self, table_name, filters=None):
        """Obtener datos de cualquier tabla con filtros opcionales"""
        try:
            query = self.client.table(table_name).select('*')
            if filters:
                for key, value in filters.items():
                    query = query.eq(key, value)
            response = query.execute()
            return response.data
        except Exception as e:
            st.error(f"Error obteniendo datos de {table_name}: {e}")
            return []
    def get_data_in(self, table_name, column_name, values_list):
        """Obtener datos de una tabla donde una columna coincide con una lista de valores."""
        try:
            # Si la lista de valores está vacía, devuelve una lista vacía para evitar errores de Supabase
            if not values_list:
                return []
                
            # Filtra usando el operador 'in' de Postgrest
            # Nota: 'in_' es el método correcto para usar la cláusula IN en la librería supabase-py
            response = self.client.table(table_name).select('*').in_(column_name, values_list).execute()
            return response.data
        except Exception as e:
            st.error(f"Error obteniendo datos con filtro IN de {table_name}: {e}")
            return []   
    def sign_in_with_credentials(self, email: str, password: str):
        """
        Método SEGURO para autenticar usando Supabase Auth (GoTrue).
        Retorna el objeto user de Supabase si la autenticación es exitosa, sino None.
        """
        try:
            # Llama al método de autenticación oficial de Supabase
            response = self.client.auth.sign_in_with_password({
                "email": email,
                "password": password
            })
            
            # La respuesta exitosa contiene una 'user' key
            if response.user:
                return response.user
            return None
        except Exception as e:
            # Manejo de errores (por ejemplo, credenciales incorrectas)
            st.error(f"Error de Supabase Auth: {e}")
            return None

    def get_user_data_by_uuid(self, user_uuid: str):
        """
        Obtener datos extendidos desde la tabla 'usuarios' usando el UUID de Supabase Auth.
        """
        try:
            # El ID en auth.users es el mismo que el ID en tu tabla 'usuarios'
            response = self.client.table('usuarios').select('*').eq('id', user_uuid).execute()
            
            # Solo debe haber un resultado (ya que 'id' es PRIMARY KEY)
            return response.data[0] if response.data else None
        except Exception as e:
            st.error(f"Error obteniendo datos extendidos: {e}")
            return None
        
    # Dentro de la clase SupabaseClient

    def sign_up_and_insert_user(self, email: str, password: str, user_data: dict):
        """
        Registra al usuario en Supabase Auth y luego inserta los datos extendidos.
        Retorna los datos del usuario si es exitoso, sino None.
        """
        try:
            # 1. Registro en Supabase Auth (Crea la entrada en auth.users)
            auth_response = self.client.auth.sign_up(
                {
                    "email": email,
                    "password": password
                }
            )
            
            # Verificar si el registro en Auth fue exitoso
            if not auth_response.user:
                raise Exception("Fallo el registro en Supabase Auth.")

            user_uuid = auth_response.user.id
            
            # 2. Preparar los datos extendidos para la tabla 'usuarios'
            # Es CRUCIAL pasar el UUID del usuario de Auth a la tabla 'usuarios'
            user_data['id'] = user_uuid
            
            # 3. Insertar datos extendidos en tu tabla 'usuarios'
            response = self.client.table('usuarios').insert(user_data).execute()
            
            return response.data[0] if response.data else None
            
        except Exception as e:
            st.error(f"Error en el registro: {e}")
            return None