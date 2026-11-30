import streamlit as st
import streamlit.components.v1 as components
import json
import os
import re
import base64
import calendar
from datetime import datetime, date, timedelta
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
# QUALIDADES / FIXAÇÕES OPERACIONAIS E CATEGORIAS DE POSTOS
# ==============================================================================
SPECIALTY_META = {
    "Fixo Trânsito": {"icon": "🚦", "bg": "#ca8a04", "fg": "#0f172a"},
    "Vídeo Monitoramento": {"icon": "📹", "bg": "#7c3aed", "fg": "#ffffff"},
    "CEOP": {"icon": "📡", "bg": "#0f766e", "fg": "#ffffff"},
    "Gabinete": {"icon": "🏛️", "bg": "#475569", "fg": "#ffffff"},
    "Delegacia Justinópolis": {"icon": "🚔", "bg": "#1d4ed8", "fg": "#ffffff"},
    "GPE": {"icon": "🛡️", "bg": "#be123c", "fg": "#ffffff"}
}
SPECIALTY_LIST = list(SPECIALTY_META.keys())

POST_CATEGORIES = [
    "Patrulhamento Motorizado",
    "Trânsito (Viatura Fixa)",
    "Vídeo Monitoramento",
    "CEOP",
    "Gabinete",
    "Delegacia Justinópolis",
    "GPE",
    "Posto Fixo / Patrimonial"
]

CRIT_RANK = {"Alto": 0, "Moderado": 1, "Leve": 2}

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
    "currentMonth": "2026-12",
    "parityMode": "odd_alfa",
    "formulatedMonths": [],
    "posts": [
        {"id": "p1", "name": "VTR 01 - Ronda Centro", "sector": "Regional Centro", "category": "Patrulhamento Motorizado", "availability": "Disponível para trabalho", "criticality": "Alto", "requiresDriver": True},
        {"id": "p2", "name": "VTR 02 - Justinópolis", "sector": "Regional Justinópolis", "category": "Patrulhamento Motorizado", "availability": "Disponível para trabalho", "criticality": "Alto", "requiresDriver": True},
        {"id": "p3", "name": "VTR 03 - Região Veneza", "sector": "Regional Veneza", "category": "Patrulhamento Motorizado", "availability": "Disponível para trabalho", "criticality": "Moderado", "requiresDriver": True},
        {"id": "p4", "name": "VTR Trânsito 01 - Centro", "sector": "Trânsito / Corredor Central", "category": "Trânsito (Viatura Fixa)", "availability": "Disponível para trabalho", "criticality": "Moderado", "requiresDriver": True},
        {"id": "p5", "name": "VTR Trânsito 02 - Justinópolis", "sector": "Trânsito / Av. Civilização", "category": "Trânsito (Viatura Fixa)", "availability": "Disponível para trabalho", "criticality": "Moderado", "requiresDriver": True},
        {"id": "p6", "name": "CIM - Vídeo Monitoramento", "sector": "Sede Comando / 153", "category": "Vídeo Monitoramento", "availability": "Disponível para trabalho", "criticality": "Leve", "requiresDriver": False},
        {"id": "p7", "name": "UPA / Hospital São Judas Tadeu", "sector": "Saúde Municipal", "category": "Posto Fixo / Patrimonial", "availability": "Disponível para trabalho", "criticality": "Moderado", "requiresDriver": False},
        {"id": "p8", "name": "Paço Municipal / Gabinete", "sector": "Patrimonial Centro", "category": "Gabinete", "availability": "Disponível para trabalho", "criticality": "Leve", "requiresDriver": False}
    ],
    "staff": [
        {"id": "s1", "re": "GCM-101", "warName": "GCM Silva", "fullName": "Carlos Eduardo Silva", "team": "Alfa", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:00 às 13:00", "postId": "p1", "status": "Ativo", "isDriver": True, "cnhCategory": "AB", "vehicleSkill": "Ambos", "fixedTraffic": False, "qualities": [], "isFixed": False, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s2", "re": "GCM-102", "warName": "GCM Batista", "fullName": "Marcos Batista", "team": "Alfa", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "13:00 às 14:00", "postId": "p1", "status": "Ativo", "isDriver": False, "cnhCategory": "Não dirige", "vehicleSkill": "Nenhum", "fixedTraffic": False, "qualities": [], "isFixed": False, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s3", "re": "GCM-103", "warName": "GCM Moreira", "fullName": "André Moreira", "team": "Alfa", "shift": "Noturno", "hours": "19:00 às 07:00", "lunch": "23:00 às 00:00", "postId": "p1", "status": "Ativo", "isDriver": True, "cnhCategory": "D", "vehicleSkill": "Viatura (4 Rodas)", "fixedTraffic": False, "qualities": [], "isFixed": False, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s4", "re": "GCM-104", "warName": "GCM Rocha", "fullName": "Rafael Rocha", "team": "Alfa", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:00 às 13:00", "postId": "p2", "status": "Ativo", "isDriver": True, "cnhCategory": "AB", "vehicleSkill": "Ambos", "fixedTraffic": False, "qualities": [], "isFixed": False, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s5", "re": "GCM-105", "warName": "GCM Nogueira", "fullName": "Paulo Nogueira", "team": "Alfa", "shift": "Noturno", "hours": "19:00 às 07:00", "lunch": "00:00 às 01:00", "postId": "p2", "status": "Ativo", "isDriver": True, "cnhCategory": "B", "vehicleSkill": "Viatura (4 Rodas)", "fixedTraffic": False, "qualities": [], "isFixed": False, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s6", "re": "GCM-106", "warName": "GCM Letícia", "fullName": "Letícia Souza", "team": "Alfa", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:30 às 13:30", "postId": "p4", "status": "Ativo", "isDriver": True, "cnhCategory": "AB", "vehicleSkill": "Viatura (4 Rodas)", "fixedTraffic": True, "qualities": ["Fixo Trânsito"], "isFixed": True, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s7", "re": "GCM-107", "warName": "GCM Vitor", "fullName": "Vitor Hugo", "team": "Alfa", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:00 às 13:00", "postId": "p5", "status": "Ativo", "isDriver": True, "cnhCategory": "AD", "vehicleSkill": "Ambos", "fixedTraffic": True, "qualities": ["Fixo Trânsito"], "isFixed": True, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s8", "re": "GCM-108", "warName": "GCM Cardoso", "fullName": "Roberto Cardoso", "team": "Alfa", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:00 às 13:00", "postId": "p6", "status": "Ativo", "isDriver": False, "cnhCategory": "B", "vehicleSkill": "Nenhum", "fixedTraffic": False, "qualities": ["Vídeo Monitoramento"], "isFixed": True, "healthRestriction": "Restrição Leve (Baixo Esforço)", "healthNotes": "Laudo ortopédico: evitar corrida, esforço físico intenso e longos deslocamentos a pé."},
        {"id": "s9", "re": "GCM-201", "warName": "GCM Ferreira", "fullName": "Lucas Ferreira", "team": "Bravo", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:00 às 13:00", "postId": "p1", "status": "Ativo", "isDriver": True, "cnhCategory": "B", "vehicleSkill": "Viatura (4 Rodas)", "fixedTraffic": False, "qualities": [], "isFixed": False, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s10", "re": "GCM-202", "warName": "GCM Ribeiro", "fullName": "Diego Ribeiro", "team": "Bravo", "shift": "Noturno", "hours": "19:00 às 07:00", "lunch": "23:00 às 00:00", "postId": "p1", "status": "Ativo", "isDriver": True, "cnhCategory": "AB", "vehicleSkill": "Ambos", "fixedTraffic": False, "qualities": [], "isFixed": False, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s11", "re": "GCM-203", "warName": "GCM Patrícia", "fullName": "Patrícia Lima", "team": "Bravo", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:30 às 13:30", "postId": "p4", "status": "Ativo", "isDriver": True, "cnhCategory": "B", "vehicleSkill": "Viatura (4 Rodas)", "fixedTraffic": True, "qualities": ["Fixo Trânsito"], "isFixed": True, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s12", "re": "GCM-204", "warName": "GCM Gomes", "fullName": "Henrique Gomes", "team": "Bravo", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "13:00 às 14:00", "postId": "p5", "status": "Ativo", "isDriver": True, "cnhCategory": "D", "vehicleSkill": "Viatura (4 Rodas)", "fixedTraffic": True, "qualities": ["Fixo Trânsito"], "isFixed": True, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s13", "re": "GCM-205", "warName": "GCM Teixeira", "fullName": "Samuel Teixeira", "team": "Bravo", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:00 às 13:00", "postId": "p3", "status": "Ativo", "isDriver": True, "cnhCategory": "AB", "vehicleSkill": "Ambos", "fixedTraffic": False, "qualities": [], "isFixed": False, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s14", "re": "GCM-206", "warName": "GCM Aline", "fullName": "Aline Martins", "team": "Bravo", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "13:00 às 14:00", "postId": "p8", "status": "Ativo", "isDriver": False, "cnhCategory": "Não dirige", "vehicleSkill": "Nenhum", "fixedTraffic": False, "qualities": ["Gabinete"], "isFixed": True, "healthRestriction": "Restrição Moderada (Posto Fixo/Admin)", "healthNotes": "Recomendação médica para posto fixo sem esforço físico intenso (nível Leve)."},
        {"id": "s15", "re": "GCM-207", "warName": "GCM Santana", "fullName": "Eduardo Santana", "team": "Bravo", "shift": "Noturno", "hours": "19:00 às 07:00", "lunch": "23:00 às 00:00", "postId": "p7", "status": "Ativo", "isDriver": False, "cnhCategory": "B", "vehicleSkill": "Nenhum", "fixedTraffic": False, "qualities": [], "isFixed": False, "healthRestriction": "Sem restrição", "healthNotes": ""},
        {"id": "s16", "re": "GCM-208", "warName": "GCM Mendes", "fullName": "Ricardo Mendes", "team": "Bravo", "shift": "Diurno", "hours": "07:00 às 19:00", "lunch": "12:00 às 13:00", "postId": "p2", "status": "Férias", "isDriver": True, "cnhCategory": "AB", "vehicleSkill": "Ambos", "fixedTraffic": False, "qualities": [], "isFixed": False, "healthRestriction": "Sem restrição", "healthNotes": ""}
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
        {"id": "nt1", "title": "Regra de Rodízio e Postos Fixos", "priority": "Urgente", "date": "30/11/2026", "body": "Salvo os guardas fixos (Trânsito, Vídeo Monitoramento, CEOP, Gabinete, Delegacia Justinópolis, GPE ou designação expressa), todo o efetivo rotaciona obrigatoriamente entre postos e viaturas sem repetição consecutiva."},
        {"id": "nt2", "title": "Alocação Preventiva por Restrição de Saúde", "priority": "Importante", "date": "30/11/2026", "body": "Servidores com particularidade de saúde que impeça esforço físico intenso devem ser priorizados nos postos de criticidade Leve."}
    ]
}

# ==============================================================================
# NORMALIZAÇÃO E PERSISTÊNCIA NA NUVEM (GOOGLE SHEETS) + FALLBACK LOCAL
# ==============================================================================
GSHEETS_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

def normalize_db(data):
    """Garante retrocompatibilidade com versões antigas já salvas no Google Sheets."""
    data.setdefault("formulatedMonths", [])
    data.setdefault("scheduleOverrides", {})
    data.setdefault("holidays", json.loads(json.dumps(DEFAULT_STATE["holidays"])))
    data.setdefault("leaves", [])
    data.setdefault("notices", [])
    for p in data.get("posts", []):
        p.setdefault("category", "Patrulhamento Motorizado")
        p.setdefault("availability", "Disponível para trabalho")
        p.setdefault("criticality", "Moderado")
        p.setdefault("requiresDriver", False)
    for s in data.get("staff", []):
        quals = list(s.get("qualities", []))
        if s.get("fixedTraffic") and "Fixo Trânsito" not in quals:
            quals.append("Fixo Trânsito")
        s["qualities"] = quals
        s["fixedTraffic"] = "Fixo Trânsito" in quals
        if "isFixed" not in s:
            s["isFixed"] = len(quals) > 0
        s.setdefault("isDriver", False)
        s.setdefault("cnhCategory", "Não dirige")
        s.setdefault("vehicleSkill", "Nenhum")
        s.setdefault("healthRestriction", "Sem restrição")
        s.setdefault("healthNotes", "")
        s.setdefault("hours", "07:00 às 19:00" if s.get("shift") == "Diurno" else "19:00 às 07:00")
        s.setdefault("lunch", "12:00 às 13:00" if s.get("shift") == "Diurno" else "23:00 às 00:00")
    return data

@st.cache_resource
def get_gsheet_worksheet():
    """Conecta à aba Dados_Sistema do Google Sheets usando os Secrets do Streamlit."""
    try:
        if "GCP_JSON" not in st.secrets or "SPREADSHEET_URL" not in st.secrets:
            return None
        creds_dict = json.loads(st.secrets["GCP_JSON"])
        creds = Credentials.from_service_account_info(creds_dict, scopes=GSHEETS_SCOPES)
        client = gspread.authorize(creds)
        sheet = client.open_by_url(st.secrets["SPREADSHEET_URL"])
        try:
            ws = sheet.worksheet("Dados_Sistema")
        except gspread.WorksheetNotFound:
            ws = sheet.add_worksheet(title="Dados_Sistema", rows=100, cols=2)
        return ws
    except Exception:
        return None

def save_data(data_override=None):
    payload = normalize_db(data_override if data_override is not None else st.session_state.db)
    raw_str = json.dumps(payload, ensure_ascii=False)

    ws = get_gsheet_worksheet()
    if ws is not None:
        try:
            chunk_size = 40000
            chunks = [raw_str[i:i + chunk_size] for i in range(0, len(raw_str), chunk_size)]
            timestamp = f"Última atualização: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
            rows_to_write = [[timestamp]] + [[c] for c in chunks]
            ws.clear()
            ws.update(range_name=f"A1:A{len(rows_to_write)}", values=rows_to_write)
            st.session_state.storage_mode = "☁️ Google Sheets Conectado"
            return
        except Exception as e:
            st.error(f"Erro ao gravar no Google Sheets: {e}")

    st.session_state.storage_mode = "💾 Modo Local (Temporário)"
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            f.write(raw_str)
    except Exception as e:
        st.warning(f"Aviso ao gravar arquivo local: {e}")

def load_data():
    ws = get_gsheet_worksheet()
    if ws is not None:
        try:
            col_values = ws.col_values(1)
            if len(col_values) >= 2:
                raw_json = "".join(col_values[1:])
                loaded = json.loads(raw_json)
                merged = json.loads(json.dumps(DEFAULT_STATE))
                merged.update(loaded)
                st.session_state.storage_mode = "☁️ Google Sheets Conectado"
                return normalize_db(merged)
            else:
                initial = normalize_db(json.loads(json.dumps(DEFAULT_STATE)))
                save_data(initial)
                return initial
        except Exception as e:
            st.warning(f"Falha ao ler do Google Sheets (usando modo local): {e}")

    st.session_state.storage_mode = "💾 Modo Local (Temporário)"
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
if "last_reform_report" not in st.session_state:
    st.session_state.last_reform_report = None

db = normalize_db(st.session_state.db)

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
    padding-top: 1.2rem !important;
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

def render_clean_html(raw_html):
    cleaned = " ".join(line.strip() for line in raw_html.splitlines() if line.strip())
    st.markdown(cleaned, unsafe_allow_html=True)

# ==============================================================================
# MOTOR OPERACIONAL: ESCALA 12/36, RODÍZIO ANTIRREPETIÇÃO E REFORMULAÇÃO
# ==============================================================================
WEEKDAYS_PT = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]
MONTHS_PT = {
    "01": "Janeiro", "02": "Fevereiro", "03": "Março", "04": "Abril",
    "05": "Maio", "06": "Junho", "07": "Julho", "08": "Agosto",
    "09": "Setembro", "10": "Outubro", "11": "Novembro", "12": "Dezembro"
}

def find_staff_by_name(name):
    low = name.strip().lower()
    return next((s for s in db["staff"] if s["warName"].strip().lower() == low), None)

def is_agent_fixed(staff_obj):
    if not staff_obj:
        return False
    return bool(staff_obj.get("isFixed") or staff_obj.get("fixedTraffic") or len(staff_obj.get("qualities", [])) > 0)

def is_agent_on_leave(war_name, date_key):
    low = war_name.strip().lower()
    for lv in db.get("leaves", []):
        if lv.get("agent", "").strip().lower() == low:
            st_d, en_d = lv.get("start", ""), lv.get("end", "")
            if st_d and en_d and st_d <= date_key <= en_d:
                return True
    return False

def get_days_in_month(month_str, parity_mode=None):
    pm = parity_mode or db.get("parityMode", "odd_alfa")
    y, m = map(int, month_str.split("-"))
    num_days = calendar.monthrange(y, m)[1]
    days = []
    for d in range(1, num_days + 1):
        dt = date(y, m, d)
        dd, mm = f"{d:02d}", f"{m:02d}"
        date_key = f"{y}-{mm}-{dd}"
        ddmm = f"{dd}-{mm}"
        is_weekend = dt.weekday() in (5, 6)
        is_odd = (d % 2 != 0)
        team = ("Alfa" if is_odd else "Bravo") if pm == "odd_alfa" else ("Bravo" if is_odd else "Alfa")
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
        quals = list(stf.get("qualities", []))
        if stf.get("fixedTraffic") and "Fixo Trânsito" not in quals:
            quals.append("Fixo Trânsito")
        enriched["isDriver"] = stf.get("isDriver", False)
        enriched["cnhCategory"] = stf.get("cnhCategory", "Não dirige")
        enriched["fixedTraffic"] = "Fixo Trânsito" in quals
        enriched["qualities"] = quals
        enriched["isFixed"] = is_agent_fixed(stf)
        enriched["healthRestriction"] = stf.get("healthRestriction", "Sem restrição")
        enriched["healthNotes"] = stf.get("healthNotes", "")
    else:
        enriched.setdefault("isDriver", False)
        enriched.setdefault("cnhCategory", "Não dirige")
        enriched.setdefault("fixedTraffic", False)
        enriched.setdefault("qualities", [])
        enriched.setdefault("isFixed", False)
        enriched.setdefault("healthRestriction", "Sem restrição")
        enriched.setdefault("healthNotes", "")
    return enriched

def make_slot_item(staff_obj, shift, tag=""):
    return {
        "id": staff_obj["id"],
        "name": staff_obj["warName"],
        "hours": staff_obj.get("hours") or ("07:00 às 19:00" if shift == "Diurno" else "19:00 às 07:00"),
        "lunch": staff_obj.get("lunch") or ("12:00 às 13:00" if shift == "Diurno" else "23:00 às 00:00"),
        "tag": tag
    }

def get_previous_shift_posts_map(date_key, shift):
    """Consulta o posto em que cada agente trabalhou no plantão anterior (2 dias antes na 12x36)."""
    prev_map = {}
    try:
        dt = datetime.strptime(date_key, "%Y-%m-%d").date()
    except ValueError:
        return prev_map
    for delta in (2, 1):
        prev_key = (dt - timedelta(days=delta)).strftime("%Y-%m-%d")
        for p in db["posts"]:
            sk = f"{prev_key}|{p['id']}|{shift}"
            if sk in db["scheduleOverrides"]:
                for ag in db["scheduleOverrides"][sk]:
                    nm = ag["name"].strip().lower()
                    if nm not in prev_map:
                        prev_map[nm] = p["id"]
    return prev_map

def assign_rotative_pool(avail_posts, day_alloc, rotative_staff, shift, last_post_map, usage_count, day_idx=0, allow_uncover_leve=False, shortage_mode=False):
    """
    Distribui agentes rotativos respeitando:
    1) Restrição de saúde -> prioridade para postos de criticidade Leve.
    2) Motoristas obrigatórios em viaturas (Alto -> Moderado -> Leve).
    3) Vedação de repetir o mesmo posto do plantão anterior (com troca 2-vias automática antes de aceitar exceção).
    """
    exceptions = 0
    post_by_id = {p["id"]: p for p in avail_posts}
    staff_by_name = {s["warName"].strip().lower(): s for s in rotative_staff}

    # Postos exclusivos de setores fixos que já possuem agente fixo não recebem efetivo rotativo comum por padrão
    fixed_categories = {"Trânsito (Viatura Fixa)", "Vídeo Monitoramento", "CEOP", "Gabinete", "Delegacia Justinópolis", "GPE"}
    rotative_posts = [
        p for p in avail_posts
        if not (p.get("category") in fixed_categories and len(day_alloc[p["id"]]) > 0)
    ]
    if not rotative_posts:
        rotative_posts = list(avail_posts)

    restricted = [s for s in rotative_staff if s.get("healthRestriction", "Sem restrição") != "Sem restrição"]
    normal = [s for s in rotative_staff if s.get("healthRestriction", "Sem restrição") == "Sem restrição"]

    # 1. Agentes com limitação de saúde -> áreas de menor nível de patrulhamento (Leve)
    leve_posts = [p for p in rotative_posts if p["criticality"] == "Leve"]
    if not leve_posts:
        leve_posts = [p for p in avail_posts if p["criticality"] == "Leve"]
    if not leve_posts:
        leve_posts = [p for p in rotative_posts if p["criticality"] == "Moderado"] or rotative_posts

    for i_r, s in enumerate(restricted):
        nm = s["warName"].strip().lower()
        prev_pid = last_post_map.get(nm)
        candidates = sorted(
            leve_posts,
            key=lambda p: (
                1 if p["id"] == prev_pid else 0,
                len(day_alloc[p["id"]]),
                usage_count.get((nm, p["id"]), 0),
                (i_r + day_idx) % max(1, len(leve_posts))
            )
        )
        chosen = candidates[0]
        repeated = (chosen["id"] == prev_pid)
        tag = ("Exceção Falta" if shortage_mode else "Exceção Efetivo") if repeated else ("Reajuste Falta" if shortage_mode else "")
        if repeated:
            exceptions += 1
        day_alloc[chosen["id"]].append(make_slot_item(s, shift, tag))
        usage_count[(nm, chosen["id"])] = usage_count.get((nm, chosen["id"]), 0) + 1

    # Define lista de postos alvo para efetivo normal (em modo falta, pode priorizar Alto/Moderado se faltar gente)
    target_posts = list(rotative_posts)
    if shortage_mode and allow_uncover_leve:
        high_mod = [p for p in target_posts if p["criticality"] in ("Alto", "Moderado")]
        if len(normal) <= len(high_mod) and high_mod:
            target_posts = high_mod

    remaining = list(normal)
    placed_rotative_entries = []  # lista de (post_id, idx_na_lista, staff_obj, repeated_bool)

    # 2. Garantir 1 motorista habilitado em cada viatura que exige motorista e ainda está sem motorista
    driver_posts = [
        p for p in target_posts
        if p.get("requiresDriver") and not any(enrich_agent_record(a).get("isDriver") for a in day_alloc[p["id"]])
    ]
    driver_posts.sort(key=lambda p: (CRIT_RANK.get(p["criticality"], 1), len(day_alloc[p["id"]])))

    for p in driver_posts:
        avail_drivers = [s for s in remaining if s.get("isDriver")]
        if not avail_drivers:
            break
        avail_drivers.sort(
            key=lambda s: (
                1 if last_post_map.get(s["warName"].strip().lower()) == p["id"] else 0,
                usage_count.get((s["warName"].strip().lower(), p["id"]), 0),
                (day_idx + abs(hash(s["id"]))) % 97
            )
        )
        chosen_s = avail_drivers[0]
        nm = chosen_s["warName"].strip().lower()
        repeated = (last_post_map.get(nm) == p["id"])
        tag = ("Exceção Falta" if shortage_mode else "Exceção Efetivo") if repeated else ("Reajuste Falta" if shortage_mode else "")
        day_alloc[p["id"]].append(make_slot_item(chosen_s, shift, tag))
        placed_rotative_entries.append([p["id"], len(day_alloc[p["id"]]) - 1, chosen_s, repeated])
        remaining.remove(chosen_s)
        usage_count[(nm, p["id"])] = usage_count.get((nm, p["id"]), 0) + 1

    # 3. Distribuir demais agentes rotativos priorizando cobertura de postos vazios e criticidade
    while remaining and target_posts:
        target_posts.sort(
            key=lambda p: (
                0 if len(day_alloc[p["id"]]) == 0 else 1,
                len(day_alloc[p["id"]]),
                CRIT_RANK.get(p["criticality"], 1),
                (day_idx + target_posts.index(p)) % max(1, len(target_posts))
            )
        )
        p = target_posts[0]
        remaining.sort(
            key=lambda s: (
                1 if last_post_map.get(s["warName"].strip().lower()) == p["id"] else 0,
                usage_count.get((s["warName"].strip().lower(), p["id"]), 0),
                (day_idx + abs(hash(s["id"]))) % 97
            )
        )
        chosen_s = remaining.pop(0)
        nm = chosen_s["warName"].strip().lower()
        repeated = (last_post_map.get(nm) == p["id"])
        tag = ("Exceção Falta" if shortage_mode else "Exceção Efetivo") if repeated else ("Reajuste Falta" if shortage_mode else "")
        day_alloc[p["id"]].append(make_slot_item(chosen_s, shift, tag))
        placed_rotative_entries.append([p["id"], len(day_alloc[p["id"]]) - 1, chosen_s, repeated])
        usage_count[(nm, p["id"])] = usage_count.get((nm, p["id"]), 0) + 1

    # 4. Troca de 2 vias (2-opt) para eliminar qualquer repetição residual se houver par compatível
    for i, entry_a in enumerate(placed_rotative_entries):
        if not entry_a[3]:
            continue
        pa_id, idx_a, sa, _ = entry_a
        nm_a = sa["warName"].strip().lower()
        for j, entry_b in enumerate(placed_rotative_entries):
            if i == j:
                continue
            pb_id, idx_b, sb, _ = entry_b
            if pa_id == pb_id:
                continue
            nm_b = sb["warName"].strip().lower()
            # Verifica se trocar A e B elimina repetição para ambos sem quebrar regra de motorista
            if last_post_map.get(nm_a) == pb_id or last_post_map.get(nm_b) == pa_id:
                continue
            pa_req = post_by_id[pa_id].get("requiresDriver", False)
            pb_req = post_by_id[pb_id].get("requiresDriver", False)
            # Checa se ambos os postos continuam com motorista após troca
            if pa_req and sa.get("isDriver") and not sb.get("isDriver"):
                other_drv_a = any(
                    k != idx_a and enrich_agent_record(a).get("isDriver")
                    for k, a in enumerate(day_alloc[pa_id])
                )
                if not other_drv_a:
                    continue
            if pb_req and sb.get("isDriver") and not sa.get("isDriver"):
                other_drv_b = any(
                    k != idx_b and enrich_agent_record(a).get("isDriver")
                    for k, a in enumerate(day_alloc[pb_id])
                )
                if not other_drv_b:
                    continue
            # Executa a troca limpa
            clean_tag = "Reajuste Falta" if shortage_mode else ""
            day_alloc[pa_id][idx_a] = make_slot_item(sb, shift, clean_tag)
            day_alloc[pb_id][idx_b] = make_slot_item(sa, shift, clean_tag)
            entry_a[2], entry_a[3] = sb, False
            entry_b[2], entry_b[3] = sa, False
            break

    # Conta exceções que realmente não puderam ser evitadas
    for entry in placed_rotative_entries:
        if entry[3]:
            exceptions += 1

    # Atualiza last_post_map para o próximo plantão
    for pid, ags in day_alloc.items():
        for a in ags:
            last_post_map[a["name"].strip().lower()] = pid

    return exceptions

def compute_rotated_month_plan(month_str, parity_mode=None, use_existing_overrides=True):
    """Gera o plano mensal completo com rodízio antirrepetição para todos os dias/turnos."""
    days = get_days_in_month(month_str, parity_mode)
    avail_posts = [p for p in db["posts"] if p["availability"] == "Disponível para trabalho"]
    plan = {}
    exceptions_total = 0

    # Histórico separado por turno (Diurno / Noturno) semeado com os últimos dias do mês anterior
    first_date = days[0]["dateKey"]
    last_post_by_shift = {
        "Diurno": get_previous_shift_posts_map(first_date, "Diurno"),
        "Noturno": get_previous_shift_posts_map(first_date, "Noturno")
    }
    usage_by_shift = {"Diurno": {}, "Noturno": {}}

    for d_idx, d in enumerate(days):
        for sh in ("Diurno", "Noturno"):
            if use_existing_overrides:
                has_day_override = any(f"{d['dateKey']}|{p['id']}|{sh}" in db["scheduleOverrides"] for p in db["posts"])
                if has_day_override:
                    for p in db["posts"]:
                        sk = f"{d['dateKey']}|{p['id']}|{sh}"
                        ags = db["scheduleOverrides"].get(sk, [])
                        plan[sk] = ags
                        for a in ags:
                            last_post_by_shift[sh][a["name"].strip().lower()] = p["id"]
                    continue

            active_shift_staff = [
                s for s in db["staff"]
                if s["status"] == "Ativo"
                and s["team"] == d["team"]
                and s["shift"] == sh
                and not is_agent_on_leave(s["warName"], d["dateKey"])
            ]

            day_alloc = {p["id"]: [] for p in db["posts"]}
            avail_ids = {p["id"] for p in avail_posts}

            fixed_staff = [s for s in active_shift_staff if is_agent_fixed(s)]
            rotative_staff = [s for s in active_shift_staff if not is_agent_fixed(s)]

            # 1. Aloca agentes fixos no seu posto padrão (se disponível)
            for s in fixed_staff:
                pid = s["postId"]
                if pid in avail_ids:
                    primary_tag = s["qualities"][0] if s.get("qualities") else "Fixo"
                    day_alloc[pid].append(make_slot_item(s, sh, primary_tag))
                    last_post_by_shift[sh][s["warName"].strip().lower()] = pid

            # 2. Aloca agentes rotativos sem repetir posto consecutivo
            if avail_posts and rotative_staff:
                exceptions_total += assign_rotative_pool(
                    avail_posts=avail_posts,
                    day_alloc=day_alloc,
                    rotative_staff=rotative_staff,
                    shift=sh,
                    last_post_map=last_post_by_shift[sh],
                    usage_count=usage_by_shift[sh],
                    day_idx=d_idx,
                    shortage_mode=False
                )

            for p in db["posts"]:
                plan[f"{d['dateKey']}|{p['id']}|{sh}"] = day_alloc[p["id"]]

    return plan, exceptions_total

def formulate_and_save_month(month_str, parity_mode, overwrite_existing=True):
    """Formula a escala de qualquer mês escolhido e salva definitivamente no banco (Google Sheets)."""
    plan, exceptions_total = compute_rotated_month_plan(
        month_str=month_str,
        parity_mode=parity_mode,
        use_existing_overrides=not overwrite_existing
    )
    if overwrite_existing:
        keys_to_del = [k for k in db["scheduleOverrides"] if k.startswith(f"{month_str}-")]
        for k in keys_to_del:
            del db["scheduleOverrides"][k]
    db["scheduleOverrides"].update(plan)
    if month_str not in db["formulatedMonths"]:
        db["formulatedMonths"].append(month_str)
        db["formulatedMonths"].sort()
    db["currentMonth"] = month_str
    db["parityMode"] = parity_mode
    save_data()
    return exceptions_total

def reformulate_day_shortage(day_obj, shifts_to_process, absent_names, allow_uncover_leve=True):
    """
    Reformula a escala apenas do dia/turno selecionado após ausências:
    - Remove os ausentes.
    - Preserva intactos os agentes FIXOS presentes.
    - Remaneja os agentes móveis para maximizar cobertura de viaturas/criticidade Alta e Moderada.
    """
    absent_low = {n.strip().lower() for n in absent_names}
    avail_posts = [p for p in db["posts"] if p["availability"] == "Disponível para trabalho"]
    post_name_map = {p["id"]: p["name"] for p in db["posts"]}
    report_lines = []
    uncovered_posts = []

    fallback_plan, _ = compute_rotated_month_plan(f"{day_obj['year']}-{day_obj['mm']}", use_existing_overrides=True)

    for sh in shifts_to_process:
        prev_map = get_previous_shift_posts_map(day_obj["dateKey"], sh)
        day_alloc = {p["id"]: [] for p in db["posts"]}
        mobile_staff_objs = []
        original_post_of_agent = {}

        for p in db["posts"]:
            sk = f"{day_obj['dateKey']}|{p['id']}|{sh}"
            curr_list = db["scheduleOverrides"].get(sk, fallback_plan.get(sk, []))
            for ag in curr_list:
                nm_low = ag["name"].strip().lower()
                if nm_low in absent_low:
                    report_lines.append(f"❌ **{ag['name']}** ({sh}) removido por ausência (era de *{p['name']}*).")
                    continue
                original_post_of_agent[nm_low] = p["id"]
                stf = find_staff_by_name(ag["name"])
                if stf and is_agent_fixed(stf):
                    # Agente FIXO permanece intocável no posto original
                    day_alloc[p["id"]].append(dict(ag))
                else:
                    # Agente móvel entra no pool de remanejamento
                    if stf:
                        mobile_staff_objs.append(stf)
                    else:
                        mobile_staff_objs.append({
                            "id": ag.get("id", f"tmp_{nm_low}"),
                            "warName": ag["name"],
                            "hours": ag.get("hours"),
                            "lunch": ag.get("lunch"),
                            "isDriver": False,
                            "cnhCategory": "Não dirige",
                            "qualities": [],
                            "isFixed": False,
                            "healthRestriction": "Sem restrição"
                        })

        if avail_posts and mobile_staff_objs:
            assign_rotative_pool(
                avail_posts=avail_posts,
                day_alloc=day_alloc,
                rotative_staff=mobile_staff_objs,
                shift=sh,
                last_post_map=prev_map,
                usage_count={},
                day_idx=day_obj["day"],
                allow_uncover_leve=allow_uncover_leve,
                shortage_mode=True
            )

        # Grava o novo arranjo do dia/turno e registra movimentações no relatório
        for p in db["posts"]:
            sk = f"{day_obj['dateKey']}|{p['id']}|{sh}"
            db["scheduleOverrides"][sk] = day_alloc[p["id"]]
            if p["availability"] == "Disponível para trabalho" and len(day_alloc[p["id"]]) == 0:
                uncovered_posts.append(f"{p['name']} ({sh} • {p['criticality']})")
            for ag in day_alloc[p["id"]]:
                nm_low = ag["name"].strip().lower()
                orig_pid = original_post_of_agent.get(nm_low)
                if orig_pid and orig_pid != p["id"]:
                    report_lines.append(
                        f"🔄 **{ag['name']}** ({sh}): *{post_name_map.get(orig_pid, orig_pid)}* ➔ **{p['name']}**"
                    )

    save_data()
    return report_lines, uncovered_posts

def get_slot_agents(date_key, team, post_id, shift, fallback_plan=None):
    slot_key = f"{date_key}|{post_id}|{shift}"
    if slot_key in db["scheduleOverrides"]:
        return [enrich_agent_record(a) for a in db["scheduleOverrides"][slot_key]]
    if fallback_plan and slot_key in fallback_plan:
        return [enrich_agent_record(a) for a in fallback_plan[slot_key]]
    return [
        enrich_agent_record(make_slot_item(s, shift, s["qualities"][0] if s.get("qualities") else ""))
        for s in db["staff"]
        if s["status"] == "Ativo" and s["team"] == team and s["postId"] == post_id and s["shift"] == shift
    ]

def ensure_slot_override(date_key, team, post_id, shift, fallback_plan=None):
    slot_key = f"{date_key}|{post_id}|{shift}"
    if slot_key not in db["scheduleOverrides"]:
        raw_list = get_slot_agents(date_key, team, post_id, shift, fallback_plan)
        db["scheduleOverrides"][slot_key] = [
            {"id": a["id"], "name": a["name"], "hours": a["hours"], "lunch": a["lunch"], "tag": a.get("tag", "")}
            for a in raw_list
        ]
    return db["scheduleOverrides"][slot_key]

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

def generate_next_re():
    max_num = 200
    for s in db["staff"]:
        m = re.search(r"(\d+)", str(s.get("re", "")))
        if m:
            max_num = max(max_num, int(m.group(1)))
    return max_num + 1

def build_war_name_from_full(full_name, style="GCM + Primeiro Nome"):
    parts = [p for p in full_name.strip().split() if p]
    if not parts:
        return "GCM Agente"
    if style == "GCM + Último Sobrenome" and len(parts) >= 2:
        base = parts[-1]
    elif style == "GCM + Primeiro e Último" and len(parts) >= 2:
        base = f"{parts[0]} {parts[-1]}"
    else:
        base = parts[0]
    return base if base.upper().startswith("GCM") else f"GCM {base}"

def build_printable_a4_html(days, visible_posts, fallback_plan, orientation="landscape"):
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
                diurno = get_slot_agents(d["dateKey"], d["team"], p["id"], "Diurno", fallback_plan)
                noturno = get_slot_agents(d["dateKey"], d["team"], p["id"], "Noturno", fallback_plan)
                def fmt_list(arr):
                    if not arr: return "—"
                    parts = []
                    for a in arr:
                        drv = f" [🚗 CNH {a['cnhCategory']}]" if a.get("isDriver") else ""
                        q_str = "".join([f" [{SPECIALTY_META[q]['icon']} {q}]" for q in a.get("qualities", []) if q in SPECIALTY_META])
                        tag = f" [{a['tag']}]" if a.get("tag") and a["tag"] not in SPECIALTY_META and a["tag"] != "Fixo" else ""
                        parts.append(f"<strong>{a['name']}</strong>{drv}{q_str}{tag} <span style='color:#475569;'>({a['hours']} | Ref: {a['lunch']})</span>")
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
storage_badge = st.session_state.get("storage_mode", "💾 Modo Local")

col_logo, col_title, col_actions = st.columns([1.15, 6.1, 3.25])

with col_logo:
    render_clean_html(f"""
    <div style="background:#0a1628; border:2px solid #eab308; border-radius:12px; padding:5px; text-align:center; width:82px; margin:0 auto 4px auto;">
      <img src="{logo_src}" style="width:62px; height:72px; object-fit:contain;" />
    </div>
    """)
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
    render_clean_html(f"""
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
            Secretaria Municipal de Segurança e Trânsito • Subcomando Operacional • <span style="color:#fef08a;">{storage_badge}</span>
          </div>
        </div>
        <span style="padding:5px 12px; border-radius:999px; font-size:11px; font-weight:800; background:{role_bg}">
          {role_text}
        </span>
      </div>
    </div>
    """)

with col_actions:
    c_auth, c_pass, c_bkp = st.columns(3)
    with c_auth:
        if not st.session_state.is_admin:
            with st.popover("🔐 Subcomando", use_container_width=True):
                pin = st.text_input("Senha (Padrão: 153)", type="password", key="auth_pin_input")
                if st.button("Entrar", type="primary", key="btn_auth_login", use_container_width=True):
                    if pin == db.get("adminPassword", "153"):
                        st.session_state.is_admin = True
                        st.rerun()
                    else:
                        st.error("Senha incorreta!")
        else:
            if st.button("🔒 Sair Admin", key="btn_auth_logout", use_container_width=True):
                st.session_state.is_admin = False
                st.rerun()

    with c_pass:
        if st.session_state.is_admin:
            with st.popover("🔑 Senha", use_container_width=True):
                curr_p = st.text_input("Senha Atual", type="password", key="pass_curr_input")
                new_p = st.text_input("Nova Senha", type="password", key="pass_new_input")
                if st.button("Atualizar Senha", key="btn_pass_save", use_container_width=True):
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
            st.caption(f"Armazenamento: {storage_badge}")
            st.download_button(
                "📥 Salvar Backup (.json)",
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

if st.session_state.is_admin:
    h_warns = get_health_warnings()
    if h_warns:
        nomes_alerta = ", ".join([f"{s['warName']} ({p['name']} - {p['criticality']})" for s, p in h_warns])
        st.warning(f"🩺 **Alerta de Saúde / Ergonomia:** {len(h_warns)} agente(s) com limitação física em posto de maior intensidade: {nomes_alerta}. Acesse a aba **Efetivo** para realocar em 1 clique para áreas de nível **Leve**.")

# ==============================================================================
# ABAS PRINCIPAIS
# ==============================================================================
ativos_count = sum(1 for s in db["staff"] if s["status"] == "Ativo")

tabs = st.tabs([
    "📅 Escala 12/36 Mensal",
    f"👥 Efetivo, Motoristas & Saúde ({ativos_count}/{len(db['staff'])})",
    f"🚓 Postos, Viaturas & Setores ({len(db['posts'])})",
    f"🏖️ Férias & Licenças ({len(db['leaves'])})",
    f"📢 Mural de Avisos ({len(db['notices'])})"
])

# ==============================================================================
# ABA 1: ESCALA 12/36 MENSAL
# ==============================================================================
with tabs[0]:
    # Pré-calcula o plano rotacionado de referência para dias ainda não formulados/salvos
    month_fallback_plan, _ = compute_rotated_month_plan(db["currentMonth"], use_existing_overrides=True)

    # Legenda de Feriados Nacionais, Eventos Municipais & Especialidades Fixas
    with st.container(border=True):
        l1, l2 = st.columns([4.2, 1.1])
        with l1:
            st.markdown("""
            **🏛️ Legenda de Feriados, Eventos Municipais (Neves) & Fixações Operacionais:**  
            🔴 `Nacional` &nbsp;|&nbsp; 🔵 `Municipal` &nbsp;|&nbsp; 🟣 `Operação` &nbsp;|&nbsp; 🟠 `FDS` &nbsp;|&nbsp; 🚗 `Motorista` &nbsp;|&nbsp; 🩺 `Saúde (Leve)` &nbsp;|&nbsp; ⚡ `Última Hora`  
            🚦 `Fixo Trânsito` &nbsp;|&nbsp; 📹 `Vídeo Monitoramento` &nbsp;|&nbsp; 📡 `CEOP` &nbsp;|&nbsp; 🏛️ `Gabinete` &nbsp;|&nbsp; 🚔 `Delegacia Justinópolis` &nbsp;|&nbsp; 🛡️ `GPE`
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

    # Faixa de Meses já Formulados e Salvos
    if db.get("formulatedMonths"):
        saved_labels = ", ".join([f"**{MONTHS_PT.get(m.split('-')[1], m)}/{m.split('-')[0]}**" for m in db["formulatedMonths"]])
        status_curr = "✅ Escala formulada e salva" if db["currentMonth"] in db["formulatedMonths"] else "ℹ️ Prévia automática com rodízio (use 'Formular Escala' para gravar definitivamente)"
        st.caption(f"📚 **Escalas mensais salvas no banco:** {saved_labels}  •  **Mês exibido ({MONTHS_PT.get(curr_m, curr_m)}/{curr_y}):** {status_curr}")

    # Painel de Filtros Operacionais
    with st.container(border=True):
        f1, f2, f3, f4, f5, f6 = st.columns(6)
        with f1:
            cy, cm = db["currentMonth"].split("-")
            mc1, mc2 = st.columns(2)
            sel_m = mc1.selectbox("Mês", list(MONTHS_PT.keys()), index=list(MONTHS_PT.keys()).index(cm), format_func=lambda k: MONTHS_PT[k][:3], key="flt_month_sel")
            years_list = ["2025", "2026", "2027", "2028", "2029"]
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
                ["ALL", "Alto", "Moderado", "Leve"] + [c for c in POST_CATEGORIES if c != "Patrulhamento Motorizado"],
                format_func=lambda x: {
                    "ALL": "🚨 Todos os Níveis",
                    "Alto": "🔴 Patrulhamento Alto",
                    "Moderado": "🟡 Patrulhamento Moderado",
                    "Leve": "🟢 Patrulhamento Leve"
                }.get(x, f"📌 Setor: {x}"),
                key="flt_crit_sel"
            )

    # Filtragem de Postos e Dias
    visible_posts = [
        p for p in db["posts"]
        if (filter_avail == "ALL" or (filter_avail == "AVAILABLE_ONLY" and p["availability"] == "Disponível para trabalho") or p["availability"] == filter_avail)
        and (
            filter_crit == "ALL"
            or p["criticality"] == filter_crit
            or p.get("category") == filter_crit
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
                    for ag in get_slot_agents(d["dateKey"], d["team"], p["id"], sh, month_fallback_plan):
                        if q_low in ag["name"].lower() or q_low in ag.get("tag", "").lower() or any(q_low in q.lower() for q in ag.get("qualities", [])):
                            ag_match = True
            if not (date_match or hol_match or ag_match):
                continue
        filtered_days.append(d)

    # LIN
