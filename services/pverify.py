import requests
import json
import time
import uuid
import os
import random
import string
from datetime import date, datetime
from typing import Optional

from api.builders import _rnd_id
class PVerifyService:
    def __init__(self):
        self.auth_url        = os.getenv("PVERIFY_AUTH_URL", "https://api.pverify.com/Token")
        self.elig_url        = os.getenv("PVERIFY_ELIGIBILITY_URL", "https://api.pverify.com/API/EligibilitySummary")
        self.consumer_key    = os.getenv("PVERIFY_CONSUMER_KEY", "")
        self.consumer_secret = os.getenv("PVERIFY_CONSUMER_SECRET", "")
        self.client_api_id   = os.getenv("PVERIFY_CLIENT_API_ID", "")

    def is_configured(self) -> bool:
        return all([self.consumer_key, self.consumer_secret, self.client_api_id])

    def get_token(self) -> str:
        r = requests.post(
            self.auth_url,
            data={"grant_type": "client_credentials", "client_id": self.consumer_key, "client_secret": self.consumer_secret},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=15,
        )
        r.raise_for_status()
        return r.json()["access_token"]

    def check_eligibility(self, payload: dict) -> dict:
        token = self.get_token()
        r = requests.post(
            self.elig_url,
            json=payload,
            headers={"Authorization": f"Bearer {token}", "Client-API-Id": self.client_api_id, "Content-Type": "application/json"},
            timeout=30,
        )
        if not r.ok:
            try:
                err_body = r.json()
            except Exception:
                err_body = r.text[:800]
            raise Exception(f"HTTP {r.status_code} — {err_body}")
        return r.json()

    @staticmethod
    def _val(obj: Optional[dict], key: str = "Value", fallback: str = "—") -> str:
        if obj is None:
            return fallback
        v = obj.get(key, fallback)
        if v is None or v == "" or v == {}:
            return fallback
        return str(v)

    @staticmethod
    def _safe(v, fallback: str = "—") -> str:
        if v is None or v == "" or v == {} or v == []:
            return fallback
        return str(v)

    @staticmethod
    def _coinsurance_pct(care_summary: dict) -> str:
        for key in ["CoInsInNet", "CoInsOutNet"]:
            obj = (care_summary or {}).get(key)
            if isinstance(obj, dict):
                val = obj.get("Value", "")
            else:
                val = obj or ""
            if val and "%" in str(val):
                return str(val)
        return "—"

    @staticmethod
    def _is_prior_auth(service_details: list) -> str:
        for svc in (service_details or []):
            for det in (svc.get("EligibilityDetails") or []):
                if det.get("AuthorizationOrCertificationRequired") == "Yes":
                    return "Yes"
        return "No"

    @staticmethod
    def _places_of_service(service_details: list) -> str:
        places = set()
        for svc in (service_details or []):
            for det in (svc.get("EligibilityDetails") or []):
                pos = det.get("PlaceOfService")
                if pos:
                    places.add(pos)
        return ", ".join(sorted(places)) if places else "—"

    @staticmethod
    def _benefit_messages(service_details: list) -> list:
        msgs = []
        for svc in (service_details or []):
            for det in (svc.get("EligibilityDetails") or []):
                for m in (det.get("Message") or []):
                    if m and m not in msgs:
                        msgs.append(m)
        return msgs

    @staticmethod
    def _practice_type_to_service_name(care_sum_key: Optional[str]) -> Optional[str]:
        mapping = {
            "AnesthesiaSummary": "Anesthesia", "PrimaryCareSummary": "Health Benefit Plan Coverage",
            "SpecialtySummary": "Specialty", "ChiropracticSummary": "Chiropractic",
            "PhysicalTherapySummary": "Physical Therapy", "MentalHealthSummary": "Mental Health",
            "UrgentCareSummary": "Urgent Care", "EmergencyRoomSummary": "Emergency Room",
            "HomeCareServicesSummary": "Home Care",
        }
        return mapping.get(care_sum_key or "")

    def parse_response(self, records: dict, practice_type_label: str) -> tuple:
        plan      = records.get("PlanCoverageSummary") or {}
        pcp_info  = records.get("PCPAuthInfoSummary") or {}
        summary   = records.get("HBPC_Deductible_OOP_Summary") or {}
        misc      = records.get("MiscellaneousInfoSummary") or {}
        dem       = records.get("DemographicInfo") or {}
        sub       = dem.get("Subscriber") or {}
        dep_wrapper = dem.get("Dependent") or {}
        dep         = dep_wrapper.get("DependentInfo") or {} if dep_wrapper else {}
        svc_det     = records.get("ServiceDetails") or []

        is_dependent = records.get("VerificationType", "").lower() == "dependent verification"
        name_block   = dep if is_dependent else sub

        CARE_SUM_KEYS = [
            "PrimaryCareSummary", "SpecialtySummary", "AnesthesiaSummary",
            "ChiropracticSummary", "PhysicalTherapySummary", "MentalHealthSummary",
            "UrgentCareSummary", "EmergencyRoomSummary", "HomeCareServicesSummary",
        ]
        _PTYPE_TO_CARE_KEY = {
            "17": "SpecialtySummary", "pharmacy": "SpecialtySummary", "specialty": "SpecialtySummary",
            "58": "PrimaryCareSummary", "11": "PrimaryCareSummary", "primary": "PrimaryCareSummary",
            "medical": "PrimaryCareSummary", "7": "AnesthesiaSummary", "14": "PhysicalTherapySummary",
            "13": "MentalHealthSummary", "1": "ChiropracticSummary",
        }
        _ptl = str(practice_type_label or "").lower()
        _preferred_care_key = None
        for _k, _v in _PTYPE_TO_CARE_KEY.items():
            if _k in _ptl:
                _preferred_care_key = _v
                break

        care_sum_key = None
        if _preferred_care_key:
            _blk = records.get(_preferred_care_key)
            if _blk and isinstance(_blk, dict) and any(v is not None for v in _blk.values()):
                care_sum_key = _preferred_care_key
        if care_sum_key is None:
            for key in CARE_SUM_KEYS:
                block = records.get(key)
                if block and isinstance(block, dict) and any(v is not None for v in block.values()):
                    care_sum_key = key
                    break
        care_sum = records.get(care_sum_key) or {}

        def _merge_care_val(field_name: str, current_val: str) -> str:
            if current_val not in ("—", "", None):
                return current_val
            for _ck in CARE_SUM_KEYS:
                _b = records.get(_ck) or {}
                _obj = _b.get(field_name)
                if _obj is None:
                    continue
                if isinstance(_obj, dict):
                    _v = _obj.get("Value")
                    if _v not in (None, "", "—"):
                        return str(_v)
                elif str(_obj) not in ("", "—", "None"):
                    return str(_obj)
            return current_val

        def _ident(ident_list: list, type_name: str) -> str:
            for id_item in (ident_list or []):
                if id_item.get("Type", "").lower() == type_name.lower():
                    v = id_item.get("Code") or id_item.get("Name") or ""
                    return self._safe(v)
            return "—"

        sub_idents  = sub.get("Identification") or []
        dep_idents  = (dep.get("Identification") or []) if dep else []
        name_idents = dep_idents if is_dependent else sub_idents

        member_id = _ident(name_idents, "Member ID")
        if member_id in ("—", "01", "04", ""):
            member_id = self._safe(misc.get("MemberID"))
        if member_id in ("—", ""):
            member_id = _ident(name_idents, "ID Card Number")

        group_num  = _ident(name_idents, "Group Number")
        if group_num == "—": group_num = self._safe(plan.get("GroupNumber"))
        group_name = _ident(name_idents, "Group Name")
        if group_name == "—": group_name = self._safe(plan.get("GroupName"))
        plan_net_id = _ident(name_idents, "Plan Network ID Number")
        if plan_net_id == "—": plan_net_id = self._safe(plan.get("PlanNetworkID"))
        plan_num = _ident(name_idents, "Plan Number")
        if plan_num == "—": plan_num = self._safe(plan.get("PlanNumber"))

        raw_full  = name_block.get("FullName") or ""
        raw_first = name_block.get("Firstname") or name_block.get("FirstName") or ""
        raw_last  = name_block.get("Lastname_R") or name_block.get("LastName") or ""
        if not raw_full.strip():
            raw_full = f"{raw_first} {raw_last}".strip()
        full_name = self._safe(raw_full)

        gender = self._safe(name_block.get("Gender_R") or name_block.get("Gender") or plan.get("PatientGender"))
        city   = self._safe(name_block.get("City"))
        state  = self._safe(name_block.get("State"))
        rel    = dep_wrapper.get("Relationship", "—") if (is_dependent and dep_wrapper) else "Subscriber"

        status      = self._safe(plan.get("Status"))
        eff_date    = self._safe(plan.get("EffectiveDate"))
        exp_date    = self._safe(plan.get("ExpiryDate"))
        plan_name   = self._safe(plan.get("PlanName"))
        policy_type = self._safe(plan.get("PolicyType"))
        self_funded = self._safe(plan.get("SelfFundedPlan"))

        pcp_name  = self._safe(pcp_info.get("PrimaryCareProviderName"))
        pcp_phone = self._safe(pcp_info.get("PrimaryCareProviderPhoneNumber"))
        pcp_start = self._safe(pcp_info.get("PCPStartDate"))
        pcp_end   = self._safe(pcp_info.get("PCPEndDate"))

        if pcp_name == "—":
            for svc in svc_det:
                for det in (svc.get("EligibilityDetails") or []):
                    if det.get("EligibilityOrBenefit") == "Primary Care Provider":
                        for ent in (det.get("BenefitEntities") or []):
                            fn = ent.get("Firstname", "")
                            ln = ent.get("Lastname_R", "")
                            if fn or ln:
                                pcp_name = f"{fn} {ln}".strip()
                                break

        pcp_required = "Yes" if pcp_name != "—" else "—"
        in_network   = self._safe(records.get("IsProviderInNetwork"))
        npi_in_net   = self._safe(misc.get("IsNPIInNetwork"))

        prior_auth   = self._is_prior_auth(svc_det)
        pos          = self._places_of_service(svc_det)
        benefit_msgs = self._benefit_messages(svc_det)
        disclaimer   = self._safe(records.get("DisclaimerMessage"))
        is_hmo       = "Yes" if records.get("IsHMOPlan") else "No"
        verification = self._safe(records.get("VerificationType"))
        result_ptype = self._safe(records.get("ResultPracticeType"))
        location     = self._safe(records.get("Location"))
        exception    = self._safe(records.get("ExceptionNotes"))

        _COVERAGE_NORM = {
            "yes": "Covered", "no": "Non-Covered", "covered": "Covered",
            "non-covered": "Non-Covered", "limited": "Limited", "not covered": "Non-Covered",
        }
        raw_in  = self._safe(care_sum.get("ServiceCoveredInNet"))
        raw_out = self._safe(care_sum.get("ServiceCoveredOutNet"))
        raw_in  = _merge_care_val("ServiceCoveredInNet",  raw_in)
        raw_out = _merge_care_val("ServiceCoveredOutNet", raw_out)
        svc_in_net  = _COVERAGE_NORM.get(raw_in.lower(),  raw_in)
        svc_out_net = _COVERAGE_NORM.get(raw_out.lower(), raw_out)

        copay_in  = self._val(care_sum.get("CoPayInNet"))
        copay_out = self._val(care_sum.get("CoPayOutNet"))
        copay_in  = _merge_care_val("CoPayInNet",  copay_in)
        copay_out = _merge_care_val("CoPayOutNet", copay_out)

        practice_svc_name = self._practice_type_to_service_name(care_sum_key)
        for _pass in (1, 2):
            for svc in svc_det:
                svc_name = (svc.get("ServiceName") or "").lower()
                if _pass == 1 and practice_svc_name and practice_svc_name.lower() not in svc_name:
                    continue
                if _pass == 2 and copay_in != "—" and copay_out != "—":
                    break
                for det in (svc.get("EligibilityDetails") or []):
                    benefit = det.get("EligibilityOrBenefit", "")
                    net_ind = det.get("PlanNetworkIndicator", "")
                    amt     = det.get("MonetaryAmount")
                    msgs    = det.get("Message") or []
                    if benefit == "Co-Payment":
                        if net_ind in ("Yes", "Both") and copay_in == "—":
                            if amt is not None:
                                copay_in = "$0.00 (Covered in Full)" if str(amt) == "0" else f"${float(amt):.2f}"
                            if copay_in == "—":
                                for m in msgs:
                                    if "covered in full" in m.lower():
                                        copay_in = "$0.00 (Covered in Full)"
                                        break
                        if net_ind in ("No", "") and copay_out == "—":
                            if amt is not None:
                                copay_out = f"${float(amt):.2f}" if str(amt) != "0" else "$0.00"
                    if benefit == "Non-Covered" and net_ind == "No" and svc_out_net == "—":
                        svc_out_net = "Non-Covered"
                    if benefit == "Active Coverage" and net_ind in ("Yes", "Both", None) and svc_in_net == "—":
                        svc_in_net = "Active"
            if _pass == 1 and (copay_in != "—" or copay_out != "—"):
                break

        coins_in = self._coinsurance_pct(care_sum)
        if coins_in == "—":
            for _ck in CARE_SUM_KEYS:
                _ci = self._coinsurance_pct(records.get(_ck) or {})
                if _ci != "—":
                    coins_in = _ci
                    break

        ums_name  = self._safe(care_sum.get("UMOName"))
        ums_phone = self._safe(care_sum.get("UMOTelephone"))
        if ums_name == "—": ums_name = _merge_care_val("UMOName", "—")
        if ums_phone == "—": ums_phone = _merge_care_val("UMOTelephone", "—")

        in_auth_info  = self._safe(care_sum.get("InNetServiceAuthorizationInfo") or care_sum.get("InNetHBPCAuthorizationInfo"))
        out_auth_info = self._safe(care_sum.get("OutNetServiceAuthorizationInfo") or care_sum.get("OutNetHBPCAuthorizationInfo"))
        if in_auth_info == "—": in_auth_info = _merge_care_val("InNetServiceAuthorizationInfo", "—")
        if out_auth_info == "—": out_auth_info = _merge_care_val("OutNetServiceAuthorizationInfo", "—")

        def dv(path_obj) -> str:
            return self._val(path_obj)

        fields = {
            "patient_full_name": full_name, "patient_gender": gender,
            "patient_city_state": f"{city}, {state}" if city != "—" and state != "—" else self._safe(city or state),
            "patient_relationship": rel, "verification_type": verification,
            "payer_name": self._safe(records.get("PayerName")), "payer_code": self._safe(records.get("PverifyPayerCode")),
            "plan_name": plan_name, "policy_type": policy_type, "is_hmo": is_hmo,
            "coverage_status": status, "effective_date": eff_date,
            "termination_date": exp_date if exp_date != "—" else "No Expiry",
            "result_practice_type": result_ptype, "location": location,
            "member_id": member_id, "group_number": group_num, "group_name": group_name,
            "plan_network_id": plan_net_id, "plan_number": plan_num, "self_funded": self_funded,
            "subscriber_rel": self._safe(plan.get("SubscriberRelationship")),
            "in_network_status": in_network, "npi_in_network": npi_in_net,
            "pcp_required": pcp_required, "pcp_name": pcp_name, "pcp_phone": pcp_phone,
            "pcp_start_date": pcp_start, "pcp_end_date": pcp_end,
            "service_covered_in": svc_in_net, "service_covered_out": svc_out_net,
            "place_of_service": pos, "ums_name": ums_name, "ums_phone": ums_phone,
            "in_net_auth_info": in_auth_info, "out_net_auth_info": out_auth_info,
            "prior_auth_required": prior_auth, "is_prior_auth_flag": self._safe(records.get("IsPriorAuthRequired")),
            "exception_notes": exception, "copay_in_net": copay_in, "copay_out_net": copay_out,
            "coinsurance_in_net": coins_in,
            "ded_ind_in_net": dv(summary.get("IndividualDeductibleInNet")),
            "ded_ind_out_net": dv(summary.get("IndividualDeductibleOutNet")),
            "ded_ind_rem_in": dv(summary.get("IndividualDeductibleRemainingInNet")),
            "ded_ind_rem_out": dv(summary.get("IndividualDeductibleRemainingOutNet")),
            "ded_fam_in_net": dv(summary.get("FamilyDeductibleInNet")),
            "ded_fam_out_net": dv(summary.get("FamilyDeductibleOutNet")),
            "ded_fam_rem_in": dv(summary.get("FamilyDeductibleRemainingInNet")),
            "ded_fam_rem_out": dv(summary.get("FamilyDeductibleRemainingOutNet")),
            "oop_ind_in_net": dv(summary.get("IndividualOOP_InNet")),
            "oop_ind_out_net": dv(summary.get("IndividualOOP_OutNet")),
            "oop_ind_rem_in": dv(summary.get("IndividualOOPRemainingInNet")),
            "oop_ind_rem_out": dv(summary.get("IndividualOOPRemainingOutNet")),
            "oop_fam_in_net": dv(summary.get("FamilyOOPInNet")),
            "oop_fam_out_net": dv(summary.get("FamilyOOPOutNet")),
            "oop_fam_rem_in": dv(summary.get("FamilyOOPRemainingInNet")),
            "oop_fam_rem_out": dv(summary.get("FamilyOOPRemainingOutNet")),
            # Pharmacy fields (default — until CH/Optum/Availity fill them)
            "pbm_name": "—", "bin": "—", "pcn": "—", "rx_group": "—",
            "formulary_status": "—", "tier_level": "—", "pa_required_drug": "—",
            "step_therapy": "—", "quantity_limits": "—", "specialty_pharm_req": "—",
            "specialty_pharm_names": "—", "days_supply": "—", "refill_limits": "—",
            "annual_benefit_max": "—", "pa_required_flag": "—", "pa_decision_time": "—",
            "pa_contact_phone": "—", "pa_contact_fax": "—", "pa_criteria": "—",
            "pa_instructions": "—", "coverage_status_supp": "—",
        }

        extras = {
            "benefit_messages": benefit_msgs, "disclaimer": disclaimer,
            "request_id": self._safe(records.get("RequestID")),
            "details_url": self._safe(records.get("DetailsURL")),
            "care_summary_key": care_sum_key,
        }
        return fields, extras


def _demo_pverify(form: dict) -> dict:
    payer    = form.get("payer_name", "Demo Payer")
    rand_mem = "MBR" + "".join(random.choices(string.digits, k=7))
    rand_grp = "GRP" + "".join(random.choices(string.digits, k=6))
    return {
        "RequestID": random.randint(100000000, 999999999), "APIResponseCode": "0",
        "APIResponseMessage": "Processed", "IsHMOPlan": random.choice([True, False]),
        "PverifyPayerCode": form.get("payer_code", "00001"), "PayerName": payer,
        "VerificationType": "Subscriber Verification",
        "ResultPracticeType": form.get("practice_type_label", "Primary Care (58)"),
        "Location": "NY", "IsProviderInNetwork": random.choice(["Yes", "No", None]),
        "IsPriorAuthRequired": None, "ExceptionNotes": None,
        "DisclaimerMessage": "Summary Objects information is parsed information from the payer and is not guaranteed.",
        "DetailsURL": "https://premium.pverify.com/PremiumAccount/ViewSummaryDetails?elgID=demo",
        "DemographicInfo": {
            "Subscriber": {
                "FullName": f"{form.get('sub_first','')} {form.get('sub_last','')}".strip() or "Demo Patient",
                "Firstname": form.get("sub_first", ""), "Lastname_R": form.get("sub_last", ""),
                "Gender_R": "Unknown", "City": "New York", "State": "NY",
                "Identification": [
                    {"Code": form.get("member_id", rand_mem), "Type": "Member ID"},
                    {"Code": rand_grp, "Type": "Group Number"},
                    {"Code": "DEMO EMPLOYER GROUP", "Type": "Group Name"},
                ],
            },
            "Dependent": None,
        },
        "PlanCoverageSummary": {
            "Status": "Active", "EffectiveDate": "01/01/2025", "ExpiryDate": None,
            "PlanName": f"{payer} PPO", "SelfFundedPlan": None,
            "PolicyType": random.choice(["HMO", "PPO", "EPO"]),
            "GroupNumber": rand_grp, "GroupName": "DEMO EMPLOYER GROUP",
            "PlanNetworkID": "0001", "SubscriberRelationship": "Self", "PlanNumber": _rnd_id("PL"),
        },
        "PCPAuthInfoSummary": {
            "PrimaryCareProviderName": "DR. JOHN SMITH", "PCPStartDate": "01/01/2025",
            "PCPEndDate": None, "PrimaryCareProviderPhoneNumber": "212-555-0100",
        } if random.random() > 0.4 else None,
        "HBPC_Deductible_OOP_Summary": {
            "IndividualDeductibleInNet":          {"Value": "$1,500.00"},
            "IndividualDeductibleOutNet":         {"Value": "$3,000.00"},
            "IndividualDeductibleRemainingInNet": {"Value": "$850.00"},
            "IndividualDeductibleRemainingOutNet":{"Value": "$2,400.00"},
            "FamilyDeductibleInNet":              {"Value": "$3,000.00"},
            "FamilyDeductibleOutNet":             {"Value": "$6,000.00"},
            "FamilyDeductibleRemainingInNet":     {"Value": "$1,800.00"},
            "FamilyDeductibleRemainingOutNet":    {"Value": "$4,200.00"},
            "IndividualOOP_InNet":                {"Value": "$5,000.00"},
            "IndividualOOP_OutNet":               {"Value": "$10,000.00"},
            "IndividualOOPRemainingInNet":        {"Value": "$3,200.00"},
            "IndividualOOPRemainingOutNet":        {"Value": "$8,500.00"},
            "FamilyOOPInNet":                     {"Value": "$10,000.00"},
            "FamilyOOPOutNet":                    None,
            "FamilyOOPRemainingInNet":            {"Value": "$7,000.00"},
            "FamilyOOPRemainingOutNet":           None,
        },
        "MiscellaneousInfoSummary": {
            "MemberID": form.get("member_id", rand_mem),
            "IsNPIInNetwork": random.choice(["Yes", "No", None]),
        },
        "PrimaryCareSummary": {
            "ServiceCoveredInNet": "Yes", "ServiceCoveredOutNet": "Limited",
            "CoPayInNet":  {"Value": f"${random.choice([0, 20, 30, 35, 50])}.00"},
            "CoPayOutNet": {"Value": f"${random.choice([50, 75, 100])}.00"},
            "CoInsInNet":  {"Value": f"{random.choice([0, 10, 20, 25])}%"},
            "UMOName": None, "UMOTelephone": None,
            "InNetServiceAuthorizationInfo": None, "OutNetServiceAuthorizationInfo": None,
        },
        "ServiceDetails": [{
            "ServiceName": "Health Benefit Plan Coverage",
            "EligibilityDetails": [{
                "EligibilityOrBenefit": "Active Coverage", "PlanNetworkIndicator": "Yes",
                "InsuranceType": random.choice(["HMO", "PPO"]),
                "Message": [], "AuthorizationOrCertificationRequired": None, "PlaceOfService": "Office",
            }],
        }],
    }


# ─── MOCK RESPONSE TEMPLATES ──────────────────────────────────────────────────
