import os
import sys
import json
import requests
from pathlib import Path

# Paths to credentials
ENV_PATH = Path("C:/dev/tenants/realizzati_moveis/config/realizzati_moveis/.env")
ACT_ID = "act_356351353346277"
API_VERSION = "v20.0"

# Load Meta API Token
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

if not ACCESS_TOKEN:
    print("[!] META_MARKETING_API_ACCESS_TOKEN not found.")
    sys.exit(1)

def get(endpoint, params=None):
    if params is None:
        params = {}
    params["access_token"] = ACCESS_TOKEN
    url = f"https://graph.facebook.com/{API_VERSION}/{endpoint}"
    try:
        r = requests.get(url, params=params, timeout=15)
        if r.status_code != 200:
            return None
        return r.json()
    except Exception:
        return None

def main():
    print("[*] Buscando todas as campanhas do ad account...")
    res = get(f"{ACT_ID}/campaigns", {"fields": "id,name,status,objective,daily_budget,lifetime_budget,bid_strategy", "limit": 100})
    if not res:
        print("[!] Erro ao buscar campanhas.")
        return
        
    campaigns = res.get("data", [])
    
    target_names = [
        "[Realizzati] [Prospecção] [Conversão-LP]",
        "[Realizzati] [Prospecção] [WhatsApp-Direct]"
    ]
    
    matched_campaigns = []
    for c in campaigns:
        name = c.get("name")
        if any(t.lower() in name.lower() for t in target_names):
            matched_campaigns.append(c)
            
    if not matched_campaigns:
        print("[!] Nenhuma campanha com os nomes especificados foi encontrada.")
        print("Campanhas disponíveis no Meta Ads:")
        for c in campaigns[:15]:
            print(f" - {c.get('name')} (Status: {c.get('status')})")
        return
        
    print(f"[OK] Encontradas {len(matched_campaigns)} campanhas correspondentes:\n")
    
    for c in matched_campaigns:
        c_id = c.get("id")
        c_name = c.get("name")
        c_status = c.get("status")
        c_objective = c.get("objective")
        c_budget = c.get("daily_budget") or c.get("lifetime_budget") or "Sob consulta (CBO desativado/AdSet Budget)"
        
        print("=" * 60)
        print(f"CAMPANHA: {c_name}")
        print(f"ID: {c_id}")
        print(f"Status: {c_status}")
        print(f"Objetivo: {c_objective}")
        print(f"Orçamento da Campanha: {c_budget}")
        print("=" * 60)
        
        # Buscar Ad Sets dessa campanha
        print("[*] Buscando conjuntos de anúncios (Ad Sets)...")
        adsets_res = get(f"{c_id}/adsets", {"fields": "id,name,status,daily_budget,lifetime_budget,targeting,optimization_goal"})
        adsets = adsets_res.get("data", []) if adsets_res else []
        
        if not adsets:
            print("  Nenhum conjunto de anúncios encontrado para esta campanha.")
        else:
            for adset in adsets:
                adset_id = adset.get("id")
                adset_name = adset.get("name")
                adset_status = adset.get("status")
                adset_opt = adset.get("optimization_goal")
                adset_budget = adset.get("daily_budget") or adset.get("lifetime_budget") or "Herdado da Campanha (CBO)"
                
                print(f"\n  • CONJUNTO: {adset_name} ({adset_status})")
                print(f"    ID: {adset_id}")
                print(f"    Otimização: {adset_opt}")
                print(f"    Orçamento: {adset_budget}")
                
                # Mostrar detalhes resumidos de direcionamento
                targeting = adset.get("targeting", {})
                geo = targeting.get("geo_locations", {}).get("regions", []) or targeting.get("geo_locations", {}).get("cities", [])
                geo_names = [g.get("name") for g in geo] if geo else ["Não especificado (Brasil/Padrão)"]
                genders = targeting.get("genders", "Todos")
                age_min = targeting.get("age_min", "18")
                age_max = targeting.get("age_max", "65+")
                print(f"    Direcionamento: Local={geo_names} | Idade={age_min}-{age_max} | Gêneros={genders}")
                
                # Buscar Ads desse Ad Set
                ads_res = get(f"{adset_id}/ads", {"fields": "id,name,status,creative"})
                ads = ads_res.get("data", []) if ads_res else []
                
                if not ads:
                    print("    Anúncios: Nenhum anúncio encontrado.")
                else:
                    print("    Anúncios ativos/pausados no conjunto:")
                    for ad in ads:
                        ad_name = ad.get("name")
                        ad_status = ad.get("status")
                        print(f"      - {ad_name} ({ad_status})")
        print("\n")

if __name__ == "__main__":
    main()
