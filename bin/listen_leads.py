import time
import sys
import io
from pathlib import Path

# Força stdout para UTF-8 para evitar UnicodeEncodeError no terminal do Windows (cp1252)
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Ajustar sys.path para importar o cloud_gateway
sys.path.append(str(Path(__file__).parent))

from cloud_gateway import init_firebase

def format_lead(doc_id, lead_data):
    """
    Formata os dados do lead para exibição.
    """
    name = lead_data.get("name", "N/A")
    email = lead_data.get("email", "N/A")
    phone = lead_data.get("phone", "N/A")
    message = lead_data.get("message", "")
    created_at = lead_data.get("createdAt", "N/A")
    tenant = lead_data.get("tenant", "N/A")
    
    return (
        f"ID: {doc_id}\n"
        f"  Cliente (Tenant): {tenant}\n"
        f"  Nome:             {name}\n"
        f"  E-mail:           {email}\n"
        f"  Telefone:         {phone}\n"
        f"  Mensagem:         {message}\n"
        f"  Data de Cadastro: {created_at}\n"
        f"{'-'*60}"
    )

def list_leads(tenant_name=None):
    """
    Lista todos os leads gravados no Firestore.
    Opcionalmente filtra por um tenant_name específico.
    """
    db = init_firebase()
    
    print("[*] Conectando ao Firestore e listando leads...")
    query = db.collection("leads")
    
    if tenant_name:
        tenant_slug = tenant_name.lower().replace(" ", "_")
        query = query.where("tenant", "==", tenant_slug)
        print(f"[*] Filtrando leads para o tenant: {tenant_slug}")
        
    # Ordenar por data (createdAt) decrescente
    # Obs: Se não houver índice criado para essa ordenação de múltiplos campos,
    # fazemos a ordenação localmente após obter os documentos para evitar erros 400.
    docs = query.get()
    
    leads = []
    for doc in docs:
        leads.append((doc.id, doc.to_dict()))
        
    # Ordena localmente pela data decrescente
    leads.sort(key=lambda x: x[1].get("createdAt", ""), reverse=True)
    
    if not leads:
        print("[AVISO] Nenhum lead encontrado no banco Firestore.")
        return
        
    print(f"\n[ OK ] Foram localizados {len(leads)} leads no banco:\n")
    print("=" * 60)
    for doc_id, lead_data in leads:
        print(format_lead(doc_id, lead_data))
    print("=" * 60)

def watch_leads(interval_seconds=5):
    """
    Monitora novos leads via polling da REST API do Firestore a cada N segundos.
    
    Usa polling em vez de on_snapshot (gRPC streaming) para evitar o erro
    'Regional Access Boundary FAILED_PRECONDITION' em ambientes com restrições
    de acesso de Service Account no GCP.
    
    Parâmetros:
        interval_seconds: Intervalo de polling em segundos (padrão: 5s).
    """
    import requests as _requests
    
    FIRESTORE_REST_URL = (
        "https://firestore.googleapis.com/v1/projects/seafeet-starken-core"
        "/databases/(default)/documents/leads"
        "?key=AIzaSyBzrCiUVyrbutrgwBHcxPf2mWIjWqOqBGA"
    )
    
    print(f"[*] Iniciando monitoramento de leads via polling REST (intervalo: {interval_seconds}s)...")
    print("[*] Aguardando novos leads no site... Pressione Ctrl+C para encerrar.\n")
    
    known_ids = set()
    first_run = True

    def fetch_leads_rest():
        """Busca todos os documentos da coleção 'leads' via REST API."""
        try:
            resp = _requests.get(FIRESTORE_REST_URL, timeout=10)
            if resp.status_code != 200:
                print(f"[ERRO] REST API retornou {resp.status_code}: {resp.text[:200]}")
                return []
            data = resp.json()
            return data.get("documents", [])
        except _requests.RequestException as e:
            print(f"[ERRO] Falha na requisição REST: {e}")
            return []

    def parse_doc(doc):
        """Extrai o ID e os campos de um documento REST."""
        doc_id = doc.get("name", "").split("/")[-1]
        fields = doc.get("fields", {})
        return doc_id, {
            "name":      fields.get("name",      {}).get("stringValue", "N/A"),
            "email":     fields.get("email",     {}).get("stringValue", "N/A"),
            "phone":     fields.get("phone",     {}).get("stringValue", "N/A"),
            "message":   fields.get("message",   {}).get("stringValue", ""),
            "tenant":    fields.get("tenant",    {}).get("stringValue", "N/A"),
            "createdAt": fields.get("createdAt", {}).get("stringValue", "N/A"),
        }

    try:
        while True:
            docs = fetch_leads_rest()
            current_ids = set()

            for doc in docs:
                doc_id, lead_data = parse_doc(doc)
                current_ids.add(doc_id)

                if first_run:
                    # Na primeira rodada, apenas registra os IDs existentes sem exibir
                    known_ids.add(doc_id)
                elif doc_id not in known_ids:
                    # Novo lead detectado
                    known_ids.add(doc_id)
                    print("\n[>>> NOVO LEAD CAPTURADO NA NUVEM EM TEMPO REAL! <<<]")
                    print("=" * 60)
                    print(format_lead(doc_id, lead_data))
                    print(f"[*] Aguardando proximo lead (polling a cada {interval_seconds}s)...")

            if first_run:
                print(f"[*] {len(known_ids)} leads pre-existentes carregados. Monitorando novos...")
                first_run = False

            time.sleep(interval_seconds)

    except KeyboardInterrupt:
        print("\n[*] Encerrando monitoramento de leads.")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "list":
            tenant = sys.argv[2] if len(sys.argv) > 2 else None
            list_leads(tenant)
        elif command == "watch":
            watch_leads()
        else:
            print("Comando inválido. Use:")
            print("  python listen_leads.py list [tenant_name] - Lista os leads gravados no Firestore")
            print("  python listen_leads.py watch              - Monitora leads em tempo real")
    else:
        print("Uso:")
        print("  python listen_leads.py list [tenant_name]")
        print("  python listen_leads.py watch")
