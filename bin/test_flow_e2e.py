"""
test_flow_e2e.py
----------------
Script de teste end-to-end para o ecossistema Realizzati Moveis.

Valida:
1. Gravacao de lead no Firestore via REST API (replica exata do LeadForm.tsx do frontend)
2. Leitura do lead salvo via Admin SDK (Firebase Admin)
3. Relatorio dos eventos GTM esperados no dataLayer

Uso:
    python skills/NotFair/bin/test_flow_e2e.py
"""

import sys
import io
import json
import time
import requests
from datetime import datetime
from pathlib import Path

# Forca stdout UTF-8 (compatibilidade Windows cp1252)
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Adiciona o diretório bin ao path para importar cloud_gateway
sys.path.append(str(Path(__file__).parent))
from cloud_gateway import init_firebase

# =============================================================================
# CONFIGURACOES DO TESTE
# =============================================================================
FIRESTORE_REST_URL = (
    "https://firestore.googleapis.com/v1/projects/seafeet-starken-core"
    "/databases/(default)/documents/leads"
    "?key=AIzaSyBzrCiUVyrbutrgwBHcxPf2mWIjWqOqBGA"
)
TENANT = "realizzati_moveis"
TIMESTAMP = datetime.utcnow().isoformat() + "Z"

TEST_LEAD = {
    "name":    "Carlos Silva GTM E2E Test",
    "phone":   "(47) 99123-4567",
    "email":   "carlos.gtm.e2e@realizzati-test.com",
    "message": "Teste de integracao GTM + Firebase - Script automatizado",
}

# Eventos GTM esperados no dataLayer durante o fluxo completo
EXPECTED_GTM_EVENTS = [
    {
        "event": "virtual_pageview",
        "page_path": "/",
        "page_title": "Home",
        "descricao": "Disparo ao carregar a Home (RouteTracker no App.tsx)"
    },
    {
        "event": "cta_click",
        "cta_label": "Solicitar Estudo de Viabilidade",
        "cta_location": "hero",
        "descricao": "Clique no botao CTA da secao Hero"
    },
    {
        "event": "lead_submit_success",
        "user_data": {
            "email": TEST_LEAD["email"],
            "phone": TEST_LEAD["phone"],
            "name":  TEST_LEAD["name"],
        },
        "descricao": "Conversao disparada no ThankYou.tsx (Enhanced Conversions)"
    },
    {
        "event": "virtual_pageview",
        "page_path": "/obrigado",
        "page_title": "Obrigado",
        "descricao": "Disparo ao navegar para /obrigado (RouteTracker)"
    },
    {
        "event": "whatsapp_click",
        "whatsapp_url": "https://wa.me/554733084390?text=...",
        "descricao": "Redirecionamento automatico ou clique no botao WhatsApp"
    }
]

def divider(char="=", width=65):
    print(char * width)

def print_section(title):
    divider()
    print(f"  {title}")
    divider()

# =============================================================================
# TESTE 1: Gravacao via REST API (replica o LeadForm.tsx)
# =============================================================================
def test_rest_api_lead_capture():
    print_section("TESTE 1: Gravacao de Lead via REST API (replica do Frontend)")
    print(f"  Tenant:    {TENANT}")
    print(f"  Nome:      {TEST_LEAD['name']}")
    print(f"  E-mail:    {TEST_LEAD['email']}")
    print(f"  Telefone:  {TEST_LEAD['phone']}")
    print(f"  Mensagem:  {TEST_LEAD['message']}")
    print(f"  Timestamp: {TIMESTAMP}")
    divider("-")

    payload = {
        "fields": {
            "tenant":    {"stringValue": TENANT},
            "name":      {"stringValue": TEST_LEAD["name"]},
            "phone":     {"stringValue": TEST_LEAD["phone"]},
            "email":     {"stringValue": TEST_LEAD["email"]},
            "message":   {"stringValue": TEST_LEAD["message"]},
            "createdAt": {"stringValue": TIMESTAMP},
        }
    }

    try:
        response = requests.post(
            FIRESTORE_REST_URL,
            headers={"Content-Type": "application/json"},
            data=json.dumps(payload),
            timeout=15,
        )
        if response.status_code in (200, 201):
            doc = response.json()
            doc_name = doc.get("name", "")
            doc_id = doc_name.split("/")[-1] if doc_name else "N/A"
            print(f"  [OK] Lead gravado com sucesso!")
            print(f"       Document ID: {doc_id}")
            print(f"       Status HTTP: {response.status_code}")
            return doc_id
        else:
            print(f"  [ERRO] Falha ao gravar lead via REST API.")
            print(f"         Status HTTP: {response.status_code}")
            print(f"         Resposta:    {response.text[:500]}")
            return None
    except requests.RequestException as e:
        print(f"  [ERRO] Excecao na requisicao REST: {e}")
        return None

# =============================================================================
# TESTE 2: Leitura do lead via Admin SDK (firebase-admin)
# =============================================================================
def test_admin_sdk_read(doc_id):
    print_section("TESTE 2: Leitura do Lead via Admin SDK (Firebase Admin)")
    if not doc_id:
        print("  [SKIP] Nenhum document ID disponivel (Teste 1 falhou).")
        return False

    print(f"  Buscando documento: {doc_id}")
    divider("-")

    try:
        db = init_firebase()
        doc_ref = db.collection("leads").document(doc_id)
        # Pequena espera para garantir consistencia eventual do Firestore
        time.sleep(1)
        snapshot = doc_ref.get()

        if snapshot.exists:
            data = snapshot.to_dict()
            print(f"  [OK] Documento encontrado no Firestore!")
            print(f"       Tenant:    {data.get('tenant', 'N/A')}")
            print(f"       Nome:      {data.get('name', 'N/A')}")
            print(f"       E-mail:    {data.get('email', 'N/A')}")
            print(f"       Telefone:  {data.get('phone', 'N/A')}")
            print(f"       Mensagem:  {data.get('message', 'N/A')}")
            print(f"       CreatedAt: {data.get('createdAt', 'N/A')}")

            # Valida os campos
            ok = (
                data.get("name")    == TEST_LEAD["name"] and
                data.get("email")   == TEST_LEAD["email"] and
                data.get("phone")   == TEST_LEAD["phone"] and
                data.get("tenant")  == TENANT
            )
            if ok:
                print("\n  [PASS] Todos os campos do lead estao corretos!")
            else:
                print("\n  [FAIL] Algum campo do lead nao corresponde ao esperado.")
            return ok
        else:
            print(f"  [ERRO] Documento {doc_id} nao encontrado no Firestore.")
            return False
    except Exception as e:
        print(f"  [ERRO] Excecao ao ler via Admin SDK: {e}")
        return False

# =============================================================================
# TESTE 3: Relatorio dos eventos GTM esperados no dataLayer
# =============================================================================
def test_gtm_datalayer_report():
    print_section("TESTE 3: Relatorio de Eventos GTM Esperados no dataLayer")
    print("  Os eventos abaixo devem ser validados manualmente via GTM Preview")
    print("  ou DevTools > Console > window.dataLayer no navegador:")
    divider("-")

    all_ok = True
    for i, evento in enumerate(EXPECTED_GTM_EVENTS, 1):
        event_name = evento.get("event", "N/A")
        descricao  = evento.pop("descricao", "")
        print(f"\n  Evento #{i}: '{event_name}'")
        print(f"  Descricao:  {descricao}")
        print(f"  Payload esperado:")
        payload_clean = {k: v for k, v in evento.items()}
        for k, v in payload_clean.items():
            print(f"    {k}: {json.dumps(v, ensure_ascii=False)}")

    divider("-")
    print("\n  Para inspecionar o dataLayer ao vivo:")
    print("    1. Abra http://localhost:8080/ no Chrome")
    print("    2. DevTools > Console")
    print("    3. Digite: JSON.stringify(window.dataLayer, null, 2)")
    print("    4. Ou use GTM Preview: https://tagmanager.google.com/")

# =============================================================================
# TESTE 4: Verificar total de leads no Firestore
# =============================================================================
def test_total_leads():
    print_section("TESTE 4: Contagem Total de Leads no Firestore")
    try:
        db = init_firebase()
        docs = db.collection("leads").where("tenant", "==", TENANT).get()
        total = len(list(docs))
        print(f"  [OK] Total de leads do tenant '{TENANT}': {total}")
        return total
    except Exception as e:
        print(f"  [ERRO] Nao foi possivel contar os leads: {e}")
        return 0

# =============================================================================
# MAIN
# =============================================================================
if __name__ == "__main__":
    print("\n")
    divider("*")
    print("  TESTE END-TO-END - ECOSSISTEMA REALIZZATI MOVEIS")
    print("  GTM Tageamento + Firebase Firestore Lead Capture")
    divider("*")
    print(f"  Inicio: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    # Roda os testes em sequencia
    doc_id   = test_rest_api_lead_capture()
    print()
    sdk_ok   = test_admin_sdk_read(doc_id)
    print()
    test_gtm_datalayer_report()
    print()
    total    = test_total_leads()
    print()

    # Resultado final
    divider("*")
    print("  RESULTADO FINAL")
    divider("*")
    print(f"  Teste 1 (REST API):     {'[PASS]' if doc_id else '[FAIL]'}")
    print(f"  Teste 2 (Admin SDK):    {'[PASS]' if sdk_ok else '[FAIL]'}")
    print(f"  Teste 3 (GTM Report):   [MANUAL - ver instrucoes acima]")
    print(f"  Teste 4 (Total Leads):  {total} leads no Firestore")
    divider("*")
    print()
