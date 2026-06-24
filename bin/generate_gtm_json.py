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
        # ID do Meta Pixel (Constante)
        {
            "name": "Meta Pixel ID",
            "type": "c",
            "parameter": [
                {
                    "type": "template",
                    "key": "value",
                    "value": "2140873999801508"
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
                {"type": "template", "key": "measurementIdOverride", "value": "{{GA4 Measurement ID}}"},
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
                {"type": "template", "key": "measurementIdOverride", "value": "{{GA4 Measurement ID}}"},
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
                {"type": "template", "key": "measurementIdOverride", "value": "{{GA4 Measurement ID}}"},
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
                {"type": "template", "key": "measurementIdOverride", "value": "{{GA4 Measurement ID}}"},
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
        },
        # Google Ads: Linker de Conversão
        {
            "tagId": "206",
            "name": "Google Ads - Conversion Linker",
            "type": "cl",
            "parameter": [
                {"type": "template", "key": "enableCrossDomain", "value": "false"}
            ],
            "firingTriggerId": ["2147479553"] # All Pages
        },
        # Google Ads: Conversão - Lead Site
        {
            "tagId": "207",
            "name": "Google Ads - Conversão - Lead Site",
            "type": "awct",
            "parameter": [
                {"type": "template", "key": "conversionId", "value": "16816060380"},
                {"type": "template", "key": "conversionLabel", "value": "agZ7CIS708QcENzvwtI-"},
                {"type": "template", "key": "enableConversionLinker", "value": "true"}
            ],
            "firingTriggerId": ["103"] # Custom - Lead Submit Success
        },
        # Google Ads: Conversão - Lead WhatsApp
        {
            "tagId": "208",
            "name": "Google Ads - Conversão - Lead WhatsApp",
            "type": "awct",
            "parameter": [
                {"type": "template", "key": "conversionId", "value": "16816060380"},
                {"type": "template", "key": "conversionLabel", "value": "SqhECODYwbwcENzvwtI-"},
                {"type": "template", "key": "enableConversionLinker", "value": "true"}
            ],
            "firingTriggerId": ["104"] # Custom - WhatsApp Click
        },
        # Google Ads: Conversão - Contato
        {
            "tagId": "209",
            "name": "Google Ads - Conversão - Contato",
            "type": "awct",
            "parameter": [
                {"type": "template", "key": "conversionId", "value": "16816060380"},
                {"type": "template", "key": "conversionLabel", "value": "w_oqCOje0LwcENzvwtI-"},
                {"type": "template", "key": "enableConversionLinker", "value": "true"}
            ],
            "firingTriggerId": ["104"] # Custom - WhatsApp Click
        },
        # Meta Pixel: Código Base
        {
            "tagId": "210",
            "name": "Meta Pixel - Base Code",
            "type": "html",
            "parameter": [
                {
                    "type": "template",
                    "key": "html",
                    "value": (
                        "<script>\n"
                        "  !function(f,b,e,v,n,t,s)\n"
                        "  {if(f.fbq)return;n=f.fbq=function(){n.callMethod?\n"
                        "  n.callMethod.apply(n,arguments):n.queue.push(arguments)};\n"
                        "  if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';\n"
                        "  n.queue=[];t=b.createElement(e);t.async=!0;\n"
                        "  t.src=v;s=b.getElementsByTagName(e)[0];\n"
                        "  s.parentNode.insertBefore(t,s)}(window, document,'script',\n"
                        "  'https://connect.facebook.net/en_US/fbevents.js');\n"
                        "  fbq('init', '{{Meta Pixel ID}}');\n"
                        "</script>\n"
                        "<noscript>\n"
                        "  <img height=\"1\" width=\"1\" style=\"display:none\" src=\"https://www.facebook.com/tr?id={{Meta Pixel ID}}&ev=PageView&noscript=1\"/>\n"
                        "</noscript>"
                    )
                },
                {
                    "type": "boolean",
                    "key": "supportDocumentWrite",
                    "value": "false"
                }
            ],
            "firingTriggerId": ["2147479553"] # All Pages
        },
        # Meta Pixel: Evento - PageView (Virtual Pageview para SPA)
        {
            "tagId": "211",
            "name": "Meta Pixel - Evento - PageView",
            "type": "html",
            "parameter": [
                {
                    "type": "template",
                    "key": "html",
                    "value": (
                        "<script>\n"
                        "  if (window.fbq) {\n"
                        "    fbq('track', 'PageView');\n"
                        "  }\n"
                        "</script>"
                    )
                },
                {
                    "type": "boolean",
                    "key": "supportDocumentWrite",
                    "value": "false"
                }
            ],
            "firingTriggerId": ["101"] # Custom - Virtual Pageview
        },
        # Meta Pixel: Evento - Lead Success (Advanced Matching)
        {
            "tagId": "212",
            "name": "Meta Pixel - Evento - Lead Success",
            "type": "html",
            "parameter": [
                {
                    "type": "template",
                    "key": "html",
                    "value": (
                        "<script>\n"
                        "  if (window.fbq) {\n"
                        "    var userData = {};\n"
                        "    if ('{{dlv - user_data.email}}') userData.em = '{{dlv - user_data.email}}'.toLowerCase().trim();\n"
                        "    if ('{{dlv - user_data.phone}}') userData.ph = '{{dlv - user_data.phone}}'.replace(/\\D/g, '');\n"
                        "    if ('{{dlv - user_data.name}}') {\n"
                        "      var name = '{{dlv - user_data.name}}'.trim().toLowerCase();\n"
                        "      var parts = name.split(' ');\n"
                        "      userData.fn = parts[0];\n"
                        "      if (parts.length > 1) userData.ln = parts.slice(1).join(' ');\n"
                        "    }\n"
                        "    fbq('init', '{{Meta Pixel ID}}', userData);\n"
                        "    fbq('track', 'Lead');\n"
                        "  }\n"
                        "</script>"
                    )
                },
                {
                    "type": "boolean",
                    "key": "supportDocumentWrite",
                    "value": "false"
                }
            ],
            "firingTriggerId": ["103"] # Custom - Lead Submit Success
        },
        # Meta Pixel: Evento - WhatsApp Click (Contato)
        {
            "tagId": "213",
            "name": "Meta Pixel - Evento - WhatsApp Click",
            "type": "html",
            "parameter": [
                {
                    "type": "template",
                    "key": "html",
                    "value": (
                        "<script>\n"
                        "  if (window.fbq) {\n"
                        "    fbq('track', 'Contact', {\n"
                        "      content_name: 'WhatsApp Click',\n"
                        "      content_category: 'Lead Acquisition'\n"
                        "    });\n"
                        "  }\n"
                        "</script>"
                    )
                },
                {
                    "type": "boolean",
                    "key": "supportDocumentWrite",
                    "value": "false"
                }
            ],
            "firingTriggerId": ["104"] # Custom - WhatsApp Click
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
