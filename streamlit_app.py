import streamlit as st
import streamlit.components.v1 as components
import json
import os
import base64
import calendar
from datetime import datetime, date
import urllib.parse
import gspread
from google.oauth2.service_account import Credentials

try:
    from streamlit_sortables import sort_items
    HAS_SORTABLES = True
except ImportError:
    HAS_SORTABLES = False

# ==============================================================================
# CONFIGURAÇÃO DA PÁGINA (RESPONSIVO PARA SMARTPHONES, TABLETS E PCS)
# ==============================================================================
st.set_page_config(
    page_title="SGO - GCM Ribeirão das Neves",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

DATA_FILE = os.environ.get("GCM_DATA_FILE", "gcm_neves_dados.json")

# ==============================================================================
# ESPECIALIDADES / FIXAÇÕES OPERACIONAIS
# ==============================================================================
ROTATIVE_ROLE = "Rotativo (Sem Fixação)"

FIXED_ROLE_META = {
    ROTATIVE_ROLE: {"icon": "🔄", "short": "Rotativo", "bg": "#64748b", "fg": "#ffffff"},
    "Fixo Trânsito": {"icon": "🚦", "short": "Trânsito", "bg": "#ca8a04", "fg": "#0f172a"},
    "Vídeo Monitoramento": {"icon": "📹", "short": "Vídeo Monit.", "bg": "#7c3aed", "fg": "#ffffff"},
    "CEOP": {"icon": "📡", "short": "CEOP", "bg": "#0369a1", "fg": "#ffffff"},
    "Gabinete": {"icon": "🏛️", "short": "Gabinete", "bg": "#475569", "fg": "#ffffff"},
    "Delegacia Justinópolis": {"icon": "🚔", "short": "Del. Justinópolis", "bg": "#1d4ed8", "fg": "#ffffff"},
    "GPE": {"icon": "🛡️", "short": "GPE", "bg": "#0f172a", "fg": "#fde047"},
    "Outro Posto Fixo": {"icon": "📌", "short": "Fixo", "bg": "#334155", "fg": "#ffffff"},
}

FIXED_ROLE_OPTIONS = list(FIXED_ROLE_META.keys())

POST_CATEGORIES = [
    "Patrulhamento Motorizado",
    "Posto Fixo / Patrimonial",
    "Trânsito (Viatura Fixa)",
    "Vídeo Monitoramento",
    "CEOP",
    "Gabinete",
    "Delegacia Justinópolis",
    "GPE",
]

FIXED_ONLY_POST_CATEGORIES = {
    "Trânsito (Viatura Fixa)",
    "Vídeo Monitoramento",
    "CEOP",
    "Gabinete",
    "Delegacia Justinópolis",
    "GPE",
}

TEAM_OPTIONS = ["A definir", "Alfa", "Bravo"]
SHIFT_OPTIONS = ["A definir", "Diurno", "Noturno"]
CNH_OPTIONS = ["Não dirige", "A", "B", "AB", "C", "D", "AD", "E"]
VEHICLE_SKILL_OPTIONS = ["Nenhum", "Viatura (4 Rodas)", "Motocicleta", "Ambos"]
HEALTH_OPTIONS = [
    "Sem restrição",
    "Restrição Leve (Baixo Esforço)",
    "Restrição Moderada (Posto Fixo/Admin)"
]
STATUS_OPTIONS = ["Ativo", "Férias", "Afastado", "Curso", "Inativo"]
AVAIL_OPTIONS = ["Disponível para trabalho", "Sem expediente", "Não selecionar"]
CRIT_OPTIONS = ["Leve", "Moderado", "Alto"]
CRIT_PRIORITY = {"Alto": 0, "Moderado": 1, "Leve": 2}

# ==============================================================================
# BRASÃO OFICIAL VETORIAL EMBUTIDO (PADRÃO)
# ==============================================================================
DEFAULT_SVG_RAW = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 400">
  <defs>
    <linearGradient id="goldGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fef08a"/>
      <stop offset="35%" stop-color="#eab308"/>
      <stop offset="70%" stop-color="#ca8a04"/>
      <stop offset="100%" stop-color="#854d0e"/>
    </linearGradient>
    <linearGradient id="innerYellow" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#fde047"/>
      <stop offset="100%" stop-color="#eab308"/>
    </linearGradient>
  </defs>
  <path d="M160 12 C215 12 260 35 296 75 C288 215 260 320 160 388 C60 320 32 215 24 75 C60 35 105 12 160 12 Z" fill="url(#goldGrad)" stroke="#713f12" stroke-width="8"/>
  <path d="M160 26 C208 26 248 46 280 82 C272 208 246 304 160 368 C74 304 48 208 40 82 C72 46 112 26 160 26 Z" fill="none" stroke="#fef08a" stroke-width="3" opacity="0.8"/>
  <path d="M75 72 Q115 55 148 75 Q160 58 175 68 Q205 55 245 72 Q218 92 185 92 L160 104 L135 92 Q102 92 75 72 Z" fill="#fef08a" stroke="#713f12" stroke-width="2.5"/>
  <path d="M92 145 L228 145 C228 225 205 275 160 305 C115 275 92 225 92 145 Z" fill="url(#innerYellow)" stroke="#1e3a8a" stroke-width="8"/>
  <rect x="155" y="152" width="10" height="135" rx="3" fill="#fef08a" stroke="#713f12" stroke-width="2"/>
  <rect x="132" y="255" width="56" height="12" rx="4" fill="#fef08a" stroke="#713f12" stroke-width="2"/>
  <text x="160" y="264" font-family="Arial, sans-serif" font-size="10" font-weight="900" fill="#0f172a" text-anchor="middle">G C M</text>
  <polygon points="160,158 174,198 216,198 182,222 195,262 160,238 125,262 138,222 104,198 146,198" fill="#1d4ed8" stroke="#ffffff" stroke-width="2.5"/>
  <path d="M52 128 Q160 96 268 128 L262 160 Q160 128 58 160 Z" fill="#172554" stroke="#eab308" stroke-width="3"/>
  <text x="160" y="138" font-family="Arial, sans-serif" font-size="13.5" font-weight="bold" fill="#fde047" text-anchor="middle">GUARDA CIVIL MUNICIPAL</text>
  <path d="M48 298 Q160 332 272 298 L266 332 Q160 364 54 332 Z" fill="#172554" stroke="#eab308" stroke-width="3"/>
  <text x="160" y="330" font-family="Arial, sans-serif" font-size="13.5" font-weight="bold" fill="#fde047" text-anchor="middle">RIBEIRÃO DAS NEVES - MG</text>
</svg>"""

DEFAULT_LOGO_DATA_URI = "data:image/svg+xml;utf8," + urllib.parse.quote(DEFAULT_SVG_RAW)

# ==============================================================================
# ESTADO INICIAL PADRÃO
# ==============================================================================
DEFAULT_STATE = {
    "adminPassword": "153",
    "logoDataUrl": "",
    "currentMonth": "2026-11",
    "parityMode": "odd_alfa",
    "savedMonths": {},
    "posts": [
        {"id": "p1", "name": "VTR 01 - Ronda Centro", "sector": "Regional Centro", "category": "Patrulhamento Motorizado", "availability": "Disponível para trabalho", "criticality": "Alto", "requiresDriver": True},
        {"id": "p2", "name": "VTR 02 - Justinópolis", "sector": "Regional Justinópolis", "category": "Patrulhamento Motorizado", "availability": "Disponível para trabalho", "criticality": "Alto", "requiresDriver": True},
        {"id": "p3", "name": "VTR 03 - Região Veneza", "sector": "Regional Veneza", "category": "Patrulhamento Motorizado", "availability": "Disponível para trabalho", "criticality": "Moderado", "requiresDriver": True},
        {"id": "p4", "name": "VTR Trânsito 01 - Centro", "sector": "Trânsito / Corredor Central", "category": "Trânsito (Viatura Fixa)", "availability": "Disponível para trabalho", "criticality": "Moderado", "requiresDriver": True},
        {"id": "p5", "name": "VTR Trânsito 02 - Justinópolis", "sector": "Trânsito / Av. Civilização", "category": "Trânsito (Viatura Fixa)", "availability": "Disponível para trabalho", "criticality": "Moderado", "requiresDriver": True},
        {"id": "p6", "name": "CIM - Vídeo Monitoramento", "sector": "Sede Comando / 153", "category": "Vídeo Monitoramento", "availability": "Disponível para trabalho", "criticality": "Leve", "requiresDriver": False},
        {"id": "p7", "name": "UPA / Hospital São Judas Tadeu", "sector": "Saúde Municipal", "category": "Posto Fixo / Patrimonial", "availability": "Disponível para trabalho", "criticality": "Moderado", "requiresDriver": False},
        {"id": "p8", "name": "Paço Municipal / Prefeitura", "sector": "Patrimonial Centro", "category": "Posto Fixo / Patrimonial", "availability": "Disponível para trabalho", "criticality": "Leve", "requiresDriver": False},
        {"id": "p9", "name": "CEOP - Central de Operações", "sector": "Sede Comando", "category": "CEOP", "availability": "Disponível para trabalho", "criticality": "Leve", "requiresDriver": False},
        {"id": "p10", "name": "Gabinete", "sector": "Prefeitura / Gabinete", "category": "Gabinete", "availability": "Disponível para trabalho", "criticality": "Leve", "requiresDriver": False},
        {"id": "p11", "name": "Delegacia Justinópolis", "sector": "Regional Justinópolis", "category": "Delegacia Justinópolis", "availability": "Disponível para trabalho", "criticality": "Moderado", "requiresDriver": False},
        {"id": "p12", "name": "GPE - Grupamento Especial", "sector": "Operacional Especial", "category": "GPE", "availability": "Disponível para trabalho", "criticality": "Alto", "requiresDriver": True}
    ],
    "staff": [
        {"id": "s1", "re": "GCM-101", "warName": "GCM Silva", "fullName": "Carlos Eduardo Silva", "team": "Alfa", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:00 às 13:00", "postId": "p1", "status": "Ativo", "isDriver": True, "cnhCategory": "AB", "vehicleSkill": "Ambos", "fixedTraffic": False, "fixedRole": ROTATIVE_ROLE, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s2", "re": "GCM-102", "warName": "GCM Batista", "fullName": "Marcos Batista", "team": "Alfa", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "13:00 às 14:00", "postId": "p1", "status": "Ativo", "isDriver": False, "cnhCategory": "Não dirige", "vehicleSkill": "Nenhum", "fixedTraffic": False, "fixedRole": ROTATIVE_ROLE, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s3", "re": "GCM-103", "warName": "GCM Moreira", "fullName": "André Moreira", "team": "Alfa", "shift": "Noturno", "hours": "19:00 às 07:00", "lunch": "23:00 às 00:00", "postId": "p1", "status": "Ativo", "isDriver": True, "cnhCategory": "D", "vehicleSkill": "Viatura (4 Rodas)", "fixedTraffic": False, "fixedRole": ROTATIVE_ROLE, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s4", "re": "GCM-104", "warName": "GCM Rocha", "fullName": "Rafael Rocha", "team": "Alfa", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:00 às 13:00", "postId": "p2", "status": "Ativo", "isDriver": True, "cnhCategory": "AB", "vehicleSkill": "Ambos", "fixedTraffic": False, "fixedRole": ROTATIVE_ROLE, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s5", "re": "GCM-105", "warName": "GCM Nogueira", "fullName": "Paulo Nogueira", "team": "Alfa", "shift": "Noturno", "hours": "19:00 às 07:00", "lunch": "00:00 às 01:00", "postId": "p2", "status": "Ativo", "isDriver": True, "cnhCategory": "B", "vehicleSkill": "Viatura (4 Rodas)", "fixedTraffic": False, "fixedRole": ROTATIVE_ROLE, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s6", "re": "GCM-106", "warName": "GCM Letícia", "fullName": "Letícia Souza", "team": "Alfa", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:30 às 13:30", "postId": "p4", "status": "Ativo", "isDriver": True, "cnhCategory": "AB", "vehicleSkill": "Viatura (4 Rodas)", "fixedTraffic": True, "fixedRole": "Fixo Trânsito", "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s7", "re": "GCM-107", "warName": "GCM Vitor", "fullName": "Vitor Hugo", "team": "Alfa", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:00 às 13:00", "postId": "p5", "status": "Ativo", "isDriver": True, "cnhCategory": "AD", "vehicleSkill": "Ambos", "fixedTraffic": True, "fixedRole": "Fixo Trânsito", "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s8", "re": "GCM-108", "warName": "GCM Cardoso", "fullName": "Roberto Cardoso", "team": "Alfa", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:00 às 13:00", "postId": "p8", "status": "Ativo", "isDriver": False, "cnhCategory": "B", "vehicleSkill": "Nenhum", "fixedTraffic": False, "fixedRole": ROTATIVE_ROLE, "healthRestriction": "Restrição Leve (Baixo Esforço)", "healthNotes": "Laudo ortopédico: evitar corrida, esforço físico intenso e longos deslocamentos a pé."},
        {"id": "s9", "re": "GCM-201", "warName": "GCM Ferreira", "fullName": "Lucas Ferreira", "team": "Bravo", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:00 às 13:00", "postId": "p1", "status": "Ativo", "isDriver": True, "cnhCategory": "B", "vehicleSkill": "Viatura (4 Rodas)", "fixedTraffic": False, "fixedRole": ROTATIVE_ROLE, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s10", "re": "GCM-202", "warName": "GCM Ribeiro", "fullName": "Diego Ribeiro", "team": "Bravo", "shift": "Noturno", "hours": "19:00 às 07:00", "lunch": "23:00 às 00:00", "postId": "p1", "status": "Ativo", "isDriver": True, "cnhCategory": "AB", "vehicleSkill": "Ambos", "fixedTraffic": False, "fixedRole": ROTATIVE_ROLE, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s11", "re": "GCM-203", "warName": "GCM Patrícia", "fullName": "Patrícia Lima", "team": "Bravo", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:30 às 13:30", "postId": "p4", "status": "Ativo", "isDriver": True, "cnhCategory": "B", "vehicleSkill": "Viatura (4 Rodas)", "fixedTraffic": True, "fixedRole": "Fixo Trânsito", "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s12", "re": "GCM-204", "warName": "GCM Gomes", "fullName": "Henrique Gomes", "team": "Bravo", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "13:00 às 14:00", "postId": "p5", "status": "Ativo", "isDriver": True, "cnhCategory": "D", "vehicleSkill": "Viatura (4 Rodas)", "fixedTraffic": True, "fixedRole": "Fixo Trânsito", "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s13", "re": "GCM-205", "warName": "GCM Teixeira", "fullName": "Samuel Teixeira", "team": "Bravo", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:00 às 13:00", "postId": "p3", "status": "Ativo", "isDriver": True, "cnhCategory": "AB", "vehicleSkill": "Ambos", "fixedTraffic": False, "fixedRole": ROTATIVE_ROLE, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s14", "re": "GCM-206", "warName": "GCM Aline", "fullName": "Aline Martins", "team": "Bravo", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "13:00 às 14:00", "postId": "p8", "status": "Ativo", "isDriver": False, "cnhCategory": "Não dirige", "vehicleSkill": "Nenhum", "fixedTraffic": False, "fixedRole": ROTATIVE_ROLE, "healthRestriction": "Restrição Moderada (Posto Fixo/Admin)", "healthNotes": "Recomendação médica para posto fixo sem esforço físico intenso (nível Leve)."},
        {"id": "s15", "re": "GCM-207", "warName": "GCM Santana", "fullName": "Eduardo Santana", "team": "Bravo", "shift": "Noturno", "hours": "19:00 às 07:00", "lunch": "23:00 às 00:00", "postId": "p7", "status": "Ativo", "isDriver": False, "cnhCategory": "B", "vehicleSkill": "Nenhum", "fixedTraffic": False, "fixedRole": ROTATIVE_ROLE, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s16", "re": "GCM-208", "warName": "GCM Mendes", "fullName": "Ricardo Mendes", "team": "Bravo", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:00 às 13:00", "postId": "p2", "status": "Férias", "isDriver": True, "cnhCategory": "AB", "vehicleSkill": "Ambos", "fixedTraffic": False, "fixedRole": ROTATIVE_ROLE, "healthRestriction": "Sem restrição", "healthNotes": ""}
    ],
    "holidays": [
        {"date": "01-01", "name": "Confraternização Universal", "type": "nacional"},
        {"date": "21-04", "name": "Tiradentes", "type": "nacional"},
        {"date": "01-05", "name": "Dia do Trabalhador", "type": "nacional"},
        {"date": "05-08", "name": "Padroeira Nossa Senhora das Neves", "type": "municipal"},
        {"date": "07-09", "name": "Independência do Brasil", "type": "nacional"},
        {"date": "12-10", "name": "Nossa Senhora Aparecida", "type": "nacional"},
        {"date": "02-11", "name": "Finados (Operação Cemitérios)", "type": "nacional"},
        {"date": "15-11", "name": "Proclamação da República", "type": "nacional"},
        {"date": "20-11", "name": "Dia da Consciência Negra", "type": "nacional"},
        {"date": "12-12", "name": "Aniversário de Emancipação de Ribeirão das Neves", "type": "municipal"},
        {"date": "25-12", "name": "Natal (Operação Natal Seguro GCM)", "type": "nacional"}
    ],
    "scheduleOverrides": {},
    "leaves": [
        {"id": "lv1", "agent": "GCM Mendes", "type": "Férias Regulamentares", "start": "2026-11-01", "end": "2026-11-30"}
    ],
    "notices": [
        {"id": "nt1", "title": "Escala de Viaturas de Trânsito, Setores Fixos e Rodízio", "priority": "Urgente", "date": "30/11/2026", "body": "Servidores fixos (Trânsito, Vídeo Monitoramento, CEOP, Gabinete, Delegacia Justinópolis e GPE) permanecem vinculados aos respectivos setores. O restante do efetivo rotaciona diariamente nos postos e viaturas sem repetição consecutiva."},
        {"id": "nt2", "title": "Alocação Preventiva por Restrição de Saúde", "priority": "Importante", "date": "30/11/2026", "body": "Servidores com particularidade de saúde que impeça esforço físico intenso devem ser priorizados nos postos de criticidade Leve."}
    ]
}

# ==============================================================================
# NORMALIZAÇÃO DE DADOS
# ==============================================================================
def get_agent_fixed_role(agent_dict):
    role = agent_dict.get("fixedRole")
    if role in FIXED_ROLE_META:
        return role
    if agent_dict.get("fixedTraffic"):
        return "Fixo Trânsito"
    return ROTATIVE_ROLE

def is_agent_fixed(agent_dict):
    return get_agent_fixed_role(agent_dict) != ROTATIVE_ROLE

def normalize_db(data):
    data.setdefault("savedMonths", {})
    data.setdefault("scheduleOverrides", {})
    data.setdefault("holidays", json.loads(json.dumps(DEFAULT_STATE["holidays"])))
    data.setdefault("leaves", [])
    data.setdefault("notices", [])
    for s in data.get("staff", []):
        role = get_agent_fixed_role(s)
        s["fixedRole"] = role
        s["fixedTraffic"] = (role == "Fixo Trânsito")
        s.setdefault("team", "A definir")
        s.setdefault("shift", "A definir")
        s.setdefault("postId", "")
        s.setdefault("hours", "07:00 às 19:00" if s["shift"] == "Diurno" else ("19:00 às 07:00" if s["shift"] == "Noturno" else "A definir"))
        s.setdefault("lunch", "12:00 às 13:00" if s["shift"] == "Diurno" else ("23:00 às 00:00" if s["shift"] == "Noturno" else "A definir"))
        s.setdefault("isDriver", False)
        s.setdefault("cnhCategory", "Não dirige")
        s.setdefault("vehicleSkill", "Nenhum")
        s.setdefault("healthRestriction", "Sem restrição")
        s.setdefault("healthNotes", "")
    for p in data.get("posts", []):
        p.setdefault("category", "Patrulhamento Motorizado")
        p.setdefault("requiresDriver", False)
        p.setdefault("availability", "Disponível para trabalho")
        p.setdefault("criticality", "Moderado")
    return data

# ==============================================================================
# PERSISTÊNCIA NA NUVEM (GOOGLE SHEETS) COM DIAGNÓSTICO REAL + FALLBACK LOCAL
# ==============================================================================
GSHEETS_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

def _read_secrets_config():
    try:
        secrets_keys = list(st.secrets.keys())
    except Exception as e:
        return None, None, f"Streamlit Secrets não configurado ou inválido ({e})."

    url = None
    for k in ("SPREADSHEET_URL", "spreadsheet_url"):
        if k in st.secrets and str(st.secrets[k]).strip():
            url = str(st.secrets[k]).strip()
            break
    if not url:
        return None, None, "Falta a chave SPREADSHEET_URL nos Secrets do Streamlit."

    creds_dict = None
    if "GCP_JSON" in st.secrets:
        raw_val = st.secrets["GCP_JSON"]
        if isinstance(raw_val, dict):
            creds_dict = dict(raw_val)
        else:
            raw_str = str(raw_val).strip()
            try:
                creds_dict = json.loads(raw_str, strict=False)
            except Exception as e:
                return url, None, f"Erro de formato JSON em GCP_JSON nos Secrets: {e}"
    elif "gcp_service_account" in st.secrets:
        creds_dict = dict(st.secrets["gcp_service_account"])
    else:
        return url, None, f"Falta a chave GCP_JSON (ou [gcp_service_account]) nos Secrets. Chaves atuais: {secrets_keys}"

    if "private_key" in creds_dict and isinstance(creds_dict["private_key"], str):
        creds_dict["private_key"] = creds_dict["private_key"].replace("\\n", "\n")

    return url, creds_dict, None

def get_gsheet_worksheet(force_reconnect=False):
    if not force_reconnect and st.session_state.get("_gsheet_ws") is not None:
        return st.session_state["_gsheet_ws"]

    url, creds_dict, err = _read_secrets_config()
    if err:
        st.session_state["gsheet_error"] = err
        st.session_state["_gsheet_ws"] = None
        return None

    try:
        creds = Credentials.from_service_account_info(creds_dict, scopes=GSHEETS_SCOPES)
        client = gspread.authorize(creds)
        sheet = client.open_by_url(url)
        try:
            ws = sheet.worksheet("Dados_Sistema")
        except gspread.WorksheetNotFound:
            ws = sheet.add_worksheet(title="Dados_Sistema", rows=100, cols=2)
        st.session_state["_gsheet_ws"] = ws
        st.session_state["gsheet_error"] = ""
        st.session_state["gsheet_email"] = creds_dict.get("client_email", "")
        return ws
    except Exception as e:
        client_email = creds_dict.get("client_email", "e-mail do robô") if isinstance(creds_dict, dict) else "e-mail do robô"
        st.session_state["_gsheet_ws"] = None
        st.session_state["gsheet_email"] = client_email
        st.session_state["gsheet_error"] = (
            f"{type(e).__name__}: {e}. "
            f"Verifique se a planilha foi compartilhada como EDITOR com {client_email} "
            f"e se Google Sheets API + Google Drive API estão ativadas."
        )
        return None

def save_data(data_override=None, force_reconnect=False):
    payload = data_override if data_override is not None else st.session_state.db
    raw_str = json.dumps(payload, ensure_ascii=False)

    ws = get_gsheet_worksheet(force_reconnect=force_reconnect)
    if ws is not None:
        try:
            chunk_size = 40000
            chunks = [raw_str[i:i + chunk_size] for i in range(0, len(raw_str), chunk_size)]
            timestamp = f"Última atualização: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
            rows_to_write = [[timestamp]] + [[c] for c in chunks]
            rng = f"A1:A{len(rows_to_write)}"
            ws.clear()
            try:
                ws.update(values=rows_to_write, range_name=rng)
            except TypeError:
                ws.update(rng, rows_to_write)
            st.session_state.storage_mode = "☁️ Google Sheets Conectado"
            st.session_state["gsheet_error"] = ""
            st.session_state["last_sync_time"] = datetime.now().strftime("%H:%M:%S")
            return True
        except Exception as e:
            st.session_state["_gsheet_ws"] = None
            st.session_state["gsheet_error"] = f"Erro ao gravar no Sheets ({type(e).__name__}): {e}"
            st.error(f"Falha ao gravar no Google Sheets: {e}")

    st.session_state.storage_mode = "⚠️ Modo Local (Sheets não gravou)"
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            f.write(raw_str)
    except Exception as e:
        st.warning(f"Aviso ao gravar arquivo local: {e}")
    return False

def load_data(force_reconnect=False):
    ws = get_gsheet_worksheet(force_reconnect=force_reconnect)
    if ws is not None:
        try:
            col_values = ws.col_values(1)
            if len(col_values) >= 2:
                raw_json = "".join(col_values[1:])
                loaded = json.loads(raw_json)
                merged = json.loads(json.dumps(DEFAULT_STATE))
                merged.update(loaded)
                st.session_state.storage_mode = "☁️ Google Sheets Conectado"
                st.session_state["last_sync_time"] = datetime.now().strftime("%H:%M:%S")
                return normalize_db(merged)
            else:
                initial = normalize_db(json.loads(json.dumps(DEFAULT_STATE)))
                save_data(initial)
                return initial
        except Exception as e:
            st.session_state["gsheet_error"] = f"Erro ao ler do Sheets ({type(e).__name__}): {e}"

    st.session_state.storage_mode = "⚠️ Modo Local (Sheets desconectado)"
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                merged = json.loads(json.dumps(DEFAULT_STATE))
                merged.update(loaded)
                return normalize_db(merged)
        except Exception:
            pass
    return normalize_db(json.loads(json.dumps(DEFAULT_STATE)))

if "db" not in st.session_state:
    st.session_state.db = load_data()
if "is_admin" not in st.session_state:
    st.session_state.is_admin = False
if "active_tab" not in st.session_state:
    st.session_state.active_tab = "escala"

db = st.session_state.db

# ==============================================================================
# ESTILO VISUAL INSTITUCIONAL
# ==============================================================================
st.markdown("""
<style>
  header[data-testid="stHeader"],
  [data-testid="stToolbar"],
  [data-testid="stDecoration"],
  [data-testid="stStatusWidget"],
  #MainMenu,
  footer {
    display: none !important;
    visibility: hidden !important;
    height: 0 !important;
  }

  .block-container {
    padding-top: 1.1rem !important;
    padding-bottom: 2rem !important;
    max-width: 1650px !important;
  }

  .gcm-header-card {
    background: linear-gradient(90deg, #060d1a 0%, #0a1628 60%, #0f2342 100%);
    color: white;
    padding: 14px 20px;
    border-radius: 14px;
    border-bottom: 4px solid #eab308;
    box-shadow: 0 4px 14px rgba(0,0,0,0.16);
    margin-bottom: 8px;
  }

  .gcm-table-wrap {
    overflow-x: auto;
    border: 1px solid #cbd5e1;
    border-radius: 12px;
    background: #ffffff;
    color: #0f172a !important;
  }

  .gcm-table {
    width: 100%;
    border-collapse: collapse;
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 12px;
    color: #0f172a !important;
  }

  .gcm-table th {
    background: #0a1628;
    color: #ffffff !important;
    padding: 10px;
    border: 1px solid #1e293b;
    text-align: left;
    vertical-align: top;
  }

  .gcm-table td {
    padding: 7px;
    border: 1px solid #e2e8f0;
    vertical-align: top;
    color: #0f172a !important;
  }

  .chip-diurno { background: #fffbeb; border: 1px solid #fde68a; border-radius: 7px; padding: 5px 7px; margin-bottom: 4px; color: #0f172a !important; }
  .chip-noturno { background: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 7px; padding: 5px 7px; margin-bottom: 4px; color: #0f172a !important; }
  .badge-crit-alto { background: #dc2626; color: white !important; padding: 2px 6px; border-radius: 4px; font-size: 10px; font-weight: 800; }
  .badge-crit-mod { background: #f59e0b; color: #0f172a !important; padding: 2px 6px; border-radius: 4px; font-size: 10px; font-weight: 800; }
  .badge-crit-leve { background: #16a34a; color: white !important; padding: 2px 6px; border-radius: 4px; font-size: 10px; font-weight: 800; }
  .alert-box-sm { background: #fef2f2; border: 1px solid #fca5a5; color: #991b1b !important; border-radius: 5px; padding: 3px 6px; font-size: 10px; font-weight: 700; margin-top: 3px; }
</style>
""", unsafe_allow_html=True)

# ==============================================================================
# MOTOR OPERACIONAL DA ESCALA 12/36 + RODÍZIO OBRIGATÓRIO + REFORMULAÇÃO
# ==============================================================================
WEEKDAYS_PT = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
MONTHS_PT = {
    "01": "Janeiro", "02": "Fevereiro", "03": "Março", "04": "Abril",
    "05": "Maio", "06": "Junho", "07": "Julho", "08": "Agosto",
    "09": "Setembro", "10": "Outubro", "11": "Novembro", "12": "Dezembro"
}

def find_staff_by_name(name):
    return next((s for s in db["staff"] if s["warName"].lower() == name.lower()), None)

def get_post_icon(category, requires_driver=False):
    icons = {
        "Trânsito (Viatura Fixa)": "🚦",
        "Vídeo Monitoramento": "📹",
        "CEOP": "📡",
        "Gabinete": "🏛️",
        "Delegacia Justinópolis": "🚔",
        "GPE": "🛡️",
        "Patrulhamento Motorizado": "🚓",
        "Posto Fixo / Patrimonial": "🏢",
    }
    if category in icons:
        return icons[category]
    return "🚓" if requires_driver else "🏢"

def get_days_in_month(month_str, parity_override=None):
    y, m = map(int, month_str.split("-"))
    num_days = calendar.monthrange(y, m)[1]
    parity = parity_override or db.get("parityMode", "odd_alfa")
    days = []
    for d in range(1, num_days + 1):
        dt = date(y, m, d)
        dd, mm = f"{d:02d}", f"{m:02d}"
        date_key = f"{y}-{mm}-{dd}"
        ddmm = f"{dd}-{mm}"
        is_weekend = dt.weekday() in (5, 6)
        is_odd = (d % 2 != 0)
        team = ("Alfa" if is_odd else "Bravo") if parity == "odd_alfa" else ("Bravo" if is_odd else "Alfa")
        holiday = next((h for h in db["holidays"] if h["date"] == ddmm), None)
        days.append({
            "day": d, "dd": dd, "mm": mm, "year": y,
            "dateKey": date_key, "ddmm": ddmm,
            "weekDay": WEEKDAYS_PT[dt.weekday()],
            "isWeekend": is_weekend, "team": team, "holiday": holiday
        })
    return days

def enrich_agent_record(agent_dict):
    stf = find_staff_by_name(agent_dict["name"])
    enriched = dict(agent_dict)
    if stf:
        role = get_agent_fixed_role(stf)
        enriched["isDriver"] = stf.get("isDriver", False)
        enriched["cnhCategory"] = stf.get("cnhCategory", "Não dirige")
        enriched["fixedRole"] = role
        enriched["fixedTraffic"] = (role == "Fixo Trânsito")
        enriched["healthRestriction"] = stf.get("healthRestriction", "Sem restrição")
        enriched["healthNotes"] = stf.get("healthNotes", "")
    else:
        enriched.setdefault("isDriver", False)
        enriched.setdefault("cnhCategory", "Não dirige")
        enriched.setdefault("fixedRole", ROTATIVE_ROLE)
        enriched.setdefault("fixedTraffic", False)
        enriched.setdefault("healthRestriction", "Sem restrição")
        enriched.setdefault("healthNotes", "")
    return enriched

def get_slot_agents(date_key, team, post_id, shift):
    slot_key = f"{date_key}|{post_id}|{shift}"
    if slot_key in db["scheduleOverrides"]:
        return [enrich_agent_record(a) for a in db["scheduleOverrides"][slot_key]]
    return [
        enrich_agent_record({
            "id": s["id"],
            "name": s["warName"],
            "hours": s.get("hours") if s.get("hours") not in ("", "A definir", None) else ("07:00 às 19:00" if shift == "Diurno" else "19:00 às 07:00"),
            "lunch": s.get("lunch") if s.get("lunch") not in ("", "A definir", None) else ("12:00 às 13:00" if shift == "Diurno" else "23:00 às 00:00"),
            "tag": get_agent_fixed_role(s) if is_agent_fixed(s) else ""
        })
        for s in db["staff"]
        if s["status"] == "Ativo" and s["team"] == team and s["postId"] == post_id and s["shift"] == shift
    ]

def ensure_slot_override(date_key, team, post_id, shift):
    slot_key = f"{date_key}|{post_id}|{shift}"
    if slot_key not in db["scheduleOverrides"]:
        raw_list = get_slot_agents(date_key, team, post_id, shift)
        db["scheduleOverrides"][slot_key] = [
            {"id": a["id"], "name": a["name"], "hours": a["hours"], "lunch": a["lunch"], "tag": a.get("tag", "")}
            for a in raw_list
        ]
    return db["scheduleOverrides"][slot_key]

def make_slot_entry(staff_obj, shift, tag=""):
    hrs = staff_obj.get("hours")
    lnc = staff_obj.get("lunch")
    if not hrs or hrs == "A definir":
        hrs = "07:00 às 19:00" if shift == "Diurno" else "19:00 às 07:00"
    if not lnc or lnc == "A definir":
        lnc = "12:00 às 13:00" if shift == "Diurno" else "23:00 às 00:00"
    return {
        "id": staff_obj["id"],
        "name": staff_obj["warName"],
        "hours": hrs,
        "lunch": lnc,
        "tag": tag
    }

def allocate_shift_with_rotation(
    active_agents,
    all_posts,
    shift,
    last_post_map,
    visit_count_map,
    day_index,
    is_shortage_mode=False,
    allow_cover_vacated_fixed=False,
    vacated_fixed_post_ids=None
):
    vacated_fixed_post_ids = vacated_fixed_post_ids or set()
    avail_posts = [p for p in all_posts if p["availability"] == "Disponível para trabalho"]
    avail_post_map = {p["id"]: p for p in avail_posts}
    assignments = {p["id"]: [] for p in all_posts}
    assigned_records = {}

    fixed_agents = [s for s in active_agents if is_agent_fixed(s)]
    rotative_agents = [s for s in active_agents if not is_agent_fixed(s)]
    occupied_fixed_post_ids = set()

    for s in fixed_agents:
        pid = s.get("postId")
        if pid in avail_post_map:
            role = get_agent_fixed_role(s)
            assignments[pid].append(make_slot_entry(s, shift, tag=role))
            occupied_fixed_post_ids.add(pid)
            assigned_records[s["id"]] = (pid, False)

    rotatable_posts = [
        p for p in avail_posts
        if p["id"] not in occupied_fixed_post_ids
        and (
            p.get("category") not in FIXED_ONLY_POST_CATEGORIES
            or (allow_cover_vacated_fixed and p["id"] in vacated_fixed_post_ids)
        )
    ]
    if not rotatable_posts:
        rotatable_posts = [p for p in avail_posts if p["id"] not in occupied_fixed_post_ids]

    rotatable_posts.sort(key=lambda p: (CRIT_PRIORITY.get(p["criticality"], 1), 0 if p.get("requiresDriver") else 1, p["id"]))

    if not rotatable_posts or not rotative_agents:
        return assignments, {"repeated": 0, "uncovered": [], "drivers_missing": []}

    restricted_agents = [s for s in rotative_agents if s.get("healthRestriction", "Sem restrição") != "Sem restrição"]
    unrestricted = [s for s in rotative_agents if s.get("healthRestriction", "Sem restrição") == "Sem restrição"]
    mobile_drivers = [s for s in unrestricted if s.get("isDriver")]
    mobile_others = [s for s in unrestricted if not s.get("isDriver")]

    def order_agents(ags):
        if not ags:
            return []
        ordered = sorted(ags, key=lambda x: x["id"])
        offset = day_index % len(ordered)
        return ordered[offset:] + ordered[:offset]

    restricted_agents = order_agents(restricted_agents)
    mobile_drivers = order_agents(mobile_drivers)
    mobile_others = order_agents(mobile_others)

    def pick_best_post(agent, candidates, prefer_empty=True):
        if not candidates:
            return None, False
        last_pid = last_post_map.get(agent["id"])
        non_repeat = [p for p in candidates if p["id"] != last_pid]
        pool = non_repeat if non_repeat else candidates
        repeated = (len(non_repeat) == 0 and last_pid is not None)

        def score(p):
            curr_cnt = len(assignments[p["id"]])
            empty_rank = (0 if curr_cnt == 0 else 1) if prefer_empty else curr_cnt
            crit_rank = CRIT_PRIORITY.get(p["criticality"], 1)
            visits = visit_count_map.get((agent["id"], p["id"]), 0)
            tie = (candidates.index(p) + day_index) % max(len(candidates), 1)
            return (empty_rank, curr_cnt, crit_rank, visits, tie)

        chosen = min(pool, key=score)
        return chosen, repeated

    assigned_rotative_meta = []

    def place_rotative(agent, post, repeated, pool_tag, candidates):
        if repeated:
            tag = "Exceção: Falta Efetivo"
        elif is_shortage_mode:
            tag = "Recomposto (Falta)"
        else:
            tag = ""
        entry = make_slot_entry(agent, shift, tag=tag)
        assignments[post["id"]].append(entry)
        assigned_records[agent["id"]] = (post["id"], repeated)
        assigned_rotative_meta.append({
            "agent": agent, "post_id": post["id"], "repeated": repeated,
            "pool_tag": pool_tag, "candidates": candidates
        })

    leve_posts = [p for p in rotatable_posts if p["criticality"] == "Leve"]
    mod_posts = [p for p in rotatable_posts if p["criticality"] == "Moderado"]
    restricted_cands = leve_posts if leve_posts else (mod_posts if mod_posts else rotatable_posts)

    for s in restricted_agents:
        chosen, rep = pick_best_post(s, restricted_cands, prefer_empty=True)
        if chosen:
            place_rotative(s, chosen, rep, "restricted", restricted_cands)

    driver_posts = [p for p in rotatable_posts if p.get("requiresDriver")]
    remaining_drivers = list(mobile_drivers)

    for p in driver_posts:
        if not remaining_drivers:
            break
        non_rep_drv = [d for d in remaining_drivers if last_post_map.get(d["id"]) != p["id"]]
        drv_pool = non_rep_drv if non_rep_drv else remaining_drivers
        repeated = (len(non_rep_drv) == 0 and any(last_post_map.get(d["id"]) == p["id"] for d in drv_pool))
        chosen_drv = min(
            drv_pool,
            key=lambda d: (visit_count_map.get((d["id"], p["id"]), 0), remaining_drivers.index(d))
        )
        remaining_drivers.remove(chosen_drv)
        place_rotative(chosen_drv, p, repeated, "driver", driver_posts)

    general_pool = mobile_others + remaining_drivers
    for s in general_pool:
        empty_posts = [p for p in rotatable_posts if len(assignments[p["id"]]) == 0]
        if empty_posts:
            if any(p["id"] != last_post_map.get(s["id"]) for p in empty_posts):
                chosen, rep = pick_best_post(s, empty_posts, prefer_empty=True)
            else:
                chosen, rep = pick_best_post(s, rotatable_posts, prefer_empty=True)
        else:
            chosen, rep = pick_best_post(s, rotatable_posts, prefer_empty=False)
        if chosen:
            place_rotative(s, chosen, rep, "general", rotatable_posts)

    for item_a in assigned_rotative_meta:
        if not item_a["repeated"]:
            continue
        ag_a = item_a["agent"]
        pid_a = item_a["post_id"]
        for item_b in assigned_rotative_meta:
            if item_b is item_a or item_b["pool_tag"] != item_a["pool_tag"]:
                continue
            ag_b = item_b["agent"]
            pid_b = item_b["post_id"]
            if pid_a == pid_b:
                continue
            if last_post_map.get(ag_a["id"]) != pid_b and last_post_map.get(ag_b["id"]) != pid_a:
                assignments[pid_a] = [x for x in assignments[pid_a] if x["id"] != ag_a["id"]]
                assignments[pid_b] = [x for x in assignments[pid_b] if x["id"] != ag_b["id"]]
                new_tag = "Recomposto (Falta)" if is_shortage_mode else ""
                assignments[pid_b].append(make_slot_entry(ag_a, shift, tag=new_tag))
                assignments[pid_a].append(make_slot_entry(ag_b, shift, tag=new_tag))
                item_a["post_id"], item_b["post_id"] = pid_b, pid_a
                item_a["repeated"], item_b["repeated"] = False, False
                assigned_records[ag_a["id"]] = (pid_b, False)
                assigned_records[ag_b["id"]] = (pid_a, False)
                break

    for ag_id, (pid, _) in assigned_records.items():
        last_post_map[ag_id] = pid
        visit_count_map[(ag_id, pid)] = visit_count_map.get((ag_id, pid), 0) + 1

    repeated_count = sum(1 for _, (_, rep) in assigned_records.items() if rep)
    uncovered = [p["name"] for p in rotatable_posts if len(assignments[p["id"]]) == 0]
    drivers_missing = [
        p["name"] for p in avail_posts
        if p.get("requiresDriver") and len(assignments[p["id"]]) > 0
        and not any(enrich_agent_record(a).get("isDriver") for a in assignments[p["id"]])
    ]
    return assignments, {
        "repeated": repeated_count,
        "uncovered": uncovered,
        "drivers_missing": drivers_missing
    }

def formulate_month_schedule(month_str, parity_mode, preserve_last_minute=True):
    days = get_days_in_month(month_str, parity_override=parity_mode)
    last_post_map = {}
    visit_count_map = {}
    total_repeated = 0

    for idx_d, d in enumerate(days):
        for sh in ("Diurno", "Noturno"):
            active_agents = [
                s for s in db["staff"]
                if s["status"] == "Ativo" and s["team"] == d["team"] and s["shift"] == sh
            ]
            preserved_lm = {}
            if preserve_last_minute:
                for p in db["posts"]:
                    sk = f"{d['dateKey']}|{p['id']}|{sh}"
                    if sk in db["scheduleOverrides"]:
                        lm_items = [
                            a for a in db["scheduleOverrides"][sk]
                            if a.get("tag") in ("Última Hora", "Reforço", "Hora Extra", "Permuta", "Cobertura Motorista")
                        ]
                        if lm_items:
                            preserved_lm[p["id"]] = lm_items

            assignments, stats = allocate_shift_with_rotation(
                active_agents=active_agents,
                all_posts=db["posts"],
                shift=sh,
                last_post_map=last_post_map,
                visit_count_map=visit_count_map,
                day_index=idx_d,
                is_shortage_mode=False
            )
            total_repeated += stats["repeated"]

            for p in db["posts"]:
                sk = f"{d['dateKey']}|{p['id']}|{sh}"
                final_list = list(assignments[p["id"]])
                if p["id"] in preserved_lm:
                    existing_names = {x["name"].lower() for x in final_list}
                    for lm in preserved_lm[p["id"]]:
                        if lm["name"].lower() not in existing_names:
                            final_list.append(lm)
                db["scheduleOverrides"][sk] = final_list

    y, m = month_str.split("-")
    db.setdefault("savedMonths", {})[month_str] = {
        "label": f"{MONTHS_PT.get(m, m)}/{y}",
        "parityMode": parity_mode,
        "updatedAt": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "repeatedExceptions": total_repeated
    }
    return len(days), total_repeated

def get_previous_duty_posts_for_day(target_day_obj, shift):
    all_days = get_days_in_month(f"{target_day_obj['year']}-{target_day_obj['mm']}")
    prev_days = [d for d in all_days if d["day"] < target_day_obj["day"] and d["team"] == target_day_obj["team"]]
    last_post_map = {}
    visit_count_map = {}
    for d in prev_days:
        for p in db["posts"]:
            ags = get_slot_agents(d["dateKey"], d["team"], p["id"], shift)
            for a in ags:
                ag_id = a.get("id")
                if ag_id:
                    last_post_map[ag_id] = p["id"]
                    visit_count_map[(ag_id, p["id"])] = visit_count_map.get((ag_id, p["id"]), 0) + 1
    return last_post_map, visit_count_map

def reformulate_day_shortage(target_day_obj, shifts_to_run, absent_ids, allow_cover_vacated_fixed=False):
    summary_lines = []
    for sh in shifts_to_run:
        active_team_shift = [
            s for s in db["staff"]
            if s["status"] == "Ativo" and s["team"] == target_day_obj["team"] and s["shift"] == sh
        ]
        present_agents = [s for s in active_team_shift if s["id"] not in absent_ids]
        absent_fixed_posts = {
            s["postId"] for s in active_team_shift
            if s["id"] in absent_ids and is_agent_fixed(s)
        }
        last_post_map, visit_count_map = get_previous_duty_posts_for_day(target_day_obj, sh)

        assignments, stats = allocate_shift_with_rotation(
            active_agents=present_agents,
            all_posts=db["posts"],
            shift=sh,
            last_post_map=last_post_map,
            visit_count_map=visit_count_map,
            day_index=target_day_obj["day"],
            is_shortage_mode=True,
            allow_cover_vacated_fixed=allow_cover_vacated_fixed,
            vacated_fixed_post_ids=absent_fixed_posts
        )

        for p in db["posts"]:
            sk = f"{target_day_obj['dateKey']}|{p['id']}|{sh}"
            db["scheduleOverrides"][sk] = assignments[p["id"]]

        info = f"**{sh}:** {len(present_agents)} agente(s) redistribuído(s)"
        if stats["uncovered"]:
            info += f" • Sem cobertura por falta: {', '.join(stats['uncovered'])}"
        if stats["drivers_missing"]:
            info += f" • Atenção sem motorista: {', '.join(stats['drivers_missing'])}"
        summary_lines.append(info)
    return summary_lines

def generate_next_re():
    max_num = 300
    for s in db["staff"]:
        digits = "".join(ch for ch in str(s.get("re", "")) if ch.isdigit())
        if digits:
            max_num = max(max_num, int(digits))
    return f"GCM-{max_num + 1}"

def crit_badge_html(crit):
    if crit == "Alto":
        return '<span class="badge-crit-alto">🔴 ALTO</span>'
    if crit == "Moderado":
        return '<span class="badge-crit-mod">🟡 MODERADO</span>'
    return '<span class="badge-crit-leve">🟢 LEVE</span>'

def get_health_warnings():
    post_map = {p["id"]: p for p in db["posts"]}
    warnings = []
    for s in db["staff"]:
        if s["status"] == "Ativo" and s.get("healthRestriction", "Sem restrição") != "Sem restrição":
            p = post_map.get(s["postId"])
            if p and p["criticality"] in ("Alto", "Moderado"):
                warnings.append((s, p))
    return warnings

def build_printable_a4_html(days, visible_posts, orientation="landscape"):
    logo_src = db["logoDataUrl"] if db.get("logoDataUrl") else DEFAULT_LOGO_DATA_URI
    y, m = db["currentMonth"].split("-")
    rows_html = []
    for d in days:
        hol_txt = f'<div style="font-size:9px;color:#b91c1c;font-weight:bold;">★ {d["holiday"]["name"]}</div>' if d["holiday"] else ""
        cells = []
        for p in visible_posts:
            if p["availability"] != "Disponível para trabalho":
                cells.append(f'<td style="border:1px solid #cbd5e1;padding:4px;font-size:9px;text-align:center;color:#64748b;">{p["availability"]}</td>')
            else:
                diurno = get_slot_agents(d["dateKey"], d["team"], p["id"], "Diurno")
                noturno = get_slot_agents(d["dateKey"], d["team"], p["id"], "Noturno")
                def fmt_list(arr):
                    if not arr: return "—"
                    parts = []
                    for a in arr:
                        drv = f" [🚗 CNH {a['cnhCategory']}]" if a.get("isDriver") else ""
                        f_role = get_agent_fixed_role(a)
                        role_txt = f" [{FIXED_ROLE_META[f_role]['icon']} {FIXED_ROLE_META[f_role]['short']}]" if f_role != ROTATIVE_ROLE else ""
                        tag = f" [{a['tag']}]" if a.get("tag") and a["tag"] != f_role else ""
                        parts.append(f"<strong>{a['name']}</strong>{drv}{role_txt}{tag} <span style='color:#475569;'>({a['hours']} | Ref: {a['lunch']})</span>")
                    return "<br/>".join(parts)
                cells.append(f"""
                <td style="border:1px solid #cbd5e1;padding:4px;font-size:9px;vertical-align:top;">
                  <div style="margin-bottom:3px;"><span style="font-weight:bold;color:#92400e;">☀️ D:</span> {fmt_list(diurno)}</div>
                  <div style="border-top:1px dashed #e2e8f0;padding-top:2px;"><span style="font-weight:bold;color:#1e293b;">🌙 N:</span> {fmt_list(noturno)}</div>
                </td>""")
        bg = "#fef2f2" if d["holiday"] else ("#fffbeb" if d["isWeekend"] else "#ffffff")
        rows_html.append(f"""
        <tr style="background:{bg};">
          <td style="border:1px solid #cbd5e1;padding:4px;font-size:10px;font-weight:bold;white-space:nowrap;">{d["dd"]}/{d["mm"]} ({d["weekDay"]}) {hol_txt}</td>
          <td style="border:1px solid #cbd5e1;padding:4px;font-size:10px;font-weight:bold;text-align:center;">Eq. {d["team"]}</td>
          {"".join(cells)}
        </tr>""")

    headers_posts = "".join([
        f'<th style="border:1px solid #334155;padding:5px;">{p["name"]}<br/><span style="font-size:8px;color:#fde047;">{p.get("category","Posto")} • {p["criticality"]}</span></th>'
        for p in visible_posts
    ])

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>Escala Oficial A4 - GCM Ribeirão das Neves ({m}/{y})</title>
<style>
  @page {{ size: A4 {orientation}; margin: 8mm; }}
  body {{ font-family: Arial, sans-serif; color: #0f172a; margin: 0; padding: 10px; }}
  table {{ width: 100%; border-collapse: collapse; }}
  .print-btn-bar {{ background: #0a1628; color: white; padding: 10px 16px; margin-bottom: 12px; border-radius: 8px; display: flex; justify-content: space-between; align-items: center; }}
  @media print {{ .print-btn-bar {{ display: none !important; }} }}
</style>
</head>
<body>
  <div class="print-btn-bar">
    <span><strong>Folha Oficial A4 Pronta</strong> — Guarda Civil Municipal de Ribeirão das Neves</span>
    <button onclick="window.print()" style="background:#eab308;color:#000;border:none;padding:8px 16px;border-radius:6px;font-weight:bold;cursor:pointer;">🖨️ Imprimir Agora / Salvar PDF</button>
  </div>
  <div style="display:flex;align-items:center;justify-content:space-between;border-bottom:2px solid #0f172a;padding-bottom:8px;margin-bottom:10px;">
    <div style="display:flex;align-items:center;gap:12px;">
      <img src="{logo_src}" style="width:55px;height:65px;object-fit:contain;" />
      <div>
        <div style="font-size:11px;font-weight:bold;text-transform:uppercase;">Prefeitura Municipal de Ribeirão das Neves - MG</div>
        <div style="font-size:16px;font-weight:900;">GUARDA CIVIL MUNICIPAL — SUBCOMANDO OPERACIONAL</div>
        <div style="font-size:11px;">Escala Mensal 12/36 • Referência: <strong>{MONTHS_PT.get(m, m)} / {y}</strong></div>
      </div>
    </div>
    <div style="text-align:right;font-size:10px;">
      <div>Emitido em: {datetime.now().strftime("%d/%m/%Y")}</div>
      <div>Emergência GCM: <strong>153</strong></div>
    </div>
  </div>
  <table>
    <thead>
      <tr style="background:#0f172a;color:#fff;font-size:10px;">
        <th style="border:1px solid #334155;padding:5px;">Data / Dia</th>
        <th style="border:1px solid #334155;padding:5px;">Guarnição</th>
        {headers_posts}
      </tr>
    </thead>
    <tbody>{"".join(rows_html)}</tbody>
  </table>
  <div style="display:flex;justify-content:space-around;margin-top:26px;padding-top:16px;font-size:11px;text-align:center;">
    <div style="width:260px;border-top:1px solid #0f172a;padding-top:4px;"><strong>Subcomandante da GCM</strong><br/>Guarda Civil Municipal de Ribeirão das Neves</div>
    <div style="width:260px;border-top:1px solid #0f172a;padding-top:4px;"><strong>Comandante Geral da GCM</strong><br/>Homologação Oficial</div>
  </div>
</body>
</html>"""

# ==============================================================================
# CABEÇALHO — PONTO ÚNICO DE TROCA DA LOGOTIPO NO CANTO SUPERIOR ESQUERDO
# ==============================================================================
logo_src = db["logoDataUrl"] if db.get("logoDataUrl") else DEFAULT_LOGO_DATA_URI
role_text = "⚡ MODO SUBCOMANDO ATIVO (EDIÇÃO)" if st.session_state.is_admin else "👁️ MODO EQUIPE (SOMENTE LEITURA)"
role_bg = "#eab308; color:#0f172a;" if st.session_state.is_admin else "#1e293b; color:#e2e8f0;"
storage_badge = st.session_state.get("storage_mode", "")
sync_time = st.session_state.get("last_sync_time", "")
storage_text = f"{storage_badge} ({sync_time})" if sync_time else storage_badge

col_logo, col_title, col_actions = st.columns([1.15, 5.8, 3.55])

with col_logo:
    st.markdown(f"""
    <div style="background:#0a1628; border:2px solid #eab308; border-radius:12px; padding:5px; text-align:center; width:82px; margin:0 auto 4px auto;">
      <img src="{logo_src}" style="width:62px; height:72px; object-fit:contain;" />
    </div>
    """, unsafe_allow_html=True)
    with st.popover("📷 Trocar", use_container_width=True):
        st.caption("Alterar Logotipo do Cabeçalho")
        uploaded_logo = st.file_uploader("Selecionar imagem (PNG/JPG)", type=["png", "jpg", "jpeg", "webp"], key="logo_up")
        if uploaded_logo is not None:
            b64 = base64.b64encode(uploaded_logo.read()).decode("utf-8")
            mime = uploaded_logo.type or "image/png"
            db["logoDataUrl"] = f"data:{mime};base64,{b64}"
            save_data()
            st.rerun()
        if db.get("logoDataUrl") and st.button("Restaurar Padrão", key="btn_reset_logo", use_container_width=True):
            db["logoDataUrl"] = ""
            save_data()
            st.rerun()

with col_title:
    st.markdown(f"""
    <div class="gcm-header-card">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
        <div>
          <div style="font-size:11px; font-weight:800; color:#eab308; letter-spacing:1px; text-transform:uppercase;">
            Prefeitura Municipal de Ribeirão das Neves • MG
          </div>
          <div style="font-size:21px; font-weight:900; line-height:1.15; margin:2px 0;">
            GUARDA CIVIL MUNICIPAL
          </div>
          <div style="font-size:12px; color:#cbd5e1;">
            Secretaria Municipal de Segurança e Trânsito • Subcomando Operacional
          </div>
        </div>
        <div style="display:flex; flex-direction:column; align-items:flex-end; gap:4px;">
          <span style="padding:5px 12px; border-radius:999px; font-size:11px; font-weight:800; background:{role_bg}">
            {role_text}
          </span>
          <span style="font-size:10px; color:#94a3b8; font-weight:600;">{storage_text}</span>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

with col_actions:
    c_auth, c_sheets, c_pass, c_bkp = st.columns(4)
    with c_auth:
        if not st.session_state.is_admin:
            with st.popover("🔐 Admin", use_container_width=True):
                pin = st.text_input("Senha (Padrão: 153)", type="password", key="auth_pin_input")
                if st.button("Entrar", type="primary", key="btn_auth_login", use_container_width=True):
                    if pin == db.get("adminPassword", "153"):
                        st.session_state.is_admin = True
                        st.rerun()
                    else:
                        st.error("Senha incorreta!")
        else:
            if st.button("🔒 Sair", key="btn_auth_logout", use_container_width=True):
                st.session_state.is_admin = False
                st.rerun()

    with c_sheets:
        sheets_ok = not bool(st.session_state.get("gsheet_error")) and "Conectado" in st.session_state.get("storage_mode", "")
        with st.popover("☁️ Sheets" if sheets_ok else "⚠️ Sheets", use_container_width=True):
            if sheets_ok:
                st.success("Conectado ao Google Sheets!")
                if st.session_state.get("gsheet_email"):
                    st.caption(f"Robô: `{st.session_state['gsheet_email']}`")
            else:
                st.error("Google Sheets não conectado:")
                st.code(st.session_state.get("gsheet_error", "Verifique Secrets e permissões da planilha."), language=None)
            if st.button("🔄 Gravar no Sheets Agora", type="primary", key="btn_force_push_sheets", use_container_width=True):
                ok = save_data(force_reconnect=True)
                if ok:
                    st.success("Dados gravados na aba Dados_Sistema do Sheets!")
                st.rerun()
            if st.button("📥 Recarregar do Sheets", key="btn_force_pull_sheets", use_container_width=True):
                st.session_state.db = load_data(force_reconnect=True)
                st.rerun()

    with c_pass:
        if st.session_state.is_admin:
            with st.popover("🔑 Senha", use_container_width=True):
                curr_p = st.text_input("Senha Atual", type="password", key="pass_curr_input")
                new_p = st.text_input("Nova Senha", type="password", key="pass_new_input")
                if st.button("Atualizar", key="btn_pass_save", use_container_width=True):
                    if curr_p != db.get("adminPassword", "153"):
                        st.error("Senha atual incorreta.")
                    elif len(new_p.strip()) < 3:
                        st.error("Mínimo de 3 caracteres.")
                    else:
                        db["adminPassword"] = new_p.strip()
                        save_data()
                        st.success("Senha atualizada!")

    with c_bkp:
        with st.popover("💾 Backup", use_container_width=True):
            st.download_button(
                "📥 Salvar (.json)",
                data=json.dumps(db, ensure_ascii=False, indent=2),
                file_name=f"Backup_GCM_Neves_{db['currentMonth']}.json",
                mime="application/json",
                key="btn_bkp_download",
                use_container_width=True
            )
            if st.session_state.is_admin:
                up_json = st.file_uploader("Restaurar JSON", type=["json"], key="bkp_json_up")
                if up_json is not None and st.button("Carregar Backup", key="btn_bkp_load", use_container_width=True):
                    st.session_state.db = normalize_db(json.loads(up_json.read().decode("utf-8")))
                    save_data()
                    st.rerun()

if st.session_state.is_admin and st.session_state.get("gsheet_error"):
    st.error(f"⚠️ **Google Sheets desconectado — clique em `⚠️ Sheets` no topo para reconectar:** {st.session_state['gsheet_error']}")

if st.session_state.is_admin:
    h_warns = get_health_warnings()
    if h_warns:
        nomes_alerta = ", ".join([f"{s['warName']} ({p['name']} - {p['criticality']})" for s, p in h_warns])
        st.warning(f"🩺 **Alerta de Saúde / Ergonomia:** {len(h_warns)} agente(s) com limitação física em posto de maior intensidade: {nomes_alerta}.")

# ==============================================================================
# NAVEGAÇÃO PERSISTENTE POR ABAS (NUNCA REDIRECIONA PARA A ABA INICIAL)
# ==============================================================================
ativos_count = sum(1 for s in db["staff"] if s["status"] == "Ativo")
nav_items = [
    ("escala", "📅 Escala 12/36 Mensal"),
    ("efetivo", f"👥 Efetivo & Saúde ({ativos_count}/{len(db['staff'])})"),
    ("postos", f"🚓 Postos & Setores ({len(db['posts'])})"),
    ("ferias", f"🏖️ Férias & Licenças ({len(db['leaves'])})"),
    ("avisos", f"📢 Mural de Avisos ({len(db['notices'])})"),
]

nav_cols = st.columns(len(nav_items))
for idx_nav, (tab_key, tab_label) in enumerate(nav_items):
    btn_type = "primary" if st.session_state.active_tab == tab_key else "secondary"
    if nav_cols[idx_nav].button(tab_label, key=f"nav_btn_{tab_key}", type=btn_type, use_container_width=True):
        st.session_state.active_tab = tab_key
        st.rerun()

st.divider()

# ==============================================================================
# ABA 1: ESCALA 12/36 MENSAL
# ==============================================================================
if st.session_state.active_tab == "escala":
    with st.container(border=True):
        l1, l2 = st.columns([4.2, 1.1])
        with l1:
            st.markdown("""
            **🏛️ Legenda de Feriados, Eventos Municipais (Ribeirão das Neves) & Especialidades Fixas:**  
            🔴 `Feriado Nacional` | 🔵 `Evento Municipal` | 🟣 `Operação Especial` | 🟠 `FDS` | 🚦 `Trânsito` | 📹 `Vídeo Monit.` | 📡 `CEOP` | 🏛️ `Gabinete` | 🚔 `Del. Justinópolis` | 🛡️ `GPE` | 🚗 `Motorista` | 🩺 `Saúde` | ⚡ `Última Hora`
            """)
            curr_y, curr_m = db["currentMonth"].split("-")
            month_hols = [h for h in db["holidays"] if h["date"].endswith(f"-{curr_m}")]
            if month_hols:
                badges = " &nbsp;•&nbsp; ".join([
                    f"{'🔴' if h['type']=='nacional' else ('🔵' if h['type']=='municipal' else '🟣')} **{h['date'].replace('-','/')}**: {h['name']}"
                    for h in month_hols
                ])
                st.markdown(f"**Datas deste mês:** {badges}")
            else:
                st.caption("Nenhum feriado ou evento municipal cadastrado para este mês.")
        with l2:
            if st.session_state.is_admin:
                with st.popover("➕ Feriado / Evento", use_container_width=True):
                    h_date = st.text_input("Dia-Mês (DD-MM)", placeholder="Ex: 05-08", key="hol_date_in")
                    h_name = st.text_input("Nome do Feriado/Evento", key="hol_name_in")
                    h_type = st.selectbox("Categoria", ["municipal", "nacional", "operacao"], key="hol_type_in")
                    if st.button("Salvar na Legenda", type="primary", key="btn_hol_save", use_container_width=True):
                        if h_date and h_name:
                            db["holidays"].append({"date": h_date.strip(), "name": h_name.strip(), "type": h_type})
                            save_data()
                            st.rerun()

    saved_months = db.get("savedMonths", {})
    if saved_months:
        sm_keys = sorted(saved_months.keys())
        sm_c1, sm_c2 = st.columns([3.5, 1.2])
        with sm_c1:
            info_curr = saved_months.get(db["currentMonth"])
            if info_curr:
                st.success(f"📌 **Escala Oficial Salva ({info_curr['label']}):** formulada em {info_curr['updatedAt']} com rodízio obrigatório antirrepetição.")
            else:
                st.info("ℹ️ Este mês ainda está em pré-visualização padrão. Use **⚙️ Formular Escala** para gerar o rodízio obrigatório sem repetição e salvar.")
        with sm_c2:
            quick_m = st.selectbox(
                "Abrir Mês Salvo",
                sm_keys,
                index=sm_keys.index(db["currentMonth"]) if db["currentMonth"] in sm_keys else 0,
                format_func=lambda k: f"📁 {saved_months[k]['label']}",
                key="saved_month_quick_sel",
                label_visibility="collapsed"
            )
            if quick_m != db["currentMonth"] and st.button("Abrir Mês Selecionado", key="btn_open_saved_month", use_container_width=True):
                db["currentMonth"] = quick_m
                db["parityMode"] = saved_months[quick_m].get("parityMode", db["parityMode"])
                save_data()
                st.rerun()

    unassigned_agents = [
        s for s in db["staff"]
        if s["status"] == "Ativo" and (s.get("team") not in ("Alfa", "Bravo") or s.get("shift") not in ("Diurno", "Noturno"))
    ]
    if st.session_state.is_admin and unassigned_agents:
        st.info(f"📋 **{len(unassigned_agents)} agente(s) importado(s)** ainda sem Guarnição/Turno definido. Use o botão **📋 Definir Equipe/Turno** abaixo para alocá-los antes de formular a escala.")

    with st.container(border=True):
        f1, f2, f3, f4, f5, f6 = st.columns(6)
        with f1:
            cy, cm = db["currentMonth"].split("-")
            mc1, mc2 = st.columns(2)
            sel_m = mc1.selectbox("Mês", list(MONTHS_PT.keys()), index=list(MONTHS_PT.keys()).index(cm), format_func=lambda k: MONTHS_PT[k][:3], key="flt_month_sel")
            years_list = ["2025", "2026", "2027", "2028", "2029", "2030"]
            sel_y = mc2.selectbox("Ano", years_list, index=years_list.index(cy) if cy in years_list else 1, key="flt_year_sel")
            if f"{sel_y}-{sel_m}" != db["currentMonth"]:
                db["currentMonth"] = f"{sel_y}-{sel_m}"
                save_data()
                st.rerun()
            parity_label = st.selectbox(
                "Ciclo 12x36",
                ["odd_alfa", "odd_bravo"],
                index=0 if db.get("parityMode") == "odd_alfa" else 1,
                format_func=lambda x: "Ímpar: Alfa / Par: Bravo" if x == "odd_alfa" else "Ímpar: Bravo / Par: Alfa",
                key="flt_parity_sel"
            )
            if parity_label != db.get("parityMode"):
                db["parityMode"] = parity_label
                save_data()
                st.rerun()

        all_days_month = get_days_in_month(db["currentMonth"])

        with f2:
            search_query = st.text_input("2. Pesquisar Nome ou Dia", placeholder="Ex: GCM Silva, Dia 12, 15/11...", key="flt_search_in")

        with f3:
            day_options = ["ALL", "HOLIDAYS", "WEEKENDS"] + [d["dd"] for d in all_days_month]
            def fmt_day_opt(val):
                if val == "ALL": return f"📅 Todos os Dias ({len(all_days_month)})"
                if val == "HOLIDAYS": return "🏛️ Apenas Feriados / Eventos"
                if val == "WEEKENDS": return "🟠 Apenas Finais de Semana"
                d_obj = next((x for x in all_days_month if x["dd"] == val), None)
                return f"Dia {d_obj['dd']}/{d_obj['mm']} ({d_obj['weekDay']}) - Eq. {d_obj['team']}" if d_obj else val
            filter_day = st.selectbox("3. Filtrar Dia / Feriado", day_options, format_func=fmt_day_opt, key="flt_day_sel")

        with f4:
            filter_shift_team = st.selectbox(
                "4. Guarnição / Turno",
                ["ALL", "TEAM_ALFA", "TEAM_BRAVO", "SHIFT_DIURNO", "SHIFT_NOTURNO"],
                format_func=lambda x: {
                    "ALL": "👥 Todas Guarnições & Turnos",
                    "TEAM_ALFA": "🛡️ Apenas ALFA",
                    "TEAM_BRAVO": "⚔️ Apenas BRAVO",
                    "SHIFT_DIURNO": "☀️ Apenas DIURNO (07h-19h)",
                    "SHIFT_NOTURNO": "🌙 Apenas NOTURNO (19h-07h)"
                }[x],
                key="flt_shift_team_sel"
            )

        with f5:
            filter_avail = st.selectbox(
                "5. Disponibilidade do Posto",
                ["AVAILABLE_ONLY", "ALL", "Sem expediente", "Não selecionar"],
                format_func=lambda x: "🟢 Disponível para trabalho" if x == "AVAILABLE_ONLY" else ("📋 Todos os Postos" if x == "ALL" else x),
                key="flt_avail_sel"
            )

        with f6:
            filter_crit = st.selectbox(
                "6. Criticidade / Setor",
                ["ALL", "Alto", "Moderado", "Leve"] + list(FIXED_ONLY_POST_CATEGORIES),
                format_func=lambda x: {
                    "ALL": "🚨 Todos os Níveis",
                    "Alto": "🔴 Patrulhamento Alto",
                    "Moderado": "🟡 Patrulhamento Moderado",
                    "Leve": "🟢 Patrulhamento Leve",
                    "Trânsito (Viatura Fixa)": "🚦 Apenas Trânsito",
                    "Vídeo Monitoramento": "📹 Apenas Vídeo Monitoramento",
                    "CEOP": "📡 Apenas CEOP",
                    "Gabinete": "🏛️ Apenas Gabinete",
                    "Delegacia Justinópolis": "🚔 Apenas Del. Justinópolis",
                    "GPE": "🛡️ Apenas GPE"
                }.get(x, x),
                key="flt_crit_sel"
            )

    visible_posts = [
        p for p in db["posts"]
        if (filter_avail == "ALL" or (filter_avail == "AVAILABLE_ONLY" and p["availability"] == "Disponível para trabalho") or p["availability"] == filter_avail)
        and (
            filter_crit == "ALL"
            or (filter_crit in FIXED_ONLY_POST_CATEGORIES and p.get("category") == filter_crit)
            or p["criticality"] == filter_crit
        )
    ]

    filtered_days = []
    q_low = search_query.strip().lower()
    for d in all_days_month:
        if filter_day == "HOLIDAYS" and not d["holiday"]: continue
        if filter_day == "WEEKENDS" and not d["isWeekend"]: continue
        if filter_day not in ("ALL", "HOLIDAYS", "WEEKENDS") and d["dd"] != filter_day: continue
        if filter_shift_team == "TEAM_ALFA" and d["team"] != "Alfa": continue
        if filter_shift_team == "TEAM_BRAVO" and d["team"] != "Bravo": continue

        if q_low:
            date_match = (f"dia {d['day']}" in q_low) or (f"dia {d['dd']}" in q_low) or (f"{d['dd']}/{d['mm']}" in q_low) or (d["weekDay"].lower() in q_low)
            hol_match = d["holiday"] and (q_low in d["holiday"]["name"].lower())
            ag_match = False
            for p in visible_posts:
                for sh in ("Diurno", "Noturno"):
                    for ag in get_slot_agents(d["dateKey"], d["team"], p["id"], sh):
                        if q_low in ag["name"].lower() or q_low in ag.get("tag", "").lower() or q_low in get_agent_fixed_role(ag).lower():
                            ag_match = True
            if not (date_match or hol_match or ag_match):
                continue
        filtered_days.append(d)

    tb1, tb2, tb3, tb4 = st.columns([1.4, 1.8, 2.3, 1.3])
    with tb1:
        view_mode = st.radio("Visualização", ["🖥️ Tabela (PC)", "📱 Cards (Mobile)"], horizontal=True, label_visibility="collapsed", key="escala_view_radio")

    with tb2:
        if st.session_state.is_admin:
            with st.popover("⚙️ Formular Escala", use_container_width=True):
                st.markdown("**⚙️ Formular e Salvar Escala Mensal (Rodízio Obrigatório)**")
                st.caption(
                    "Gera a escala de qualquer mês respeitando os agentes fixos, motoristas nas viaturas, "
                    "restrições de saúde (nível Leve) e **proibindo repetir o mesmo posto em plantões consecutivos**."
                )
                fc_m, fc_y = st.columns(2)
                fm_m = fc_m.selectbox("Mês", list(MONTHS_PT.keys()), index=list(MONTHS_PT.keys()).index(cm), format_func=lambda k: MONTHS_PT[k], key="fm_month_sel")
                fm_y = fc_y.selectbox("Ano", years_list, index=years_list.index(cy) if cy in years_list else 1, key="fm_year_sel")
                fm_parity = st.selectbox(
                    "Ciclo 12x36 deste mês",
                    ["odd_alfa", "odd_bravo"],
                    index=0 if db.get("parityMode") == "odd_alfa" else 1,
                    format_func=lambda x: "Ímpar: Alfa / Par: Bravo" if x == "odd_alfa" else "Ímpar: Bravo / Par: Alfa",
                    key="fm_parity_sel"
                )
                fm_keep_lm = st.checkbox("Preservar inclusões de Última Hora já lançadas", value=True, key="fm_keep_lm_chk")
                fm_switch = st.checkbox("Abrir este mês na tela ao finalizar", value=True, key="fm_switch_chk")

                if st.button("🚀 Formular e Salvar Mês", type="primary", key="btn_formulate_month", use_container_width=True):
                    target_m = f"{fm_y}-{fm_m}"
                    n_days, n_rep = formulate_month_schedule(target_m, fm_parity, preserve_last_minute=fm_keep_lm)
                    if fm_switch:
                        db["currentMonth"] = target_m
                        db["parityMode"] = fm_parity
                    save_data()
                    msg = f"Escala de {MONTHS_PT[fm_m]}/{fm_y} ({n_days} dias) formulada e salva!"
                    if n_rep > 0:
                        msg += f" ({n_rep} exceção(ões) sinalizada(s) por falta de efetivo para alternância)."
                    st.session_state.last_reform_msg = msg
                    st.rerun()

    with tb3:
        if st.session_state.is_admin:
            with st.popover("🚨 Reformular Escala Pela Falta de Efetivo", use_container_width=True):
                st.markdown("**🚨 Reformular Dia por Falta de Efetivo**")
                st.caption(
                    "Selecione o dia e quem faltou. Os **agentes fixos permanecem intocados** nos seus setores, "
                    "e o efetivo móvel é rearranjado automaticamente priorizando criticidade Alta/Moderada e motoristas."
                )
                rf_day = st.selectbox(
                    "1. Dia a Reformular",
                    all_days_month,
                    format_func=lambda x: f"Dia {x['dd']}/{x['mm']} ({x['weekDay']}) - Equipe {x['team']}",
                    key="rf_day_sel"
                )
                rf_shift_opt = st.selectbox("2. Turno Afetado", ["Diurno", "Noturno", "Ambos os Turnos"], key="rf_shift_sel")
                rf_shifts = ["Diurno", "Noturno"] if rf_shift_opt == "Ambos os Turnos" else [rf_shift_opt]

                day_staff_pool = [
                    s for s in db["staff"]
                    if s["status"] == "Ativo" and s["team"] == rf_day["team"] and s["shift"] in rf_shifts
                ]
                staff_id_map = {s["id"]: s for s in day_staff_pool}
                rf_absent = st.multiselect(
                    "3. Agentes que NÃO podem trabalhar neste dia",
                    options=[s["id"] for s in day_staff_pool],
                    format_func=lambda sid: (
                        f"{staff_id_map[sid]['warName']} ({staff_id_map[sid]['shift']} • "
                        f"{'🔒 ' + get_agent_fixed_role(staff_id_map[sid]) if is_agent_fixed(staff_id_map[sid]) else '🔄 Rotativo'}"
                        f"{' • 🚗' if staff_id_map[sid].get('isDriver') else ''})"
                    ),
                    key="rf_absent_ms"
                )
                rf_cover_fixed = st.checkbox(
                    "Se um agente FIXO faltar, permitir cobrir o posto dele com efetivo móvel",
                    value=False,
                    key="rf_cover_fixed_chk"
                )

                if st.button("🔄 Reformular Escala do Dia", type="primary", key="btn_reformulate_day", use_container_width=True):
                    summary = reformulate_day_shortage(
                        target_day_obj=rf_day,
                        shifts_to_run=rf_shifts,
                        absent_ids=set(rf_absent),
                        allow_cover_vacated_fixed=rf_cover_fixed
                    )
                    save_data()
                    st.session_state.last_reform_msg = f"Dia {rf_day['dd']}/{rf_day['mm']} reformulado! " + " | ".join(summary)
                    st.rerun()

    with tb4:
        a4_html_doc = build_printable_a4_html(filtered_days, visible_posts, "landscape")
        with st.popover("🖨️ Imprimir A4", use_container_width=True):
            st.download_button(
                "📥 Baixar Folha A4 (.html)",
                data=a4_html_doc,
                file_name=f"Escala_A4_GCM_Neves_{db['currentMonth']}.html",
                mime="text/html",
                type="primary",
                key="btn_a4_dl",
                use_container_width=True
            )
            if st.checkbox("Pré-visualizar A4 aqui", key="chk_a4_prev"):
                components.html(a4_html_doc, height=520, scrolling=True)

    if st.session_state.get("last_reform_msg"):
        st.success(f"✅ {st.session_state.pop('last_reform_msg')}")

    if st.session_state.is_admin:
        ad0, ad1, ad2, ad3 = st.columns([1.8, 1.6, 1.6, 1.2])
        with ad0:
            lbl_alloc = f"📋 Definir Equipe/Turno ({len(unassigned_agents)} pend.)" if unassigned_agents else "📋 Definir Equipe/Turno"
            with st.popover(lbl_alloc, use_container_width=True):
                st.markdown("**📋 Alocar Equipe (Alfa/Bravo) e Turno (Diurno/Noturno)**")
                st.caption("Selecione um ou vários agentes cadastrados/importados e defina em qual Guarnição e Turno eles entram na escala.")
                all_active_staff = [s for s in db["staff"] if s["status"] == "Ativo"]
                s_map_alloc = {s["id"]: s for s in all_active_staff}
                only_unassigned = st.checkbox("Mostrar apenas quem está 'A definir'", value=bool(unassigned_agents), key="alloc_only_undef")
                pool_alloc = unassigned_agents if only_unassigned else all_active_staff
                sel_alloc_ids = st.multiselect(
                    "Selecionar servidores",
                    options=[s["id"] for s in pool_alloc],
                    format_func=lambda sid: f"{s_map_alloc[sid]['warName']} (Eq: {s_map_alloc[sid]['team']} | {s_map_alloc[sid]['shift']})",
                    key="alloc_ms_ids"
                )
                ac1, ac2 = st.columns(2)
                alloc_team = ac1.selectbox("Guarnição", ["Alfa", "Bravo", "Dividir Alfa / Bravo"], key="alloc_team_sel")
                alloc_shift = ac2.selectbox("Turno", ["Diurno", "Noturno"], key="alloc_shift_sel")
                if st.button("✅ Aplicar Equipe e Turno", type="primary", key="btn_apply_alloc", use_container_width=True):
                    if sel_alloc_ids:
                        for idx_a, sid in enumerate(sel_alloc_ids):
                            stf_obj = s_map_alloc[sid]
                            stf_obj["team"] = ("Alfa" if idx_a % 2 == 0 else "Bravo") if alloc_team == "Dividir Alfa / Bravo" else alloc_team
                            stf_obj["shift"] = alloc_shift
                            stf_obj["hours"] = "07:00 às 19:00" if alloc_shift == "Diurno" else "19:00 às 07:00"
                            stf_obj["lunch"] = "12:00 às 13:00" if alloc_shift == "Diurno" else "23:00 às 00:00"
                        save_data()
                        st.session_state.last_reform_msg = f"{len(sel_alloc_ids)} servidor(es) alocado(s) em {alloc_team} / {alloc_shift}!"
                        st.rerun()

        with ad1:
            with st.popover("⚡ + Última Hora", use_container_width=True):
                st.markdown("**⚡ Inclusão de Última Hora (Não-Destrutiva)**")
                st.caption("Insere reforço/troca pontual mantendo todos os componentes anteriores da escala intactos.")
                lm_day_sel = st.selectbox("Dia", all_days_month, format_func=lambda x: f"Dia {x['dd']}/{x['mm']} ({x['weekDay']}) - Eq. {x['team']}", key="lm_day_sel")
                lm_post_sel = st.selectbox("Posto de Destino", db["posts"], format_func=lambda x: f"{x['name']} ({x['criticality']})", key="lm_post_sel")
                lm_shift_sel = st.selectbox("Turno", ["Diurno", "Noturno"], key="lm_shift_sel")
                active_names = [f"{s['warName']}" + (" 🚗" if s.get("isDriver") else "") for s in db["staff"]]
                lm_choice = st.selectbox("Escolher do Efetivo", [""] + active_names, key="lm_choice_sel")
                lm_custom = st.text_input("Ou digitar nome avulso", key="lm_custom_in")
                final_lm_name = lm_custom.strip() if lm_custom.strip() else lm_choice.replace(" 🚗", "").strip()
                def_h = "07:00 às 19:00" if lm_shift_sel == "Diurno" else "19:00 às 07:00"
                def_l = "12:00 às 13:00" if lm_shift_sel == "Diurno" else "23:00 às 00:00"
                lm_hours = st.text_input("🕒 Horário do Plantão", value=def_h, key=f"lm_hours_in_{lm_shift_sel}")
                lm_lunch = st.text_input("🍽️ Intervalo do Almoço", value=def_l, key=f"lm_lunch_in_{lm_shift_sel}")
                lm_tag = st.selectbox("Motivo", ["Última Hora", "Reforço", "Hora Extra", "Permuta", "Cobertura Motorista"], key="lm_tag_sel")
                if st.button("⚡ Inserir sem alterar escala", type="primary", key="btn_lm_insert", use_container_width=True):
                    if final_lm_name:
                        slot_list = ensure_slot_override(lm_day_sel["dateKey"], lm_day_sel["team"], lm_post_sel["id"], lm_shift_sel)
                        slot_list.append({
                            "id": f"lm_{int(datetime.now().timestamp())}",
                            "name": final_lm_name,
                            "hours": lm_hours,
                            "lunch": lm_lunch,
                            "tag": lm_tag
                        })
                        save_data()
                        st.session_state.last_reform_msg = f"{final_lm_name} inserido em {lm_day_sel['dd']}/{lm_day_sel['mm']}!"
                        st.rerun()

        with ad2:
            with st.popover("👮 Editar / Mover Agente", use_container_width=True):
                st.markdown("**🎯 Editar Agente, Horário, Almoço ou Transferir**")
                ed_day = st.selectbox("1. Dia", all_days_month, format_func=lambda x: f"Dia {x['dd']}/{x['mm']} ({x['weekDay']}) - Eq. {x['team']}", key="ed_d")
                ed_post = st.selectbox("2. Posto Atual", db["posts"], format_func=lambda x: x["name"], key="ed_p")
                ed_shift = st.selectbox("3. Turno Atual", ["Diurno", "Noturno"], key="ed_s")
                curr_agents = get_slot_agents(ed_day["dateKey"], ed_day["team"], ed_post["id"], ed_shift)
                if not curr_agents:
                    st.info("Sem agente escalado neste turno/posto.")
                else:
                    ag_idx = st.selectbox("4. Selecione o Agente", range(len(curr_agents)), format_func=lambda i: f"{curr_agents[i]['name']} ({curr_agents[i]['hours']})", key="ed_ag_idx")
                    sel_ag = curr_agents[ag_idx]
                    slot_uid = f"{ed_day['dateKey']}_{ed_post['id']}_{ed_shift}_{ag_idx}"
                    n_name = st.text_input("Nome / Substituto", value=sel_ag["name"], key=f"ed_name_{slot_uid}")
                    n_hours = st.text_input("🕒 Horário do Plantão", value=sel_ag.get("hours", "07:00 às 19:00"), key=f"ed_hours_{slot_uid}")
                    n_lunch = st.text_input("🍽️ Intervalo Almoço", value=sel_ag.get("lunch", "12:00 às 13:00"), key=f"ed_lunch_{slot_uid}")
                    d_post = st.selectbox(
                        "🔄 Transferir para Posto",
                        db["posts"],
                        index=next((i for i, p in enumerate(db["posts"]) if p["id"] == ed_post["id"]), 0),
                        format_func=lambda x: f"{x['name']} ({x['criticality']})",
                        key=f"ed_dpost_{slot_uid}"
                    )
                    d_shift = st.selectbox("🔄 Transferir para Turno", ["Diurno", "Noturno"], index=0 if ed_shift == "Diurno" else 1, key=f"ed_dshift_{slot_uid}")

                    b_sv, b_rm = st.columns(2)
                    with b_sv:
                        if st.button("💾 Salvar / Mover", type="primary", key="btn_ed_save", use_container_width=True):
                            src_list = ensure_slot_override(ed_day["dateKey"], ed_day["team"], ed_post["id"], ed_shift)
                            upd = {"id": sel_ag.get("id", "ed"), "name": n_name.strip(), "hours": n_hours.strip(), "lunch": n_lunch.strip(), "tag": sel_ag.get("tag", "")}
                            if d_post["id"] == ed_post["id"] and d_shift == ed_shift:
                                src_list[ag_idx] = upd
                            else:
                                src_list.pop(ag_idx)
                                dst_list = ensure_slot_override(ed_day["dateKey"], ed_day["team"], d_post["id"], d_shift)
                                dst_list.append(upd)
                            save_data()
                            st.rerun()
                    with b_rm:
                        if st.button("🗑️ Remover", key="btn_ed_rem", use_container_width=True):
                            src_list = ensure_slot_override(ed_day["dateKey"], ed_day["team"], ed_post["id"], ed_shift)
                            src_list.pop(ag_idx)
                            save_data()
                            st.rerun()

        with ad3:
            if st.button("🔒 Fixar Mês", key="btn_freeze_month", use_container_width=True, help="Blinda os plantões deste mês contra mudanças futuras"):
                for d in all_days_month:
                    for p in db["posts"]:
                        for sh in ("Diurno", "Noturno"):
                            ensure_slot_override(d["dateKey"], d["team"], p["id"], sh)
                save_data()
                st.toast("Escala mensal fixada!", icon="🔒")

    if st.session_state.is_admin:
        with st.expander("✋ Quadro Interativo: Arrastar e Soltar Agentes entre Postos (Drag & Drop)", expanded=False):
            if not HAS_SORTABLES:
                st.info("Instale `streamlit-sortables` no `requirements.txt` para ativar o arrastar e soltar.")
            else:
                dd_c1, dd_c2 = st.columns(2)
                dd_day = dd_c1.selectbox("Dia para reorganizar", all_days_month, format_func=lambda x: f"Dia {x['dd']}/{x['mm']} ({x['weekDay']}) - Equipe {x['team']}", key="dd_day_sel")
                dd_shift = dd_c2.selectbox("Turno para reorganizar", ["Diurno", "Noturno"], key="dd_shift_sel")
                avail_posts_dd = [p for p in db["posts"] if p["availability"] == "Disponível para trabalho"]

                agent_meta_lookup = {}
                containers_input = []
                for p in avail_posts_dd:
                    ags = get_slot_agents(dd_day["dateKey"], dd_day["team"], p["id"], dd_shift)
                    items_names = []
                    for a in ags:
                        label = f"{a['name']} ({a['hours']})"
                        agent_meta_lookup[label] = a
                        items_names.append(label)
                    containers_input.append({"header": f"{p['name']} [{p['criticality']}]", "items": items_names})

                st.caption("Segure e arraste o nome de qualquer guarda de um posto para outro abaixo e clique em **Salvar Nova Distribuição**:")
                sorted_result = sort_items(containers_input, multi_containers=True, direction="vertical", key=f"sort_{dd_day['dateKey']}_{dd_shift}")

                if st.button("💾 Salvar Nova Distribuição (Arrastar e Soltar)", type="primary", key="btn_dd_save"):
                    for idx_p, p in enumerate(avail_posts_dd):
                        new_labels = sorted_result[idx_p]["items"]
                        new_slot_objs = []
                        for lbl in new_labels:
                            orig = agent_meta_lookup.get(lbl)
                            if orig:
                                new_slot_objs.append({
                                    "id": orig["id"], "name": orig["name"],
                                    "hours": orig["hours"], "lunch": orig["lunch"], "tag": orig.get("tag", "")
                                })
                        db["scheduleOverrides"][f"{dd_day['dateKey']}|{p['id']}|{dd_shift}"] = new_slot_objs
                    save_data()
                    st.session_state.last_reform_msg = f"Distribuição do dia {dd_day['dd']}/{dd_day['mm']} ({dd_shift}) atualizada!"
                    st.rerun()

    if not filtered_days:
        st.warning("Nenhum dia ou plantão encontrado para os filtros aplicados.")
    elif "Tabela" in view_mode:
        th_posts = "".join([
            f"""<th style="min-width:235px;">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:4px;">
                  <span style="color:#eab308;font-weight:800;">{get_post_icon(p.get('category',''), p.get('requiresDriver', False))} {p['name']}</span>
                  {crit_badge_html(p['criticality'])}
                </div>
                <div style="font-size:10px;color:#cbd5e1;font-weight:normal;margin-top:3px;">
                  {p.get('category','Posto')} • {p['availability']}
                </div>
            </th>"""
            for p in visible_posts
        ])

        body_rows = []
        for d in filtered_days:
            hol_html, row_bg = "", "#ffffff"
            if d["holiday"]:
                h_color = "#dc2626" if d["holiday"]["type"] == "nacional" else ("#2563eb" if d["holiday"]["type"] == "municipal" else "#7c3aed")
                row_bg = "#fef2f2" if d["holiday"]["type"] == "nacional" else "#eff6ff"
                hol_html = f'<div style="margin-top:4px;padding:2px 6px;border-radius:4px;background:{h_color};color:white;font-size:10px;font-weight:bold;">★ {d["holiday"]["name"]}</div>'
            elif d["isWeekend"]:
                row_bg = "#fffbeb"
                hol_html = '<div style="margin-top:4px;display:inline-block;padding:1px 6px;border-radius:4px;background:#fde68a;color:#92400e;font-size:10px;font-weight:800;">FDS</div>'

            team_badge = (
                '<span style="background:#1e3a8a;color:white;padding:4px 10px;border-radius:999px;font-weight:800;font-size:11px;">🛡️ ALFA</span>'
                if d["team"] == "Alfa" else
                '<span style="background:#eab308;color:#0f172a;padding:4px 10px;border-radius:999px;font-weight:800;font-size:11px;">⚔️ BRAVO</span>'
            )

            post_cells = []
            for p in visible_posts:
                if p["availability"] != "Disponível para trabalho":
                    post_cells.append(f'<td><div style="padding:8px;border-radius:6px;background:#f8fafc;border:1px dashed #cbd5e1;text-align:center;color:#64748b;font-weight:bold;">{p["availability"]}</div></td>')
                    continue

                cell_parts = []
                for sh in ("Diurno", "Noturno"):
                    if filter_shift_team == "SHIFT_DIURNO" and sh != "Diurno": continue
                    if filter_shift_team == "SHIFT_NOTURNO" and sh != "Noturno": continue
                    ags = get_slot_agents(d["dateKey"], d["team"], p["id"], sh)
                    sh_title = "☀️ DIURNO" if sh == "Diurno" else "🌙 NOTURNO"
                    cls_chip = "chip-diurno" if sh == "Diurno" else "chip-noturno"

                    alerts_html = ""
                    if ags:
                        if p.get("requiresDriver") and not any(a.get("isDriver") for a in ags):
                            alerts_html += '<div class="alert-box-sm">⚠️ Viatura sem motorista habilitado!</div>'
                        if p.get("category") == "Trânsito (Viatura Fixa)" and sum(1 for a in ags if get_agent_fixed_role(a) == "Fixo Trânsito") > 1:
                            alerts_html += '<div class="alert-box-sm">⚠️ Regra Trânsito: +1 guarda fixo nesta viatura</div>'

                        chips_list = []
                        for a in ags:
                            badges = []
                            if a.get("isDriver"):
                                badges.append(f'<span style="background:#0284c7;color:white;padding:0 5px;border-radius:3px;font-size:9px;font-weight:700;">🚗 CNH {a["cnhCategory"]}</span>')
                            f_role = get_agent_fixed_role(a)
                            if f_role != ROTATIVE_ROLE:
                                rm = FIXED_ROLE_META[f_role]
                                badges.append(f'<span style="background:{rm["bg"]};color:{rm["fg"]};padding:0 5px;border-radius:3px;font-size:9px;font-weight:800;">{rm["icon"]} {rm["short"]}</span>')
                            if a.get("healthRestriction", "Sem restrição") != "Sem restrição":
                                h_bg = "#dc2626" if p["criticality"] in ("Alto", "Moderado") else "#0d9488"
                                h_txt = "🩺 Atenção: Esforço!" if p["criticality"] in ("Alto", "Moderado") else "🩺 Nível Leve"
                                badges.append(f'<span style="background:{h_bg};color:white;padding:0 5px;border-radius:3px;font-size:9px;font-weight:700;">{h_txt}</span>')
                            if a.get("tag") and a["tag"] != f_role:
                                t_bg = "#b91c1c" if "Exceção" in a["tag"] else ("#d97706" if "Recomposto" in a["tag"] else "#059669")
                                badges.append(f'<span style="background:{t_bg};color:white;padding:0 5px;border-radius:3px;font-size:9px;font-weight:700;">⚡ {a["tag"]}</span>')

                            chips_list.append(f"""
                            <div class="{cls_chip}">
                              <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:3px;font-weight:800;color:#0f172a;">
                                <span>{a['name']}</span>
                                <span style="display:flex;gap:3px;flex-wrap:wrap;">{"".join(badges)}</span>
                              </div>
                              <div style="font-size:10px;color:#475569;margin-top:2px;">
                                🕒 {a.get('hours','07:00-19:00')} &nbsp;|&nbsp; 🍽️ {a.get('lunch','12:00-13:00')}
                              </div>
                            </div>""")
                        chips = "".join(chips_list) + alerts_html
                    else:
                        chips = '<div style="font-size:10px;color:#94a3b8;font-style:italic;padding:3px 0;">Sem efetivo ativo</div>'
                    cell_parts.append(f'<div style="margin-bottom:6px;"><div style="font-size:10px;font-weight:800;color:#334155;margin-bottom:3px;">{sh_title}</div>{chips}</div>')
                post_cells.append(f"<td>{''.join(cell_parts)}</td>")

            body_rows.append(f"""
            <tr style="background:{row_bg};">
              <td style="font-weight:bold;white-space:nowrap;">
                <span style="font-size:14px;color:#0f172a;">{d['dd']}/{d['mm']}</span>
                <span style="background:#e2e8f0;color:#334155;padding:2px 6px;border-radius:4px;font-size:11px;margin-left:4px;">{d['weekDay']}</span>
                {hol_html}
              </td>
              <td style="text-align:center;vertical-align:middle;">{team_badge}</td>
              {''.join(post_cells)}
            </tr>""")

        tabela_bruta = f"""
        <div class="gcm-table-wrap">
          <table class="gcm-table">
            <thead>
              <tr>
                <th style="width:140px;">Data / Dia / Evento</th>
                <th style="width:95px;text-align:center;">Guarnição</th>
                {th_posts}
              </tr>
            </thead>
            <tbody>{"".join(body_rows)}</tbody>
          </table>
        </div>
        """
        tabela_limpa = " ".join(linha.strip() for linha in tabela_bruta.splitlines() if linha.strip())
        st.markdown(tabela_limpa, unsafe_allow_html=True)
    else:
        cols_cards = st.columns(2)
        for idx, d in enumerate(filtered_days):
            with cols_cards[idx % 2]:
                with st.container(border=True):
                    hol_badge = f" • 🏛️ **{d['holiday']['name']}**" if d["holiday"] else ""
                    st.markdown(f"#### 📅 {d['dd']}/{d['mm']}/{d['year']} ({d['weekDay']}) — Equipe **{d['team']}**{hol_badge}")
                    for p in visible_posts:
                        st.markdown(f"**{get_post_icon(p.get('category',''), p.get('requiresDriver', False))} {p['name']}** (`{p['criticality']}` • *{p['availability']}*)")
                        if p["availability"] == "Disponível para trabalho":
                            cd, cn = st.columns(2)
                            with cd:
                                st.caption("☀️ Diurno")
                                for a in get_slot_agents(d["dateKey"], d["team"], p["id"], "Diurno"):
                                    fr = get_agent_fixed_role(a)
                                    role_ic = f" {FIXED_ROLE_META[fr]['icon']}" if fr != ROTATIVE_ROLE else ""
                                    flags = (" 🚗" if a.get("isDriver") else "") + role_ic + (" 🩺" if a.get("healthRestriction") != "Sem restrição" else "")
                                    st.markdown(f"- **{a['name']}**{flags}  \n  `🕒 {a['hours']}` | `🍽️ {a['lunch']}`")
                            with cn:
                                st.caption("🌙 Noturno")
                                for a in get_slot_agents(d["dateKey"], d["team"], p["id"], "Noturno"):
                                    fr = get_agent_fixed_role(a)
                                    role_ic = f" {FIXED_ROLE_META[fr]['icon']}" if fr != ROTATIVE_ROLE else ""
                                    flags = (" 🚗" if a.get("isDriver") else "") + role_ic + (" 🩺" if a.get("healthRestriction") != "Sem restrição" else "")
                                    st.markdown(f"- **{a['name']}**{flags}  \n  `🕒 {a['hours']}` | `🍽️ {a['lunch']}`")
                        st.divider()

# ==============================================================================
# ABA 2: EFETIVO, MOTORISTAS, FIXAÇÕES & LIMITAÇÕES DE SAÚDE
# ==============================================================================
elif st.session_state.active_tab == "efetivo":
    total_s = len(db["staff"])
    ativos_s = sum(1 for s in db["staff"] if s["status"] == "Ativo")
    diurnos_s = sum(1 for s in db["staff"] if s["status"] == "Ativo" and s["shift"] == "Diurno")
    noturnos_s = sum(1 for s in db["staff"] if s["status"] == "Ativo" and s["shift"] == "Noturno")
    drivers_s = sum(1 for s in db["staff"] if s["status"] == "Ativo" and s.get("isDriver"))
    fixed_s = sum(1 for s in db["staff"] if s["status"] == "Ativo" and is_agent_fixed(s))
    health_s = sum(1 for s in db["staff"] if s["status"] == "Ativo" and s.get("healthRestriction", "Sem restrição") != "Sem restrição")

    m1, m2, m3, m4, m5, m6 = st.columns(6)
    m1.metric("🟢 Ativos (Escala)", f"{ativos_s}/{total_s}")
    m2.metric("☀️ Diurno", diurnos_s)
    m3.metric("🌙 Noturno", noturnos_s)
    m4.metric("🚗 Motoristas", drivers_s)
    m5.metric("📌 Setores Fixos", fixed_s)
    m6.metric("🩺 Restrição Saúde", health_s)

    if st.session_state.get("efetivo_feedback"):
        st.success(st.session_state.pop("efetivo_feedback"))

    if st.session_state.is_admin:
        c_act1, c_act2, _ = st.columns([1.8, 1.8, 2.4])
        with c_act1:
            if st.button("⚖️ Auto-Alocar Restritos em Nível Leve", key="btn_auto_health", use_container_width=True):
                leve_posts = [p for p in db["posts"] if p["criticality"] == "Leve" and p["availability"] == "Disponível para trabalho"]
                if not leve_posts:
                    st.error("Cadastre pelo menos um posto disponível com criticidade 'Leve'.")
                else:
                    moved = 0
                    for idx_r, s in enumerate(db["staff"]):
                        if s["status"] == "Ativo" and s.get("healthRestriction", "Sem restrição") != "Sem restrição":
                            curr_p = next((p for p in db["posts"] if p["id"] == s["postId"]), None)
                            if not curr_p or curr_p["criticality"] != "Leve":
                                s["postId"] = leve_posts[idx_r % len(leve_posts)]["id"]
                                s["fixedRole"] = ROTATIVE_ROLE
                                s["fixedTraffic"] = False
                                moved += 1
                    save_data()
                    st.session_state.efetivo_feedback = f"{moved} servidor(es) com limitação de saúde realocado(s) para postos de patrulhamento Leve!"
                    st.rerun()

        with c_act2:
            with st.popover("📄 Importar Lista (.txt)", use_container_width=True):
                st.markdown("**📄 Importar Nomes (.txt)**")
                st.caption("Suba um arquivo `.txt` com um nome por linha. Equipe e turno são escolhidos depois na aba **Escala**.")
                uploaded_txt = st.file_uploader("Selecionar arquivo .txt", type=["txt"], key="txt_upload_staff")
                txt_name_mode = st.radio(
                    "Cadastrar os nomes como:",
                    ["Nome Completo", "Nome de Guerra"],
                    horizontal=True,
                    key="txt_name_mode"
                )
                if uploaded_txt is not None:
                    raw_bytes = uploaded_txt.read()
                    try:
                        decoded_txt = raw_bytes.decode("utf-8-sig")
                    except UnicodeDecodeError:
                        decoded_txt = raw_bytes.decode("latin-1", errors="ignore")
                    lines = [ln.strip() for ln in decoded_txt.splitlines() if ln.strip()]
                    st.info(f"**{len(lines)}** nome(s) encontrado(s).")
                    if lines:
                        st.caption("Prévia: " + ", ".join(lines[:5]) + ("..." if len(lines) > 5 else ""))

                    if st.button("✅ Importar Nomes", type="primary", key="btn_txt_import_go", use_container_width=True):
                        existing_war = {s["warName"].strip().lower() for s in db["staff"]}
                        existing_full = {s.get("fullName", "").strip().lower() for s in db["staff"] if s.get("fullName", "").strip()}
                        added_cnt = 0
                        skipped_cnt = 0
                        for idx_ln, raw_name in enumerate(lines):
                            if txt_name_mode == "Nome Completo":
                                full_name = raw_name
                                parts = raw_name.split()
                                war_name = f"{parts[0]} {parts[-1]}" if len(parts) >= 2 else parts[0]
                                if full_name.lower() in existing_full:
                                    skipped_cnt += 1
                                    continue
                            else:
                                full_name = ""
                                war_name = raw_name
                                if war_name.lower() in existing_war:
                                    skipped_cnt += 1
                                    continue

                            db["staff"].append({
                                "id": f"s_{int(datetime.now().timestamp())}_{idx_ln}",
                                "re": generate_next_re(),
                                "warName": war_name,
                                "fullName": full_name,
                                "team": "A definir",
                                "shift": "A definir",
                                "hours": "A definir",
                                "lunch": "A definir",
                                "postId": "",
                                "status": "Ativo",
                                "isDriver": False,
                                "cnhCategory": "Não dirige",
                                "vehicleSkill": "Nenhum",
                                "fixedTraffic": False,
                                "fixedRole": ROTATIVE_ROLE,
                                "healthRestriction": "Sem restrição",
                                "healthNotes": ""
                            })
                            existing_war.add(war_name.lower())
                            if full_name:
                                existing_full.add(full_name.lower())
                            added_cnt += 1

                        save_data()
                        st.session_state.efetivo_feedback = f"Importados **{added_cnt}** servidor(es) ({skipped_cnt} duplicado(s) ignorado(s))."
                        st.rerun()

        with st.expander("➕ Cadastrar Novo Servidor Individualmente", expanded=False):
            with st.form("form_add_staff", clear_on_submit=True):
                fc1, fc2, fc3, fc4 = st.columns(4)
                s_re = fc1.text_input("Matrícula / RE *", placeholder="Ex: GCM-109", key="fs_re")
                s_war = fc2.text_input("Nome de Guerra *", placeholder="Ex: GCM Oliveira", key="fs_war")
                s_full = fc3.text_input("Nome Completo", key="fs_full")
                s_team = fc4.selectbox("Guarnição 12/36", TEAM_OPTIONS, key="fs_team")

                fc5, fc6, fc7, fc8, fc9 = st.columns(5)
                s_shift = fc5.selectbox("Turno", SHIFT_OPTIONS, key="fs_shift")
                s_hours = fc6.text_input("🕒 Horário Plantão", value="07:00 às 19:00", key="fs_hours")
                s_lunch = fc7.text_input("🍽️ Intervalo Almoço", value="12:00 às 13:00", key="fs_lunch")
                post_opts_form = [{"id": "", "name": "— A definir —", "criticality": ""}] + db["posts"]
                s_post = fc8.selectbox("Posto / Viatura Base", post_opts_form, format_func=lambda x: f"{x['name']} ({x['criticality']})" if x["id"] else x["name"], key="fs_post")
                s_status = fc9.selectbox("Status *", STATUS_OPTIONS, key="fs_status")

                st.markdown("**🚗 Motorista, 🎖️ Qualidade / Setor Fixo e 🩺 Particularidades de Saúde**")
                fd1, fd2, fd3, fd4 = st.columns(4)
                s_driver = fd1.checkbox("🚗 Possível Motorista (Habilitado)", key="fs_driver")
                s_cnh = fd2.selectbox("Categoria CNH", CNH_OPTIONS, key="fs_cnh")
                s_vskill = fd3.selectbox("Conduz", VEHICLE_SKILL_OPTIONS, key="fs_vskill")
                s_fixed_role = fd4.selectbox(
                    "Qualidade / Fixação Operacional",
                    FIXED_ROLE_OPTIONS,
                    format_func=lambda r: f"{FIXED_ROLE_META[r]['icon']} {r}",
                    key="fs_fixed_role"
                )

                fh1, fh2 = st.columns([1.5, 2.5])
                s_health = fh1.selectbox("Limitação de Saúde / Esforço Físico", HEALTH_OPTIONS, key="fs_health")
                s_hnotes = fh2.text_input("Particularidades / Observação Médica (Restrito ao Subcomando)", placeholder="Ex: Evitar esforço físico intenso, manter em área Leve", key="fs_hnotes")

                if st.form_submit_button("💾 Cadastrar Servidor", type="primary"):
                    if s_re.strip() and s_war.strip():
                        db["staff"].append({
                            "id": f"s_{int(datetime.now().timestamp())}",
                            "re": s_re.strip(),
                            "warName": s_war.strip(),
                            "fullName": s_full.strip(),
                            "team": s_team,
                            "shift": s_shift,
                            "hours": s_hours.strip(),
                            "lunch": s_lunch.strip(),
                            "postId": s_post["id"],
                            "status": s_status,
                            "isDriver": s_driver,
                            "cnhCategory": s_cnh,
                            "vehicleSkill": s_vskill,
                            "fixedRole": s_fixed_role,
                            "fixedTraffic": (s_fixed_role == "Fixo Trânsito"),
                            "healthRestriction": s_health,
                            "healthNotes": s_hnotes.strip()
                        })
                        save_data()
                        st.session_state.efetivo_feedback = f"{s_war} cadastrado com sucesso!"
                        st.rerun()

    sf1, sf2 = st.columns([2, 2])
    staff_search = sf1.text_input("🔍 Buscar servidor por nome ou RE", placeholder="Digite o nome ou matrícula...", key="stf_search_in")
    staff_profile_filter = sf2.selectbox(
        "Filtrar perfil operacional / qualidade",
        ["TODOS", "ATIVOS", "SEM_TURNO", "ROTATIVOS", "MOTORISTAS", "SAUDE_RESTRITA"] + [r for r in FIXED_ROLE_OPTIONS if r != ROTATIVE_ROLE],
        format_func=lambda x: {
            "TODOS": "👥 Todo o Efetivo",
            "ATIVOS": "🟢 Apenas Ativos na Escala",
            "SEM_TURNO": "📋 Apenas sem Equipe/Turno (Importados)",
            "ROTATIVOS": "🔄 Apenas Efetivo Rotativo (Sem Fixação)",
            "MOTORISTAS": "🚗 Apenas Possíveis Motoristas",
            "SAUDE_RESTRITA": "🩺 Apenas com Limitação de Saúde"
        }.get(x, f"{FIXED_ROLE_META[x]['icon']} Apenas {x}" if x in FIXED_ROLE_META else x),
        key="stf_profile_sel"
    )

    filtered_staff = []
    for s in db["staff"]:
        f_role = get_agent_fixed_role(s)
        if staff_search.strip():
            sq = staff_search.strip().lower()
            if sq not in s["warName"].lower() and sq not in s["re"].lower() and sq not in s.get("fullName", "").lower():
                continue
        if staff_profile_filter == "ATIVOS" and s["status"] != "Ativo": continue
        if staff_profile_filter == "SEM_TURNO" and not (s.get("team") == "A definir" or s.get("shift") == "A definir"): continue
        if staff_profile_filter == "ROTATIVOS" and f_role != ROTATIVE_ROLE: continue
        if staff_profile_filter == "MOTORISTAS" and not s.get("isDriver"): continue
        if staff_profile_filter == "SAUDE_RESTRITA" and s.get("healthRestriction", "Sem restrição") == "Sem restrição": continue
        if staff_profile_filter in FIXED_ROLE_META and staff_profile_filter != ROTATIVE_ROLE and f_role != staff_profile_filter: continue
        filtered_staff.append(s)

    if st.session_state.is_admin and filtered_staff:
        selected_staff_ids = [s["id"] for s in db["staff"] if st.session_state.get(f"chk_stf_{s['id']}", False)]
        b_sel1, b_sel2, b_sel3, _ = st.columns([1.5, 1.5, 2.0, 2.0])
        if b_sel1.button("☑️ Selecionar Todos", key="btn_stf_sel_all", use_container_width=True):
            for s in filtered_staff:
                st.session_state[f"chk_stf_{s['id']}"] = True
            st.rerun()
        if b_sel2.button("☐ Limpar Seleção", key="btn_stf_sel_none", use_container_width=True):
            for s in db["staff"]:
                st.session_state[f"chk_stf_{s['id']}"] = False
            st.rerun()
        if b_sel3.button(
            f"🗑️ Excluir Selecionados ({len(selected_staff_ids)})",
            key="btn_stf_del_batch",
            type="primary" if selected_staff_ids else "secondary",
            disabled=(len(selected_staff_ids) == 0),
            use_container_width=True
        ):
            ids_set = set(selected_staff_ids)
            db["staff"] = [s for s in db["staff"] if s["id"] not in ids_set]
            for sid in ids_set:
                st.session_state.pop(f"chk_stf_{sid}", None)
            save_data()
            st.session_state.efetivo_feedback = f"🗑️ {len(ids_set)} servidor(es) excluído(s)."
            st.rerun()

    post_map = {p["id"]: p for p in db["posts"]}
    p_ids = [""] + [p["id"] for p in db["posts"]]

    for s in filtered_staff:
        f_role = get_agent_fixed_role(s)
        curr_p = post_map.get(s["postId"])
        with st.container(border=True):
            if st.session_state.is_admin:
                sc_chk, sc1, sc2, sc3, sc4, sc5, sc6 = st.columns([0.35, 2.2, 0.9, 1.25, 1.65, 0.95, 1.0])
                sc_chk.checkbox("Selecionar", key=f"chk_stf_{s['id']}", label_visibility="collapsed")
            else:
                sc1, sc2, sc3, sc4, sc5 = st.columns([2.4, 0.95, 1.3, 1.75, 1.0])

            flags_line = []
            if s.get("isDriver"):
                v_txt = f" • {s.get('vehicleSkill')}" if s.get("vehicleSkill") not in ("", "Nenhum", None) else ""
                flags_line.append(f"🚗 Motorista (CNH {s.get('cnhCategory','B')}{v_txt})")
            if f_role != ROTATIVE_ROLE:
                flags_line.append(f"{FIXED_ROLE_META[f_role]['icon']} **{f_role}**")
            else:
                flags_line.append("🔄 Rotativo")
            if s.get("healthRestriction", "Sem restrição") != "Sem restrição":
                flags_line.append(f"🩺 {s['healthRestriction']}")
            full_sub = f" — *{s['fullName']}*" if s.get("fullName") else ""
            sc1.markdown(f"**{s['warName']}** (`{s['re']}`){full_sub}  \n" + " • ".join(flags_line))
            if st.session_state.is_admin and s.get("healthNotes"):
                sc1.caption(f"📋 Particularidade (Admin): {s['healthNotes']}")

            team_icon = "🛡️" if s["team"] == "Alfa" else ("⚔️" if s["team"] == "Bravo" else "📋")
            sc2.markdown(f"**Equipe**  \n{team_icon} {s['team']}")
            sh_lbl = "☀️ Diurno" if s["shift"] == "Diurno" else ("🌙 Noturno" if s["shift"] == "Noturno" else "📋 A definir")
            sc3.markdown(f"**{sh_lbl}**  \n🕒 `{s.get('hours','A definir')}`  \n🍽️ `{s.get('lunch','A definir')}`")
            sc4.markdown(f"**Posto Base**  \n🚓 {curr_p['name'] if curr_p else '— A definir —'}")
            st_icon = "🟢" if s["status"] == "Ativo" else ("🏖️" if s["status"] == "Férias" else "🔴")
            sc5.markdown(f"**Status**  \n{st_icon} {s['status']}")

            # BOTÃO SIMPLES E SUGESTIVO DE EDIÇÃO COMPLETA DO SERVIDOR
            if st.session_state.is_admin:
                with sc6:
                    with st.popover("✏️ Editar", use_container_width=True):
                        st.markdown(f"**✏️ Editar Servidor — {s['warName']}**")
                        with st.form(key=f"form_edit_stf_{s['id']}"):
                            ec1, ec2 = st.columns(2)
                            e_re = ec1.text_input("Matrícula / RE *", value=s.get("re", ""), key=f"ef_re_{s['id']}")
                            e_war = ec2.text_input("Nome de Guerra *", value=s.get("warName", ""), key=f"ef_war_{s['id']}")
                            e_full = st.text_input("Nome Completo", value=s.get("fullName", ""), key=f"ef_full_{s['id']}")

                            ec3, ec4, ec5 = st.columns(3)
                            tm_idx = TEAM_OPTIONS.index(s["team"]) if s["team"] in TEAM_OPTIONS else 0
                            sh_idx = SHIFT_OPTIONS.index(s["shift"]) if s["shift"] in SHIFT_OPTIONS else 0
                            st_idx = STATUS_OPTIONS.index(s["status"]) if s["status"] in STATUS_OPTIONS else 0
                            e_team = ec3.selectbox("Guarnição", TEAM_OPTIONS, index=tm_idx, key=f"ef_tm_{s['id']}")
                            e_shift = ec4.selectbox("Turno", SHIFT_OPTIONS, index=sh_idx, key=f"ef_sh_{s['id']}")
                            e_status = ec5.selectbox("Status", STATUS_OPTIONS, index=st_idx, key=f"ef_st_{s['id']}")

                            ec6, ec7 = st.columns(2)
                            e_hr = ec6.text_input("🕒 Horário do Plantão", value=s.get("hours", "A definir"), key=f"ef_hr_{s['id']}")
                            e_ln = ec7.text_input("🍽️ Intervalo Almoço", value=s.get("lunch", "A definir"), key=f"ef_ln_{s['id']}")

                            curr_p_idx = p_ids.index(s["postId"]) if s["postId"] in p_ids else 0
                            e_post = st.selectbox(
                                "Posto / Viatura Base",
                                p_ids,
                                index=curr_p_idx,
                                format_func=lambda pid: f"{post_map[pid]['name']} ({post_map[pid]['criticality']})" if pid in post_map else "— A definir —",
                                key=f"ef_ps_{s['id']}"
                            )
                            e_frole = st.selectbox(
                                "Qualidade / Setor Fixo",
                                FIXED_ROLE_OPTIONS,
                                index=FIXED_ROLE_OPTIONS.index(f_role) if f_role in FIXED_ROLE_OPTIONS else 0,
                                format_func=lambda r: f"{FIXED_ROLE_META[r]['icon']} {r}",
                                key=f"ef_fr_{s['id']}"
                            )

                            ec8, ec9, ec10 = st.columns(3)
                            e_drv = ec8.checkbox("🚗 Motorista", value=s.get("isDriver", False), key=f"ef_drv_{s['id']}")
                            cnh_idx = CNH_OPTIONS.index(s.get("cnhCategory", "Não dirige")) if s.get("cnhCategory") in CNH_OPTIONS else 0
                            vsk_idx = VEHICLE_SKILL_OPTIONS.index(s.get("vehicleSkill", "Nenhum")) if s.get("vehicleSkill") in VEHICLE_SKILL_OPTIONS else 0
                            e_cnh = ec9.selectbox("CNH", CNH_OPTIONS, index=cnh_idx, key=f"ef_cnh_{s['id']}")
                            e_vsk = ec10.selectbox("Conduz", VEHICLE_SKILL_OPTIONS, index=vsk_idx, key=f"ef_vsk_{s['id']}")

                            hlth_idx = HEALTH_OPTIONS.index(s.get("healthRestriction", "Sem restrição")) if s.get("healthRestriction") in HEALTH_OPTIONS else 0
                            e_hlth = st.selectbox("Limitação de Saúde", HEALTH_OPTIONS, index=hlth_idx, key=f"ef_hlth_{s['id']}")
                            e_hnt = st.text_input("Particularidade / Observação Médica", value=s.get("healthNotes", ""), key=f"ef_hnt_{s['id']}")

                            if st.form_submit_button("💾 Salvar Alterações", type="primary", use_container_width=True):
                                new_war = e_war.strip() or s["warName"]
                                new_hr = e_hr.strip()
                                new_ln = e_ln.strip()
                                if e_shift == "Diurno" and new_hr in ("", "A definir"):
                                    new_hr = "07:00 às 19:00"
                                elif e_shift == "Noturno" and new_hr in ("", "A definir"):
                                    new_hr = "19:00 às 07:00"
                                if e_shift == "Diurno" and new_ln in ("", "A definir"):
                                    new_ln = "12:00 às 13:00"
                                elif e_shift == "Noturno" and new_ln in ("", "A definir"):
                                    new_ln = "23:00 às 00:00"

                                s["re"] = e_re.strip() or s["re"]
                                s["warName"] = new_war
                                s["fullName"] = e_full.strip()
                                s["team"] = e_team
                                s["shift"] = e_shift
                                s["status"] = e_status
                                s["hours"] = new_hr or "A definir"
                                s["lunch"] = new_ln or "A definir"
                                s["postId"] = e_post
                                s["fixedRole"] = e_frole
                                s["fixedTraffic"] = (e_frole == "Fixo Trânsito")
                                s["isDriver"] = e_drv
                                s["cnhCategory"] = e_cnh
                                s["vehicleSkill"] = e_vsk
                                s["healthRestriction"] = e_hlth
                                s["healthNotes"] = e_hnt.strip()

                                # Atualiza o nome nas escalas já salvas caso o Nome de Guerra tenha sido alterado
                                for slot_list in db.get("scheduleOverrides", {}).values():
                                    for entry in slot_list:
                                        if entry.get("id") == s["id"]:
                                            entry["name"] = new_war

                                save_data()
                                st.session_state.efetivo_feedback = f"Alterações de **{new_war}** salvas!"
                                st.rerun()

                        if st.button("🗑️ Excluir Servidor", key=f"del_s_{s['id']}", use_container_width=True):
                            db["staff"] = [x for x in db["staff"] if x["id"] != s["id"]]
                            st.session_state.pop(f"chk_stf_{s['id']}", None)
                            save_data()
                            st.session_state.efetivo_feedback = f"Servidor **{s['warName']}** excluído."
                            st.rerun()

# ==============================================================================
# ABA 3: POSTOS, VIATURAS & SETORES FIXOS
# ==============================================================================
elif st.session_state.active_tab == "postos":
    if st.session_state.get("postos_feedback"):
        st.success(st.session_state.pop("postos_feedback"))

    if st.session_state.is_admin:
        with st.expander("🚓 Adicionar Novo Posto, Viatura ou Setor Fixo", expanded=False):
            with st.form("form_add_post", clear_on_submit=True):
                pc1, pc2, pc3 = st.columns(3)
                p_name = pc1.text_input("Nome do Posto / Viatura *", placeholder="Ex: VTR Trânsito 03 - Veneza", key="fp_name")
                p_sec = pc2.text_input("Regional / Setor *", placeholder="Ex: Regional Veneza", key="fp_sec")
                p_cat = pc3.selectbox("Categoria *", POST_CATEGORIES, key="fp_cat")
                pc4, pc5, pc6 = st.columns(3)
                p_av = pc4.selectbox("Disponibilidade *", AVAIL_OPTIONS, key="fp_av")
                p_cr = pc5.selectbox("Criticidade / Patrulhamento *", CRIT_OPTIONS, key="fp_cr")
                p_drv = pc6.checkbox("🚗 Exige Motorista Habilitado na Viatura", value=True, key="fp_drv")
                if st.form_submit_button("💾 Salvar Posto / Viatura", type="primary"):
                    if p_name.strip():
                        db["posts"].append({
                            "id": f"p_{int(datetime.now().timestamp())}",
                            "name": p_name.strip(),
                            "sector": p_sec.strip(),
                            "category": p_cat,
                            "availability": p_av,
                            "criticality": p_cr,
                            "requiresDriver": p_drv
                        })
                        save_data()
                        st.session_state.postos_feedback = f"Posto '{p_name.strip()}' adicionado!"
                        st.rerun()

        sel_post_ids = [p["id"] for p in db["posts"] if st.session_state.get(f"chk_post_{p['id']}", False)]
        pb1, pb2, pb3, _ = st.columns([1.4, 1.4, 2.0, 2.2])
        if pb1.button("☑️ Selecionar Todos", key="btn_post_sel_all", use_container_width=True):
            for p in db["posts"]:
                st.session_state[f"chk_post_{p['id']}"] = True
            st.rerun()
        if pb2.button("☐ Limpar Seleção", key="btn_post_sel_none", use_container_width=True):
            for p in db["posts"]:
                st.session_state[f"chk_post_{p['id']}"] = False
            st.rerun()
        if pb3.button(
            f"🗑️ Excluir Postos ({len(sel_post_ids)})",
            key="btn_post_del_batch",
            type="primary" if sel_post_ids else "secondary",
            disabled=(len(sel_post_ids) == 0),
            use_container_width=True
        ):
            ids_set = set(sel_post_ids)
            db["posts"] = [p for p in db["posts"] if p["id"] not in ids_set]
            for pid in ids_set:
                st.session_state.pop(f"chk_post_{pid}", None)
            save_data()
            st.session_state.postos_feedback = f"🗑️ {len(ids_set)} posto(s) excluído(s)."
            st.rerun()

    p_cols = st.columns(3)
    for idx, p in enumerate(db["posts"]):
        with p_cols[idx % 3]:
            with st.container(border=True):
                icon_p = get_post_icon(p.get("category", ""), p.get("requiresDriver", False))
                top_l, top_r = st.columns([4.5, 0.8])
                top_l.markdown(f"#### {icon_p} {p['name']}")
                if st.session_state.is_admin:
                    top_r.checkbox("Sel", key=f"chk_post_{p['id']}", label_visibility="collapsed")

                st.caption(f"📍 {p.get('sector', 'Sem setor')} • **{p.get('category', 'Posto')}**")
                avail_ic = "🟢" if p["availability"] == "Disponível para trabalho" else ("🟡" if p["availability"] == "Sem expediente" else "🔴")
                crit_ic = "🔴" if p["criticality"] == "Alto" else ("🟡" if p["criticality"] == "Moderado" else "🟢")
                drv_txt = "🚗 Exige Motorista" if p.get("requiresDriver") else "🏢 Sem exigência de motorista"
                assigned_active = [s for s in db["staff"] if s["status"] == "Ativo" and s["postId"] == p["id"]]

                st.markdown(
                    f"{avail_ic} **{p['availability']}**  \n"
                    f"{crit_ic} Patrulhamento: **{p['criticality']}**  \n"
                    f"{drv_txt} • Efetivo base: **{len(assigned_active)}** (`🚗 {sum(1 for a in assigned_active if a.get('isDriver'))}`)"
                )

                # BOTÃO SIMPLES E SUGESTIVO DE EDIÇÃO COMPLETA DO POSTO
                if st.session_state.is_admin:
                    with st.popover("✏️ Editar", use_container_width=True):
                        st.markdown(f"**✏️ Editar Posto — {p['name']}**")
                        with st.form(key=f"form_edit_post_{p['id']}"):
                            ep_name = st.text_input("Nome do Posto / Viatura *", value=p.get("name", ""), key=f"ep_name_{p['id']}")
                            ep_sec = st.text_input("Regional / Setor", value=p.get("sector", ""), key=f"ep_sec_{p['id']}")
                            curr_cat = p.get("category", "Patrulhamento Motorizado")
                            cat_idx = POST_CATEGORIES.index(curr_cat) if curr_cat in POST_CATEGORIES else 0
                            av_idx = AVAIL_OPTIONS.index(p["availability"]) if p["availability"] in AVAIL_OPTIONS else 0
                            cr_idx = CRIT_OPTIONS.index(p["criticality"]) if p["criticality"] in CRIT_OPTIONS else 0
                            ep_cat = st.selectbox("Categoria", POST_CATEGORIES, index=cat_idx, key=f"ep_cat_{p['id']}")
                            ep_av = st.selectbox("Disponibilidade", AVAIL_OPTIONS, index=av_idx, key=f"ep_av_{p['id']}")
                            ep_cr = st.selectbox("Nível Patrulhamento / Criticidade", CRIT_OPTIONS, index=cr_idx, key=f"ep_cr_{p['id']}")
                            ep_drv = st.checkbox("🚗 Exige Motorista Habilitado na Viatura", value=p.get("requiresDriver", False), key=f"ep_drv_{p['id']}")

                            if st.form_submit_button("💾 Salvar Alterações", type="primary", use_container_width=True):
                                if ep_name.strip():
                                    p["name"] = ep_name.strip()
                                    p["sector"] = ep_sec.strip()
                                    p["category"] = ep_cat
                                    p["availability"] = ep_av
                                    p["criticality"] = ep_cr
                                    p["requiresDriver"] = ep_drv
                                    save_data()
                                    st.session_state.postos_feedback = f"Posto **{p['name']}** atualizado!"
                                    st.rerun()

                        if st.button("🗑️ Excluir Posto", key=f"del_p_{p['id']}", use_container_width=True):
                            db["posts"] = [x for x in db["posts"] if x["id"] != p["id"]]
                            st.session_state.pop(f"chk_post_{p['id']}", None)
                            save_data()
                            st.session_state.postos_feedback = f"Posto **{p['name']}** excluído."
                            st.rerun()

# ==============================================================================
# ABA 4: FÉRIAS, FOLGAS & LICENÇAS
# ==============================================================================
elif st.session_state.active_tab == "ferias":
    if st.session_state.is_admin:
        with st.form("form_leave", clear_on_submit=True):
            st.subheader("🏖️ Registrar Férias, Folga ou Licença")
            lc1, lc2, lc3, lc4 = st.columns(4)
            lv_ag = lc1.text_input("Nome do Servidor *", key="flv_ag")
            lv_tp = lc2.selectbox("Tipo *", ["Férias Regulamentares", "Folga Compensatória", "Licença Médica", "Dispensa / Abono"], key="flv_tp")
            lv_st = lc3.date_input("Data Início", value=date(2026, 11, 1), key="flv_st")
            lv_en = lc4.date_input("Data Fim", value=date(2026, 11, 30), key="flv_en")
            if st.form_submit_button("➕ Registrar Afastamento", type="primary"):
                if lv_ag.strip():
                    db["leaves"].insert(0, {
                        "id": f"lv_{int(datetime.now().timestamp())}",
                        "agent": lv_ag.strip(),
                        "type": lv_tp,
                        "start": lv_st.strftime("%Y-%m-%d"),
                        "end": lv_en.strftime("%Y-%m-%d")
                    })
                    save_data()
                    st.rerun()

        if db["leaves"]:
            sel_lv_ids = [lv["id"] for lv in db["leaves"] if st.session_state.get(f"chk_lv_{lv['id']}", False)]
            lb1, lb2, lb3, _ = st.columns([1.4, 1.4, 2.0, 2.2])
            if lb1.button("☑️ Selecionar Todos", key="btn_lv_sel_all", use_container_width=True):
                for lv in db["leaves"]:
                    st.session_state[f"chk_lv_{lv['id']}"] = True
                st.rerun()
            if lb2.button("☐ Limpar Seleção", key="btn_lv_sel_none", use_container_width=True):
                for lv in db["leaves"]:
                    st.session_state[f"chk_lv_{lv['id']}"] = False
                st.rerun()
            if lb3.button(
                f"🗑️ Excluir Selecionados ({len(sel_lv_ids)})",
                key="btn_lv_del_batch",
                type="primary" if sel_lv_ids else "secondary",
                disabled=(len(sel_lv_ids) == 0),
                use_container_width=True
            ):
                ids_set = set(sel_lv_ids)
                db["leaves"] = [lv for lv in db["leaves"] if lv["id"] not in ids_set]
                for lid in ids_set:
                    st.session_state.pop(f"chk_lv_{lid}", None)
                save_data()
                st.rerun()

    for lv in db["leaves"]:
        with st.container(border=True):
            if st.session_state.is_admin:
                c0, c1, c2 = st.columns([0.4, 5, 1])
                c0.checkbox("Sel", key=f"chk_lv_{lv['id']}", label_visibility="collapsed")
                c1.markdown(f"**👮 {lv['agent']}** — `{lv['type']}`  \n📅 Período: **{lv['start']}** até **{lv['end']}**")
                if c2.button("🗑️ Remover", key=f"del_lv_{lv['id']}"):
                    db["leaves"] = [x for x in db["leaves"] if x["id"] != lv["id"]]
                    st.session_state.pop(f"chk_lv_{lv['id']}", None)
                    save_data()
                    st.rerun()
            else:
                st.markdown(f"**👮 {lv['agent']}** — `{lv['type']}`  \n📅 Período: **{lv['start']}** até **{lv['end']}**")

# ==============================================================================
# ABA 5: MURAL DE AVISOS
# ==============================================================================
elif st.session_state.active_tab == "avisos":
    if st.session_state.is_admin:
        with st.form("form_notice", clear_on_submit=True):
            st.subheader("📢 Publicar Comunicado ou Ordem de Serviço")
            nc1, nc2 = st.columns([3, 1])
            nt_title = nc1.text_input("Título do Comunicado *", key="fnt_title")
            nt_prio = nc2.selectbox("Prioridade *", ["Urgente", "Importante", "Informativo"], key="fnt_prio")
            nt_body = st.text_area("Orientação detalhada da Subcomandante *", key="fnt_body")
            if st.form_submit_button("📌 Publicar no Mural", type="primary"):
                if nt_title.strip() and nt_body.strip():
                    db["notices"].insert(0, {
                        "id": f"nt_{int(datetime.now().timestamp())}",
                        "title": nt_title.strip(),
                        "priority": nt_prio,
                        "date": datetime.now().strftime("%d/%m/%Y"),
                        "body": nt_body.strip()
                    })
                    save_data()
                    st.rerun()

        if db["notices"]:
            sel_nt_ids = [n["id"] for n in db["notices"] if st.session_state.get(f"chk_nt_{n['id']}", False)]
            nb1, nb2, nb3, _ = st.columns([1.4, 1.4, 2.0, 2.2])
            if nb1.button("☑️ Selecionar Todos", key="btn_nt_sel_all", use_container_width=True):
                for n in db["notices"]:
                    st.session_state[f"chk_nt_{n['id']}"] = True
                st.rerun()
            if nb2.button("☐ Limpar Seleção", key="btn_nt_sel_none", use_container_width=True):
                for n in db["notices"]:
                    st.session_state[f"chk_nt_{n['id']}"] = False
                st.rerun()
            if nb3.button(
                f"🗑️ Excluir Selecionados ({len(sel_nt_ids)})",
                key="btn_nt_del_batch",
                type="primary" if sel_nt_ids else "secondary",
                disabled=(len(sel_nt_ids) == 0),
                use_container_width=True
            ):
                ids_set = set(sel_nt_ids)
                db["notices"] = [n for n in db["notices"] if n["id"] not in ids_set]
                for nid in ids_set:
                    st.session_state.pop(f"chk_nt_{nid}", None)
                save_data()
                st.rerun()

    for n in db["notices"]:
        with st.container(border=True):
            badge_icon = "🔴" if n["priority"] == "Urgente" else ("🟡" if n["priority"] == "Importante" else "🔵")
            if st.session_state.is_admin:
                nc0, nc1, nc2 = st.columns([0.4, 5, 1])
                nc0.checkbox("Sel", key=f"chk_nt_{n['id']}", label_visibility="collapsed")
                nc1.markdown(f"#### {badge_icon} [{n['priority']}] {n['title']}  \n*{n['date']}*")
                nc1.write(n["body"])
                if nc2.button("🗑️ Excluir", key=f"del_nt_{n['id']}"):
                    db["notices"] = [x for x in db["notices"] if x["id"] != n["id"]]
                    st.session_state.pop(f"chk_nt_{n['id']}", None)
                    save_data()
                    st.rerun()
            else:
                st.markdown(f"#### {badge_icon} [{n['priority']}] {n['title']}  \n*{n['date']}*")
                st.write(n["body"])
