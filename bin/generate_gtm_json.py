import json
from pathlib import Path

# Caminho para salvar o arquivo de template na raiz do projeto
OUTPUT_PATH = Path(__file__).resolve().parent.parent.parent.parent / "gtm_container_template.json"

def fix_types(data):
    """
    GTM exige que os tipos dos parâmetros sejam maiúsculos (ex: TEMPLATE, INTEGER, LIST, MAP),
    enquanto outros tipos (como variáveis 'c', 'v') são minúsculos.
    Esta função recursiva garante que todos os tipos de parâmetros sejam convertidos para maiúsculo.
    """
    if isinstance(data, dict):
        new_dict = {}
        for k, v in data.items():
            if k == "type" and v in ["template", "integer", "list", "map"]:
                new_dict[k] = v.upper()
            else:
                new_dict[k] = fix_types(v)
        return new_dict
    elif isinstance(data, list):
        return [fix_types(x) for x in data]
    else:
        return data

def generate_gtm_json():
    # Estrutura base do GTM Export V2
    gtm_data = {
        "exportFormatVersion": 2,
        "exportTime": "2026-06-24 12:00:00",
        "containerVersion": {
            "accountId": "1000",
            "containerId": "2000",
            "containerVersionId": "0",
            "container": {
                "accountId": "1000",
                "containerId": "2000",
                "name": "Seafeet Starken Hub Template",
                "publicId": "GTM-TEMPLATE",
                "usageContext": ["WEB"]
            },
            "tag": [],
            "trigger": [],
            "variable": []
        }
    }
    
    # 1. Definir Variáveis
    variables = [
        # ID de Medição GA4 (Constante)
        {
            "name": "GA4 Measurement ID",
            "type": "c",
            "parameter": [
                {
                    "type": "template",
                    "key": "value",
                    "value": "G-6ZVMW3P4WL"
                }
            ]
        },
        # Variáveis da Camada de Dados (dlv - Data Layer Variable)
        {
            "name": "dlv - page_path",
            "type": "v",
            "parameter": [
                {"type": "integer", "key": "dataLayerVersion", "value": "2"},
                {"type": "template", "key": "defaultValue", "value": ""},
                {"type": "template", "key": "name", "value": "page_path"}
            ]
        },
        {
            "name": "dlv - page_title",
            "type": "v",
            "parameter": [
                {"type": "integer", "key": "dataLayerVersion", "value": "2"},
                {"type": "template", "key": "defaultValue", "value": ""},
                {"type": "template", "key": "name", "value": "page_title"}
            ]
        },
        {
            "name": "dlv - cta_label",
            "type": "v",
            "parameter": [
                {"type": "integer", "key": "dataLayerVersion", "value": "2"},
                {"type": "template", "key": "defaultValue", "value": ""},
                {"type": "template", "key": "name", "value": "cta_label"}
            ]
        },
        {
            "name": "dlv - cta_location",
            "type": "v",
            "parameter": [
                {"type": "integer", "key": "dataLayerVersion", "value": "2"},
                {"type": "template", "key": "defaultValue", "value": ""},
                {"type": "template", "key": "name", "value": "cta_location"}
            ]
        },
        {
            "name": "dlv - whatsapp_url",
            "type": "v",
            "parameter": [
                {"type": "integer", "key": "dataLayerVersion", "value": "2"},
                {"type": "template", "key": "defaultValue", "value": ""},
                {"type": "template", "key": "name", "value": "whatsapp_url"}
            ]
        },
        {
            "name": "dlv - user_data.email",
            "type": "v",
            "parameter": [
                {"type": "integer", "key": "dataLayerVersion", "value": "2"},
                {"type": "template", "key": "defaultValue", "value": ""},
                {"type": "template", "key": "name", "value": "user_data.email"}
            ]
        },
        {
            "name": "dlv - user_data.phone",
            "type": "v",
            "parameter": [
                {"type": "integer", "key": "dataLayerVersion", "value": "2"},
                {"type": "template", "key": "defaultValue", "value": ""},
                {"type": "template", "key": "name", "value": "user_data.phone"}
            ]
        },
        {
            "name": "dlv - user_data.name",
            "type": "v",
            "parameter": [
                {"type": "integer", "key": "dataLayerVersion", "value": "2"},
                {"type": "template", "key": "defaultValue", "value": ""},
                {"type": "template", "key": "name", "value": "user_data.name"}
            ]
        }
    ]
    
    for idx, var in enumerate(variables):
        var.update({
            "accountId": "1000",
            "containerId": "2000",
            "variableId": str(idx + 1)
        })
        gtm_data["containerVersion"]["variable"].append(var)
        
    # 2. Definir Acionadores (Triggers)
    triggers = [
        {
            "triggerId": "101",
            "name": "Custom - Virtual Pageview",
            "type": "CUSTOM_EVENT",
            "customEventFilter": [
                {
                    "type": "EQUALS",
                    "parameter": [
                        {"type": "TEMPLATE", "key": "arg0", "value": "{{_event}}"},
                        {"type": "TEMPLATE", "key": "arg1", "value": "virtual_pageview"}
                    ]
                }
            ]
        },
        {
            "triggerId": "102",
            "name": "Custom - CTA Click",
            "type": "CUSTOM_EVENT",
            "customEventFilter": [
                {
                    "type": "EQUALS",
                    "parameter": [
                        {"type": "TEMPLATE", "key": "arg0", "value": "{{_event}}"},
                        {"type": "TEMPLATE", "key": "arg1", "value": "cta_click"}
                    ]
                }
            ]
        },
        {
            "triggerId": "103",
            "name": "Custom - Lead Submit Success",
            "type": "CUSTOM_EVENT",
            "customEventFilter": [
                {
                    "type": "EQUALS",
                    "parameter": [
                        {"type": "TEMPLATE", "key": "arg0", "value": "{{_event}}"},
                        {"type": "TEMPLATE", "key": "arg1", "value": "lead_submit_success"}
                    ]
                }
            ]
        },
        {
            "triggerId": "104",
            "name": "Custom - WhatsApp Click",
            "type": "CUSTOM_EVENT",
            "customEventFilter": [
                {
                    "type": "EQUALS",
                    "parameter": [
                        {"type": "TEMPLATE", "key": "arg0", "value": "{{_event}}"},
                        {"type": "TEMPLATE", "key": "arg1", "value": "whatsapp_click"}
                    ]
                }
            ]
        }
    ]
    
    for trig in triggers:
        trig.update({
            "accountId": "1000",
            "containerId": "2000"
        })
        gtm_data["containerVersion"]["trigger"].append(trig)
        
    # 3. Definir Tags
    # Observação: Usamos IDs de disparadores padrões do GTM (2147479553 para All Pages)
    tags = [
        # Tag do Google (Carregamento básico do GA4)
        {
            "tagId": "201",
            "name": "GA4 - Google Tag",
            "type": "googtag",
            "parameter": [
                {"type": "template", "key": "tagId", "value": "{{GA4 Measurement ID}}"}
            ],
            "firingTriggerId": ["2147479553"] # All Pages
        },
        # Evento: Page View Virtual
        {
            "tagId": "202",
            "name": "GA4 - Evento - Virtual Pageview",
            "type": "gaawe",
            "parameter": [
                {"type": "template", "key": "measurementId", "value": "{{GA4 Measurement ID}}"},
                {"type": "template", "key": "eventName", "value": "page_view"},
                {
                    "type": "list",
                    "key": "eventSettingsTable",
                    "list": [
                        {"type": "map", "map": [
                            {"type": "template", "key": "parameter", "value": "page_path"},
                            {"type": "template", "key": "parameterValue", "value": "{{dlv - page_path}}"}
                        ]},
                        {"type": "map", "map": [
                            {"type": "template", "key": "parameter", "value": "page_title"},
                            {"type": "template", "key": "parameterValue", "value": "{{dlv - page_title}}"}
                        ]}
                    ]
                }
            ],
            "firingTriggerId": ["101"]
        },
        # Evento: CTA Click
        {
            "tagId": "203",
            "name": "GA4 - Evento - CTA Click",
            "type": "gaawe",
            "parameter": [
                {"type": "template", "key": "measurementId", "value": "{{GA4 Measurement ID}}"},
                {"type": "template", "key": "eventName", "value": "click_cta"},
                {
                    "type": "list",
                    "key": "eventSettingsTable",
                    "list": [
                        {"type": "map", "map": [
                            {"type": "template", "key": "parameter", "value": "cta_label"},
                            {"type": "template", "key": "parameterValue", "value": "{{dlv - cta_label}}"}
                        ]},
                        {"type": "map", "map": [
                            {"type": "template", "key": "parameter", "value": "cta_location"},
                            {"type": "template", "key": "parameterValue", "value": "{{dlv - cta_location}}"}
                        ]}
                    ]
                }
            ],
            "firingTriggerId": ["102"]
        },
        # Evento: Conversão de Lead (generate_lead)
        {
            "tagId": "204",
            "name": "GA4 - Evento - Lead Success",
            "type": "gaawe",
            "parameter": [
                {"type": "template", "key": "measurementId", "value": "{{GA4 Measurement ID}}"},
                {"type": "template", "key": "eventName", "value": "generate_lead"}
            ],
            "firingTriggerId": ["103"]
        },
        # Evento: Clique no WhatsApp
        {
            "tagId": "205",
            "name": "GA4 - Evento - WhatsApp Click",
            "type": "gaawe",
            "parameter": [
                {"type": "template", "key": "measurementId", "value": "{{GA4 Measurement ID}}"},
                {"type": "template", "key": "eventName", "value": "whatsapp_contact"},
                {
                    "type": "list",
                    "key": "eventSettingsTable",
                    "list": [
                        {"type": "map", "map": [
                            {"type": "template", "key": "parameter", "value": "whatsapp_url"},
                            {"type": "template", "key": "parameterValue", "value": "{{dlv - whatsapp_url}}"}
                        ]}
                    ]
                }
            ],
            "firingTriggerId": ["104"]
        }
    ]
    
    for tag in tags:
        tag.update({
            "accountId": "1000",
            "containerId": "2000"
        })
        gtm_data["containerVersion"]["tag"].append(tag)
        
    # Corrigir tipos de parâmetros para maiúsculas (exigência do GTM)
    gtm_data_fixed = fix_types(gtm_data)
    
    # Escrever no arquivo JSON
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(gtm_data_fixed, f, indent=2, ensure_ascii=False)
        
    print(f"[ OK ] Template de Container GTM gerado com sucesso em: {OUTPUT_PATH}")

if __name__ == "__main__":
    generate_gtm_json()
