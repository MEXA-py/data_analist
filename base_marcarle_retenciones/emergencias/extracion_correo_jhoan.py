import os
import io
import base64
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
import pickle
from datetime import datetime, timedelta

# Define los permisos (scopes) necesarios para Gmail
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

def get_creds():
    """Maneja el flujo de autenticación para Gmail."""
    creds = None
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)
    
    return creds

def extract_attachments_to_local(sender, subject, local_path):
    """Extrae archivos adjuntos de correos y los guarda en una carpeta local."""
    creds = get_creds()
    gmail_service = build('gmail', 'v1', credentials=creds)

    # Construye la consulta de búsqueda de Gmail
    query = f'from:{sender} subject:"{subject}" has:attachment'
    
    # Busca los mensajes que coinciden con la consulta
    response = gmail_service.users().messages().list(userId='me', q=query).execute()
    messages = response.get('messages', [])
    
    if not messages:
        print("No se encontraron correos con los criterios especificados.")
        return

    # Genera la fecha del día anterior en el formato YYYYMMDD
    yesterday = datetime.now() - timedelta(days=1)
    date_string = yesterday.strftime('%Y%m%d')

    for msg in messages:
        msg_details = gmail_service.users().messages().get(userId='me', id=msg['id']).execute()
        
        for part in msg_details['payload'].get('parts', []):
            if 'filename' in part and part['filename']:
                filename = part['filename']

                # Filtra solo los archivos que contienen 'out' y la fecha del día anterior
                if 'out' in filename and date_string in filename:
                    attachment_id = part['body']['attachmentId']
                    
                    # Obtiene el archivo adjunto
                    attach_part = gmail_service.users().messages().attachments().get(
                        userId='me', messageId=msg['id'], id=attachment_id).execute()
                    
                    # Decodifica el archivo
                    file_data = base64.urlsafe_b64decode(attach_part['data'])
                    
                    # Construye la ruta de destino completa
                    output_path = os.path.join(local_path, filename)
                    
                    # Guarda el archivo en la ruta local
                    with open(output_path, 'wb') as f:
                        f.write(file_data)
                    
                    print(f"Archivo '{filename}' guardado en: {output_path}")

if __name__ == '__main__':
    sender_email = 'jaortiz@tiprotec.com'
    email_subject = 'Información Atom Bucket S3'
    local_folder = 'C:\\Users\\Promass\\Documents\\HILARIO\\proyecto_etl\\input'
    
    extract_attachments_to_local(sender_email, email_subject, local_folder)