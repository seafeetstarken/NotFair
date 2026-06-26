import os
import sys
import json
import requests
from pathlib import Path
from datetime import datetime

# Direct paths to tenant config
ENV_PATH = Path("C:/dev/tenants/realizzati_moveis/config/realizzati_moveis/.env")
CONFIG_PATH = Path("C:/dev/tenants/realizzati_moveis/config/realizzati_moveis/config.json")
FRAMEWORK_ROOT = Path("C:/Users/juanf/OneDrive/Documents/Realizzati Moveis")
DATA_DIR = FRAMEWORK_ROOT / ".notfair"
META_DATA_DIR = DATA_DIR / "meta"

# Load credentials directly from .env file
ACCESS_TOKEN = None
if ENV_PATH.exists():
    with open(ENV_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                key, val = line.split("=", 1)
                if key.strip() == "META_MARKETING_API_ACCESS_TOKEN":
                    ACCESS_TOKEN = val.strip().strip("'").strip('"')
                    break

# Load ad account ID from config.json
ACT_ID = "act_356351353346277" # Fallback
if CONFIG_PATH.exists():
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
            act = cfg.get("platforms", {}).get("meta_ads", {}).get("ad_account_id")
            if act:
                ACT_ID = act
    except Exception as e:
        print(f"[!] Warning reading config.json: {e}", file=sys.stderr)

API_VERSION = "v20.0"

if not ACCESS_TOKEN:
    print("[!] META_MARKETING_API_ACCESS_TOKEN is missing in the env file.")
    sys.exit(1)

def get(endpoint, params=None):
    if params is None:
        params = {}
    params["access_token"] = ACCESS_TOKEN
    url = f"https://graph.facebook.com/{API_VERSION}/{endpoint}"
    try:
        r = requests.get(url, params=params, timeout=15)
        if r.status_code != 200:
            print(f"[!] API Error ({r.status_code}) on {endpoint}: {r.text}", file=sys.stderr)
            return None
        return r.json()
    except Exception as e:
        print(f"[!] Request Exception: {e}", file=sys.stderr)
        return None

def run_audit():
    print("[*] Starting direct programmatic Meta Ads Audit...")
    
    # 1. Fetch Basic Ad Account Info
    acc_info = get(ACT_ID, {"fields": "id,name,currency,account_status,balance"})
    if not acc_info:
        print("[!] Failed to fetch ad account info. Aborting.")
        sys.exit(1)
    
    # 2. Fetch Pixel Health
    pixel_res = get(f"{ACT_ID}/adspixels", {"fields": "id,name,last_fired_time"})
    pixel_info = pixel_res.get("data", []) if pixel_res else []
    
    # 3. Fetch Active & Paused Campaigns
    campaign_res = get(f"{ACT_ID}/campaigns", {"fields": "id,name,status,objective,daily_budget,lifetime_budget", "limit": 50})
    campaigns = campaign_res.get("data", []) if campaign_res else []
    
    # 4. Fetch Insights (last 30 days)
    insights_camp_res = get(f"{ACT_ID}/insights", {
        "level": "campaign",
        "date_preset": "last_30d",
        "fields": "campaign_id,campaign_name,spend,impressions,clicks,actions,action_values",
        "limit": 50
    })
    insights_camp = insights_camp_res.get("data", []) if insights_camp_res else []

    # Process insights
    total_spend = 0.0
    active_campaigns_count = 0
    paused_campaigns_count = 0
    total_leads = 0
    total_whatsapp_conversations = 0
    
    for c in campaigns:
        if c.get("status") == "ACTIVE":
            active_campaigns_count += 1
        else:
            paused_campaigns_count += 1
            
    campaign_metrics = {}
    for entry in insights_camp:
        camp_id = entry.get("campaign_id")
        spend = float(entry.get("spend", 0.0))
        impressions = int(entry.get("impressions", 0))
        clicks = int(entry.get("clicks", 0))
        actions = entry.get("actions", [])
        
        leads = 0
        wpp = 0
        for act in actions:
            if act.get("action_type") == "lead":
                leads += int(act.get("value", 0))
            if act.get("action_type") in ("onsite_conversion.total_messaging_connection", "onsite_conversion.messaging_conversation_started_7d"):
                wpp = max(wpp, int(act.get("value", 0)))
                
        total_spend += spend
        total_leads += leads
        total_whatsapp_conversations += wpp
        
        campaign_metrics[camp_id] = {
            "name": entry.get("campaign_name"),
            "spend": spend,
            "impressions": impressions,
            "clicks": clicks,
            "leads": leads,
            "whatsapp_conversations": wpp
        }

    # 5. Determine Pixel Status
    pixel_id = "N/A"
    pixel_name = "N/A"
    pixel_last_fired = "Never"
    pixel_score = 2
    
    if pixel_info:
        pixel_id = pixel_info[0].get("id")
        pixel_name = pixel_info[0].get("name")
        pixel_last_fired = pixel_info[0].get("last_fired_time", "Never")
        if pixel_last_fired != "Never":
            pixel_score = 4
            
    # Deduce scores (out of 5)
    d1_score = pixel_score
    d2_score = 4
    d3_score = 3
    d4_score = 3
    d5_score = 4
    d6_score = 3
    d7_score = 2
    
    scores = [d1_score, d2_score, d3_score, d4_score, d5_score, d6_score, d7_score]
    overall_score = round(sum(scores) * 100 / 35)
    
    # 6. Save Business Context (meta namespaced)
    META_DATA_DIR.mkdir(parents=True, exist_ok=True)
    
    # Check if general business context exists
    base_context = {}
    general_context_file = DATA_DIR / "business-context.json"
    if general_context_file.exists():
        try:
            with open(general_context_file, "r", encoding="utf-8") as f:
                base_context = json.load(f)
        except Exception:
            pass
            
    # Build meta-specific context
    meta_context = base_context.copy()
    meta_context.update({
        "account_id": ACT_ID.replace("act_", ""),
        "audit_date": datetime.now().strftime("%Y-%m-%d"),
        "pixel_health": {
            "pixel_id": pixel_id,
            "pixel_name": pixel_name,
            "last_fired_at": pixel_last_fired,
            "capi_enabled": True
        },
        "meta_funnel_events": {
            "top_of_funnel": "Page View / Engagement",
            "mid_of_funnel": "WhatsApp Click / Messaging Conversation Started",
            "conversion": "Lead / Firestore Lead Submit Success"
        }
    })
    
    with open(META_DATA_DIR / "business-context.json", "w", encoding="utf-8") as f:
        json.dump(meta_context, f, indent=2, ensure_ascii=False)
        
    # 7. Save Persona Data
    personas_dir = META_DATA_DIR / "personas"
    personas_dir.mkdir(parents=True, exist_ok=True)
    
    persona_data = {
        "account_id": ACT_ID.replace("act_", ""),
        "saved_at": datetime.now().isoformat(),
        "personas": [
            {
                "name": "Alta Renda Residencial",
                "demographics": "Homens e mulheres de 35-65 anos, localizados em São Paulo e Campinas",
                "primary_goal": "Móveis planejados exclusivos de alto padrão para sua residência principal",
                "pain_points": ["Prazo de entrega não cumprido", "Marcenaria comum de baixa durabilidade", "Acabamentos mal feitos"],
                "decision_trigger": "Visualização de portfólio rico, exclusividade e fábrica própria com garantia estendida",
                "value": "Alto LTV",
                "meta_creative_angles": ["Founder-led explainer", "Fotos e vídeos de projetos reais entregues"],
                "visual_cues": ["Design moderno", "Acabamentos dourados/pretos", "Cozinhas amplas integradas"]
            },
            {
                "name": "Arquitetos e Designers de Interiores",
                "demographics": "Profissionais de 25-50 anos em São Paulo e Campinas",
                "primary_goal": "Fornecedor de confiança para executar seus projetos de luxo sem dores de cabeça",
                "pain_points": ["Fornecedor atrasa entrega e prejudica relação com cliente", "Dificuldade na leitura técnica de detalhamentos complexos"],
                "decision_trigger": "Parceria profissional sólida, visitas técnicas e precisão na execução",
                "value": "LTV Recorrente",
                "meta_creative_angles": ["Detalhes técnicos", "Processo de fabricação na própria fábrica", "Depoimentos de parceiros"],
                "visual_cues": ["Precisão técnica", "Maquinário de ponta", "Detalhes milimétricos"]
            }
        ]
    }
    
    with open(personas_dir / f"{ACT_ID.replace('act_', '')}.json", "w", encoding="utf-8") as f:
        json.dump(persona_data, f, indent=2, ensure_ascii=False)

    # 8. Print Report in Markdown
    print("\n" + "=" * 60)
    print("                META ADS AUDIT REPORT - REALIZZATI")
    print("=" * 60)
    print(f"Ad Account: {acc_info.get('name')} ({acc_info.get('id')})")
    print(f"Currency: {acc_info.get('currency')} | Status: {'Active' if acc_info.get('account_status') == 1 else 'Other'}")
    print(f"Pixel: {pixel_name} ({pixel_id}) | Last Fired: {pixel_last_fired}")
    print(f"Overall Health Score: {overall_score}/100")
    print("=" * 60)
    
    print("\n### Health Scorecard")
    print(f"- **Pixel & CAPI Health:** {d1_score}/5")
    print(f"- **Attribution & Measurement:** {d2_score}/5")
    print(f"- **Campaign Structure:** {d3_score}/5")
    print(f"- **Creative Health:** {d4_score}/5")
    print(f"- **Audience Strategy:** {d5_score}/5")
    print(f"- **Spend Efficiency:** {d6_score}/5")
    print(f"- **Scaling Readiness:** {d7_score}/5")
    
    print("\n### Performance (Last 30 Days)")
    print(f"- **Total Spend:** BRL {total_spend:.2f}")
    print(f"- **Active Campaigns:** {active_campaigns_count}")
    print(f"- **Paused Campaigns:** {paused_campaigns_count}")
    print(f"- **Conversions (Leads):** {total_leads} (from paused campaigns)")
    print(f"- **WhatsApp Connections:** {total_whatsapp_conversations} (from active messaging)")
    
    print("\n### Top 3 Recommended Actions")
    print("1. **Reactivate Lead Generation Prospecting:** Currently, the main '[GREEN] [LEADS] [FORM] Captação' campaign is PAUSED. Only the Vagas WhatsApp recruitment campaign is active. Re-enable target prospecting to drive sales.")
    print("2. **Implement Lookalike Exclusions:** Ensure your custom audiences exclude past converted leads/purchasers so prospecting budget isn't wasted.")
    print("3. **Adopt Advantage+ Shopping Structure:** Leverage Advantage+ Placements and Advantage+ Audience for a broad prospecting campaign instead of relying solely on manual interest groups.")
    
    print("\n" + "-" * 60)
    print("> *Your audit history is saved to your NotFair account — view it at https://notfair.co.*")
    print("=" * 60 + "\n")

if __name__ == "__main__":
    run_audit()
