import os
import sys
from pathlib import Path
from googleapiclient.discovery import build
from google.oauth2 import service_account

# Ajustar sys.path
sys.path.append(str(Path(__file__).parent))
from cloud_gateway import get_service_account_path

def test_gtm_connection():
    cred_path = get_service_account_path()
    if not cred_path:
        print("[ERRO] Arquivo JSON de credenciais da Service Account não localizado.")
        return
        
    print(f"[*] Carregando credenciais de: {cred_path.name}")
    
    # Escopos necessários para ler, editar e publicar no GTM
    scopes = [
        "https://www.googleapis.com/auth/tagmanager.readonly",
        "https://www.googleapis.com/auth/tagmanager.edit.containers",
        "https://www.googleapis.com/auth/tagmanager.edit.containerversions",
        "https://www.googleapis.com/auth/tagmanager.publish"
    ]
    
    creds = service_account.Credentials.from_service_account_file(str(cred_path), scopes=scopes)
    
    print("[*] Inicializando conexão com a API Google Tag Manager V2...")
    service = build('tagmanager', 'v2', credentials=creds)
    
    # 1. Listar Contas
    print("[*] Solicitando lista de Contas do GTM...")
    accounts_res = service.accounts().list().execute()
    accounts = accounts_res.get("account", [])
    
    if not accounts:
        print("\n[ AVISO ] Nenhuma conta do GTM foi encontrada vinculada a esta Service Account.")
        print("-> Verifique se você adicionou o e-mail da conta de serviço no menu 'Gerenciamento de Usuários' no GTM.")
        return
        
    print(f"\n[ OK ] Conexão estabelecida! {len(accounts)} conta(s) encontrada(s):\n")
    print("=" * 60)
    for acc in accounts:
        acc_id = acc.get("accountId")
        acc_name = acc.get("name")
        print(f"Conta: {acc_name} (ID: {acc_id})")
        
        # 2. Listar containers de cada conta
        print(f"  [*] Carregando containers de {acc_name}...")
        containers_res = service.accounts().containers().list(parent=f"accounts/{acc_id}").execute()
        containers = containers_res.get("container", [])
        
        if not containers:
            print("  [AVISO] Nenhum container encontrado nesta conta.")
        else:
            for cnt in containers:
                cnt_name = cnt.get("name")
                cnt_public_id = cnt.get("publicId")
                cnt_path = cnt.get("path")
                print(f"  - Container: {cnt_name} ({cnt_public_id}) | Path: {cnt_path}")
        print("-" * 60)
    print("=" * 60)

if __name__ == "__main__":
    try:
        test_gtm_connection()
    except Exception as e:
        print(f"\n[ERRO] Falha na conexão GTM: {e}")
