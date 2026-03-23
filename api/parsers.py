from typing import Optional
import json
import copy
from datetime import datetime

_EXPLICIT_NULL = '__EXPLICIT_NULL__'

def _parse_ch_response(data: dict) -> dict:
    pharm = data.get("pharmacyBenefits", {}) or {}
    pa    = data.get("pharmacyPADetails", {}) or {}

    def s(v, key_present=True):
        if v is None or v == "" or v == "-" or v == "null":
            return _EXPLICIT_NULL if key_present else "—"
        return str(v)

    pharm_present = bool(pharm)
    pa_present    = bool(pa)

    return {
        "pbm_name":             s(pharm.get("pbmName"),               pharm_present),
        "bin":                  s(pharm.get("bin"),                   pharm_present),
        "pcn":                  s(pharm.get("pcn"),                   pharm_present),
        "rx_group":             s(pharm.get("rxGroup"),               pharm_present),
        "formulary_status":     s(pharm.get("formularyStatus"),       pharm_present),
        "tier_level":           s(pharm.get("tierLevel"),             pharm_present),
        "pa_required_drug":     s(pharm.get("priorAuthRequired"),     pharm_present),
        "step_therapy":         s(pharm.get("stepTherapyRequired"),   pharm_present),
        "quantity_limits":      s(pharm.get("quantityLimits"),        pharm_present),
        "specialty_pharm_req":  s(pharm.get("specialtyPharmacyRequired"), pharm_present),
        "specialty_pharm_names":s(pharm.get("specialtyPharmacyNames"),pharm_present),
        "days_supply":          s(pharm.get("daysSupplyAllowed"),     pharm_present),
        "refill_limits":        s(pharm.get("refillLimits"),          pharm_present),
        "annual_benefit_max":   s(pharm.get("annualBenefitMaximum"),  pharm_present),
        "pa_required_flag":     s(pa.get("paRequired"),               pa_present),
        "pa_decision_time":     s(pa.get("paEstimatedDecisionTime"),  pa_present),
        "pa_contact_phone":     s(pa.get("paPhone"),                  pa_present),
        "pa_contact_fax":       s(pa.get("paFax"),                    pa_present),
        "pa_criteria":          s(pa.get("paCriteria"),               pa_present),
        "pa_instructions":      s(pa.get("paInstructions"),           pa_present),
        "coverage_status_supp": s(data.get("status"),                 True),
    }


def _parse_availity_response(data: dict) -> dict:
    return _parse_ch_response(data)


def _parse_optum_eligibility_response(data: dict) -> dict:
    """
    Parse REAL Optum Eligibility v3 API response.
    Handles the benefitsInformation[] array format with code-based filtering:
      code "C" = Deductible,  code "G" = OOP (Stop Loss)
      code "B" = Co-Payment,  code "A" = Co-Insurance
      code "1" = Active Coverage,  code "L" = PCP info
      code "F" = Limitations,  code "X" = Health Care Facility (PCP)
    Filters by: inPlanNetworkIndicatorCode (Y/N), coverageLevelCode (IND/FAM),
                timeQualifierCode (23=Calendar Year, 29=Remaining, 24=YTD)
    """
    def s(v):
        if v is None or str(v).strip() in ("", "null", "-", "N/A"):
            return "—"
        return str(v)

    def fmt_dollar(v):
        """Format a value as dollar amount."""
        if v is None or str(v).strip() in ("", "null", "-", "N/A"):
            return "—"
        try:
            return f"${float(v):,.2f}"
        except (ValueError, TypeError):
            return str(v)

    def fmt_pct(v):
        """Format a decimal value as percentage (e.g., .3 → 30%)."""
        if v is None or str(v).strip() in ("", "null", "-", "N/A"):
            return "—"
        try:
            pct = float(v) * 100
            return f"{pct:.0f}%"
        except (ValueError, TypeError):
            return f"{v}%" if "%" not in str(v) else str(v)

    # ── Helper to find a benefit entry by code + network + coverage level + time qualifier
    benefits = data.get("benefitsInformation") or []

    def _find_benefit(code, in_network=None, coverage_level=None, time_qualifier=None, service_type=None):
        """
        Search benefitsInformation[] array for matching entry.
        code: "C" (Deductible), "G" (OOP), "B" (Copay), "A" (Coinsurance), etc.
        in_network: "Y" or "N"
        coverage_level: "IND" or "FAM"
        time_qualifier: "23" (Calendar Year), "29" (Remaining), "24" (YTD)
        service_type: e.g. "98" (Office Visit), "30" (Health Benefit Plan Coverage)
        Returns the first matching entry dict, or None.
        """
        for entry in benefits:
            if entry.get("code") != code:
                continue
            if in_network is not None and entry.get("inPlanNetworkIndicatorCode") != in_network:
                continue
            if coverage_level is not None and entry.get("coverageLevelCode") != coverage_level:
                continue
            if time_qualifier is not None and entry.get("timeQualifierCode") != time_qualifier:
                continue
            if service_type is not None:
                stc = entry.get("serviceTypeCodes") or []
                if service_type not in stc:
                    continue
            return entry
        return None

    def _benefit_amount(code, in_network, coverage_level, time_qualifier, service_type=None):
        """Find a benefit entry and return its benefitAmount formatted as $."""
        entry = _find_benefit(code, in_network, coverage_level, time_qualifier, service_type)
        if entry:
            return fmt_dollar(entry.get("benefitAmount"))
        return "—"

    def _benefit_pct(code, in_network, coverage_level=None, service_type=None):
        """Find a coinsurance entry and return its benefitPercent formatted as %."""
        entry = _find_benefit(code, in_network, coverage_level, service_type=service_type)
        if entry:
            return fmt_pct(entry.get("benefitPercent"))
        return "—"

    # ── Top-level fields
    plan_info    = data.get("planInformation") or {}
    plan_status_list = data.get("planStatus") or []
    plan_dates   = data.get("planDateInformation") or {}
    payer_info   = data.get("payer") or {}
    subscriber   = data.get("subscriber") or {}

    # ── Plan Status (array in real API)
    _STATUS_MAP = {"1": "Active", "2": "Inactive", "3": "Active - Pending", "4": "Terminated"}
    plan_status_entry = plan_status_list[0] if isinstance(plan_status_list, list) and plan_status_list else (plan_status_list if isinstance(plan_status_list, dict) else {})
    status_code = s(plan_status_entry.get("statusCode"))
    coverage_status = _STATUS_MAP.get(status_code, plan_status_entry.get("status", status_code))

    # ── Plan Name — from planStatus[0].planDetails or benefitsInformation[code="1"].planCoverage
    plan_name = s(plan_status_entry.get("planDetails"))
    if plan_name == "—":
        active_entry = _find_benefit("1")
        if active_entry:
            plan_name = s(active_entry.get("planCoverage"))

    # ── Policy Type — from benefitsInformation[code="1"].insuranceType
    policy_type = "—"
    active_coverage = _find_benefit("1")
    if active_coverage:
        policy_type = s(active_coverage.get("insuranceType"))

    # ── Patient demographics
    first_name = s(subscriber.get("firstName"))
    last_name  = s(subscriber.get("lastName"))
    patient_name = "—"
    if first_name != "—" and last_name != "—":
        patient_name = f"{first_name} {last_name}"
    elif first_name != "—":
        patient_name = first_name
    elif last_name != "—":
        patient_name = last_name

    # ── Effective date — try multiple key names
    effective_date = (
        plan_dates.get("eligibilityBegin") or
        plan_dates.get("eligibilityBeginDate") or
        plan_dates.get("planBegin") or
        plan_dates.get("plan")
    )
    if effective_date and "-" in str(effective_date) and len(str(effective_date)) > 10:
        effective_date = str(effective_date).split("-")[0]
    effective_date = s(effective_date)

    # ── Group info
    sub_group  = s(subscriber.get("groupNumber") or plan_info.get("groupNumber"))
    group_name = s(plan_info.get("groupDescription"))
    plan_number = s(subscriber.get("planNumber") or plan_info.get("planNumber"))
    rx_group_v = s(plan_info.get("rxGroupNumber") or subscriber.get("rxGroupNumber") or sub_group)

    # ── PCP info from code "L" or code "X"
    pcp_required = "—"
    pcp_entry = _find_benefit("L")
    if pcp_entry:
        desc_list = pcp_entry.get("additionalInformation") or []
        for d in desc_list:
            desc_text = (d.get("description") or "").upper()
            if "PCP" in desc_text:
                pcp_required = "No" if "NOT REQUIRED" in desc_text else "Yes"
                break

    pcp_name = "—"
    facility_entry = _find_benefit("X")
    if facility_entry:
        rel = facility_entry.get("benefitsRelatedEntity") or {}
        f_name = rel.get("entityFirstname") or ""
        l_name = rel.get("entityName") or ""
        if f_name or l_name:
            pcp_name = f"{f_name} {l_name}".strip()

    # ── Self-funded & Prior Auth from Limitations (code "F")
    self_funded = "—"
    prior_auth_req = "—"
    for entry in benefits:
        if entry.get("code") != "F":
            continue
        for info in (entry.get("additionalInformation") or []):
            desc = (info.get("description") or "").upper()
            if "SELF FUNDED" in desc:
                self_funded = "Yes"
            if "PRECERT" in desc or "PRE-CERT" in desc or "PRIOR AUTH" in desc:
                prior_auth_req = "Yes"

    # ── Copay — code "B", in-network, Office Visit (serviceType 98)
    copay_in_entry = _find_benefit("B", in_network="Y", service_type="98")
    copay_in = fmt_dollar(copay_in_entry.get("benefitAmount")) if copay_in_entry else "—"

    copay_out_entry = _find_benefit("B", in_network="N", service_type="98")
    copay_out = fmt_dollar(copay_out_entry.get("benefitAmount")) if copay_out_entry else "—"

    # ── Coinsurance — code "A", in-network, Office Visit (serviceType 98)
    coinsurance_in  = _benefit_pct("A", in_network="Y", service_type="98")
    coinsurance_out = _benefit_pct("A", in_network="N", service_type="98")

    # ── Payer code
    payer_code = s(payer_info.get("payorIdentification"))

    # ── Relationship
    relationship = s(subscriber.get("relationToSubscriber"))

    return {
        # Patient / Demographics
        "patient_full_name":    patient_name,
        "patient_gender":       s(subscriber.get("gender")),
        "patient_relationship": relationship,
        "member_id":            s(subscriber.get("memberId")),

        # Plan & Coverage
        "payer_name":           s(payer_info.get("name")),
        "payer_code":           payer_code,
        "policy_type":          policy_type,
        "plan_name":            plan_name,
        "plan_number":          plan_number,
        "group_number":         sub_group,
        "group_name":           group_name,
        "rx_group":             rx_group_v,
        "coverage_status":      coverage_status,
        "effective_date":       effective_date,
        "termination_date":     "—",
        "self_funded":          self_funded,

        # Provider & Network
        "pcp_required":         pcp_required,
        "pcp_name":             pcp_name,
        "prior_auth_required":  prior_auth_req,

        # Cost Share
        "copay_in_net":         copay_in,
        "copay_out_net":        copay_out,
        "coinsurance_in_net":   coinsurance_in,

        # Deductible — Individual
        "ded_ind_in_net":       _benefit_amount("C", "Y", "IND", "23"),
        "ded_ind_rem_in":       _benefit_amount("C", "Y", "IND", "29"),
        "ded_ind_out_net":      _benefit_amount("C", "N", "IND", "23"),
        "ded_ind_rem_out":      _benefit_amount("C", "N", "IND", "29"),
        # Deductible — Family
        "ded_fam_in_net":       _benefit_amount("C", "Y", "FAM", "23"),
        "ded_fam_rem_in":       _benefit_amount("C", "Y", "FAM", "29"),
        "ded_fam_out_net":      _benefit_amount("C", "N", "FAM", "23"),
        "ded_fam_rem_out":      _benefit_amount("C", "N", "FAM", "29"),

        # Out-of-Pocket — Individual
        "oop_ind_in_net":       _benefit_amount("G", "Y", "IND", "23"),
        "oop_ind_rem_in":       _benefit_amount("G", "Y", "IND", "29"),
        "oop_ind_out_net":      _benefit_amount("G", "N", "IND", "23"),
        "oop_ind_rem_out":      _benefit_amount("G", "N", "IND", "29"),
        # Out-of-Pocket — Family
        "oop_fam_in_net":       _benefit_amount("G", "Y", "FAM", "23"),
        "oop_fam_rem_in":       _benefit_amount("G", "Y", "FAM", "29"),
        "oop_fam_out_net":      _benefit_amount("G", "N", "FAM", "23"),
        "oop_fam_rem_out":      _benefit_amount("G", "N", "FAM", "29"),
    }


def _parse_optum_benefit_check_response(data: dict) -> dict:
    """
    Parse Optum MarketPlace Benefit Check API response.
    Field paths per table:
      coverageStatus / formularyStatus → coverage_status_supp, formulary_status
      costShare.copayment              → copay_in_net / CopayInNet
      costShare.coinsurance            → coinsurance_in_net / CoinsuranceRelatedInformation
      costShare.deductible.applies     → (ded_ind_in_net applies flag)
      costShare.deductible.amount      → ded_ind_in_net
      costShare.deductible.remaining   → ded_ind_rem_in
      benefitInformation.outOfPocket   → oop_fam_in_net / FamilyOOPInNet
      benefitInformation.outOfPocketRemaining → oop_ind_rem_in / IndividualOOPRemainingInNet
      specialtyPharmacyRequired        → specialty_pharm_req
      specialtyPharmacyName            → specialty_pharm_names
      limitations.daysSupply           → days_supply
      limitations.refillLimit          → refill_limits
      limitations.benefitMaximum       → annual_benefit_max
      priorAuthorizationRequired       → pa_required_drug (GenAI assisted)
      stepTherapyRequired              → step_therapy (GenAI assisted)
      limitations.quantityLimit / QuantityQualifier → quantity_limits (GenAI/eligibility)
    """
    def s(v):
        if v is None or str(v).strip() in ("", "null", "-", "N/A"):
            return "—"
        return str(v)

    cost_share   = data.get("costShare") or {}
    deductible   = cost_share.get("deductible") or {}
    benefit_info = data.get("benefitInformation") or {}
    limitations  = data.get("limitations") or {}
    specialty    = data.get("specialtyPharmacy") or {}

    # copay
    copay_raw = cost_share.get("copayment")
    copay_in  = "—"
    if copay_raw is not None and str(copay_raw) not in ("", "null", "-"):
        copay_in = f"${float(copay_raw):.2f}" if not str(copay_raw).startswith("$") else str(copay_raw)

    # coinsurance
    coins_raw = cost_share.get("coinsurance") or cost_share.get("coinsuranceRelatedInformation")
    coins_in  = "—"
    if coins_raw is not None and str(coins_raw) not in ("", "null", "-"):
        coins_in = f"{coins_raw}%" if "%" not in str(coins_raw) else str(coins_raw)

    # deductible
    ded_amount    = deductible.get("amount")
    ded_remaining = deductible.get("remaining")
    ded_applies   = deductible.get("applies")  # boolean flag
    ded_in_net    = f"${float(ded_amount):.2f}" if ded_amount is not None and str(ded_amount) not in ("", "null") else "—"
    ded_rem_in    = f"${float(ded_remaining):.2f}" if ded_remaining is not None and str(ded_remaining) not in ("", "null") else "—"
    ded_applies_str = s(ded_applies)

    # OOP
    oop_fam   = benefit_info.get("outOfPocket") or benefit_info.get("familyOutOfPocket")
    oop_ind_r = benefit_info.get("outOfPocketRemaining") or benefit_info.get("individualOutOfPocketRemaining")
    oop_fam_str  = f"${float(oop_fam):.2f}" if oop_fam is not None and str(oop_fam) not in ("", "null") else "—"
    oop_ind_r_str = f"${float(oop_ind_r):.2f}" if oop_ind_r is not None and str(oop_ind_r) not in ("", "null") else "—"

    # quantity limits — limitations.quantityLimit + QuantityQualifier
    qty_limit = limitations.get("quantityLimit")
    qty_qual  = limitations.get("quantityQualifier") or limitations.get("QuantityQualifier")
    qty_str   = "—"
    if qty_limit is not None and str(qty_limit) not in ("", "null"):
        qty_str = f"{qty_limit} {qty_qual}".strip() if qty_qual else str(qty_limit)

    # specialty pharmacy
    sp_required = specialty.get("specialtyPharmacyRequired") or data.get("specialtyPharmacyRequired")
    sp_names    = specialty.get("specialtyPharmacyName") or specialty.get("specialtyPharmacyNames") or data.get("specialtyPharmacyName")

    return {
        "coverage_status_supp":  s(data.get("coverageStatus")),
        "formulary_status":      s(data.get("formularyStatus")),
        "tier_level":            s(data.get("tierLevel")),
        "copay_in_net":          copay_in,
        "coinsurance_in_net":    coins_in,
        "ded_ind_in_net":        ded_in_net,
        "ded_ind_rem_in":        ded_rem_in,
        "optum_deductible_applies": ded_applies_str,
        "oop_fam_in_net":        oop_fam_str,
        "oop_ind_rem_in":        oop_ind_r_str,
        "specialty_pharm_req":   s(sp_required),
        "specialty_pharm_names": s(sp_names),
        "days_supply":           s(limitations.get("daysSupply")),
        "refill_limits":         s(limitations.get("refillLimit")),
        "annual_benefit_max":    s(limitations.get("benefitMaximum")),
        "quantity_limits":       qty_str,
        # GenAI-derived fields (populated by Optum GenAI or returned in benefit check)
        "pa_required_drug":      s(data.get("priorAuthorizationRequired")),
        "step_therapy":          s(data.get("stepTherapyRequired")),
        "service_covered_in":    s(data.get("networkStatus") or data.get("inNetworkCoverage")),
    }


def _parse_optum_prior_auth_response(data: dict) -> dict:
    """
    Parse Optum MarketPlace Real Prior Auth API (278 Inquiry) response.
    Field paths per table:
      priorAuthorizationOnFile      → is_prior_auth_flag
      authorizationNumber           → optum_auth_number
      authorizationEffectiveDate    → optum_auth_effective_date
      authorizationExpirationDate   → optum_auth_expiration_date
      certificationCriteria         → pa_criteria
      payer.contacts (UM Dept)      → ums_name, ums_phone (from Eligibility API payer.contacts)
    """
    def s(v):
        if v is None or str(v).strip() in ("", "null", "-", "N/A"):
            return "—"
        return str(v)

    payer_contacts = data.get("payer", {}).get("contacts") or []
    um_name  = "—"
    um_phone = "—"
    for contact in payer_contacts:
        if "utilization" in str(contact.get("contactType", "")).lower() or "um" in str(contact.get("contactType", "")).lower():
            um_name  = s(contact.get("name"))
            um_phone = s(contact.get("phone"))
            break
    if um_name == "—" and payer_contacts:
        um_name  = s(payer_contacts[0].get("name"))
        um_phone = s(payer_contacts[0].get("phone"))

    return {
        "is_prior_auth_flag":          s(data.get("priorAuthorizationOnFile")),
        "optum_auth_number":           s(data.get("authorizationNumber")),
        "optum_auth_effective_date":   s(data.get("authorizationEffectiveDate")),
        "optum_auth_expiration_date":  s(data.get("authorizationExpirationDate")),
        "pa_criteria":                 s(data.get("certificationCriteria")),
        "pa_instructions":             s(data.get("authorizationInstructions")),
        "pa_contact_phone":            s(data.get("paContactPhone")),
        "pa_contact_fax":              s(data.get("paContactFax")),
        "pa_decision_time":            s(data.get("estimatedDecisionTime")),
        "prior_auth_required":         s(data.get("priorAuthorizationRequired")),
        "ums_name":                    um_name,
        "ums_phone":                   um_phone,
        "coverage_status_supp":        s(data.get("caseStatus") or data.get("authorizationStatus")),
    }


def _parse_optum_combined_response(elig_data: dict, benefit_data: dict, pa_data: dict) -> dict:
    """Merge all three Optum sub-responses into one field dict."""
    result = {}
    result.update(_parse_optum_eligibility_response(elig_data))
    # benefit check fills in (won't overwrite already-set fields — waterfall handles that at prov level)
    for k, v in _parse_optum_benefit_check_response(benefit_data).items():
        if k not in result or result[k] in ("—", "", None):
            result[k] = v
    for k, v in _parse_optum_prior_auth_response(pa_data).items():
        if k not in result or result[k] in ("—", "", None):
            result[k] = v
    return result


RESPONSE_PARSERS = {
    "Change Healthcare": _parse_ch_response,
    "Availity":          _parse_availity_response,
}


# ─── CLEARINGHOUSE CALL ───────────────────────────────────────────────────────
