import os
import sys
import json
from pathlib import Path

# Ajustar sys.path para garantir importação do cloud_gateway no mesmo diretório
sys.path.append(str(Path(__file__).parent))

def flatten_dict(d, parent_key='', sep='_'):
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        elif isinstance(v, list):
            items.append((new_key, json.dumps(v)))
        else:
            items.append((new_key, str(v) if v is not None else ""))
    return dict(items)

def load_tenant_context(tenant_name, base_tenants_dir="C:/dev/tenants"):
    """
    Carrega o contexto de um tenant (cliente) específico:
    1. Dinamicamente da nuvem (Firestore) se SEA_MODE=CLOUD ou se os arquivos locais estiverem ausentes.
    2. Achatando o config.json em variáveis de ambiente prefixed por SEA_*
    3. Injetando segredos do arquivo .env nas variáveis de ambiente globais.
    """
    tenant_slug = tenant_name.lower().replace(" ", "_")
    base_path = Path(base_tenants_dir) / tenant_name
    config_path = base_path / "config" / tenant_name / "config.json"
    env_path = base_path / "config" / tenant_name / ".env"

    # Verificar se devemos usar o carregamento via nuvem
    use_cloud = os.environ.get("SEA_MODE") == "CLOUD"
    
    if not use_cloud and not config_path.exists():
        # Se não existe config local, mas a chave do Firebase está presente, ativa o modo Cloud
        try:
            from cloud_gateway import get_service_account_path
            if get_service_account_path():
                use_cloud = True
        except ImportError:
            pass

    if use_cloud:
        try:
            from cloud_gateway import load_tenant_from_firestore
            return load_tenant_from_firestore(tenant_name)
        except Exception as e:
            print(f"[AVISO/CLOUD] Falha ao carregar do Firestore: {e}")
            if not config_path.exists():
                raise FileNotFoundError(
                    f"Não foi possível carregar o tenant '{tenant_name}' localmente "
                    f"nem via nuvem (Firestore): {e}"
                )
            print("[INFO] Fazendo fallback para carregamento local...")

    if not config_path.exists():
        raise FileNotFoundError(f"Configuração do tenant '{tenant_name}' não localizada em: {config_path}")

    # 1. Carrega e achata o config.json
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)
        flat_config = flatten_dict(config, parent_key="SEA")
        for key, val in flat_config.items():
            os.environ[key.upper()] = val

    # 2. Carrega as variáveis do .env
    if env_path.exists():
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip().strip("'").strip('"')
                    os.environ[key] = val

    print(f"Contexto do Tenant '{tenant_name}' injetado com sucesso no ambiente.")
    return config

if __name__ == "__main__":
    # Teste de importação e sanidade
    import sys
    if len(sys.argv) > 1:
        load_tenant_context(sys.argv[1])
