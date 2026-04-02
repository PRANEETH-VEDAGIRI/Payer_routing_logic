from typing import Optional

CHANGE_HEALTHCARE_PAYERS = {p.upper() for p in [
    "SEAVIEW IPA","OJAI VALLEY COMMUNITY MEDICAL GROUP","ALABAMA BLUE CROSS MEDICARE ADVANTAGE",
    "VIRGINIA PREMIER ELITE","VIRGINIA PREMIER MEDALLION 4","VIRGINIA PREMIER HEALTH PLANS",
    "VIRGINIA PREMIER MEDICARE ADVANTAGE (MAPD)","VIRGINIA PREMIER COMPLETE CARE",
    "VIRGINIA PREMIER MEDALLION 3","VIRGINIA PREMIER ELITE PLUS (MLTSS)","ALVARADO IPA",
    "CENTRAL PENNSYLVANIA TEAMSTERS FUND","DIST 9 INTL ASSOC MACH & AERO WORKERS WEL & PEN",
    "PREFERRED MEDICAL CLAIMS SERVICES","ASSOCIATED ADMINISTRATORS, LLC",
    "SOUTHERN BENEFIT ADMINISTRATORS INC","TRANSAMERICA LIFE INSURANCE COMPANY",
    "CARECENTRIX CIGNA","CARECENTRIX HORIZON","MOLINA HEALTHCARE OF CALIFORNIA",
    "WPS OPTUM HEALTH","HEALTHTEAM ADVANTAGE","LITTLE COMPANY OF MARY HEALTH PROVIDERS",
    "CONVERSION PLAN – APWU","TRELLIS HEALTH PARTNERS","AMERICAN HEALTH ADVANTAGE OF OKLAHOMA",
    "PHYSICIANS HEALTH ASSOCIATES / MIDLAND MGMT","INDIVIDUAL ASSURANCE COMPANY",
    "COLORADO COMMUNITY HEALTH ALLIANCE","LIFECIRCLES PACE","SOUTH COUNTRY HEALTH ALLIANCE",
    "INSURANCE MANAGEMENT ADMINISTRATORS","GMR HEALTH","ALLIANCE COAL HEALTH PLAN",
    "CELTIC INSURANCE","BRAND NEW DAY","MSA CAREGUARD","HERITAGE VICTOR VALLEY MEDICAL GROUP",
    "OSF HEALTHCARE CENTRAL","MENTAL HEALTH CONSULTANTS INC","CEDARS SINAI MEDICAL ENCOUNTER",
    "MOLINA HEALTHCARE OF MISSISSIPPI","LACH HEALTHNET BY MEDPOINT","FENIX MEDICAL GROUP",
    "ST. FRANCIS – HCLA BY MEDPOINT","THE CHESTERFIELD COMPANIES","COMMUNITY CARE BHO",
    "COMMUNITY CARE BEHAVIORAL HEALTH ORGANIZATION","PODIATRY FIRST","PRESBYTERIAN HEALTH PLAN",
    "PRESBYTERIAN SALUD","ONE CALL MEDICAL","PRIORITY HEALTH","COMMUNITY CARE ASSOCIATES",
    "OFFICE ALLY – PROFESSIONAL","ASSURED BENEFITS ADMINISTRATORS","1199 NATIONAL BENEFIT FUND",
    "3P ADMINISTRATORS","A.G.I.A. INC","ABLEPAY","ACCESS BEHAVIORAL CARE",
    "ADVANTEK BENEFIT ADMINISTRATORS","ADVENTIST HEALTH PLAN","ADVENTIST WHITE MEMORIAL CROWN CITY",
    "ADVOCATE HEALTH CENTERS","AETNA AFFORDABLE HEALTH CHOICES","AETNA BETTER HEALTH NV",
    "AETNA BETTER HEALTH OF ILLINOIS – MEDICAID","AETNA SENIOR SUPPLEMENTAL INS",
    "AFFORDABLE BENEFIT ADMINISTRATORS","AGEWELL NEW YORK","AKM MEDICAL GROUP",
    "ALACURA MEDICAL TRANSPORT MGMT","ALAMITOS IPA","ALIVI HEALTH",
    "ALLIANT HEALTH PLANS OF GEORGIA","ALOHACARE","ALPHA CARE MEDICAL GROUP",
    "ALTERWOOD ADVANTAGE","ALTURA MSO","AMERI HEALTH PPO NJ","AMERICAN GENERAL",
    "AMERICAN HEALTH ADVANTAGE MISSISSIPPI","AMERICAN HEALTH ADVANTAGE TEXAS",
    "AMERICAN HEALTH ADVANTAGE TN","AMERICAN WHOLE HEALTH NETWORKS","AMERIHEALTH CARITAS DC",
    "AMERIHEALTH CARITAS DELAWARE","AMERIHEALTH CARITAS NEXT (VIP NEXT)",
    "AMERIHEALTH CARITAS NEXT FLORIDA","AMERIHEALTH CARITAS NEXT NORTH CAROLINA",
    "AMERIHEALTH CARITAS NORTHEAST","AMERIHEALTH CARITAS VIP CARE – FLORIDA DSNP",
    "AMERIHEALTH CARITAS VIP CARE PLUS","APEX BENEFIT SERVICES","ARCADIAN MANAGEMENT SERVICES INC",
    "ARISE HEALTH PLAN","ARIZONA MEDICAID (IHS)","ASIAN AMERICAN MEDICAL GROUP",
    "CONNECTED SENIOR CARE ADVANTAGE",
]}

OPTUM_PAYERS = {
    "UNITEDHEALTHCARE","UNITED HEALTHCARE","OPTUM","UHC","UNITED HEALTH",
    "AARP (A UNITED HEALTHCARE INSURANCE COMPANY)","UHC MEDICARE","UNITED HEALTHCARE COMMUNITY",
    "AMERIGROUP","AMERICHOICE",
}

AVAILITY_PAYERS = {
    "AETNA","CIGNA","HUMANA","ANTHEM","WELLCARE","CENTENE","KAISER",
    "BLUE CROSS","BLUE SHIELD","BCBS","CARESOURCE","MOLINA",
}

# ─── WATERFALL ORDER (pVerify always 4th/last) ────────────────────────────────
WATERFALL_ORDER = {
    "Change Healthcare": ["Change Healthcare", "Availity",          "Optum",  "pVerify"],
    "Availity":          ["Availity",          "Change Healthcare", "Optum",  "pVerify"],
    "Optum":             ["Optum",             "Change Healthcare", "Availity","pVerify"],
    "pVerify":           ["Change Healthcare", "Availity",          "Optum",  "pVerify"],
}

# ─── PVERIFY SUPPORTED PAYERS ─────────────────────────────────────────────────
PVERIFY_PAYERS = [
    "AARP (A United HealthCare Insurance Company)","Absolute Total Care","Aetna","Aetna Better Health (CA)",
    "AETNA BETTER HEALTH (IL)","Aetna Better Health (MD)","AETNA BETTER HEALTH (NJ)","Aetna Better Health (NV)",
    "Aetna Better Health (NY)","AETNA BETTER HEALTH (PA)","AETNA BETTER HEALTH (TX)","AETNA BETTER HEALTH (WV)",
    "AETNA BETTER HEALTH VIRGINIA","Aetna Health Plans (Aetna Medicare)","Aetna Senior Supplemental",
    "AFLAC","Alabama Medicaid","Alaska Medicaid","ALIERA HEALTH CARE","AlohaCare","AMBETTER",
    "AmeriHealth (DE, NJ, PA)","AmeriHealth Administrators","AmeriHealth Caritas DC","AmeriHealth Caritas Delaware",
    "AMERIGROUP","Anthem BCBS Kentucky","Anthem Healthkeepers","ARIZONA COMPLETE HEALTH","Arizona Medicaid (AHCCCS)",
    "Arkansas Medicaid","ASCENSION COMPLETE","Banner Aetna","Banner Health Plans",
    "BCBS of Alabama (Institutional)","BCBS of Alaska (Premera)","BCBS of Arizona","BCBS of Arkansas",
    "BCBS of California","BCBS of Colorado","BCBS of Connecticut","BCBS of Delaware Highmark",
    "BCBS of Florida","BCBS of Georgia","BCBS of Hawaii","BCBS of Illinois","BCBS of Indiana",
    "BCBS of Louisiana","BCBS of Maine","BCBS of Michigan","BCBS of Minnesota","BCBS of Mississippi",
    "BCBS of Missouri","BCBS of Montana","BCBS of Nevada","BCBS of New Hampshire",
    "BCBS of New Jersey (Horizon)","BCBS of New Mexico","BCBS of New York (Empire)","BCBS of New York (Excellus)",
    "BCBS of North Carolina","BCBS of North Dakota","BCBS of Ohio","BCBS of Oklahoma","BCBS of Oregon (Regence)",
    "BCBS of Pennsylvania (Highmark)","BCBS of Rhode Island","BCBS of South Carolina","BCBS of Tennessee",
    "BCBS of Texas","BCBS of Vermont","BCBS of Virginia","BCBS of West Virginia Highmark",
    "BCBS of Wisconsin","BCBS of Wyoming","Blue Cross of Idaho","Blue Shield of California",
    "Bright Health","Buckeye Community Health","California Medicaid (Medi-Cal)","CalOptima",
    "Capital Blue Cross (Pennsylvania)","Carefirst BCBS","CARELON BEHAVIORAL HEALTH",
    "CARESOURCE (FHM)","CareSource Health","CARESOURCE INDIANA","CARESOURCE KENTUCKY",
    "CARESOURCE NORTH CAROLINA","CARESOURCE OF GEORGIA","CARESOURCE OF MICHIGAN MEDICAID","CARESOURCE OHIO",
    "Centene - Ambetter Sunshine Health","Centene - Carolina Complete Health","Centene - Coordinated Care",
    "Centene - Home State Health Plan","CENTENE MEDICARE","CENTENE PLANS","Cigna","Cigna Behavioral",
    "Cigna Healthspring","Colorado Medicaid","Connecticut Medicaid","CountyCare","Dean Health Plan",
    "Delaware Medicaid","Denver Health Medical Plan","DEVOTED HEALTH","District of Columbia Medicaid",
    "DRISCOLL CHILDRENS HEALTH PLAN","Fallon Community Health Plan","Fidelis Care New York",
    "Florida Medicaid","Gateway Health Plan","Geisinger Health Plan","Harvard Pilgrim Health Care",
    "Hawaii Medical Service Assoc (HMSA)","Health Alliance Medical Plan (IL)","Health Net Medicare Advantage",
    "Health Net National","Health Partners (Minnesota)","Healthfirst New York","HealthSpring","HealthTeam Advantage",
    "HENNEPIN HEALTH","Highmark Senior Solutions","Hometown Health","Horizon New Jersey Health",
    "Humana","Idaho Medicaid","Illinois Medicaid","Independence Blue Cross (Pennsylvania)",
    "Indiana Medicaid","Inland Empire Health (IEHP)","Iowa Medicaid","IOWA TOTAL CARE",
    "Kaiser Foundation Health Plan of Colorado","Kaiser Foundation Health Plan of Hawaii",
    "Kaiser Foundation Health Plan of the Mid-Atlantic","Kaiser Foundation Health Plan of the Northwest",
    "KAISER FOUNDATION HEALTH PLAN WASHINGTON","Kaiser Permanente of Georgia",
    "Kaiser Permanente of Northern California","Kaiser Permanente of Southern California",
    "Kansas Medicaid","Kentucky Medicaid","LA Care Health Plan","Louisiana Medicaid",
    "Maine Medicaid","Maryland Medicaid","MASSHEALTH","Massachusetts Medicaid","MCLAREN HEALTH ADVANTAGE",
    "McLaren Health Plan","Medica - Commercial","Medica - Medicare Advantage","Medicare Part A and B",
    "Medical Mutual of Ohio","MetroPlus Health Plan","Michigan Medicaid","Minnesota Medicaid",
    "Mississippi Medicaid","Missouri Medicaid","Moda Health","Molina Healthcare of California",
    "MOLINA HEALTHCARE OF FLORIDA","Molina Healthcare of Idaho","Molina Healthcare of Illinois",
    "Molina Healthcare of Michigan","Molina Healthcare of Mississippi","Molina Healthcare of New Mexico",
    "Molina Healthcare of New York (Total Care New York)","Molina Healthcare of Ohio",
    "Molina Healthcare of Texas","Molina Healthcare of Washington","Montana Medicaid",
    "MVP Health Care (New York)","Nebraska Medicaid","Nebraska Total Care",
    "Neighborhood Health Plan Rhode Island","Nevada Medicaid","New Hampshire Medicaid",
    "New Jersey Medicaid","New Mexico Health Connections","New Mexico Medicaid","New York Medicaid",
    "Ohio Medicaid","Oklahoma Medicaid","Oregon Medicaid","Oscar Health EDI","Oxford Health Plans",
    "PacificSource Health Plan","Pennsylvania Medicaid","Priority Health","Providence Health Plan",
    "Regence Group Administration","Rocky Mountain Health Plan CO","Sanford Health Plan",
    "SCAN HMO","Security Health Plan","Sharp Health Plan","South Carolina Medicaid",
    "South Dakota Medicaid","SummaCare Health Plan","Tennessee Medicaid (TennCare)",
    "Texas Medicaid","TRICARE CHAMPUS","Tricare East","TRICARE for Life","Tricare West",
    "Tufts Health Plan","Ucare of Minnesota","UHC Medicare","United Healthcare",
    "United Healthcare Community Plan Tennessee","United Healthcare Medicare",
    "UnitedHealth Group - Community Plan","UNITEDHEALTHCARE COMMUNITY PLAN KANSAS (KANCARE)",
    "Utah Medicaid","Vermont Medicaid","Virginia Medicaid","Washington Medicaid",
    "WellCare Health Plans","Wisconsin Medicaid","Wyoming Medicaid",
]

# ─── PRACTICE TYPE CODES ──────────────────────────────────────────────────────
def determine_primary_source(payer_name: str, payer_code: str = None) -> str:
    if payer_code in ("00001", "87726"):
        return "Optum"

    up = payer_name.upper()
    if up in CHANGE_HEALTHCARE_PAYERS or any(p in up for p in CHANGE_HEALTHCARE_PAYERS):
        return "Change Healthcare"
    if up in OPTUM_PAYERS or any(p in up for p in OPTUM_PAYERS):
        return "Optum"
    if up in AVAILITY_PAYERS or any(p in up for p in AVAILITY_PAYERS):
        return "Availity"
    return "pVerify"


def get_waterfall_sequence(primary_src: str) -> list:
    return WATERFALL_ORDER.get(primary_src, ["Change Healthcare", "Availity", "Optum", "pVerify"])


# ─── UI HELPERS ───────────────────────────────────────────────────────────────
SRC_BADGE = {
    "pVerify":           ("sb-pv", "✓"),
    "Change Healthcare": ("sb-ch", "⚡"),
    "Optum":             ("sb-op", "◈"),
    "Availity":          ("sb-av", "◆"),
    "Derived":           ("sb-dr", "∫"),
    "—":                 ("sb-na", "○"),
}

SRC_FC_CLASS = {
    "pVerify":           "fc-pop",
    "Change Healthcare": "fc-ch",
    "Optum":             "fc-op",
    "Availity":          "fc-av",
    "Derived":           "fc-der",
}

FIELD_LABELS = {
    "patient_full_name":    ("Patient Name",               "Patient"),
    "patient_gender":       ("Gender",                     "Patient"),
    "patient_city_state":   ("City / State",               "Patient"),
    "patient_relationship": ("Relationship",               "Patient"),
    "verification_type":    ("Verification Type",          "Patient"),
    "payer_name":           ("Payer Name",                 "Plan & Coverage"),
    "payer_code":           ("Payer Code",                 "Plan & Coverage"),
    "plan_name":            ("Plan Name",                  "Plan & Coverage"),
    "policy_type":          ("Policy Type",                "Plan & Coverage"),
    "is_hmo":               ("HMO Plan",                   "Plan & Coverage"),
    "coverage_status":      ("Coverage Status",            "Plan & Coverage"),
    "effective_date":       ("Effective Date",             "Plan & Coverage"),
    "termination_date":     ("Termination Date",           "Plan & Coverage"),
    "result_practice_type": ("Practice Type",              "Plan & Coverage"),
    "location":             ("Location",                   "Plan & Coverage"),
    "coverage_status_supp": ("Coverage Status (Supp.)",    "Plan & Coverage"),
    "member_id":            ("Member ID",                  "Member Identifiers"),
    "group_number":         ("Group Number",               "Member Identifiers"),
    "group_name":           ("Group Name",                 "Member Identifiers"),
    "plan_network_id":      ("Plan Network ID",            "Member Identifiers"),
    "plan_number":          ("Plan Number",                "Member Identifiers"),
    "self_funded":          ("Self Funded",                "Member Identifiers"),
    "subscriber_rel":       ("Subscriber Relationship",    "Member Identifiers"),
    "in_network_status":    ("In-Network Status",          "Provider & Network"),
    "npi_in_network":       ("NPI In-Network",             "Provider & Network"),
    "pcp_required":         ("PCP Required",               "Provider & Network"),
    "pcp_name":             ("PCP Name",                   "Provider & Network"),
    "pcp_phone":            ("PCP Phone",                  "Provider & Network"),
    "pcp_start_date":       ("PCP Start Date",             "Provider & Network"),
    "pcp_end_date":         ("PCP End Date",               "Provider & Network"),
    "service_covered_in":   ("Service Covered (In-Net)",   "Medical Benefits"),
    "service_covered_out":  ("Service Covered (Out-Net)",  "Medical Benefits"),
    "place_of_service":     ("Place of Service",           "Medical Benefits"),
    "ums_name":             ("UMO Name",                   "Medical Benefits"),
    "ums_phone":            ("UMO Phone",                  "Medical Benefits"),
    "in_net_auth_info":     ("In-Net Auth Info",           "Medical Benefits"),
    "out_net_auth_info":    ("Out-Net Auth Info",          "Medical Benefits"),
    "prior_auth_required":  ("Prior Auth Required",        "Authorization"),
    "is_prior_auth_flag":   ("PA On File (278 Inquiry)",   "Authorization"),
    "exception_notes":      ("Exception Notes",            "Authorization"),
    "copay_in_net":         ("Copay (In-Net)",             "Cost Share"),
    "copay_out_net":        ("Copay (Out-Net)",            "Cost Share"),
    "coinsurance_in_net":   ("Coinsurance (In-Net)",       "Cost Share"),
    "optum_deductible_applies": ("Deductible Applies",     "Cost Share"),
    "ded_ind_in_net":       ("Ind. Deductible (In)",       "Deductible"),
    "ded_ind_out_net":      ("Ind. Deductible (Out)",      "Deductible"),
    "ded_ind_rem_in":       ("Ind. Deductible Rem. (In)",  "Deductible"),
    "ded_ind_rem_out":      ("Ind. Deductible Rem. (Out)", "Deductible"),
    "ded_fam_in_net":       ("Fam. Deductible (In)",       "Deductible"),
    "ded_fam_out_net":      ("Fam. Deductible (Out)",      "Deductible"),
    "ded_fam_rem_in":       ("Fam. Deductible Rem. (In)",  "Deductible"),
    "ded_fam_rem_out":      ("Fam. Deductible Rem. (Out)", "Deductible"),
    "oop_ind_in_net":       ("Ind. OOP Max (In)",          "Out-of-Pocket"),
    "oop_ind_out_net":      ("Ind. OOP Max (Out)",         "Out-of-Pocket"),
    "oop_ind_rem_in":       ("Ind. OOP Remaining (In)",    "Out-of-Pocket"),
    "oop_ind_rem_out":      ("Ind. OOP Remaining (Out)",   "Out-of-Pocket"),
    "oop_fam_in_net":       ("Fam. OOP Max (In)",          "Out-of-Pocket"),
    "oop_fam_out_net":      ("Fam. OOP Max (Out)",         "Out-of-Pocket"),
    "oop_fam_rem_in":       ("Fam. OOP Remaining (In)",    "Out-of-Pocket"),
    "oop_fam_rem_out":      ("Fam. OOP Remaining (Out)",   "Out-of-Pocket"),
    "pbm_name":             ("PBM Name",                   "Pharmacy Plan"),
    "bin":                  ("BIN",                        "Pharmacy Plan"),
    "pcn":                  ("PCN",                        "Pharmacy Plan"),
    "rx_group":             ("RX Group",                   "Pharmacy Plan"),
    "formulary_status":     ("Formulary Status",           "Pharmacy Benefits"),
    "tier_level":           ("Tier Level",                 "Pharmacy Benefits"),
    "pa_required_drug":     ("PA Required (Drug/GenAI)",   "Pharmacy Benefits"),
    "step_therapy":         ("Step Therapy (GenAI)",        "Pharmacy Benefits"),
    "quantity_limits":      ("Quantity Limits (GenAI/Elig.)", "Pharmacy Benefits"),
    "specialty_pharm_req":   ("Specialty Pharm. Req.",      "Pharmacy Benefits"),
    "specialty_pharm_names": ("Specialty Pharm. Names",    "Pharmacy Benefits"),
    "days_supply":          ("Days Supply Allowed",        "Utilization"),
    "refill_limits":        ("Refill Limits",              "Utilization"),
    "annual_benefit_max":   ("Annual Benefit Max",         "Utilization"),
    "pa_required_flag":     ("PA Required (Flag)",         "Pharmacy PA"),
    "pa_decision_time":     ("PA Decision Time",           "Pharmacy PA"),
    "pa_contact_phone":     ("PA Contact Phone",           "Pharmacy PA"),
    "pa_contact_fax":       ("PA Contact Fax",             "Pharmacy PA"),
    "pa_criteria":          ("PA Criteria / Cert. Criteria", "Pharmacy PA"),
    "pa_instructions":      ("PA Instructions",            "Pharmacy PA"),
    # Optum-specific fields from 278 Inquiry / Prior Auth API
    "optum_auth_number":           ("Authorization Number",        "Optum Prior Auth (278)"),
    "optum_auth_effective_date":   ("Auth Effective Date",         "Optum Prior Auth (278)"),
    "optum_auth_expiration_date":  ("Auth Expiration Date",        "Optum Prior Auth (278)"),
}

_PVERIFY_OWNED_FIELDS = {
    "patient_full_name","patient_gender","patient_city_state","patient_relationship",
    "verification_type","payer_name","payer_code","plan_name","policy_type","is_hmo",
    "coverage_status","effective_date","termination_date","result_practice_type","location",
    "member_id","group_number","group_name","plan_network_id","plan_number","self_funded",
    "subscriber_rel","in_network_status","npi_in_network","pcp_required","pcp_name",
    "pcp_phone","pcp_start_date","pcp_end_date","service_covered_in","service_covered_out",
    "place_of_service","ums_name","ums_phone","in_net_auth_info","out_net_auth_info",
    "prior_auth_required","is_prior_auth_flag","exception_notes","copay_in_net","copay_out_net",
    "coinsurance_in_net","ded_ind_in_net","ded_ind_out_net","ded_ind_rem_in","ded_ind_rem_out",
    "ded_fam_in_net","ded_fam_out_net","ded_fam_rem_in","ded_fam_rem_out",
    "oop_ind_in_net","oop_ind_out_net","oop_ind_rem_in","oop_ind_rem_out",
    "oop_fam_in_net","oop_fam_out_net","oop_fam_rem_in","oop_fam_rem_out",
}

_CH_OWNED_FIELDS = {
    "pbm_name","bin","pcn","rx_group","formulary_status","tier_level","pa_required_drug",
    "step_therapy","quantity_limits","specialty_pharm_req","specialty_pharm_names",
    "days_supply","refill_limits","annual_benefit_max","pa_required_flag","pa_decision_time",
    "pa_contact_phone","pa_contact_fax","pa_criteria","pa_instructions","coverage_status_supp",
}

_OPTUM_OWNED_FIELDS = {
    # From Eligibility API
    "payer_name","policy_type","plan_name","group_number","rx_group","coverage_status",
    "effective_date","termination_date","copay_in_net","coinsurance_in_net",
    "ded_ind_in_net","ded_ind_rem_in","oop_ind_in_net","oop_ind_rem_in","member_id",
    # From Benefit Check API
    "coverage_status_supp","formulary_status","tier_level","oop_fam_in_net","oop_ind_rem_in",
    "specialty_pharm_req","specialty_pharm_names","days_supply","refill_limits",
    "annual_benefit_max","quantity_limits","pa_required_drug","step_therapy",
    "service_covered_in","optum_deductible_applies",
    # From Prior Auth API (278 Inquiry)
    "is_prior_auth_flag","optum_auth_number","optum_auth_effective_date",
    "optum_auth_expiration_date","pa_criteria","pa_instructions","pa_contact_phone",
    "pa_contact_fax","pa_decision_time","prior_auth_required","ums_name","ums_phone",
}


def _build_combined_payer_list() -> list:
    all_payers = set()
    for p in PVERIFY_PAYERS:
        all_payers.add(p.strip())
    for p in CHANGE_HEALTHCARE_PAYERS:
        all_payers.add(p.title())
    for p in OPTUM_PAYERS:
        all_payers.add(p.title())
    for p in AVAILITY_PAYERS:
        all_payers.add(p.title())
    extras = [
        "Aetna","Cigna","Humana","United Healthcare","Anthem","WellCare",
        "Molina Healthcare","Centene","Kaiser Permanente",
        "BCBS of California","BCBS of Texas","BCBS of Florida","BCBS of New York (Empire)",
        "Medicare Part A and B","EMBLEM HEALTH-EDI","Fidelis Care New York",
        "Healthfirst New York","MetroPlus Health Plan","MVP Health Care",
    ]
    for p in extras:
        all_payers.add(p)
    return sorted(all_payers, key=lambda x: x.upper())

ALL_PAYERS = _build_combined_payer_list()
