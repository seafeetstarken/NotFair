import time
import sys
from pathlib import Path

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

def watch_leads():
    """
    Abre um escutador em tempo real (Snapshot Listener) na coleção 'leads'.
    Imprime novos leads no console à medida que são cadastrados.
    """
    db = init_firebase()
    
    print("[*] Iniciando escutador em tempo real (Real-time Watch) para leads...")
    print("[*] Aguardando novos leads no site... Pressione Ctrl+C para encerrar.\n")
    
    # Callback chamado a cada alteração na coleção
    def on_snapshot(col_snapshot, changes, read_time):
        for change in changes:
            # Rastreia apenas novos documentos adicionados a partir do início do script
            if change.type.name == 'ADDED':
                doc = change.document
                data = doc.to_dict()
                
                # Exibe o novo lead recebido
                print("\n🔔 NOVO LEAD CAPTURADO NA NUVEM EM TEMPO REAL!")
                print("=" * 60)
                print(format_lead(doc.id, data))
                print("Aguardando próximo lead...")
                
    col_query = db.collection("leads")
    
    # Inicializa o escutador
    query_watch = col_query.on_snapshot(on_snapshot)
    
    # Mantém o script rodando
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[*] Encerrando escutador em tempo real.")
        query_watch.unsubscribe()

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
