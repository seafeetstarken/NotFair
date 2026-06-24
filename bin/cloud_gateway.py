import os
import sys
import json
from pathlib import Path

# Tentaremos importar as dependências do Firebase.
# Se ainda estiverem instalando, tratamos graciosamente.
try:
    import firebase_admin
    from firebase_admin import credentials, firestore
except ImportError:
    firebase_admin = None

# Diretórios base
FRAMEWORK_ROOT = Path(__file__).resolve().parent.parent.parent.parent
BASE_TENANTS_DIR = Path("C:/dev/tenants")

def get_service_account_path():
    """
    Localiza o arquivo JSON de credenciais do Firebase na raiz do projeto.
    Procura por gcp-service-account.json ou qualquer arquivo adminsdk.json.
    """
    # 1. Busca por nome específico
    specific_path = FRAMEWORK_ROOT / "gcp-service-account.json"
    if specific_path.exists():
        return specific_path
        
    # 2. Busca coringa na raiz
    candidates = list(FRAMEWORK_ROOT.glob("*-firebase-adminsdk-*.json"))
    if candidates:
        return candidates[0]
        
    return None

def init_firebase():
    """
    Inicializa o aplicativo Firebase de forma segura (singleton).
    """
    if firebase_admin is None:
        raise ImportError("O pacote 'firebase-admin' não está instalado no ambiente Python. Execute 'pip install firebase-admin'.")
        
    try:
        # Se já estiver inicializado, retorna o app existente
        firebase_admin.get_app()
    except ValueError:
        # Senão, inicializa usando as credenciais localizadas
        cred_path = get_service_account_path()
        if not cred_path:
            raise FileNotFoundError(
                "Credenciais do Firebase (Service Account) não localizadas na raiz do workspace.\n"
                "Por favor, salve o arquivo JSON como 'gcp-service-account.json' em: " + str(FRAMEWORK_ROOT)
            )
        
        cred = credentials.Certificate(str(cred_path))
        firebase_admin.initialize_app(cred)
        
    return firestore.client()

def upload_tenant_to_firestore(tenant_name):
    """
    Lê a configuração local (config.json e .env) de um tenant e faz o upload (bootstrap)
    para o Firestore na coleção 'tenants', documento '{tenant_name}'.
    """
    db = init_firebase()
    tenant_slug = tenant_name.lower().replace(" ", "_")
    
    tenant_dir = BASE_TENANTS_DIR / tenant_name
    config_path = tenant_dir / "config" / tenant_name / "config.json"
    env_path = tenant_dir / "config" / tenant_name / ".env"
    
    if not config_path.exists():
        print(f"[ERRO] Configuração local do tenant não encontrada em: {config_path}")
        return False
        
    # Carregar config.json
    with open(config_path, 'r', encoding='utf-8') as f:
        config_data = json.load(f)
        
    # Carregar .env
    env_data = {}
    if env_path.exists():
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    key, val = line.split("=", 1)
                    env_data[key.strip()] = val.strip().strip("'").strip('"')
                    
    # Documento a ser salvo no Firestore
    doc_data = {
        "name": tenant_name,
        "slug": tenant_slug,
        "config": config_data,
        "env": env_data
    }
    
    print(f"[*] Fazendo upload do tenant '{tenant_name}' para o Firestore...")
    db.collection("tenants").document(tenant_slug).set(doc_data)
    print(f"[ OK ] Tenant '{tenant_name}' enviado com sucesso para o Firestore!")
    return True

def load_tenant_from_firestore(tenant_name):
    """
    Carrega o contexto de um tenant diretamente do Firestore e injeta nas variáveis de ambiente.
    """
    db = init_firebase()
    tenant_slug = tenant_name.lower().replace(" ", "_")
    
    doc_ref = db.collection("tenants").document(tenant_slug)
    doc = doc_ref.get()
    
    if not doc.exists:
        raise ValueError(
            f"Tenant '{tenant_name}' não localizado no Firestore.\n"
            f"Você pode fazer o upload da configuração local rodando: python cloud_gateway.py upload \"{tenant_name}\""
        )
        
    data = doc.to_dict()
    config = data.get("config", {})
    env_vars = data.get("env", {})
    
    # Achatar o config e injetar com prefixo SEA_ (compatibilidade NotFair)
    from load_context import flatten_dict
    flat_config = flatten_dict(config, parent_key="SEA")
    
    for key, val in flat_config.items():
        os.environ[key.upper()] = val
        
    # Injetar variáveis do .env
    for key, val in env_vars.items():
        os.environ[key] = val
        
    print(f"[CLOUD] Contexto do Tenant '{tenant_name}' carregado do Firestore e injetado com sucesso.")
    return config

if __name__ == "__main__":
    # Suporte a CLI rápida para bootstrap
    if len(sys.argv) > 2 and sys.argv[1] == "upload":
        tenant = sys.argv[2]
        try:
            upload_tenant_to_firestore(tenant)
        except Exception as e:
            print(f"[ERRO] Falha no upload: {e}")
    elif len(sys.argv) > 2 and sys.argv[1] == "test":
        tenant = sys.argv[2]
        try:
            print(f"[*] Testando leitura do Firestore para: {tenant}...")
            cfg = load_tenant_from_firestore(tenant)
            print("Configurações lidas com sucesso. Chave Exemplo SEA_TENANT_NAME:", os.environ.get("SEA_TENANT_NAME"))
        except Exception as e:
            print(f"[ERRO] Falha no teste: {e}")
    else:
        print("Uso:")
        print("  python cloud_gateway.py upload \"NomeDoTenant\" - Faz upload das configs locais para a nuvem")
        print("  python cloud_gateway.py test \"NomeDoTenant\"   - Testa conexão e leitura da nuvem")
