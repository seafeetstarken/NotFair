import os
import sys
import json
import argparse
from pathlib import Path
from googleapiclient.discovery import build
from google.oauth2 import service_account

# Setup sys.path to find other modules in the same directory
sys.path.append(str(Path(__file__).parent))
from cloud_gateway import get_service_account_path

# Target configurations
DEFAULT_ACCOUNT_ID = "6362638098"       # Seafeet Starken Hub
DEFAULT_CONTAINER_ID = "256451630"     # Realizzati Móveis
TEMPLATE_FILENAME = "gtm_container_template.json"

def clean_payload(data, allowed_keys):
    return {k: v for k, v in data.items() if k in allowed_keys}

def deploy_gtm_container(tenant_name=None, account_id=None, container_id=None, publish=False):
    target_account = account_id or DEFAULT_ACCOUNT_ID
    target_container = container_id or DEFAULT_CONTAINER_ID
    
    if tenant_name:
        print(f"[*] Carregando contexto do tenant '{tenant_name}' para buscar configurações do GTM...")
        from load_context import load_tenant_context
        try:
            config = load_tenant_context(tenant_name)
            gtm_config = config.get("platforms", {}).get("gtm", {})
            if "account_id" in gtm_config:
                target_account = gtm_config["account_id"]
            if "container_id" in gtm_config:
                target_container = gtm_config["container_id"]
            print(f"  [ OK ] Configurações do GTM carregadas: Conta={target_account}, Container={target_container}")
        except Exception as e:
            print(f"  [AVISO] Não foi possível carregar contexto do tenant: {e}. Usando padrões.")

    cred_path = get_service_account_path()
    if not cred_path:
        print("[ERRO] Arquivo JSON de credenciais da Service Account não localizado.")
        sys.exit(1)
        
    print(f"[*] Carregando credenciais de: {cred_path.name}")
    scopes = [
        "https://www.googleapis.com/auth/tagmanager.edit.containers",
        "https://www.googleapis.com/auth/tagmanager.edit.containerversions",
        "https://www.googleapis.com/auth/tagmanager.publish"
    ]
    creds = service_account.Credentials.from_service_account_file(str(cred_path), scopes=scopes)
    service = build('tagmanager', 'v2', credentials=creds)
    
    container_path = f"accounts/{target_account}/containers/{target_container}"
    
    # 1. Obter ou Criar Workspace
    print(f"[*] Buscando workspaces para o container {container_path}...")
    try:
        workspaces_res = service.accounts().containers().workspaces().list(parent=container_path).execute()
        workspaces = workspaces_res.get("workspace", [])
        
        # Preferir "Default Workspace" ou criar um novo se não houver workspaces
        workspace_path = None
        for ws in workspaces:
            if ws.get("name") == "Default Workspace":
                workspace_path = ws.get("path")
                print(f"  [ OK ] Usando workspace existente: '{ws.get('name')}' em {workspace_path}")
                break
                
        if not workspace_path and workspaces:
            workspace_path = workspaces[0].get("path")
            print(f"  [ OK ] Usando primeiro workspace disponível: '{workspaces[0].get('name')}' em {workspace_path}")
            
        if not workspace_path:
            # Criar novo workspace
            print("[*] Criando novo workspace 'NotFair Auto Workspace'...")
            ws_body = {"name": "NotFair Auto Workspace", "description": "Criado programaticamente via NotFair CLI"}
            new_ws = service.accounts().containers().workspaces().create(parent=container_path, body=ws_body).execute()
            workspace_path = new_ws.get("path")
            print(f"  [ OK ] Workspace criado em {workspace_path}")
            
    except Exception as e:
        print(f"[ERRO] Falha ao gerenciar workspace: {e}")
        sys.exit(1)
        
    # 2. Carregar template JSON
    project_root = Path(__file__).resolve().parent.parent.parent.parent
    template_path = project_root / TEMPLATE_FILENAME
    
    if not template_path.exists():
        print(f"[ERRO] Arquivo de template '{TEMPLATE_FILENAME}' não encontrado na raiz do projeto ({template_path}).")
        sys.exit(1)
        
    print(f"[*] Carregando template de: {template_path}")
    with open(template_path, "r", encoding="utf-8") as f:
        template_data = json.load(f)
        
    container_version = template_data.get("containerVersion", {})
    template_variables = container_version.get("variable", [])
    template_triggers = container_version.get("trigger", [])
    template_tags = container_version.get("tag", [])
    
    print(f"  - Carregados do Template: {len(template_variables)} variáveis, {len(template_triggers)} acionadores, {len(template_tags)} tags.")
    
    # 2b. Substituir Pixel ID dinâmico do tenant se disponível
    pixel_id = None
    if tenant_name:
        try:
            pixel_id = config.get("platforms", {}).get("meta_ads", {}).get("pixel_id")
        except Exception:
            pass
            
    if pixel_id:
        print(f"[*] Injetando Pixel ID '{pixel_id}' do tenant '{tenant_name}' nas variáveis...")
        for var in template_variables:
            if var.get("name") == "Meta Pixel ID":
                for param in var.get("parameter", []):
                    if param.get("key") == "value":
                        param["value"] = str(pixel_id)
                        print(f"  [ OK ] Variável 'Meta Pixel ID' atualizada com: {pixel_id}")
    
    # 3. Listar recursos existentes no Workspace (para limpeza e prevenção de duplicatas)
    print("[*] Mapeando recursos existentes no Workspace...")
    existing_vars = service.accounts().containers().workspaces().variables().list(parent=workspace_path).execute().get("variable", [])
    existing_triggers = service.accounts().containers().workspaces().triggers().list(parent=workspace_path).execute().get("trigger", [])
    existing_tags = service.accounts().containers().workspaces().tags().list(parent=workspace_path).execute().get("tag", [])
    
    existing_vars_by_name = {v.get("name"): v for v in existing_vars}
    existing_triggers_by_name = {t.get("name"): t for t in existing_triggers}
    existing_tags_by_name = {t.get("name"): t for t in existing_tags}
    
    # 3b. Limpar Recursos Existentes que serão implantados (na ordem reversa de dependência)
    print("\n--- [ LIMPANDO RECURSOS ANTES DA IMPLANTAÇÃO ] ---")
    import time
    
    # 1. Deletar Tags existentes que estão no template
    for tag in template_tags:
        name = tag.get("name")
        if name in existing_tags_by_name:
            t_path = existing_tags_by_name[name].get("path")
            print(f"  [-] Removendo tag existente: '{name}'")
            try:
                service.accounts().containers().workspaces().tags().delete(path=t_path).execute()
                time.sleep(1.5)
            except Exception as e:
                print(f"  [AVISO] Falha ao remover tag '{name}': {e}")
                
    # 2. Deletar Acionadores existentes que estão no template
    for trig in template_triggers:
        name = trig.get("name")
        if name in existing_triggers_by_name:
            t_path = existing_triggers_by_name[name].get("path")
            print(f"  [-] Removendo acionador existente: '{name}'")
            try:
                service.accounts().containers().workspaces().triggers().delete(path=t_path).execute()
                time.sleep(1.5)
            except Exception as e:
                print(f"  [AVISO] Falha ao remover acionador '{name}': {e}")
                
    # 3. Deletar Variáveis existentes que estão no template
    for var in template_variables:
        name = var.get("name")
        if name in existing_vars_by_name:
            v_path = existing_vars_by_name[name].get("path")
            print(f"  [-] Removendo variável existente: '{name}'")
            try:
                service.accounts().containers().workspaces().variables().delete(path=v_path).execute()
                time.sleep(1.5)
            except Exception as e:
                print(f"  [AVISO] Falha ao remover variável '{name}': {e}")

    # 4. Implantar Variáveis
    print("\n--- [ PROGRAMANDO VARIÁVEIS ] ---")
    var_allowed = ["name", "type", "parameter", "notes"]
    for var in template_variables:
        name = var.get("name")
        cleaned_body = clean_payload(var, var_allowed)
        print(f"  [+] Criando variável: '{name}'")
        service.accounts().containers().workspaces().variables().create(parent=workspace_path, body=cleaned_body).execute()
        time.sleep(1.5)
        
    # 5. Implantar Acionadores (Triggers)
    print("\n--- [ PROGRAMANDO ACIONADORES ] ---")
    trig_allowed = ["name", "type", "customEventFilter", "filter", "notes"]
    trigger_id_map = {} # De: triggerId template (ex: '101') -> Para: novo triggerId da API GTM
    
    for trig in template_triggers:
        old_id = trig.get("triggerId")
        name = trig.get("name")
        cleaned_body = clean_payload(trig, trig_allowed)
        print(f"  [+] Criando acionador: '{name}'")
        new_trig = service.accounts().containers().workspaces().triggers().create(parent=workspace_path, body=cleaned_body).execute()
        time.sleep(1.5)
        new_id = new_trig.get("triggerId")
        trigger_id_map[old_id] = new_id
        print(f"      - ID Mapeado: {old_id} -> {new_id}")
        
    # 6. Implantar Tags
    print("\n--- [ PROGRAMANDO TAGS ] ---")
    tag_allowed = ["name", "type", "parameter", "firingTriggerId", "blockingTriggerId", "tagFiringOption", "notes"]
    
    for tag in template_tags:
        name = tag.get("name")
        
        # Mapear os acionadores da tag para os novos IDs criados no workspace
        firing_triggers = tag.get("firingTriggerId", [])
        new_firing_triggers = []
        for f_id in firing_triggers:
            # Manter acionadores padrões built-in do GTM (ex: 2147479590 - Initialization)
            if f_id in trigger_id_map:
                new_firing_triggers.append(trigger_id_map[f_id])
            else:
                new_firing_triggers.append(f_id)
                
        tag["firingTriggerId"] = new_firing_triggers
        cleaned_body = clean_payload(tag, tag_allowed)
        print(f"  [+] Criando tag: '{name}' (Disparadores: {new_firing_triggers})")
        service.accounts().containers().workspaces().tags().create(parent=workspace_path, body=cleaned_body).execute()
        time.sleep(1.5)
        
    print("\n[ OK ] Implantação concluída com sucesso no workspace!")
    
    # 7. Criar Versão e Publicar (se requisitado)
    if publish:
        print("\n--- [ COMPILANDO E PUBLICANDO VERSÃO ] ---")
        print("[*] Criando nova versão do container...")
        version_body = {
            "name": "NotFair Auto Tagging v1.0",
            "description": "Tagging automático para GA4/Enhanced Conversions gerado programaticamente via NotFair."
        }
        try:
            ver_res = service.accounts().containers().workspaces().create_version(path=workspace_path, body=version_body).execute()
            container_version = ver_res.get("containerVersion", {})
            version_id = container_version.get("containerVersionId")
            version_path = container_version.get("path")
            print(f"  [ OK ] Versão {version_id} gerada com sucesso em: {version_path}")
            
            print("[*] Publicando versão no ar...")
            pub_res = service.accounts().containers().versions().publish(path=version_path).execute()
            print(f"  [ OK ] Versão {version_id} publicada com sucesso! O site já está tageado e ativo na nuvem.")
        except Exception as e:
            print(f"[ERRO] Falha ao criar/publicar versão: {e}")
            sys.exit(1)
            
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="GTM Automator Deployer - NotFair Ecosystem")
    parser.add_argument("--tenant", help="Nome do tenant para carregar configurações dinâmicas")
    parser.add_argument("--account", help="GTM Account ID (sobrescreve config do tenant)")
    parser.add_argument("--container", help="GTM Container ID (sobrescreve config do tenant)")
    parser.add_argument("--publish", action="store_true", help="Cria versão e publica as alterações no ar")
    
    args = parser.parse_args()
    deploy_gtm_container(
        tenant_name=args.tenant,
        account_id=args.account,
        container_id=args.container,
        publish=args.publish
    )
