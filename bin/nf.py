import os
import sys
import json
import shutil
import subprocess
from pathlib import Path
from load_context import load_tenant_context

BASE_TENANTS_DIR = "C:/dev/tenants"
FRAMEWORK_ROOT = Path("C:/Users/juanf/OneDrive/Documents/Realizzati Moveis")
AAS_SKILLS_DIR = FRAMEWORK_ROOT / "skills" / "antigravity-awesome-skills" / "skills"
NOTFAIR_ROOT = FRAMEWORK_ROOT / "skills" / "NotFair"

def print_banner():
    print("=" * 60)
    print("         SEAFEETSTARKEN ORCHESTRATION CLI (nf)         ")
    print("=" * 60)

def do_scaffold(tenant_name):
    print(f"[*] Executando Scaffolding para o Tenant: {tenant_name}...")
    ps_script = NOTFAIR_ROOT / "templates" / "new-tenant" / "init_project.ps1"
    if ps_script.exists():
        cmd = ["powershell.exe", "-ExecutionPolicy", "Bypass", "-File", str(ps_script), "-TenantName", tenant_name]
        res = subprocess.run(cmd, capture_output=True, text=True)
        print(res.stdout)
        if res.stderr:
            print("Mensagens do PowerShell:", res.stderr)
    else:
        print("[ERRO] Script de scaffolding init_project.ps1 não encontrado!")

def do_run(tenant_name, skill_name, extra_args):
    print(f"[*] Inicializando contexto Multi-Tenant...")
    try:
        config = load_tenant_context(tenant_name, BASE_TENANTS_DIR)
    except FileNotFoundError as e:
        print(f"[ERRO] {e}")
        sys.exit(1)

    print(f"[*] Buscando a Skill '{skill_name}' nos repositórios...")
    
    # Caminhos de Busca
    # 1. Custom Tenant Skills (Pasta ou arquivo md)
    custom_skill_dir = Path(BASE_TENANTS_DIR) / tenant_name / "skills-custom" / skill_name
    custom_skill_file = Path(BASE_TENANTS_DIR) / tenant_name / "skills-custom" / f"{skill_name}.md"
    
    # 2. General Framework (antigravity-awesome-skills)
    general_skill_dir = AAS_SKILLS_DIR / skill_name
    
    # 3. Local Dispatcher (NotFair skills)
    mapped_skill_name = skill_name
    specific_subdir = None
    if skill_name == "meta-ads-audit":
        specific_subdir = "meta-ads"
        mapped_skill_name = "audit"
    elif skill_name == "google-ads-audit":
        specific_subdir = "google-ads"
        mapped_skill_name = "audit"
    elif skill_name == "meta-ads":
        specific_subdir = "meta-ads"
        mapped_skill_name = "manage"
    elif skill_name == "google-ads":
        specific_subdir = "google-ads"
        mapped_skill_name = "manage"

    notfair_subdirs = [specific_subdir] if specific_subdir else ["google-ads", "meta-ads", "seo", "gemini"]
    notfair_skill_dir = None
    for subdir in notfair_subdirs:
        test_dir = NOTFAIR_ROOT / subdir / mapped_skill_name
        if test_dir.exists():
            notfair_skill_dir = test_dir
            break

    target_skill_path = None
    skill_source = ""
    
    if custom_skill_dir.exists():
        target_skill_path = custom_skill_dir
        skill_source = f"Custom (Tenant: {tenant_name})"
    elif custom_skill_file.exists():
        target_skill_path = custom_skill_file
        skill_source = f"Custom File (Tenant: {tenant_name})"
    elif general_skill_dir.exists():
        target_skill_path = general_skill_dir
        skill_source = "Framework (Awesome Skills)"
    elif notfair_skill_dir and notfair_skill_dir.exists():
        target_skill_path = notfair_skill_dir
        skill_source = "Framework (NotFair Dispatcher)"
        
    if not target_skill_path:
        print(f"[ERRO] Skill '{skill_name}' não encontrada no ecossistema!")
        sys.exit(1)
        
    print(f"  [ OK ] Skill Localizada | Origem: {skill_source}")
    print(f"  [ OK ] Caminho: {target_skill_path}")
    
    # Executa se for um script executável (.py ou contendo run.py/main.py)
    executable_run = None
    if target_skill_path.is_dir():
        for filename in ["main.py", "run.py", f"{skill_name}.py"]:
            test_file = target_skill_path / filename
            if test_file.exists():
                executable_run = test_file
                break
    elif target_skill_path.suffix == ".py":
        executable_run = target_skill_path
                
    if executable_run:
        print(f"[*] Executando motor da skill: {executable_run.name}...")
        cmd = [sys.executable, str(executable_run)] + extra_args
        subprocess.run(cmd)
    else:
        # Se for um playbook Markdown (SKILL.md)
        playbook_path = target_skill_path if target_skill_path.is_file() else target_skill_path / "SKILL.md"
        if playbook_path.exists():
            print(f"[*] A skill é um playbook Markdown. Exibindo cabeçalho e descrição:")
            print("-" * 60)
            with open(playbook_path, "r", encoding="utf-8") as f:
                lines = [f.readline() for _ in range(25)]
                print("".join(lines).strip())
                print("\n... (Abra o arquivo completo no VS Code para executar as instruções)")
            print("-" * 60)
        else:
            print("[AVISO] A pasta da skill está vazia ou não possui um executável padrão.")

def do_validate(tenant_name):
    print(f"[*] Validando configurações do Tenant: {tenant_name}...")
    base_path = Path(BASE_TENANTS_DIR) / tenant_name
    config_path = base_path / "config" / tenant_name / "config.json"
    env_path = base_path / "config" / tenant_name / ".env"

    errors = 0
    warnings = 0
    config = None

    # 1. Validar config.json
    if not config_path.exists():
        print(f"  [ FALHA ] Arquivo config.json não encontrado em: {config_path}")
        errors += 1
    else:
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                
            required_paths = [
                ("tenant.name", ["tenant", "name"]),
                ("tenant.slug", ["tenant", "slug"]),
                ("platforms.google_ads.customer_id", ["platforms", "google_ads", "customer_id"]),
                ("platforms.meta_ads.ad_account_id", ["platforms", "meta_ads", "ad_account_id"]),
            ]
            
            for path_name, path_keys in required_paths:
                val = config
                for key in path_keys:
                    if isinstance(val, dict) and key in val:
                        val = val[key]
                    else:
                        val = None
                        break
                if not val or "exemplo" in str(val).lower() or str(val).startswith("123-"):
                    print(f"  [ AVISO ] Campo '{path_name}' não está configurado ou possui valor padrão.")
                    warnings += 1
                else:
                    print(f"  [ OK ] Campo '{path_name}' validado ({val}).")
        except Exception as e:
            print(f"  [ FALHA ] Erro ao ler config.json: {e}")
            errors += 1

    # Determinar se Meta Ads está ativo/configurado de fato
    meta_active = False
    if config:
        try:
            meta_acc = config.get("platforms", {}).get("meta_ads", {}).get("ad_account_id", "")
            if meta_acc and "exemplo" not in str(meta_acc).lower() and not str(meta_acc).startswith("act_1234567890"):
                meta_active = True
        except Exception:
            pass

    # 2. Validar .env
    if not env_path.exists():
        print(f"  [ FALHA ] Arquivo .env não encontrado em: {env_path}")
        errors += 1
    else:
        env_vars = {}
        try:
            with open(env_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if "=" in line and not line.startswith("#"):
                        key, val = line.split("=", 1)
                        env_vars[key.strip()] = val.strip().strip("'").strip('"')
                        
            required_env = [
                ("GOOGLE_ADS_DEVELOPER_TOKEN", True),
                ("META_MARKETING_API_ACCESS_TOKEN", meta_active),
                ("SUPABASE_URL", False),
                ("SUPABASE_ANON_KEY", False)
            ]
            
            for var, is_required in required_env:
                val = env_vars.get(var)
                if not val:
                    if is_required:
                        print(f"  [ FALHA ] Variável de ambiente obrigatória '{var}' está ausente ou vazia no .env.")
                        errors += 1
                    else:
                        print(f"  [ AVISO ] Variável '{var}' não está configurada (opcional ou inativa).")
                        warnings += 1
                else:
                    print(f"  [ OK ] Variável '{var}' validada.")
                    
            if not env_vars.get("GEMINI_API_KEY"):
                print("  [ AVISO ] 'GEMINI_API_KEY' não configurada (opcional, necessária apenas para IA helper).")
                warnings += 1
        except Exception as e:
            print(f"  [ FALHA ] Erro ao processar arquivo .env: {e}")
            errors += 1

    print("-" * 60)
    if errors > 0:
        print(f"[ERRO] Validacao CONCLUIDA com {errors} erro(s) critico(s) e {warnings} aviso(s).")
        print("Corrija as falhas antes de iniciar execucoes de automacao.")
        sys.exit(1)
    else:
        print(f"[OK] Validacao CONCLUIDA com sucesso! {warnings} aviso(s). Pronto para producao.")

def do_gtm_deploy(tenant_name, publish=False):
    print(f"[*] Executando GTM Deploy para o Tenant: {tenant_name}...")
    sys.path.append(str(Path(__file__).parent))
    try:
        from gtm_deployer import deploy_gtm_container
        deploy_gtm_container(tenant_name=tenant_name, publish=publish)
    except Exception as e:
        print(f"[ERRO] Falha ao rodar o GTM Deployer: {e}")

def main():
    if len(sys.argv) < 3:
        print_banner()
        print("Uso:")
        print("  python nf.py scaffold <TenantName>")
        print("  python nf.py validate <TenantName>")
        print("  python nf.py gtm-deploy <TenantName> [--publish]")
        print("  python nf.py run <TenantName> <SkillName> [args...]")
        sys.exit(1)
        
    command = sys.argv[1].lower()
    if command == "scaffold":
        tenant_name = sys.argv[2]
        do_scaffold(tenant_name)
    elif command == "validate":
        tenant_name = sys.argv[2]
        do_validate(tenant_name)
    elif command == "gtm-deploy":
        tenant_name = sys.argv[2]
        publish = "--publish" in sys.argv
        do_gtm_deploy(tenant_name, publish)
    elif command == "run":
        if len(sys.argv) < 4:
            print_banner()
            print("[ERRO] O comando 'run' necessita do nome da skill.")
            print("Exemplo: python nf.py run realizzi_moveis google-ads-audit")
            sys.exit(1)
        tenant_name = sys.argv[2]
        skill_name = sys.argv[3]
        extra_args = sys.argv[4:]
        do_run(tenant_name, skill_name, extra_args)
    else:
        print_banner()
        print(f"[ERRO] Comando desconhecido: {command}")
        sys.exit(1)

if __name__ == "__main__":
    main()
