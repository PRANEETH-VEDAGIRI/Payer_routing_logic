"""
Eligibility Routing Engine v4
Multi-source waterfall routing with field-level provenance.
- Medical  → pVerify only (real API)
- Pharmacy → Waterfall: primary CH source → remaining CHs → pVerify (4th/last)
- Routing:  CH (primary for CH payers) + Availity (primary for Availity payers) + Optum (primary for Optum payers)
- pVerify always last in waterfall order (4th priority)
- Each source only fills fields that are still empty ("—") from prior sources
- Field-level provenance: every field tagged with its source
- Null/explicit-empty from CH sources counts as confirmed & filled (stops waterfall for that field)

Optum MarketPlace API Endpoints used:
  1. Eligibility API        → /eligibility         → planInformation, planStatus, planDateInformation, costShare, benefitInformation
  2. Benefit Check API      → /benefitcheck        → coverageStatus, formularyStatus, costShare, limitations, specialtyPharmacy
  3. Real Prior Auth API    → /priorauth           → priorAuthorizationOnFile, authorizationNumber, certificationCriteria
"""

import streamlit as st
import requests
import json
import time
import os
import random
import string
import uuid
from datetime import datetime, date
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

# ─── PAGE CONFIG ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Eligibility Engine v4",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── REFINED PROFESSIONAL LIGHT THEME ────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:ital,wght@0,300;0,400;0,500;0,600;0,700;1,400&family=DM+Sans:ital,opsz,wght@0,9..40,300;0,9..40,400;0,9..40,500;0,9..40,600;1,9..40,400&display=swap');

:root {
  --bg:       #eef1f7;
  --bg2:      #e4e9f2;
  --s0:       #ffffff;
  --s1:       #f6f8fc;
  --s2:       #edf1f8;
  --border:   #cdd8e8;
  --border2:  #b0c2d6;
  --cyan:     #0068b5;
  --cyan2:    #004e8a;
  --blue:     #1e4fc2;
  --violet:   #6020c0;
  --amber:    #b06800;
  --amber2:   #8a5000;
  --green:    #0a6e4a;
  --green2:   #085438;
  --red:      #b91c1c;
  --text:     #14243e;
  --text2:    #364d68;
  --muted:    #546070;
  --mono:     'JetBrains Mono', monospace;
  --sans:     'DM Sans', sans-serif;
  --radius:   6px;
  --shadow-sm: 0 1px 4px rgba(0,0,0,0.06);
  --shadow:    0 2px 10px rgba(0,0,0,0.08);
  --shadow-lg: 0 4px 20px rgba(0,0,0,0.12);
}

*, *::before, *::after { box-sizing: border-box; }
html, body, [class*="css"] { font-family: var(--sans); background: var(--bg); color: var(--text); }
.stApp { background: var(--bg) !important; }
.block-container { padding-top: 0.8rem !important; background: var(--bg) !important; max-width: 1440px !important; }
.stApp > header { background: transparent !important; }
[data-testid="stAppViewContainer"] { background: var(--bg) !important; }
[data-testid="stMain"] { background: var(--bg) !important; }
.main .block-container { background: var(--bg) !important; }

.app-header {
  padding: 1.6rem 1.4rem 1.3rem;
  border-bottom: 1px solid var(--border);
  margin-bottom: 1.5rem;
  background: linear-gradient(150deg, #daeaf8 0%, #e8f0fe 35%, #f3f6ff 70%, #fafbff 100%);
  position: relative; overflow: hidden; border-radius: 0 0 8px 8px;
}
.app-header::before {
  content: ''; position: absolute; top: 0; left: 0; right: 0; bottom: 0;
  background: radial-gradient(ellipse at 0% 60%, rgba(0,104,181,0.13) 0%, transparent 50%),
              radial-gradient(ellipse at 100% 20%, rgba(96,32,192,0.07) 0%, transparent 40%);
  pointer-events: none;
}
.app-header::after {
  content: ''; position: absolute; bottom: 0; left: 0; right: 0; height: 2px;
  background: linear-gradient(90deg, var(--cyan) 0%, var(--violet) 50%, var(--amber) 100%);
}
.app-title { font-family: var(--mono); font-size: 1.55rem; font-weight: 700; color: var(--cyan); letter-spacing: -0.04em; margin: 0; display: flex; align-items: center; gap: 0.5rem; }
.app-subtitle { font-family: var(--mono); font-size: 0.58rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.18em; margin-top: 0.3rem; }
.app-ver { font-size: 0.85rem; color: #9bafc4; font-weight: 400; margin-left: 0.2rem; }

.sec { font-family: var(--mono); font-size: 0.55rem; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.2em; padding: 0.7rem 0 0.45rem; border-bottom: 1px solid var(--border); margin-bottom: 0.75rem; display: flex; align-items: center; gap: 0.5rem; }
.sec-count { font-size: 0.54rem; color: var(--cyan); background: rgba(0,104,181,0.08); border: 1px solid rgba(0,104,181,0.18); border-radius: 3px; padding: 0.04rem 0.35rem; margin-left: auto; }

.sb { display: inline-flex; align-items: center; gap: 0.22rem; padding: 0.13rem 0.44rem; border-radius: 3px; font-family: var(--mono); font-size: 0.54rem; font-weight: 700; letter-spacing: 0.07em; text-transform: uppercase; white-space: nowrap; line-height: 1.5; }
.sb-pv  { background: rgba(10,110,74,.10);  color: #085438; border: 1px solid rgba(10,110,74,.25); }
.sb-ch  { background: rgba(0,104,181,.09);  color: #0068b5; border: 1px solid rgba(0,104,181,.25); }
.sb-op  { background: rgba(96,32,192,.09);  color: #6020c0; border: 1px solid rgba(96,32,192,.25); }
.sb-av  { background: rgba(176,104,0,.10);  color: #8a5000; border: 1px solid rgba(176,104,0,.25); }
.sb-dr  { background: rgba(30,79,194,.10);  color: #1e4fc2; border: 1px solid rgba(30,79,194,.25); }
.sb-na  { background: rgba(84,96,112,.08);  color: #546070; border: 1px solid rgba(84,96,112,.18); }

.fgrid   { display: grid; grid-template-columns: 1fr 1fr;         gap: 0.5rem; }
.fgrid-3 { display: grid; grid-template-columns: 1fr 1fr 1fr;     gap: 0.5rem; }
.fgrid-4 { display: grid; grid-template-columns: 1fr 1fr 1fr 1fr; gap: 0.45rem; }

.fc { background: var(--s0); border: 1px solid var(--border); border-radius: var(--radius); padding: 0.55rem 0.7rem 0.5rem 0.9rem; position: relative; transition: border-color .15s, box-shadow .15s, transform .15s; border-left-width: 3px; box-shadow: var(--shadow-sm); min-height: 62px; }
.fc:hover { border-color: var(--border2); box-shadow: var(--shadow); transform: translateY(-1px); }
.fc-pop  { border-left-color: #0a6e4a; }
.fc-miss { border-left-color: #bfcfdf; opacity: .58; background: #f9fafc; }
.fc-der  { border-left-color: var(--blue); }
.fc-ch   { border-left-color: var(--cyan); }
.fc-av   { border-left-color: var(--amber); }
.fc-op   { border-left-color: var(--violet); }

.fn { font-family: var(--mono); font-size: 0.53rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.1em; display: block; margin-bottom: 0.22rem; padding-right: 4.5rem; line-height: 1.3; }
.fv { font-family: var(--mono); font-size: 0.78rem; font-weight: 500; color: var(--text); word-break: break-word; line-height: 1.35; }
.fv-active   { color: #0a6e4a !important; font-weight: 700 !important; }
.fv-inactive { color: #b91c1c !important; font-weight: 700 !important; }
.fv-yes      { color: #0a6e4a !important; font-weight: 700 !important; }
.fv-no       { color: #b91c1c !important; font-weight: 700 !important; }
.fv-unknown  { color: #b06800 !important; }
.fv-na       { color: #8aa0bc !important; font-style: italic; font-size: 0.68rem !important; }

.na-wrap { display: flex; flex-direction: column; gap: 0.18rem; margin-top: 0.05rem; }
.na-val  { color: #8aa0bc !important; font-style: italic; font-size: 0.68rem !important; font-family: var(--mono); }
.na-tag  { display: inline-block; font-family: var(--mono); font-size: 0.44rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; border-radius: 2px; padding: 0.05rem 0.3rem; width: fit-content; margin-top: 0.1rem; line-height: 1.5; }
.na-tag-null  { color: #7a4a00; background: #fef3e2; border: 1px solid #f0c878; }
.na-tag-field { color: #3a536e; background: #eef3fa; border: 1px solid #bfcfdf; }

.fc-src { position: absolute; top: 0.38rem; right: 0.42rem; }

.wflow { display: flex; flex-direction: column; gap: 0.25rem; padding: 0.8rem; background: var(--s0); border: 1px solid var(--border); border-radius: var(--radius); box-shadow: var(--shadow-sm); }
.wstep { display: flex; align-items: center; gap: 0.55rem; padding: 0.4rem 0.6rem; border-radius: 4px; font-family: var(--mono); font-size: 0.67rem; border-left: 3px solid transparent; transition: all .15s; }
.wstep-primary  { background: rgba(0,104,181,.07); border-left-color: var(--cyan); }
.wstep-active   { background: rgba(10,110,74,.06); border-left-color: #0a6e4a; }
.wstep-skipped  { opacity: .4; }
.wstep-error    { background: rgba(185,28,28,.06); border-left-color: var(--red); }
.wstep-pv       { background: rgba(10,110,74,.05); border-left-color: rgba(10,110,74,.4); }
.wnum  { color: var(--muted); font-size: 0.57rem; min-width: 1.8rem; font-weight: 700; }
.wtag  { margin-left: auto; font-size: 0.57rem; }

.al { padding: 0.65rem 1rem; border-left: 3px solid; border-radius: 0 var(--radius) var(--radius) 0; font-family: var(--mono); font-size: 0.69rem; margin: 0.4rem 0; line-height: 1.55; }
.al-ok   { background: rgba(10,110,74,.07);  border-color: #0a6e4a; color: #064230; }
.al-warn { background: rgba(176,104,0,.07);  border-color: var(--amber); color: #6a3e00; }
.al-err  { background: rgba(185,28,28,.07);  border-color: var(--red); color: #7f1d1d; }
.al-info { background: rgba(0,104,181,.07);  border-color: var(--cyan); color: #003d6e; }

.stat { background: var(--s0); border: 1px solid var(--border); border-radius: var(--radius); padding: 0.85rem 1rem; text-align: center; box-shadow: var(--shadow-sm); transition: box-shadow .15s, transform .15s; }
.stat:hover { box-shadow: var(--shadow); transform: translateY(-1px); }
.stat-n { font-family: var(--mono); font-size: 1.45rem; font-weight: 700; line-height: 1; }
.stat-l { font-family: var(--mono); font-size: 0.53rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.12em; margin-top: 0.28rem; }

.msg-box { background: rgba(176,104,0,.06); border: 1px solid rgba(176,104,0,.2); border-radius: var(--radius); padding: 0.62rem 0.88rem; font-family: var(--mono); font-size: 0.67rem; color: #6a3e00; line-height: 1.5; margin: 0.32rem 0; }

.prov-bar { display: flex; height: 7px; border-radius: 4px; overflow: hidden; margin: 0.55rem 0; gap: 2px; }
.prov-seg { border-radius: 3px; }

.stButton > button { background: linear-gradient(135deg, rgba(0,104,181,.11), rgba(96,32,192,.07)) !important; border: 1.5px solid var(--cyan) !important; color: var(--cyan) !important; font-family: var(--mono) !important; font-size: 0.74rem !important; font-weight: 700 !important; letter-spacing: 0.12em !important; text-transform: uppercase !important; border-radius: var(--radius) !important; padding: 0.7rem 2rem !important; width: 100%; transition: all .2s !important; }
.stButton > button:hover { background: rgba(0,104,181,.17) !important; color: #003d6e !important; box-shadow: 0 0 20px rgba(0,104,181,.15) !important; transform: translateY(-1px) !important; }

.stTextInput label, .stDateInput label, .stSelectbox label,
.stRadio label, .stTextArea label, .stNumberInput label { font-family: var(--mono) !important; font-size: 0.59rem !important; color: var(--muted) !important; text-transform: uppercase !important; letter-spacing: 0.12em !important; font-weight: 600 !important; }

.stRadio div[role="radiogroup"] label p { color: var(--text) !important; }
.stRadio div[role="radiogroup"] label span { color: var(--text) !important; }
div[data-testid="stRadio"] p { color: var(--text) !important; }
div[data-testid="stRadio"] label { color: var(--text) !important; }
div[data-testid="stRadio"] span { color: var(--text) !important; }
[data-baseweb="radio"] ~ div p { color: var(--text) !important; }
[data-baseweb="radio"] label p { color: var(--text) !important; }
.stRadio [class*="st-"] { color: var(--text) !important; }
.stRadio p, .stRadio span:not([class*="icon"]) { color: var(--text) !important; }

.stTextInput input, .stDateInput input, .stTextArea textarea, .stNumberInput input { background: var(--s0) !important; border: 1px solid var(--border) !important; border-radius: var(--radius) !important; color: var(--text) !important; font-family: var(--mono) !important; font-size: 0.79rem !important; }
.stTextInput input:focus { border-color: var(--cyan) !important; box-shadow: 0 0 0 2px rgba(0,104,181,.15) !important; }
div[data-baseweb="select"] > div { background: var(--s0) !important; border: 1px solid var(--border) !important; border-radius: var(--radius) !important; color: var(--text) !important; font-family: var(--mono) !important; font-size: 0.79rem !important; }
div[data-baseweb="select"] span { color: var(--text) !important; }

div[data-testid="stSidebar"] { background: #fff !important; border-right: 1px solid var(--border) !important; }
div[data-testid="stSidebar"] > div { background: #fff !important; }

.stTabs [data-baseweb="tab-list"] { background: var(--s0) !important; border-bottom: 1px solid var(--border) !important; gap: 0 !important; border-radius: var(--radius) var(--radius) 0 0 !important; box-shadow: var(--shadow-sm) !important; }
.stTabs [data-baseweb="tab"] { font-family: var(--mono) !important; font-size: 0.64rem !important; text-transform: uppercase !important; letter-spacing: 0.11em !important; color: var(--muted) !important; border-radius: 0 !important; padding: 0.62rem 1.15rem !important; transition: all .15s !important; }
.stTabs [data-baseweb="tab"]:hover { color: var(--cyan) !important; background: rgba(0,104,181,.04) !important; }
.stTabs [aria-selected="true"] { color: var(--cyan) !important; border-bottom: 2px solid var(--cyan) !important; background: rgba(0,104,181,.04) !important; font-weight: 600 !important; }

div[data-testid="stExpander"] { background: var(--s0) !important; border: 1px solid var(--border) !important; border-radius: var(--radius) !important; box-shadow: var(--shadow-sm) !important; }

.stRadio > div { gap: 0.5rem; }
hr { border-color: var(--border) !important; }
[data-testid="stForm"] { border: 1px solid var(--border) !important; border-radius: var(--radius) !important; padding: 1.4rem !important; background: var(--s0) !important; box-shadow: var(--shadow) !important; }

.stDownloadButton button { font-family: var(--mono) !important; font-size: 0.65rem !important; background: rgba(10,110,74,.07) !important; border: 1px solid rgba(10,110,74,.28) !important; color: #0a6e4a !important; border-radius: var(--radius) !important; }

ul[data-baseweb="menu"] { background: var(--s0) !important; border: 1px solid var(--border2) !important; border-radius: var(--radius) !important; box-shadow: var(--shadow-lg) !important; }
ul[data-baseweb="menu"] li { font-family: var(--mono) !important; font-size: 0.74rem !important; color: var(--text) !important; }
ul[data-baseweb="menu"] li:hover { background: rgba(0,104,181,.06) !important; }

.stJson { background: var(--s1) !important; border-radius: var(--radius) !important; }
table { border-collapse: collapse !important; }
th { background: var(--s1) !important; }
.stProgress > div > div { border-radius: 4px !important; background: var(--cyan) !important; }
</style>
""", unsafe_allow_html=True)

# ─── PAYER → SOURCE ROUTING MAPS ─────────────────────────────────────────────

# --- MODULAR CORE & API IMPORTS ---
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.routing_engine import (
    determine_primary_source, get_waterfall_sequence, ALL_PAYERS,
    FIELD_LABELS, SRC_BADGE, SRC_FC_CLASS,
    _PVERIFY_OWNED_FIELDS, _CH_OWNED_FIELDS, _OPTUM_OWNED_FIELDS,
    WATERFALL_ORDER,
)
from api.client import call_clearinghouse, call_pverify_waterfall, CLEARINGHOUSE_ENDPOINTS, _MOCK_BASE
from api.builders import REQUEST_BUILDERS, _build_ch_request, _build_optum_benefit_check_request, _build_optum_prior_auth_request, _build_optum_headers
from api.parsers import _EXPLICIT_NULL
from services.pverify import PVerifyService, _demo_pverify, _rnd_id

PRACTICE_TYPES = {
    "1 - Chiropractic": "1", "2 - Dental": "2", "3 - Dermatology": "3",
    "4 - Durable Medical Equipment": "4", "5 - Emergency Medicine": "5",
    "6 - General Practice": "6", "7 - Anesthesiology": "7",
    "8 - Ambulatory Surgery Center": "8", "9 - Cardiology": "9",
    "10 - General Surgery": "10", "11 - Office Visit": "11", "12 - Oncology": "12",
    "13 - Mental/Behavioral Health": "13", "14 - Physical Therapy": "14",
    "15 - Radiology": "15", "16 - Skilled Nursing Facility": "16",
    "17 - Specialty Pharmacy": "17", "18 - Substance Abuse": "18",
    "19 - Vision": "19", "20 - Home Health": "20", "21 - Hospice": "21",
    "58 - Primary Care": "58", "Medical (General)": "113", "Pharmacy (Specialty)": "88",
}

PLACE_OF_SERVICE_CODES = {
    "": "", "11 - Office": "11", "19 - Off-Campus Outpatient Hospital": "19",
    "21 - Inpatient Hospital": "21", "22 - Outpatient Hospital": "22",
    "23 - Emergency Room": "23", "24 - Ambulatory Surgical Center": "24",
    "31 - Skilled Nursing Facility": "31", "49 - Independent Clinic": "49",
    "65 - End Stage Renal Disease Treatment Facility": "65",
}

OPTUM_CLAIM_TYPES = {"P - Professional": "P", "I - Institutional": "I", "D - Dental": "D"}
OPTUM_ROLES       = {"SJ - Servicing/Rendering": "SJ", "RF - Billing/Requesting": "RF", "AT - Attending": "AT", "FA - Facility Service": "FA"}
OPTUM_DIAGNOSIS_TYPES = {"ABK - Principal Diagnosis ICD10": "ABK", "ABF - Secondary ICD10": "ABF", "ABJ - Secondary ICD10 (alt)": "ABJ"}

# ─── SENTINEL ─────────────────────────────────────────────────────────────────
_EXPLICIT_NULL = "__EXPLICIT_NULL__"


# ─── PVERIFY SERVICE ──────────────────────────────────────────────────────────
pv_svc = PVerifyService()

def badge_html(source: str) -> str:
    cls, icon = SRC_BADGE.get(source, ("sb-na", "·"))
    return f'<span class="sb {cls}">{icon} {source}</span>'


def _display_value(val: str) -> str:
    if val == _EXPLICIT_NULL:
        return "—"
    return val


def _is_populated(val: str) -> bool:
    return val not in ("—", "", None) or val == _EXPLICIT_NULL


def _get_na_tag(key: str, val: str, src: str) -> str:
    if val == _EXPLICIT_NULL:
        return f'<span class="na-tag na-tag-null">null from {src}</span>'
    elif val in ("—", "", None):
        if key in _OPTUM_OWNED_FIELDS and src not in ("Optum", "—"):
            return '<span class="na-tag na-tag-field">optum param unavailable</span>'
        elif key in _CH_OWNED_FIELDS and src == "pVerify":
            return '<span class="na-tag na-tag-field">not in pverify resp</span>'
        elif key in _CH_OWNED_FIELDS:
            return '<span class="na-tag na-tag-field">param unavailable in api resp</span>'
        elif key in _PVERIFY_OWNED_FIELDS:
            return '<span class="na-tag na-tag-field">not returned by payer</span>'
        else:
            return '<span class="na-tag na-tag-field">not in api resp</span>'
    return ""


def _vclass(val: str, key: str) -> str:
    if val in ("—", "", None) or val == _EXPLICIT_NULL:
        return "fv-na"
    vl = val.lower()
    if vl == "active":   return "fv-active"
    if vl == "inactive": return "fv-inactive"
    if vl in ("yes", "covered in full", "on formulary"): return "fv-yes"
    if vl in ("no", "non-covered", "off formulary"):     return "fv-no"
    if vl == "unknown":  return "fv-unknown"
    return ""


def fc(key: str, val: str, src: str) -> str:
    label    = FIELD_LABELS.get(key, (key.replace("_", " ").title(), ""))[0]
    disp_val = _display_value(val)
    is_explicit_null = (val == _EXPLICIT_NULL)
    pop      = _is_populated(val)
    is_miss  = not pop
    card_c   = SRC_FC_CLASS.get(src, "fc-pop") if (pop and not is_explicit_null) else ("fc-miss" if is_miss else SRC_FC_CLASS.get(src, "fc-pop"))
    vc       = _vclass(disp_val, key) if (pop and not is_explicit_null) else "fv-na"
    b        = badge_html(src)

    if is_miss or is_explicit_null:
        na_tag = _get_na_tag(key, val, src)
        return f"""<div class="fc {card_c}">
  <div class="fc-src">{b}</div>
  <span class="fn">{label}</span>
  <div class="na-wrap">
    <span class="na-val">—</span>
    {na_tag}
  </div>
</div>"""
    else:
        return f"""<div class="fc {card_c}">
  <div class="fc-src">{b}</div>
  <span class="fn">{label}</span>
  <span class="fv {vc}">{disp_val}</span>
</div>"""


def section(title: str, fields: list, cols: int = 2) -> str:
    total  = len(fields)
    filled = sum(1 for _, v, _ in fields if _is_populated(v))
    g_cls  = f"fgrid-{cols}" if cols in (3, 4) else "fgrid"
    cnt    = f'<span class="sec-count">{filled}/{total}</span>'
    html   = f'<div class="sec">{title}{cnt}</div><div class="{g_cls}">'
    for f_args in fields:
        html += fc(*f_args)
    html += "</div><br>"
    return html


# ─── DEMO MOCK PVERIFY ────────────────────────────────────────────────────────
_CH_FULL_RESPONSE = {
    "status": "Active",
    "pharmacyBenefits": {
        "pbmName": "CVS Caremark", "bin": "004336", "pcn": "ADV", "rxGroup": "RXGRP001",
        "formularyStatus": "Covered", "tierLevel": "Tier 2", "priorAuthRequired": "Yes",
        "stepTherapyRequired": "No", "quantityLimits": "No", "specialtyPharmacyRequired": "Yes",
        "specialtyPharmacyNames": "Accredo, CVS Specialty", "daysSupplyAllowed": "30",
        "refillLimits": "Up to 12/year", "annualBenefitMaximum": "Unlimited",
    },
    "pharmacyPADetails": {
        "paRequired": "Yes", "paEstimatedDecisionTime": "5–10 Business Days",
        "paPhone": "1-800-555-0101", "paFax": "1-800-555-0102",
        "paCriteria": "Letter of Medical Necessity or progress note required",
        "paInstructions": "Submit via Change Healthcare portal or call PA team at 1-800-555-0101",
    },
}

_AVAILITY_FULL_RESPONSE = {
    "status": "Active",
    "pharmacyBenefits": {
        "pbmName": "CVS Caremark", "bin": "004336", "pcn": "ADV", "rxGroup": "RXGRP002",
        "formularyStatus": "Covered", "tierLevel": "Tier 2", "priorAuthRequired": "Yes",
        "stepTherapyRequired": "No", "quantityLimits": "No", "specialtyPharmacyRequired": "Yes",
        "specialtyPharmacyNames": "Accredo, Walgreens Specialty", "daysSupplyAllowed": "30",
        "refillLimits": "Up to 12/year", "annualBenefitMaximum": "Unlimited",
    },
    "pharmacyPADetails": {
        "paRequired": "Yes", "paEstimatedDecisionTime": "3–5 Business Days",
        "paPhone": "1-866-814-5506", "paFax": "1-844-797-7601",
        "paCriteria": "Progress note or Letter of Medical Necessity (LMN). Why the drug is medically necessary.",
        "paInstructions": "Submit via Availity provider portal or fax to 1-844-797-7601",
    },
}

# ─── OPTUM MOCK RESPONSES (3 Sub-Calls) ──────────────────────────────────────
# These are the exact JSON objects your Postman mock should return for each endpoint.

_OPTUM_ELIGIBILITY_RESPONSE = {
    # Optum MarketPlace Eligibility API response
    # Field: subscriber.groupNumber → rx_group / group_number
    # Field: planInformation.planName → plan_name
    # Field: payer.name → payer_name
    # Field: payer.type → policy_type
    # Field: planStatus.statusCode → coverage_status (1=Active, 2=Inactive)
    # Field: planDateInformation.eligibilityBeginDate → effective_date
    # Field: planDateInformation.eligibilityEndDate → termination_date
    # Field: costShare.copayment → copay_in_net
    # Field: costShare.coinsurance → coinsurance_in_net
    # Field: costShare.coinsuranceRelatedInformation → coinsurance_in_net (alt)
    # Field: costShare.deductible.applies → optum_deductible_applies
    # Field: costShare.deductible.amount → ded_ind_in_net
    # Field: costShare.deductible.remaining → ded_ind_rem_in
    # Field: benefitInformation.outOfPocket / familyOutOfPocket → oop_fam_in_net
    # Field: benefitInformation.outOfPocketRemaining / individualOutOfPocketRemaining → oop_ind_rem_in
    "payer": {
        "payerId": "00001",
        "name": "United Healthcare",
        "type": "PPO",
        "contacts": [
            {
                "contactType": "Utilization Management",
                "name": "UHC Utilization Management",
                "phone": "1-888-866-6705",
                "fax": "1-866-889-8054",
            }
        ],
    },
    "subscriber": {
        "memberId":    "W27879876",
        "firstName":   "ALI",
        "lastName":    "DA",
        "dateOfBirth": "08/30/1956",
        "groupNumber": "GRP123456",
        "rxGroupNumber": "RXGRP001",
    },
    "planInformation": {
        "planName":    "UHC Choice Plus PPO",
        "planNumber":  "PL98765",
        "networkId":   "NET001",
        "rxGroupNumber": "RXGRP001",
    },
    "planStatus": {
        "statusCode":        "1",
        "statusDescription": "Active",
    },
    "planDateInformation": {
        "eligibilityBeginDate": "01/01/2025",
        "eligibilityEndDate":   None,
    },
    "costShare": {
        "copayment":   "30.00",
        "coinsurance": "20",
        "coinsuranceRelatedInformation": "20% after deductible (in-network)",
        "deductible": {
            "applies":   True,
            "amount":    1500.00,
            "remaining": 850.00,
        },
    },
    "benefitInformation": {
        "outOfPocket":                    10000.00,
        "familyOutOfPocket":              10000.00,
        "outOfPocketRemaining":           3200.00,
        "individualOutOfPocketRemaining": 3200.00,
    },
}

_OPTUM_BENEFIT_CHECK_RESPONSE = {
    # Optum MarketPlace Benefit Check API response
    # Field: coverageStatus → coverage_status_supp
    # Field: formularyStatus → formulary_status
    # Field: tierLevel → tier_level
    # Field: costShare.copayment → copay_in_net
    # Field: costShare.coinsurance / coinsuranceRelatedInformation → coinsurance_in_net
    # Field: costShare.deductible.applies → optum_deductible_applies
    # Field: costShare.deductible.amount → ded_ind_in_net
    # Field: costShare.deductible.remaining → ded_ind_rem_in
    # Field: benefitInformation.outOfPocket / familyOutOfPocket → oop_fam_in_net
    # Field: benefitInformation.outOfPocketRemaining / individualOutOfPocketRemaining → oop_ind_rem_in
    # Field: specialtyPharmacy.specialtyPharmacyRequired → specialty_pharm_req
    # Field: specialtyPharmacy.specialtyPharmacyName → specialty_pharm_names
    # Field: limitations.daysSupply → days_supply
    # Field: limitations.refillLimit → refill_limits
    # Field: limitations.benefitMaximum → annual_benefit_max
    # Field: limitations.quantityLimit + quantityQualifier → quantity_limits (GenAI/elig)
    # Field: priorAuthorizationRequired → pa_required_drug (GenAI)
    # Field: stepTherapyRequired → step_therapy (GenAI)
    # Field: networkStatus / inNetworkCoverage → service_covered_in
    "coverageStatus":       "Active",
    "formularyStatus":      "Covered",
    "tierLevel":            "Tier 2 - Preferred Brand",
    "networkStatus":        "In-Network",
    "inNetworkCoverage":    "Covered",
    "priorAuthorizationRequired": "Yes",
    "stepTherapyRequired":        "No",
    "costShare": {
        "copayment":   "30.00",
        "coinsurance": "20",
        "coinsuranceRelatedInformation": "20% after deductible",
        "deductible": {
            "applies":   True,
            "amount":    1500.00,
            "remaining": 850.00,
        },
    },
    "benefitInformation": {
        "outOfPocket":                    10000.00,
        "familyOutOfPocket":              10000.00,
        "outOfPocketRemaining":           3200.00,
        "individualOutOfPocketRemaining": 3200.00,
    },
    "specialtyPharmacy": {
        "specialtyPharmacyRequired": "Yes",
        "specialtyPharmacyName":     "Accredo, Diplomat Specialty Pharmacy",
    },
    "limitations": {
        "daysSupply":       "30",
        "refillLimit":      "Up to 12 per benefit year",
        "benefitMaximum":   "Unlimited",
        "quantityLimit":    "1",
        "quantityQualifier": "per 30 days",
        "QuantityQualifier": "per 30 days",
    },
}

_OPTUM_PRIOR_AUTH_RESPONSE = {
    # Optum MarketPlace Real Prior Auth API (278 Inquiry) response
    # Field: priorAuthorizationOnFile → is_prior_auth_flag
    # Field: authorizationNumber → optum_auth_number
    # Field: authorizationEffectiveDate → optum_auth_effective_date
    # Field: authorizationExpirationDate → optum_auth_expiration_date
    # Field: certificationCriteria → pa_criteria
    # Field: payer.contacts (UM Dept) → ums_name, ums_phone (sourced from Eligibility API payer.contacts)
    "priorAuthorizationOnFile":    "No",
    "priorAuthorizationRequired":  "Yes",
    "authorizationNumber":         None,
    "authorizationEffectiveDate":  None,
    "authorizationExpirationDate": None,
    "authorizationStatus":         "Pending",
    "caseStatus":                  "Not Submitted",
    "certificationCriteria":       (
        "Clinical documentation required: (1) Letter of Medical Necessity from treating physician, "
        "(2) Diagnosis documentation supporting medical necessity, "
        "(3) Treatment history showing failure of step therapy drugs if applicable, "
        "(4) Lab results or imaging as applicable."
    ),
    "authorizationInstructions":   (
        "Submit PA request via OptumRx provider portal at provider.optum.com "
        "or call 1-800-711-4555 (Specialty PA line). "
        "Fax clinical documentation to 1-800-527-0531."
    ),
    "paContactPhone": "1-800-711-4555",
    "paContactFax":   "1-800-527-0531",
    "estimatedDecisionTime": "3–5 Business Days (urgent: 24–72 hours)",
    "payer": {
        "payerId": "00001",
        "contacts": [
            {
                "contactType": "Utilization Management",
                "name":        "UHC Utilization Management",
                "phone":       "1-888-866-6705",
                "fax":         "1-866-889-8054",
            }
        ],
    },
}

# Combined Optum raw response (for display purposes — actual code uses sub-objects)
_OPTUM_FULL_COMBINED_RESPONSE = {
    "optumEligibility":  _OPTUM_ELIGIBILITY_RESPONSE,
    "optumBenefitCheck": _OPTUM_BENEFIT_CHECK_RESPONSE,
    "optumPriorAuth":    _OPTUM_PRIOR_AUTH_RESPONSE,
}


# ─── API SPEC CONTRACTS ────────────────────────────────────────────────────────
API_SPEC_CONTRACTS = {
    "Change Healthcare": {
        "endpoint": f"{_MOCK_BASE}/changehealthcare/eligibility", "method": "POST",
        "description": (
            "Primary source for CH-mapped payers.\n"
            "Returns ALL pharmacy fields fully populated.\n"
            "When CH runs as a secondary source, it still returns all fields —\n"
            "the waterfall skips any that are already populated."
        ),
        "fields_own": [
            "pbm_name","bin","pcn","rx_group","formulary_status","tier_level","pa_required_drug",
            "step_therapy","quantity_limits","specialty_pharm_req","specialty_pharm_names",
            "days_supply","refill_limits","annual_benefit_max","pa_required_flag",
            "pa_decision_time","pa_contact_phone","pa_contact_fax","pa_criteria","pa_instructions",
        ],
        "request": {
            "payerCode": "00001",
            "subscriber": {"firstName": "ALI", "lastName": "DA", "dateOfBirth": "08/30/1956", "memberId": "W27879876"},
            "provider": {"npi": "1234567890"},
            "serviceType": "Pharmacy", "doS_StartDate": "02/19/2026", "doS_EndDate": "02/19/2026", "requestSource": "RestAPI",
        },
        "response": _CH_FULL_RESPONSE,
    },
    "Availity": {
        "endpoint": f"{_MOCK_BASE}/availity/eligibility", "method": "POST",
        "description": "Primary source for Aetna/Cigna/Anthem/Humana/BCBS payers.\nReturns ALL pharmacy fields fully populated.",
        "fields_own": [
            "pbm_name","bin","pcn","rx_group","formulary_status","tier_level","pa_required_drug",
            "step_therapy","quantity_limits","specialty_pharm_req","specialty_pharm_names",
            "days_supply","refill_limits","annual_benefit_max","pa_required_flag",
            "pa_decision_time","pa_contact_phone","pa_contact_fax","pa_criteria","pa_instructions",
        ],
        "request": {
            "controlNumber": "AVI000000001", "tradingPartnerId": "00001",
            "provider": {"npi": "1234567890"},
            "subscriber": {"memberId": "W27879876", "firstName": "ALI", "lastName": "DA", "birthDate": "08/30/1956"},
            "serviceTypes": ["88"], "serviceBeginDate": "02/19/2026",
        },
        "response": _AVAILITY_FULL_RESPONSE,
    },
    "Optum": {
        "description": (
            "Optum MarketPlace API — 3 sub-calls fired sequentially.\n"
            "All share the same required headers; differentiated by X-Optum-Request-Type.\n\n"
            "SUB-CALL 1 · Eligibility API (/optum/eligibility)\n"
            "  payer.name → payer_name\n"
            "  payer.type → policy_type\n"
            "  planInformation.planName → plan_name\n"
            "  subscriber.groupNumber → group_number / rx_group\n"
            "  planStatus.statusCode → coverage_status (1=Active, 2=Inactive)\n"
            "  planDateInformation.eligibilityBeginDate → effective_date\n"
            "  planDateInformation.eligibilityEndDate → termination_date\n"
            "  costShare.copayment → copay_in_net\n"
            "  costShare.coinsurance → coinsurance_in_net\n"
            "  costShare.deductible.amount → ded_ind_in_net\n"
            "  costShare.deductible.remaining → ded_ind_rem_in\n"
            "  benefitInformation.outOfPocket → oop_ind_in_net / oop_fam_in_net\n"
            "  benefitInformation.outOfPocketRemaining → oop_ind_rem_in\n\n"
            "SUB-CALL 2 · Benefit Check API (/optum/benefitcheck)\n"
            "  coverageStatus → coverage_status_supp\n"
            "  formularyStatus → formulary_status\n"
            "  tierLevel → tier_level\n"
            "  priorAuthorizationRequired → pa_required_drug (GenAI)\n"
            "  stepTherapyRequired → step_therapy (GenAI)\n"
            "  limitations.quantityLimit + quantityQualifier → quantity_limits\n"
            "  specialtyPharmacy.specialtyPharmacyRequired → specialty_pharm_req\n"
            "  specialtyPharmacy.specialtyPharmacyName → specialty_pharm_names\n"
            "  limitations.daysSupply → days_supply\n"
            "  limitations.refillLimit → refill_limits\n"
            "  limitations.benefitMaximum → annual_benefit_max\n\n"
            "SUB-CALL 3 · Real Prior Auth API (/optum/priorauth) [278 Inquiry]\n"
            "  priorAuthorizationOnFile → is_prior_auth_flag\n"
            "  authorizationNumber → optum_auth_number\n"
            "  authorizationEffectiveDate → optum_auth_effective_date\n"
            "  authorizationExpirationDate → optum_auth_expiration_date\n"
            "  certificationCriteria → pa_criteria\n"
            "  payer.contacts (UM Dept) → ums_name, ums_phone"
        ),
        "fields_own": [
            "payer_name","policy_type","plan_name","group_number","rx_group",
            "coverage_status","effective_date","termination_date",
            "copay_in_net","coinsurance_in_net","ded_ind_in_net","ded_ind_rem_in",
            "oop_ind_in_net","oop_fam_in_net","oop_ind_rem_in",
            "coverage_status_supp","formulary_status","tier_level","pa_required_drug",
            "step_therapy","quantity_limits","specialty_pharm_req","specialty_pharm_names",
            "days_supply","refill_limits","annual_benefit_max","service_covered_in",
            "is_prior_auth_flag","optum_auth_number","optum_auth_effective_date",
            "optum_auth_expiration_date","pa_criteria","pa_instructions",
            "pa_contact_phone","pa_contact_fax","pa_decision_time","prior_auth_required",
            "ums_name","ums_phone",
        ],
        "fields_null": ["pbm_name","bin","pcn"],
        # Sub-call requests
        "request_eligibility": {
            "payer": {"payerId": "00001"},
            "subscriber": {
                "memberId": "W27879876", "firstName": "ALI", "lastName": "DA",
                "dateOfBirth": "08/30/1956", "groupNumber": "GRP123456",
            },
            "provider": {
                "npi": "1234567890", "taxId": "123456789",
                "firstName": "JANE", "lastName": "SMITH", "providerType": "Physician",
                "address": {"line1": "123 Main St", "line2": "", "city": "New York", "state": "NY", "zip": "10001"},
            },
            "serviceDate": {"beginDate": "02/19/2026", "endDate": "02/19/2026"},
            "placeOfServiceCode": "11",
            "claimType": "P",
            "serviceType": "88",
            "correlationId": "bc32ffeb-8606-6f23-9f26-ee76438bed9f",
        },
        "request_benefit_check": {
            "payer": {"payerId": "00001"},
            "subscriber": {
                "memberId": "W27879876", "firstName": "ALI", "lastName": "DA",
                "dateOfBirth": "08/30/1956", "groupNumber": "GRP123456",
            },
            "provider": {"npi": "1234567890", "taxId": "123456789"},
            "drug": {
                "procedureCode": "99213", "procedureCodeType": "CPT",
                "diagnosisCode": "Z00.00", "diagnosisCodeType": "ABK",
            },
            "serviceDate": {"beginDate": "02/19/2026", "endDate": "02/19/2026"},
            "placeOfServiceCode": "11",
            "claimType": "P",
            "providerRole": "SJ",
            "correlationId": "bc32ffeb-8606-6f23-9f26-ee76438bed9e",
        },
        "request_prior_auth": {
            "payer": {"payerId": "00001"},
            "subscriber": {
                "memberId": "W27879876", "firstName": "ALI", "lastName": "DA",
                "dateOfBirth": "08/30/1956", "groupNumber": "GRP123456",
            },
            "provider": {
                "npi": "1234567890", "taxId": "123456789",
                "firstName": "JANE", "lastName": "SMITH", "providerType": "Physician",
            },
            "drug": {
                "procedureCode": "99213", "procedureCodeType": "CPT",
                "diagnosisCode": "Z00.00", "diagnosisCodeType": "ABK",
            },
            "serviceDate": {"beginDate": "02/19/2026", "endDate": "02/19/2026"},
            "correlationId": "bc32ffeb-8606-6f23-9f26-ee76438bed9d",
        },
        "request_headers": {
            "Content-Type":                    "application/json",
            "Accept":                          "application/json",
            "X-Optum-TaxId":                   "123456789",
            "X-Optum-Request-Type":            "eligibility | benefitcheck | priorauth",
            "X-Optum-Environment":             "sandbox",
            "X-Optum-Consumer-Correlation-Id": "bc32ffeb-8606-6f23-9f26-ee76438bed9f",
        },
        "response_eligibility":   _OPTUM_ELIGIBILITY_RESPONSE,
        "response_benefit_check": _OPTUM_BENEFIT_CHECK_RESPONSE,
        "response_prior_auth":    _OPTUM_PRIOR_AUTH_RESPONSE,
    },
}

# ─── BUILD COMBINED PAYER LIST ─────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div class="sec" style="margin-top:0.5rem; border-top:none;">Eligibility Engine v4</div>
    <div style="font-family:var(--mono); font-size:0.62rem; line-height:2; color:#546070; padding:0.2rem 0 0.8rem;">
      <span style="color:#0a6e4a; font-weight:600;">◉ Medical</span> → pVerify direct only<br>
      <span style="color:#0068b5; font-weight:600;">◉ Pharmacy</span> → CH Waterfall + pVerify last<br>
      <span style="font-size:0.57rem; color:#8aa0bc;">Primary CH goes first, pVerify always 4th.<br>
      Each source only fills empty fields.</span>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="sec">Pharmacy Waterfall Logic</div>', unsafe_allow_html=True)
    routes = [
        ("CH payers",    "CH → Availity → Optum → pVerify",   "#0068b5"),
        ("Optum payers", "Optum → CH → Availity → pVerify",   "#6020c0"),
        ("Aetna/Cigna",  "Availity → CH → Optum → pVerify",   "#b06800"),
        ("All others",   "CH → Availity → Optum → pVerify",   "#546070"),
    ]
    rhtml = '<div style="display:flex; flex-direction:column; gap:0.45rem; padding:0.2rem 0;">'
    for lbl, seq, col in routes:
        rhtml += (f'<div style="background:#f6f8fc; border:1px solid #cdd8e8; '
                  f'border-left:3px solid {col}; border-radius:var(--radius); padding:0.42rem 0.6rem;">'
                  f'<div style="font-family:var(--mono); font-size:0.56rem; color:#546070; margin-bottom:0.18rem; text-transform:uppercase; letter-spacing:0.08em;">{lbl}</div>'
                  f'<div style="font-family:var(--mono); font-size:0.61rem; color:#364d68;">{seq}</div>'
                  f'</div>')
    rhtml += "</div>"
    st.markdown(rhtml, unsafe_allow_html=True)

    st.markdown('<div class="sec" style="margin-top:0.9rem;">Optum MarketPlace APIs</div>', unsafe_allow_html=True)
    optum_apis = [
        ("/optum/eligibility",   "Eligibility API", "#6020c0",
         "payer, planInformation, planStatus, planDateInformation, costShare, benefitInformation"),
        ("/optum/benefitcheck",  "Benefit Check API", "#6020c0",
         "coverageStatus, formularyStatus, limitations, specialtyPharmacy, GenAI fields"),
        ("/optum/priorauth",     "Prior Auth API (278)", "#6020c0",
         "priorAuthorizationOnFile, authorizationNumber, certificationCriteria"),
    ]
    ohtml = '<div style="display:flex; flex-direction:column; gap:0.45rem; padding:0.2rem 0 0.8rem;">'
    for path, label, col, desc in optum_apis:
        ohtml += (f'<div style="background:#f6f8fc; border:1px solid #cdd8e8; border-left:3px solid {col}; border-radius:var(--radius); padding:0.42rem 0.6rem;">'
                  f'<div style="font-family:var(--mono); font-size:0.6rem; color:#6020c0; font-weight:700;">{label}</div>'
                  f'<div style="font-family:var(--mono); font-size:0.55rem; color:#546070; margin-top:0.1rem;">{path}</div>'
                  f'<div style="font-family:var(--mono); font-size:0.52rem; color:#8aa0bc; margin-top:0.15rem;">{desc}</div>'
                  f'</div>')
    ohtml += "</div>"
    st.markdown(ohtml, unsafe_allow_html=True)

    st.markdown('<div class="sec" style="margin-top:0.5rem;">Source Legend</div>', unsafe_allow_html=True)
    legend_items = [
        ("sb-pv", "✓ pVerify (Real API)"),
        ("sb-ch", "⚡ Change Healthcare"),
        ("sb-op", "◈ Optum (3 sub-calls)"),
        ("sb-av", "◆ Availity"),
        ("sb-dr", "∫ Derived"),
        ("sb-na", "○ Not Available"),
    ]
    leg = '<div style="display:flex; flex-direction:column; gap:0.32rem; padding:0.2rem 0;">'
    for cls, lbl in legend_items:
        leg += f'<span class="sb {cls}" style="width:fit-content;">{lbl}</span>'
    leg += "</div>"
    st.markdown(leg, unsafe_allow_html=True)

    st.markdown('<div class="sec" style="margin-top:0.9rem;">NA Tag Legend</div>', unsafe_allow_html=True)
    na_leg = '''<div style="display:flex; flex-direction:column; gap:0.35rem; padding:0.15rem 0 0.8rem;">
      <div>
        <span class="na-tag na-tag-null" style="margin-bottom:0.15rem;">null from source</span>
        <div style="font-family:var(--mono); font-size:0.56rem; color:#546070; margin-top:0.1rem;">API confirmed null value</div>
      </div>
      <div>
        <span class="na-tag na-tag-field" style="margin-bottom:0.15rem;">param unavailable in api resp</span>
        <div style="font-family:var(--mono); font-size:0.56rem; color:#546070; margin-top:0.1rem;">Field not in API response schema</div>
      </div>
      <div>
        <span class="na-tag na-tag-field" style="margin-bottom:0.15rem;">not returned by payer</span>
        <div style="font-family:var(--mono); font-size:0.56rem; color:#546070; margin-top:0.1rem;">Payer did not send this field</div>
      </div>
    </div>'''
    st.markdown(na_leg, unsafe_allow_html=True)

    cfg = pv_svc.is_configured()
    st.markdown(f"""
    <div>
      <div class="sec">pVerify Status</div>
      <div class="al {'al-ok' if cfg else 'al-warn'}" style="margin:0; font-size:0.63rem;">
        {'✓ Credentials loaded from .env' if cfg else '⚠ Not configured → Demo mode active'}
      </div>
    </div>""", unsafe_allow_html=True)


# ─── HEADER ───────────────────────────────────────────────────────────────────
st.markdown("""
<div class="app-header">
  <div class="app-title">⚡ Eligibility Engine <span class="app-ver">v4</span></div>
  <div class="app-subtitle">Multi-Source Waterfall · Optum MarketPlace 3-API · Field-Level Provenance · pVerify 4th Priority</div>
</div>
""", unsafe_allow_html=True)


# ─── INPUT FORM ───────────────────────────────────────────────────────────────
with st.form("elig_form", clear_on_submit=False):

    st.markdown('<div class="sec">Practice Type & Benefit</div>', unsafe_allow_html=True)
    c_pt1, c_pt2 = st.columns([2, 2])
    with c_pt1:
        benefit_mode = st.radio("Benefit Type", ["Medical", "Pharmacy"], horizontal=True)
    with c_pt2:
        practice_sel = st.selectbox(
            "Practice Type Code",
            options=list(PRACTICE_TYPES.keys()),
            index=list(PRACTICE_TYPES.keys()).index("Medical (General)"),
        )

    st.markdown('<div class="sec" style="margin-top:0.8rem;">Patient Type</div>', unsafe_allow_html=True)
    ca, cb = st.columns([2, 4])
    with ca:
        is_subscriber = st.radio("Patient Is", ["Subscriber", "Dependent"], horizontal=True)
    with cb:
        member_id_inp = st.text_input("Member ID *")

    st.markdown('<div class="sec" style="margin-top:0.8rem;">Subscriber (Policyholder / ID Holder)</div>', unsafe_allow_html=True)
    cs1, cs2, cs3, cs4 = st.columns([2, 1.5, 2, 1.5])
    with cs1: sub_first  = st.text_input("Subscriber First Name *")
    with cs2: sub_middle = st.text_input("Subscriber Middle")
    with cs3: sub_last   = st.text_input("Subscriber Last Name *")
    with cs4: sub_dob    = st.text_input("Subscriber DOB (MM/DD/YYYY)")

    st.markdown('<div class="sec" style="margin-top:0.8rem;">Dependent / Patient</div>', unsafe_allow_html=True)
    st.markdown(
        '<div style="font-family:var(--mono); font-size:0.61rem; color:#8aa0bc; margin-bottom:0.5rem;">'
        'Required when Patient Is = Dependent.</div>',
        unsafe_allow_html=True,
    )
    cd1, cd2, cd3, cd4 = st.columns([2, 1.5, 2, 1.5])
    with cd1: dep_first  = st.text_input("Dependent First Name")
    with cd2: dep_middle = st.text_input("Dependent Middle")
    with cd3: dep_last   = st.text_input("Dependent Last Name")
    with cd4: dep_dob    = st.text_input("Dependent DOB (MM/DD/YYYY)")

    st.markdown('<div class="sec" style="margin-top:0.8rem;">Payer</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div style="font-family:var(--mono); font-size:0.61rem; color:#8aa0bc; margin-bottom:0.5rem;">'
        f'Combined list: pVerify + Change Healthcare + Optum + Availity payers ({len(ALL_PAYERS):,} unique). Type to search.</div>',
        unsafe_allow_html=True,
    )

    c8, c9 = st.columns([3, 1])
    with c8:
        payer_sel = st.selectbox("Payer Name *", options=ALL_PAYERS)
    with c9:
        payer_code_inp = st.text_input("Payer Code *")

    st.markdown('<div class="sec" style="margin-top:0.8rem;">Group</div>', unsafe_allow_html=True)
    group_number_inp = st.text_input("Group Number", help="Maps to subscriber.groupNumber in Optum Eligibility API")

    st.markdown('<div class="sec" style="margin-top:0.8rem;">Provider</div>', unsafe_allow_html=True)
    cp1, cp2, cp3 = st.columns([2, 2, 1])
    with cp1: prov_first = st.text_input("Provider First Name", help="Optum: provider.firstName")
    with cp2: prov_last  = st.text_input("Provider Last Name / Org Name *", help="Optum: provider.lastName")
    with cp3: prov_npi   = st.text_input("NPI *", help="Optum: provider.npi")

    cp4, cp5 = st.columns([2, 2])
    with cp4:
        prov_tax_id = st.text_input("Provider Tax ID *", help="Optum: provider.taxId body AND X-Optum-TaxId header")
    with cp5:
        prov_type_sel = st.selectbox("Provider Type", ["Physician", "Facility"], help="Optum: provider.providerType")

    st.markdown('<div class="sec" style="margin-top:0.8rem;">Provider Address (Required for Optum)</div>', unsafe_allow_html=True)
    ca1, ca2 = st.columns([3, 1])
    with ca1: prov_addr1 = st.text_input("Address Line 1 *", help="Optum: provider.address.line1")
    with ca2: prov_addr2 = st.text_input("Address Line 2",   help="Optum: provider.address.line2")
    ca3, ca4, ca5, ca6 = st.columns([2, 1, 1, 1])
    with ca3: prov_city  = st.text_input("City *",   help="Optum: provider.address.city")
    with ca4: prov_state = st.text_input("State *",  help="Optum: provider.address.state")
    with ca5: prov_zip   = st.text_input("Zip *",    help="Optum: provider.address.zip")
    with ca6: prov_zip4  = st.text_input("Zip+4")

    st.markdown('<div class="sec" style="margin-top:0.8rem;">Optum Drug / Claim Details</div>', unsafe_allow_html=True)
    st.markdown(
        '<div style="font-family:var(--mono); font-size:0.61rem; color:#8aa0bc; margin-bottom:0.5rem;">'
        'Used in Benefit Check API (drug.procedureCode, drug.diagnosisCode) and Prior Auth API.</div>',
        unsafe_allow_html=True,
    )
    ccd1, ccd2, ccd3 = st.columns([1, 1, 1])
    with ccd1:
        claim_type_sel = st.selectbox("Claim Type", list(OPTUM_CLAIM_TYPES.keys()), help="Optum: claimType")
        role_sel       = st.selectbox("Provider Role", list(OPTUM_ROLES.keys()),     help="Optum: providerRole")
    with ccd2:
        diagnosis_code_inp = st.text_input("Diagnosis Code", help="Optum: drug.diagnosisCode")
        diag_type_sel      = st.selectbox("Diagnosis Type",  list(OPTUM_DIAGNOSIS_TYPES.keys()), help="Optum: drug.diagnosisCodeType")
    with ccd3:
        procedure_code_inp = st.text_input("Procedure Code", help="Optum: drug.procedureCode")
        code_type_inp      = st.selectbox("Code Type", ["CPT", "HCPCS"],             help="Optum: drug.procedureCodeType")

    pos_sel = st.selectbox("Place of Service Code", list(PLACE_OF_SERVICE_CODES.keys()), help="Optum: placeOfServiceCode")

    st.markdown('<div class="sec" style="margin-top:0.8rem;">Service Dates</div>', unsafe_allow_html=True)
    c14, c15 = st.columns([1, 1])
    with c14: dos_start = st.text_input("DOS Start (MM/DD/YYYY) *", value=date.today().strftime("%m/%d/%Y"))
    with c15: dos_end   = st.text_input("DOS End (MM/DD/YYYY) *",   value=date.today().strftime("%m/%d/%Y"))

    st.markdown("<br>", unsafe_allow_html=True)
    _, cb2, _ = st.columns([1, 2, 1])
    with cb2:
        submitted = st.form_submit_button("⚡  CHECK ELIGIBILITY", use_container_width=True)

is_sub_patient = is_subscriber == "Subscriber"

# ─── PROCESSING ───────────────────────────────────────────────────────────────
if submitted:
    errors = []
    if not sub_first:            errors.append("Subscriber First Name is required")
    if not sub_last:             errors.append("Subscriber Last Name is required")
    if not member_id_inp:        errors.append("Member ID is required")
    if not prov_npi:             errors.append("Provider NPI is required")
    if not dos_start:            errors.append("DOS Start is required")
    if not payer_code_inp.strip(): errors.append("Payer Code is required")
    if not is_sub_patient:
        if not dep_first: errors.append("Dependent First Name is required")
        if not dep_last:  errors.append("Dependent Last Name is required")
        if not dep_dob:   errors.append("Dependent DOB is required")

    if errors:
        for e in errors:
            st.markdown(f'<div class="al al-err">✗ {e}</div>', unsafe_allow_html=True)
        st.stop()

    practice_code = PRACTICE_TYPES.get(practice_sel, "11")
    is_sub_patient = is_subscriber == "Subscriber"

    optum_claim_type = OPTUM_CLAIM_TYPES.get(claim_type_sel, "P")
    optum_role       = OPTUM_ROLES.get(role_sel, "SJ")
    optum_diag_type  = OPTUM_DIAGNOSIS_TYPES.get(diag_type_sel, "ABK")
    optum_pos_code   = PLACE_OF_SERVICE_CODES.get(pos_sel, "11") or "11"

    pv_payload: dict = {
        "payerCode":     payer_code_inp.strip(),
        "provider": {
            "firstName": prov_first.strip(), "middleName": "",
            "lastName":  prov_last.strip(),  "npi": prov_npi.strip(),
        },
        "subscriber": {
            "firstName":  sub_first.strip(),  "middleName": sub_middle.strip(),
            "lastName":   sub_last.strip(),
            "dob":        sub_dob.strip() if sub_dob.strip() and sub_dob.strip() != "/" else "",
            "memberID":   member_id_inp.strip(),
        },
        "isSubscriberPatient": is_sub_patient,
        "doS_StartDate":   dos_start.strip(),
        "doS_EndDate":     dos_end.strip() if dos_end.strip() else dos_start.strip(),
        "requestSource":   "RestAPI",
        "PracticeTypeCode": practice_code,
        "PlaceOfService":  None, "referenceId": "", "Location": "",
        "IncludeTextResponse": False,
        # Group / provider extras
        "groupNumber":          group_number_inp.strip(),
        "providerTaxId":        prov_tax_id.strip(),
        "optum_provider_type":  prov_type_sel,
        "providerAddressLine1": prov_addr1.strip(),
        "providerAddressLine2": prov_addr2.strip(),
        "providerCity":         prov_city.strip(),
        "providerState":        prov_state.strip(),
        "providerZip":          prov_zip.strip(),
        "providerZip4":         prov_zip4.strip(),
        # Optum claim details
        "optum_claim_type": optum_claim_type,
        "optum_role":       optum_role,
        "optum_diag_type":  optum_diag_type,
        "diagnosisCode":    diagnosis_code_inp.strip(),
        "procedureCode":    procedure_code_inp.strip(),
        "codeType":         code_type_inp,
        "optum_pos_code":   optum_pos_code,
    }

    if not is_sub_patient:
        pv_payload["dependent"] = {
            "firstName": dep_first.strip(), "middleName": dep_middle.strip(),
            "lastName":  dep_last.strip(),  "dob": dep_dob.strip(),
        }

    form_ctx = {
        "payer_name": payer_sel, "payer_code": payer_code_inp,
        "sub_first": sub_first, "sub_last": sub_last,
        "member_id": member_id_inp, "practice_type_label": practice_sel,
    }

    # ── Routing decision ──────────────────────────────────────────────────────
    if benefit_mode == "Medical":
        primary_src   = "pVerify"
        waterfall_seq = []
    else:
        primary_src   = determine_primary_source(payer_sel, payer_code_inp)
        waterfall_seq = get_waterfall_sequence(primary_src)

    st.markdown("<br>", unsafe_allow_html=True)

    if benefit_mode == "Medical":
        st.markdown(
            '<div class="al al-info">◉ Medical mode → pVerify only (demographics, plan, deductibles, OOP, cost share)</div>',
            unsafe_allow_html=True,
        )
    else:
        _scm = {"Change Healthcare": "ch", "Availity": "av", "Optum": "op", "pVerify": "pv"}
        _seq_badges = " → ".join(
            f'<span class="sb sb-{_scm.get(s, "na")}" style="font-size:0.59rem;">{s}</span>'
            for s in waterfall_seq
        )
        _primary_label = f"{primary_src} (payer-matched)" if primary_src in ["Change Healthcare","Availity","Optum"] else "default order"
        st.markdown(
            f'<div class="al al-info">'
            f'◉ Pharmacy mode — <strong>ALL 4 sources called</strong> · Primary: <strong>{_primary_label}</strong>'
            f'<br>Waterfall: {_seq_badges}'
            f'<br><span style="color:#364d68; font-size:0.61rem;">'
            f'Optum fires 3 sub-calls: Eligibility API + Benefit Check API + Prior Auth API (278 Inquiry) · '
            f'pVerify (4th) supplements any remaining empty fields · '
            f'Each source only fills fields still empty · '
            f'Explicit null = field confirmed, stops waterfall for that field</span></div>',
            unsafe_allow_html=True,
        )

    # ── Step 1: pVerify base call ─────────────────────────────────────────────
    pv_raw    = None
    pv_fields = None
    pv_extras = None
    pv_err    = None

    prog = st.progress(0, text="Querying pVerify (base eligibility)…")
    t0   = time.time()

    if pv_svc.is_configured():
        try:
            for i in range(40):
                prog.progress(i, text="Authenticating with pVerify…")
                time.sleep(0.01)
            pv_raw = pv_svc.check_eligibility(pv_payload)
            for i in range(40, 80):
                prog.progress(i, text="Parsing pVerify response…")
                time.sleep(0.005)
            api_msg  = pv_raw.get("APIResponseMessage", "")
            api_code = str(pv_raw.get("APIResponseCode", ""))
            has_data = bool(
                pv_raw.get("PlanCoverageSummary") or
                pv_raw.get("DemographicInfo") or
                pv_raw.get("HBPC_Deductible_OOP_Summary")
            )
            is_hard_error = (api_code not in ("0", "") and not has_data)
            if api_msg == "Processed" or has_data:
                pv_fields, pv_extras = pv_svc.parse_response(pv_raw, practice_sel)
                if api_msg != "Processed":
                    soft_msg   = pv_raw.get("EDIErrorMessage") or api_msg
                    follow_up  = pv_raw.get("FollowUpAction") or ""
                    resolution = pv_raw.get("PossibleResolution") or ""
                    warn_txt   = soft_msg
                    if follow_up:  warn_txt += f" · Follow-up: {follow_up}"
                    if resolution: warn_txt += f" · Resolution: {resolution}"
                    st.markdown(f'<div class="al al-warn">⚠ pVerify soft error (data returned): {warn_txt}</div>', unsafe_allow_html=True)
            elif is_hard_error:
                pv_err     = api_msg
                err_detail = pv_raw.get("EDIErrorMessage") or pv_raw.get("ErrorDescription") or ""
                follow_up  = pv_raw.get("FollowUpAction") or ""
                resolution = pv_raw.get("PossibleResolution") or ""
                if err_detail:  pv_err += f" — {err_detail}"
                if follow_up:   pv_err += f" · {follow_up}"
                if resolution:  pv_err += f" · {resolution}"
            else:
                pv_err = api_msg or "No data returned"
        except Exception as ex:
            pv_err = str(ex)
    else:
        for i in range(80):
            prog.progress(i, text="Running demo mode (pVerify base)…")
            time.sleep(0.006)
        pv_raw = _demo_pverify(form_ctx)
        pv_fields, pv_extras = pv_svc.parse_response(pv_raw, practice_sel)

    pv_elapsed = int((time.time() - t0) * 1000)
    prog.progress(100, text="pVerify base done")
    time.sleep(0.08)
    prog.empty()

    if pv_err:
        st.markdown(
            f'<div class="al al-err">✗ pVerify error: {pv_err}</div>'
            f'<div style="font-family:var(--mono); font-size:0.64rem; color:#546070;'
            f' margin:0.3rem 0 0.8rem; padding:0.5rem 0.8rem; background:#f6f8fc;'
            f' border:1px solid var(--border); border-radius:var(--radius);">'
            f'<strong>Tip:</strong> Verify Payer Code matches pVerify payer list. '
            f'For dependents, use the subscriber\'s Member ID + dependent name/DOB. '
            f'Ensure DOB is MM/DD/YYYY format.</div>',
            unsafe_allow_html=True,
        )
        st.stop()

    if pv_fields is None:
        st.markdown('<div class="al al-err">✗ pVerify returned no parseable data.</div>', unsafe_allow_html=True)
        st.stop()

    # ── Build provenance dict ─────────────────────────────────────────────────
    _PHARMACY_ONLY_KEYS = [
        "pbm_name","bin","pcn","rx_group","formulary_status","tier_level","pa_required_drug",
        "step_therapy","quantity_limits","specialty_pharm_req","specialty_pharm_names",
        "days_supply","refill_limits","annual_benefit_max","pa_required_flag","pa_decision_time",
        "pa_contact_phone","pa_contact_fax","pa_criteria","pa_instructions","coverage_status_supp",
        # Optum-specific
        "optum_auth_number","optum_auth_effective_date","optum_auth_expiration_date",
        "optum_deductible_applies",
    ]
    prov: dict = {}
    for k, v in (pv_fields or {}).items():
        prov[k] = (v, "pVerify")
    if benefit_mode == "Pharmacy":
        for k in _PHARMACY_ONLY_KEYS:
            if k not in prov:
                prov[k] = ("—", "—")

    pv_note   = "" if pv_svc.is_configured() else " (demo)"
    proc_flag = (pv_raw or {}).get("ProcessedWithError", False)
    exc_notes = (pv_raw or {}).get("ExceptionNotes") or ""
    _req_id   = (pv_extras or {}).get("request_id", "—")
    _care_key = (pv_extras or {}).get("care_summary_key", "—")
    _proc_badge = ('  ·  <span style="color:#b06800;">ProcessedWithError=true</span>' if proc_flag else "")

    st.markdown(
        f'<div class="al al-ok">✓ pVerify BASE{pv_note} → {pv_elapsed}ms · '
        f'Request ID: {_req_id} · Practice key: {_care_key}{_proc_badge}</div>',
        unsafe_allow_html=True,
    )
    if exc_notes.strip():
        st.markdown(
            f'<div class="al al-warn" style="font-size:0.64rem; white-space:pre-wrap;">'
            f'📋 Exception Notes: {exc_notes.strip()}</div>',
            unsafe_allow_html=True,
        )

    # ── Step 2: Pharmacy clearinghouse waterfall ──────────────────────────────
    waterfall_log   = []
    all_ch_requests = {}
    all_ch_headers  = {}
    all_ch_raws     = {}

    if benefit_mode == "Pharmacy" and waterfall_seq:
        wf_prog     = st.progress(0, text="Starting clearinghouse waterfall…")
        total_steps = len(waterfall_seq)

        for idx, src in enumerate(waterfall_seq):
            pct_start = int(idx / total_steps * 100)
            pct_end   = int((idx + 1) / total_steps * 100)
            wf_prog.progress(pct_start, text=f"Calling {src}{'  [3 sub-calls: Eligibility + Benefit Check + Prior Auth]' if src == 'Optum' else ''}…")

            if src == "pVerify":
                raw, parsed_fields, req_sent, hdrs_sent, elapsed_ms, err = call_pverify_waterfall(pv_payload, form_ctx)
                all_ch_raws["pVerify (waterfall)"] = raw
                debug_log = ""
            else:
                raw, parsed_fields, req_sent, hdrs_sent, elapsed_ms, err, debug_log = call_clearinghouse(src, pv_payload)
                all_ch_requests[src] = req_sent
                all_ch_headers[src]  = hdrs_sent
                all_ch_raws[src]     = raw

            if err:
                waterfall_log.append({"src": src, "filled": 0, "skipped": 0, "elapsed": elapsed_ms, "error": err, "debug_log": debug_log})
                st.markdown(f'<div class="al al-warn">⚠ {src}: {err} — skipping, continuing waterfall</div>', unsafe_allow_html=True)
            else:
                filled_count  = 0
                skipped_count = 0
                for field_key, new_val in parsed_fields.items():
                    existing_val, _ = prov.get(field_key, ("—", "—"))
                    if existing_val in ("—", "", None):
                        if new_val is not None and new_val != "":
                            prov[field_key] = (str(new_val), src)
                            filled_count += 1
                    else:
                        skipped_count += 1
                waterfall_log.append({"src": src, "filled": filled_count, "skipped": skipped_count, "elapsed": elapsed_ms, "error": None, "debug_log": debug_log})
                sub_call_note = " (Eligibility + Benefit Check + Prior Auth APIs)" if src == "Optum" else ""
                src_label = f"{src} (4th/last)" if src == "pVerify" else src
                st.markdown(
                    f'<div class="al al-ok">✓ {src_label}{sub_call_note} → {elapsed_ms}ms · '
                    f'<strong>{filled_count}</strong> new fields filled · '
                    f'{skipped_count} already populated (preserved)</div>',
                    unsafe_allow_html=True,
                )

            wf_prog.progress(pct_end)

        wf_prog.progress(100, text="Waterfall complete")
        time.sleep(0.08)
        wf_prog.empty()

    benefit_msgs = (pv_extras or {}).get("benefit_messages", [])
    if benefit_msgs:
        for m in benefit_msgs[:3]:
            st.markdown(f'<div class="msg-box">ℹ {m}</div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── STATS ─────────────────────────────────────────────────────────────────
    total_f  = len(prov)
    filled_f = sum(1 for v, _ in prov.values() if _is_populated(v))
    miss_f   = total_f - filled_f
    pct_f    = int(filled_f / total_f * 100) if total_f else 0

    src_counts: dict = {}
    for v, s in prov.values():
        if _is_populated(v):
            src_counts[s] = src_counts.get(s, 0) + 1

    n_extra   = len(src_counts)
    stat_cols = st.columns(4 + n_extra)

    for i, (lbl, num, color) in enumerate([
        ("Total Fields",  total_f,      "#0068b5"),
        ("Populated",     filled_f,     "#0a6e4a"),
        ("Not Available", miss_f,       "#8aa0bc"),
        ("Fill Rate",     f"{pct_f}%",  "#b06800"),
    ]):
        with stat_cols[i]:
            st.markdown(
                f'<div class="stat"><div class="stat-n" style="color:{color};">{num}</div>'
                f'<div class="stat-l">{lbl}</div></div>',
                unsafe_allow_html=True,
            )

    src_colors   = {"pVerify":"#0a6e4a","Change Healthcare":"#0068b5","Optum":"#6020c0","Availity":"#b06800","Derived":"#1e4fc2"}
    src_cls_map2 = {"pVerify":"sb-pv","Change Healthcare":"sb-ch","Optum":"sb-op","Availity":"sb-av","Derived":"sb-dr"}
    for i, (src, cnt) in enumerate(src_counts.items()):
        cls   = src_cls_map2.get(src, "sb-na")
        color = src_colors.get(src, "#546070")
        with stat_cols[4 + i]:
            st.markdown(
                f'<div class="stat">'
                f'<div style="margin-bottom:0.22rem;"><span class="sb {cls}" style="font-size:0.53rem;">{src}</span></div>'
                f'<div class="stat-n" style="color:{color}; font-size:1.2rem;">{cnt}</div>'
                f'<div class="stat-l">fields</div></div>',
                unsafe_allow_html=True,
            )

    if filled_f > 0:
        bar_html   = '<div class="prov-bar">'
        bar_colors = {"pVerify":"#0a6e4a","Change Healthcare":"#0068b5","Optum":"#6020c0","Availity":"#b06800"}
        for src, cnt in src_counts.items():
            flex = int(cnt / filled_f * 100)
            col  = bar_colors.get(src, "#8aa0bc")
            bar_html += f'<div class="prov-seg" style="flex:{flex}; background:{col};" title="{src}: {cnt} fields"></div>'
        bar_html += "</div>"
        st.markdown(bar_html, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    def g(key: str) -> tuple:
        return prov.get(key, ("—", "—"))

    # ── TABS ──────────────────────────────────────────────────────────────────
    if benefit_mode == "Medical":
        tab_med, tab_wf, tab_map, tab_req, tab_raw, tab_specs = st.tabs([
            "🏥 Medical Benefits", "🔀 Routing", "📊 Field Map",
            "📤 Requests", "🔧 Raw Responses", "📋 API Specs",
        ])
    else:
        tab_rx, tab_med, tab_wf, tab_map, tab_req, tab_raw, tab_specs = st.tabs([
            "💊 Pharmacy Benefits", "🏥 Medical / Eligibility", "🔀 Waterfall Log",
            "📊 Field Map", "📤 Requests", "🔧 Raw Responses", "📋 API Specs",
        ])

    # ── MEDICAL TAB ───────────────────────────────────────────────────────────
    with tab_med:
        st.markdown(section("Patient / Demographics", [
            ("patient_full_name",    *g("patient_full_name")),
            ("patient_gender",       *g("patient_gender")),
            ("patient_city_state",   *g("patient_city_state")),
            ("patient_relationship", *g("patient_relationship")),
            ("verification_type",    *g("verification_type")),
            ("result_practice_type", *g("result_practice_type")),
        ]), unsafe_allow_html=True)

        st.markdown(section("Member Identifiers", [
            ("member_id",       *g("member_id")),
            ("group_number",    *g("group_number")),
            ("group_name",      *g("group_name")),
            ("plan_network_id", *g("plan_network_id")),
            ("plan_number",     *g("plan_number")),
            ("subscriber_rel",  *g("subscriber_rel")),
            ("self_funded",     *g("self_funded")),
        ]), unsafe_allow_html=True)

        st.markdown(section("Plan & Coverage", [
            ("payer_name",      *g("payer_name")),
            ("payer_code",      *g("payer_code")),
            ("plan_name",       *g("plan_name")),
            ("policy_type",     *g("policy_type")),
            ("is_hmo",          *g("is_hmo")),
            ("coverage_status", *g("coverage_status")),
            ("effective_date",  *g("effective_date")),
            ("termination_date",*g("termination_date")),
            ("location",        *g("location")),
        ]), unsafe_allow_html=True)

        st.markdown(section("Provider & Network", [
            ("in_network_status", *g("in_network_status")),
            ("npi_in_network",    *g("npi_in_network")),
            ("pcp_required",      *g("pcp_required")),
            ("pcp_name",          *g("pcp_name")),
            ("pcp_phone",         *g("pcp_phone")),
            ("pcp_start_date",    *g("pcp_start_date")),
            ("pcp_end_date",      *g("pcp_end_date")),
        ]), unsafe_allow_html=True)

        st.markdown(section("Medical Benefits", [
            ("service_covered_in",  *g("service_covered_in")),
            ("service_covered_out", *g("service_covered_out")),
            ("place_of_service",    *g("place_of_service")),
            ("ums_name",            *g("ums_name")),
            ("ums_phone",           *g("ums_phone")),
            ("in_net_auth_info",    *g("in_net_auth_info")),
            ("out_net_auth_info",   *g("out_net_auth_info")),
        ]), unsafe_allow_html=True)

        st.markdown(section("Authorization", [
            ("prior_auth_required", *g("prior_auth_required")),
            ("is_prior_auth_flag",  *g("is_prior_auth_flag")),
            ("exception_notes",     *g("exception_notes")),
        ]), unsafe_allow_html=True)

        st.markdown(section("Cost Share", [
            ("copay_in_net",       *g("copay_in_net")),
            ("copay_out_net",      *g("copay_out_net")),
            ("coinsurance_in_net", *g("coinsurance_in_net")),
        ], cols=3), unsafe_allow_html=True)

        st.markdown(section("Deductible", [
            ("ded_ind_in_net",  *g("ded_ind_in_net")),
            ("ded_ind_rem_in",  *g("ded_ind_rem_in")),
            ("ded_ind_out_net", *g("ded_ind_out_net")),
            ("ded_ind_rem_out", *g("ded_ind_rem_out")),
            ("ded_fam_in_net",  *g("ded_fam_in_net")),
            ("ded_fam_rem_in",  *g("ded_fam_rem_in")),
            ("ded_fam_out_net", *g("ded_fam_out_net")),
            ("ded_fam_rem_out", *g("ded_fam_rem_out")),
        ], cols=4), unsafe_allow_html=True)

        st.markdown(section("Out-of-Pocket", [
            ("oop_ind_in_net",  *g("oop_ind_in_net")),
            ("oop_ind_rem_in",  *g("oop_ind_rem_in")),
            ("oop_ind_out_net", *g("oop_ind_out_net")),
            ("oop_ind_rem_out", *g("oop_ind_rem_out")),
            ("oop_fam_in_net",  *g("oop_fam_in_net")),
            ("oop_fam_rem_in",  *g("oop_fam_rem_in")),
            ("oop_fam_out_net", *g("oop_fam_out_net")),
            ("oop_fam_rem_out", *g("oop_fam_rem_out")),
        ], cols=4), unsafe_allow_html=True)

    # ── PHARMACY TAB ──────────────────────────────────────────────────────────
    if benefit_mode == "Pharmacy":
        with tab_rx:
            seen  = set(s for _, s in prov.values() if _is_populated(_))
            leg2  = '<div style="display:flex; flex-wrap:wrap; gap:0.4rem; margin-bottom:1.2rem;">'
            for src in ["pVerify", "Change Healthcare", "Availity", "Optum", "Derived"]:
                if src in seen:
                    leg2 += badge_html(src) + " "
            leg2 += "</div>"
            st.markdown(leg2, unsafe_allow_html=True)

            st.markdown(section("Patient & Member Information", [
                ("patient_full_name", *g("patient_full_name")), ("patient_gender", *g("patient_gender")),
                ("patient_city_state", *g("patient_city_state")), ("patient_relationship", *g("patient_relationship")),
                ("verification_type", *g("verification_type")), ("result_practice_type", *g("result_practice_type")),
                ("member_id", *g("member_id")), ("group_number", *g("group_number")),
                ("group_name", *g("group_name")), ("plan_network_id", *g("plan_network_id")),
                ("plan_number", *g("plan_number")), ("subscriber_rel", *g("subscriber_rel")),
                ("self_funded", *g("self_funded")),
            ], cols=4), unsafe_allow_html=True)

            st.markdown(section("Plan & Coverage Information", [
                ("payer_name", *g("payer_name")), ("payer_code", *g("payer_code")),
                ("plan_name", *g("plan_name")), ("policy_type", *g("policy_type")),
                ("coverage_status", *g("coverage_status")), ("effective_date", *g("effective_date")),
                ("termination_date", *g("termination_date")), ("is_hmo", *g("is_hmo")),
                ("location", *g("location")), ("place_of_service", *g("place_of_service")),
                ("coverage_status_supp", *g("coverage_status_supp")),
            ], cols=4), unsafe_allow_html=True)

            st.markdown(section("Service & Auth Info", [
                ("service_covered_in", *g("service_covered_in")), ("service_covered_out", *g("service_covered_out")),
                ("ums_name", *g("ums_name")), ("ums_phone", *g("ums_phone")),
                ("in_net_auth_info", *g("in_net_auth_info")), ("out_net_auth_info", *g("out_net_auth_info")),
                ("exception_notes", *g("exception_notes")), ("is_prior_auth_flag", *g("is_prior_auth_flag")),
            ]), unsafe_allow_html=True)

            st.markdown(section("Pharmacy Plan (BIN / PCN / PBM)", [
                ("pbm_name", *g("pbm_name")), ("bin", *g("bin")),
                ("pcn", *g("pcn")),           ("rx_group", *g("rx_group")),
            ], cols=4), unsafe_allow_html=True)

            st.markdown(section("Pharmacy Benefit Details", [
                ("formulary_status", *g("formulary_status")), ("tier_level", *g("tier_level")),
                ("pa_required_drug", *g("pa_required_drug")), ("step_therapy", *g("step_therapy")),
                ("quantity_limits", *g("quantity_limits")), ("specialty_pharm_req", *g("specialty_pharm_req")),
                ("specialty_pharm_names", *g("specialty_pharm_names")),
            ]), unsafe_allow_html=True)

            st.markdown(section("Patient Cost Share", [
                ("copay_in_net", *g("copay_in_net")), ("copay_out_net", *g("copay_out_net")),
                ("coinsurance_in_net", *g("coinsurance_in_net")),
                ("optum_deductible_applies", *g("optum_deductible_applies")),
            ], cols=4), unsafe_allow_html=True)

            st.markdown(section("Deductible", [
                ("ded_ind_in_net", *g("ded_ind_in_net")), ("ded_ind_rem_in", *g("ded_ind_rem_in")),
                ("ded_ind_out_net", *g("ded_ind_out_net")), ("ded_ind_rem_out", *g("ded_ind_rem_out")),
                ("ded_fam_in_net", *g("ded_fam_in_net")), ("ded_fam_rem_in", *g("ded_fam_rem_in")),
                ("ded_fam_out_net", *g("ded_fam_out_net")), ("ded_fam_rem_out", *g("ded_fam_rem_out")),
            ], cols=4), unsafe_allow_html=True)

            st.markdown(section("Out-of-Pocket", [
                ("oop_ind_in_net", *g("oop_ind_in_net")), ("oop_ind_rem_in", *g("oop_ind_rem_in")),
                ("oop_ind_out_net", *g("oop_ind_out_net")), ("oop_ind_rem_out", *g("oop_ind_rem_out")),
                ("oop_fam_in_net", *g("oop_fam_in_net")), ("oop_fam_rem_in", *g("oop_fam_rem_in")),
                ("oop_fam_out_net", *g("oop_fam_out_net")), ("oop_fam_rem_out", *g("oop_fam_rem_out")),
            ], cols=4), unsafe_allow_html=True)

            st.markdown(section("Utilization & Limits", [
                ("days_supply", *g("days_supply")), ("refill_limits", *g("refill_limits")),
                ("annual_benefit_max", *g("annual_benefit_max")),
            ], cols=3), unsafe_allow_html=True)

            st.markdown(section("Pharmacy PA Details", [
                ("prior_auth_required", *g("prior_auth_required")), ("pa_required_drug", *g("pa_required_drug")),
                ("pa_required_flag", *g("pa_required_flag")), ("pa_decision_time", *g("pa_decision_time")),
                ("pa_contact_phone", *g("pa_contact_phone")), ("pa_contact_fax", *g("pa_contact_fax")),
                ("pa_criteria", *g("pa_criteria")), ("pa_instructions", *g("pa_instructions")),
            ]), unsafe_allow_html=True)

            optum_pa_fields = [
                ("optum_auth_number",          *g("optum_auth_number")),
                ("optum_auth_effective_date",  *g("optum_auth_effective_date")),
                ("optum_auth_expiration_date", *g("optum_auth_expiration_date")),
                ("is_prior_auth_flag",         *g("is_prior_auth_flag")),
            ]
            if any(_is_populated(v) for _, v, _ in optum_pa_fields):
                st.markdown(section("Optum Prior Auth (278 Inquiry)", optum_pa_fields, cols=4), unsafe_allow_html=True)

            st.markdown(section("Provider & Network", [
                ("in_network_status", *g("in_network_status")), ("npi_in_network", *g("npi_in_network")),
                ("pcp_required", *g("pcp_required")), ("pcp_name", *g("pcp_name")),
                ("pcp_phone", *g("pcp_phone")), ("pcp_start_date", *g("pcp_start_date")),
                ("pcp_end_date", *g("pcp_end_date")),
            ]), unsafe_allow_html=True)

    # ── WATERFALL LOG TAB ─────────────────────────────────────────────────────
    with tab_wf:
        st.markdown('<div class="sec">Source Routing Decision</div>', unsafe_allow_html=True)
        routing_html = f"""
        <div style="background:#f6f8fc; border:1px solid #cdd8e8; border-radius:var(--radius); padding:1rem; margin-bottom:1rem; box-shadow:var(--shadow-sm);">
          <div style="font-family:var(--mono); font-size:0.57rem; color:#546070; margin-bottom:0.5rem; text-transform:uppercase; letter-spacing:0.12em;">Payer → Source Resolution</div>
          <div style="display:flex; align-items:center; gap:0.7rem; flex-wrap:wrap;">
            <span style="font-family:var(--mono); font-size:0.72rem; color:#14243e;">"{payer_sel}"</span>
            <span style="color:#8aa0bc;">→</span>
            {badge_html(primary_src)}
            <span style="font-family:var(--mono); font-size:0.61rem; color:#546070;">{"primary CH" if primary_src != "pVerify" else "default order"}</span>
          </div>
          <div style="margin-top:0.6rem; display:flex; align-items:center; gap:0.5rem; flex-wrap:wrap;">
            <span style="font-family:var(--mono); font-size:0.57rem; color:#546070;">Waterfall order:</span>
        """
        if waterfall_seq:
            routing_html += " → ".join(badge_html(s) for s in waterfall_seq)
        else:
            routing_html += badge_html("pVerify") + " (medical only)"
        routing_html += "</div></div>"
        st.markdown(routing_html, unsafe_allow_html=True)

        st.markdown('<div class="sec">Execution Log</div>', unsafe_allow_html=True)
        pv_fields_count = sum(1 for v, s in prov.values() if s == "pVerify" and _is_populated(v))

        st.markdown(f"""
        <div class="wflow">
          <div class="wstep wstep-pv">
            <span class="wnum">BASE</span>
            {badge_html("pVerify")}
            <span style="font-family:var(--mono); font-size:0.62rem; color:#0a6e4a; margin-left:0.3rem;">
              ✓ {pv_elapsed}ms · {pv_fields_count} fields (demographics, deductibles, OOP, cost share)
            </span>
            <span class="wtag" style="font-family:var(--mono); font-size:0.55rem; color:#0a6e4a; background:rgba(10,110,74,.08); border:1px solid rgba(10,110,74,.2); border-radius:2px; padding:0.04rem 0.3rem;">ALWAYS FIRST</span>
          </div>
        </div>
        """, unsafe_allow_html=True)

        if waterfall_log:
            wflow_html = '<div class="wflow" style="margin-top:0.5rem;">'
            for i, entry in enumerate(waterfall_log):
                src    = entry["src"]
                filled = entry["filled"]
                skip   = entry["skipped"]
                ms     = entry["elapsed"]
                err    = entry["error"]
                is_primary = (src == primary_src)
                is_last_pv = (src == "pVerify")

                if err:
                    step_cls    = "wstep-error"
                    status_html = f'<span style="font-family:var(--mono); font-size:0.62rem; color:#991b1b;">✗ {err}</span>'
                elif filled == 0 and skip > 0:
                    step_cls    = "wstep-skipped"
                    status_html = f'<span style="font-family:var(--mono); font-size:0.62rem; color:#8aa0bc;">0 new · {skip} already populated · {ms}ms</span>'
                elif filled > 0:
                    step_cls    = "wstep-primary" if is_primary else "wstep-active"
                    if is_last_pv: step_cls = "wstep-pv"
                    status_html = f'<span style="font-family:var(--mono); font-size:0.62rem; color:#0a6e4a;">✓ {ms}ms · <strong>{filled}</strong> new fields</span>'
                    if skip > 0:
                        status_html += f'<span style="font-family:var(--mono); font-size:0.57rem; color:#8aa0bc;"> · {skip} preserved</span>'
                    if src == "Optum":
                        status_html += '<span style="font-family:var(--mono); font-size:0.52rem; color:#6020c0; margin-left:0.4rem;">[Eligibility + Benefit Check + Prior Auth]</span>'
                else:
                    step_cls    = "wstep-skipped"
                    status_html = f'<span style="font-family:var(--mono); font-size:0.62rem; color:#8aa0bc;">No new fields · {ms}ms</span>'

                if is_last_pv:
                    priority_tag = '<span class="wtag" style="font-family:var(--mono); font-size:0.55rem; color:#0a6e4a; background:rgba(10,110,74,.08); border:1px solid rgba(10,110,74,.18); border-radius:2px; padding:0.04rem 0.3rem;">4TH / LAST</span>'
                elif is_primary:
                    priority_tag = '<span class="wtag" style="font-family:var(--mono); font-size:0.55rem; color:#0068b5; background:rgba(0,104,181,.08); border:1px solid rgba(0,104,181,.18); border-radius:2px; padding:0.04rem 0.3rem;">PRIMARY</span>'
                else:
                    priority_tag = f'<span class="wtag" style="font-family:var(--mono); font-size:0.55rem; color:#8aa0bc;">P{i+1}</span>'

                wflow_html += f"""
                <div class="wstep {step_cls}">
                  <span class="wnum">P{i+1}</span>
                  {badge_html(src)}
                  {status_html}
                  {priority_tag}
                </div>"""
                
            wflow_html += "</div>"
            st.markdown(wflow_html, unsafe_allow_html=True)
            
            st.markdown('<div class="sec" style="margin-top:1.5rem;">API Debug Logs</div>', unsafe_allow_html=True)
            for entry in waterfall_log:
                debug_log = entry.get("debug_log", "")
                if debug_log:
                    with st.expander(f"View API Requests & Responses for {entry['src']}", expanded=(entry['src'] == primary_src)):
                        st.code(debug_log, language="json")

        if src_counts:
            st.markdown('<div class="sec" style="margin-top:1rem;">Field Distribution by Source</div>', unsafe_allow_html=True)
            tbl_html  = '<table style="width:100%; border-collapse:collapse; font-family:var(--mono); font-size:0.67rem;">'
            tbl_html += ('<tr style="border-bottom:1px solid #cdd8e8;">'
                         '<th style="text-align:left; color:#546070; padding:0.35rem 0.6rem; background:#f6f8fc;">Source</th>'
                         '<th style="text-align:right; color:#546070; padding:0.35rem 0.6rem; background:#f6f8fc;">Fields Filled</th>'
                         '<th style="text-align:right; color:#546070; padding:0.35rem 0.6rem; background:#f6f8fc;">% of Populated</th>'
                         '<th style="text-align:left; color:#546070; padding:0.35rem 0.6rem; background:#f6f8fc;">Bar</th>'
                         '</tr>')
            bar_colors_map = {"pVerify":"#0a6e4a","Change Healthcare":"#0068b5","Optum":"#6020c0","Availity":"#b06800"}
            for src, cnt in src_counts.items():
                pct  = int(cnt / filled_f * 100) if filled_f else 0
                col  = bar_colors_map.get(src, "#8aa0bc")
                tbl_html += (f'<tr style="border-bottom:1px solid rgba(205,216,232,.5);">'
                             f'<td style="padding:0.3rem 0.6rem;">{badge_html(src)}</td>'
                             f'<td style="padding:0.3rem 0.6rem; text-align:right; color:{col}; font-weight:700;">{cnt}</td>'
                             f'<td style="padding:0.3rem 0.6rem; text-align:right; color:#364d68;">{pct}%</td>'
                             f'<td style="padding:0.3rem 0.6rem;"><div style="background:{col}; border-radius:2px; height:4px; width:{pct}%;"></div></td></tr>')
            tbl_html += "</table>"
            st.markdown(tbl_html, unsafe_allow_html=True)

    # ── FIELD MAP TAB ─────────────────────────────────────────────────────────
    with tab_map:
        from collections import defaultdict
        by_sec: dict = defaultdict(list)
        for k, (v, s) in prov.items():
            sec_name = FIELD_LABELS.get(k, (k, "Other"))[1]
            by_sec[sec_name].append((k, v, s))

        skip_secs = set()
        if benefit_mode == "Medical":
            skip_secs = {"Pharmacy Plan", "Pharmacy Benefits", "Pharmacy PA", "Utilization", "Optum Prior Auth (278)"}

        for sec_name, fields in by_sec.items():
            if sec_name in skip_secs:
                continue
            pop_c = sum(1 for _, v, _ in fields if _is_populated(v))
            with st.expander(f"▸ {sec_name}  ({pop_c}/{len(fields)} populated)", expanded=pop_c > 0):
                grid = '<div class="fgrid-3">'
                for f_args in fields:
                    grid += fc(*f_args)
                grid += "</div>"
                st.markdown(grid, unsafe_allow_html=True)

    # ── REQUESTS TAB ──────────────────────────────────────────────────────────
    with tab_req:
        st.markdown('<div class="sec">pVerify Payload</div>', unsafe_allow_html=True)
        pv_display = {k: v for k, v in pv_payload.items() if k not in [
            "optum_claim_type","optum_role","optum_diag_type","optum_pos_code",
            "providerTaxId","providerAddressLine1","providerAddressLine2",
            "providerCity","providerState","providerZip","providerZip4",
            "groupNumber","diagnosisCode","procedureCode","codeType",
        ]}
        st.json(pv_display)

        if "Optum" in all_ch_requests:
            ep = CLEARINGHOUSE_ENDPOINTS["Optum"]
            hdrs = all_ch_headers.get("Optum", {})
            st.markdown('<div class="sec">Optum MarketPlace · Sub-Call 1 · Eligibility API</div>', unsafe_allow_html=True)
            st.markdown(f'<code style="font-family:var(--mono); font-size:0.65rem; color:#6020c0;">POST {ep["url_eligibility"]}</code>', unsafe_allow_html=True)
            st.markdown('<div style="font-family:var(--mono); font-size:0.61rem; color:#546070; margin:0.3rem 0;">Required Headers (same for all 3 sub-calls):</div>', unsafe_allow_html=True)
            st.json(hdrs)
            st.markdown('<div style="font-family:var(--mono); font-size:0.61rem; color:#546070; margin:0.3rem 0;">Request Body:</div>', unsafe_allow_html=True)
            st.json(all_ch_requests["Optum"])
            st.markdown('<div class="sec">Optum MarketPlace · Sub-Call 2 · Benefit Check API</div>', unsafe_allow_html=True)
            st.markdown(f'<code style="font-family:var(--mono); font-size:0.65rem; color:#6020c0;">POST {ep["url_benefit_check"]}</code>', unsafe_allow_html=True)
            st.json(_build_optum_benefit_check_request(pv_payload))
            st.markdown('<div class="sec">Optum MarketPlace · Sub-Call 3 · Prior Auth API (278 Inquiry)</div>', unsafe_allow_html=True)
            st.markdown(f'<code style="font-family:var(--mono); font-size:0.65rem; color:#6020c0;">POST {ep["url_prior_auth"]}</code>', unsafe_allow_html=True)
            st.json(_build_optum_prior_auth_request(pv_payload))

        for src, req in all_ch_requests.items():
            if src == "Optum":
                continue
            ep = CLEARINGHOUSE_ENDPOINTS.get(src, {})
            st.markdown(
                f'<div class="sec">{src} · <span style="color:#0068b5; font-size:0.61rem;">POST {ep.get("url","")}</span></div>',
                unsafe_allow_html=True,
            )
            st.json(req)

    # ── RAW RESPONSES TAB ─────────────────────────────────────────────────────
    with tab_raw:
        if pv_raw:
            with st.expander("pVerify Raw Response", expanded=True):
                st.json(pv_raw)

        for src, raw in all_ch_raws.items():
            if raw:
                label = src
                if src == "Optum" and isinstance(raw, dict) and "optumEligibility" in raw:
                    with st.expander("Optum Eligibility API Response", expanded=False):
                        st.json(raw.get("optumEligibility", {}))
                    with st.expander("Optum Benefit Check API Response", expanded=False):
                        st.json(raw.get("optumBenefitCheck", {}))
                    with st.expander("Optum Prior Auth API Response", expanded=False):
                        st.json(raw.get("optumPriorAuth", {}))
                else:
                    with st.expander(f"{label} Raw Response", expanded=False):
                        st.json(raw)

        dl = {
            "meta": {
                "timestamp": datetime.now().isoformat(), "patient": f"{sub_first} {sub_last}",
                "payer": payer_sel, "benefit_mode": benefit_mode,
                "primary_source": primary_src, "waterfall_sequence": waterfall_seq,
                "pverify_priority": "4th (last) in pharmacy waterfall",
                "optum_api_note": "Optum fires 3 sub-calls: Eligibility API + Benefit Check API + Prior Auth API (278 Inquiry)",
                "request_id": (pv_extras or {}).get("request_id", "—"),
                "pverify_elapsed_ms": pv_elapsed,
                "clearinghouse_waterfall_log": waterfall_log,
                "demo_mode": not pv_svc.is_configured(),
            },
            "requests": {"pverify": pv_payload, "clearinghouses": all_ch_requests},
            "request_headers": {"clearinghouses": {k: v for k, v in all_ch_headers.items()}},
            "provenance": {
                k: {
                    "value":          _display_value(v) if v != _EXPLICIT_NULL else None,
                    "source":         s,
                    "confirmed_null": v == _EXPLICIT_NULL,
                }
                for k, (v, s) in prov.items()
            },
            "raw_responses": {"pverify": pv_raw, "clearinghouses": all_ch_raws},
        }
        st.download_button(
            "⬇  Download Full Response JSON",
            data=json.dumps(dl, indent=2, default=str),
            file_name=f"eligibility_{sub_first}_{sub_last}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json",
        )

    # ── API SPECS TAB ─────────────────────────────────────────────────────────
    with tab_specs:
        st.markdown("""
        <div class="sec">Mock API Contracts · Postman Mock Server · Optum MarketPlace 3 Endpoints</div>
        <div style="font-family:var(--mono); font-size:0.67rem; color:#546070; margin-bottom:1rem; line-height:1.8;">
          Configure your Postman mock with <strong>3 separate Optum endpoints</strong>.<br>
          All share the same headers — differentiated by <code>X-Optum-Request-Type</code>: 
          <code style="color:#6020c0;">eligibility</code> | <code style="color:#6020c0;">benefitcheck</code> | <code style="color:#6020c0;">priorauth</code>
        </div>
        """, unsafe_allow_html=True)

        # ── Optum API Spec (expanded with 3 sub-calls) ──────────────────────
        optum_spec = API_SPEC_CONTRACTS["Optum"]
        with st.expander("◈ Optum MarketPlace API (3 Sub-Calls)", expanded=True):
            st.markdown(f"""
            <div style="font-family:var(--mono); font-size:0.64rem; color:#546070; margin-bottom:0.8rem; line-height:1.65; white-space:pre-wrap;">{optum_spec['description']}</div>
            """, unsafe_allow_html=True)

            st.markdown('<div class="sec">Shared Headers (all 3 sub-calls)</div>', unsafe_allow_html=True)
            st.json(optum_spec["request_headers"])

            ep = CLEARINGHOUSE_ENDPOINTS["Optum"]

            st.markdown(f'<div class="sec">Sub-Call 1 · Eligibility API · <code style="color:#6020c0;">POST {ep["url_eligibility"]}</code></div>', unsafe_allow_html=True)
            col1, col2 = st.columns(2)
            with col1:
                st.markdown('<div style="font-family:var(--mono); font-size:0.61rem; color:#546070; margin-bottom:0.3rem;">Request Body:</div>', unsafe_allow_html=True)
                st.json(optum_spec["request_eligibility"])
            with col2:
                st.markdown('<div style="font-family:var(--mono); font-size:0.61rem; color:#546070; margin-bottom:0.3rem;">Response (Postman mock):</div>', unsafe_allow_html=True)
                st.json(optum_spec["response_eligibility"])

            st.markdown(f'<div class="sec">Sub-Call 2 · Benefit Check API · <code style="color:#6020c0;">POST {ep["url_benefit_check"]}</code></div>', unsafe_allow_html=True)
            col3, col4 = st.columns(2)
            with col3:
                st.markdown('<div style="font-family:var(--mono); font-size:0.61rem; color:#546070; margin-bottom:0.3rem;">Request Body:</div>', unsafe_allow_html=True)
                st.json(optum_spec["request_benefit_check"])
            with col4:
                st.markdown('<div style="font-family:var(--mono); font-size:0.61rem; color:#546070; margin-bottom:0.3rem;">Response (Postman mock):</div>', unsafe_allow_html=True)
                st.json(optum_spec["response_benefit_check"])

            st.markdown(f'<div class="sec">Sub-Call 3 · Real Prior Auth API (278 Inquiry) · <code style="color:#6020c0;">POST {ep["url_prior_auth"]}</code></div>', unsafe_allow_html=True)
            col5, col6 = st.columns(2)
            with col5:
                st.markdown('<div style="font-family:var(--mono); font-size:0.61rem; color:#546070; margin-bottom:0.3rem;">Request Body:</div>', unsafe_allow_html=True)
                st.json(optum_spec["request_prior_auth"])
            with col6:
                st.markdown('<div style="font-family:var(--mono); font-size:0.61rem; color:#546070; margin-bottom:0.3rem;">Response (Postman mock):</div>', unsafe_allow_html=True)
                st.json(optum_spec["response_prior_auth"])

        # ── CH + Availity Specs ──────────────────────────────────────────────
        for src_name in ["Change Healthcare", "Availity"]:
            spec = API_SPEC_CONTRACTS[src_name]
            cls3 = {"Change Healthcare": "ch", "Availity": "av"}.get(src_name, "pv")
            icon = {"Change Healthcare": "⚡", "Availity": "◆"}.get(src_name, "●")
            is_active_src = (benefit_mode == "Pharmacy" and src_name in waterfall_seq)

            with st.expander(f"{icon} {src_name}", expanded=is_active_src):
                active_label = (
                    f' <span style="color:#0068b5; font-size:0.61rem;">← ACTIVE THIS REQUEST '
                    f'{"(PRIMARY)" if src_name == primary_src else "(WATERFALL)"}</span>'
                ) if is_active_src else ""

                st.markdown(f"""
                <div style="display:flex; align-items:center; gap:0.8rem; margin-bottom:0.8rem; flex-wrap:wrap;">
                  <span class="sb sb-{cls3}">{src_name}</span>
                  <code style="font-family:var(--mono); font-size:0.65rem; color:#0068b5; background:rgba(0,104,181,.06); padding:0.2rem 0.5rem; border-radius:3px; border:1px solid rgba(0,104,181,.18);">POST {spec['endpoint']}</code>
                  {active_label}
                </div>
                <div style="font-family:var(--mono); font-size:0.64rem; color:#546070; margin-bottom:0.8rem; line-height:1.65;">{spec['description']}</div>
                """, unsafe_allow_html=True)

                c_req, c_res = st.columns(2)
                with c_req:
                    st.markdown('<div class="sec">Request Schema</div>', unsafe_allow_html=True)
                    st.json(spec["request"])
                with c_res:
                    st.markdown('<div class="sec">Response Schema (Postman mock)</div>', unsafe_allow_html=True)
                    st.json(spec["response"])

        # ── Field Ownership Matrix ───────────────────────────────────────────
        st.markdown('<div class="sec" style="margin-top:1.2rem;">Field Ownership Matrix · Optum MarketPlace</div>', unsafe_allow_html=True)
        ownership_fields = [
            # (key, label, CH, Optum_sub, Availity, pVerify)
            ("pbm_name",             "PBM Name",                    "CH",   None,          "AVI",  None),
            ("bin",                  "BIN",                         "CH",   None,          "AVI",  None),
            ("pcn",                  "PCN",                         "CH",   None,          "AVI",  None),
            ("rx_group",             "RX Group / subscriber.groupNumber", "CH", "ELIG",    "AVI",  None),
            ("formulary_status",     "Formulary Status",            "CH",   "BENEFIT",     "AVI",  None),
            ("tier_level",           "Tier Level",                  "CH",   "BENEFIT",     "AVI",  None),
            ("pa_required_drug",     "PA Required (GenAI/Benefit)", "CH",   "BENEFIT/AI",  "AVI",  None),
            ("step_therapy",         "Step Therapy (GenAI)",        "CH",   "BENEFIT/AI",  "AVI",  None),
            ("quantity_limits",      "Quantity Limits (limitations.quantityLimit)", "CH", "BENEFIT/AI", "AVI", None),
            ("specialty_pharm_req",  "Specialty Pharm Req.",        "CH",   "BENEFIT",     "AVI",  None),
            ("specialty_pharm_names","Specialty Pharm Names",       "CH",   "BENEFIT",     "AVI",  None),
            ("days_supply",          "Days Supply (limitations.daysSupply)", "CH", "BENEFIT", "AVI", None),
            ("refill_limits",        "Refill Limits (limitations.refillLimit)", "CH", "BENEFIT", "AVI", None),
            ("annual_benefit_max",   "Annual Benefit Max (limitations.benefitMaximum)", "CH", "BENEFIT", "AVI", None),
            ("pa_required_flag",     "PA Required Flag",            "CH",   "PRIORAUTH",   "AVI",  None),
            ("pa_decision_time",     "PA Decision Time",            "CH",   "PRIORAUTH",   "AVI",  None),
            ("pa_contact_phone",     "PA Contact Phone",            "CH",   "PRIORAUTH",   "AVI",  None),
            ("pa_contact_fax",       "PA Contact Fax",              "CH",   "PRIORAUTH",   "AVI",  None),
            ("pa_criteria",          "PA Criteria / certificationCriteria", "CH", "PRIORAUTH", "AVI", None),
            ("pa_instructions",      "PA Instructions",             "CH",   "PRIORAUTH",   "AVI",  None),
            ("payer_name",           "payer.name",                  None,   "ELIG",        None,   "PV"),
            ("policy_type",          "payer.type",                  None,   "ELIG",        None,   "PV"),
            ("plan_name",            "planInformation.planName",    None,   "ELIG",        None,   "PV"),
            ("coverage_status",      "planStatus.statusCode",       None,   "ELIG",        None,   "PV"),
            ("effective_date",       "planDateInformation.eligibilityBeginDate", None, "ELIG", None, "PV"),
            ("termination_date",     "planDateInformation.eligibilityEndDate",   None, "ELIG", None, "PV"),
            ("copay_in_net",         "costShare.copayment → copay_in_net", None, "ELIG+BENEFIT", None, "PV"),
            ("coinsurance_in_net",   "costShare.coinsurance → coinsurance_in_net", None, "ELIG+BENEFIT", None, "PV"),
            ("ded_ind_in_net",       "costShare.deductible.amount", None,   "ELIG+BENEFIT", None,  "PV"),
            ("ded_ind_rem_in",       "costShare.deductible.remaining", None, "ELIG+BENEFIT", None, "PV"),
            ("oop_ind_in_net",       "benefitInformation.outOfPocket", None, "ELIG",       None,   "PV"),
            ("oop_ind_rem_in",       "benefitInformation.outOfPocketRemaining", None, "ELIG+BENEFIT", None, "PV"),
            ("oop_fam_in_net",       "benefitInformation.familyOutOfPocket → oop_fam_in_net", None, "BENEFIT", None, "PV"),
            ("coverage_status_supp", "coverageStatus (Benefit Check)", None, "BENEFIT",    None,   None),
            ("service_covered_in",   "networkStatus / inNetworkCoverage", None, "BENEFIT",  None,  "PV"),
            ("is_prior_auth_flag",   "priorAuthorizationOnFile (278)", None, "PRIORAUTH",  None,   "PV"),
            ("optum_auth_number",    "authorizationNumber (278)",     None,   "PRIORAUTH",  None,   None),
            ("optum_auth_effective_date", "authorizationEffectiveDate (278)", None, "PRIORAUTH", None, None),
            ("optum_auth_expiration_date","authorizationExpirationDate (278)", None,"PRIORAUTH", None, None),
            ("ums_name",             "payer.contacts UM Dept → ums_name", None, "PRIORAUTH", None, "PV"),
            ("ums_phone",            "payer.contacts UM Dept → ums_phone", None, "PRIORAUTH", None, "PV"),
            ("prior_auth_required",  "priorAuthorizationRequired (278)", None, "PRIORAUTH", None,  "PV"),
        ]

        _OPTUM_SUB_COLORS = {
            "ELIG": "#6020c0", "BENEFIT": "#8030d8", "PRIORAUTH": "#a040f0",
            "BENEFIT/AI": "#9040e0", "ELIG+BENEFIT": "#7028cc",
        }

        mat_html = ('<table style="width:100%; border-collapse:collapse; font-family:var(--mono); font-size:0.61rem;">'
                    '<tr style="border-bottom:1px solid #cdd8e8;">'
                    '<th style="text-align:left; color:#546070; padding:0.3rem 0.5rem; background:#f6f8fc; min-width:200px;">Field / API Path</th>'
                    '<th style="text-align:center; color:#0068b5; padding:0.3rem 0.5rem; background:#f6f8fc;">⚡ CH</th>'
                    '<th style="text-align:center; color:#6020c0; padding:0.3rem 0.5rem; background:#f6f8fc; min-width:120px;">◈ Optum Sub-Call</th>'
                    '<th style="text-align:center; color:#b06800; padding:0.3rem 0.5rem; background:#f6f8fc;">◆ Availity</th>'
                    '<th style="text-align:center; color:#0a6e4a; padding:0.3rem 0.5rem; background:#f6f8fc;">✓ pVerify</th>'
                    '</tr>')

        for _, label, ch, opt, avi, pv in ownership_fields:
            ch_cell  = f'<td style="text-align:center; padding:0.28rem 0.5rem;"><span style="color:#0068b5; font-weight:700; font-size:0.85rem;">✓</span></td>' if ch else '<td style="text-align:center; padding:0.28rem 0.5rem; color:#dde5ef;">—</td>'
            avi_cell = f'<td style="text-align:center; padding:0.28rem 0.5rem;"><span style="color:#b06800; font-weight:700; font-size:0.85rem;">✓</span></td>' if avi else '<td style="text-align:center; padding:0.28rem 0.5rem; color:#dde5ef;">—</td>'
            pv_cell  = f'<td style="text-align:center; padding:0.28rem 0.5rem;"><span style="color:#0a6e4a; font-weight:700; font-size:0.85rem;">✓</span></td>' if pv else '<td style="text-align:center; padding:0.28rem 0.5rem; color:#dde5ef;">—</td>'
            if opt:
                opt_color = _OPTUM_SUB_COLORS.get(opt.split("/")[0].split("+")[0], "#6020c0")
                opt_cell  = f'<td style="text-align:center; padding:0.28rem 0.5rem;"><span style="color:{opt_color}; font-weight:700; font-size:0.65rem; background:rgba(96,32,192,.08); border:1px solid rgba(96,32,192,.2); border-radius:2px; padding:0.03rem 0.3rem;">{opt}</span></td>'
            else:
                opt_cell = '<td style="text-align:center; padding:0.28rem 0.5rem; color:#dde5ef;">—</td>'
            mat_html += (f'<tr style="border-bottom:1px solid rgba(205,216,232,.45);">'
                         f'<td style="padding:0.28rem 0.5rem; color:#364d68;">{label}</td>'
                         f'{ch_cell}{opt_cell}{avi_cell}{pv_cell}</tr>')
        mat_html += "</table>"
        st.markdown(mat_html, unsafe_allow_html=True)

        st.markdown("""
        <div style="margin-top:1.5rem; padding:0.9rem 1.1rem; background:rgba(96,32,192,.04);
          border:1px solid rgba(96,32,192,.14); border-radius:var(--radius);
          font-family:var(--mono); font-size:0.64rem; line-height:1.85; color:#364d68;">
          <strong style="color:#6020c0;">◈ When Optum credentials arrive:</strong><br>
          1. Set real Optum base URLs in <code>.env</code> → <code>POSTMAN_MOCK_BASE</code><br>
          2. Set <code>OPTUM_ENVIRONMENT=production</code> in <code>.env</code><br>
          3. All 3 sub-call request bodies + headers are correct per the MarketPlace field table<br>
          4. Update parser field paths if real Optum response differs from mock schema<br>
          5. GenAI-derived fields (step_therapy, pa_required_drug, quantity_limits) may come<br>
             from Benefit Check API response or a separate GenAI enrichment step
        </div>
        """, unsafe_allow_html=True)