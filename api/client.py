import os
import time
import requests
import json

from .builders import (
    REQUEST_BUILDERS,
    _rnd_id, _new_correlation_id,
    _build_ch_request, _build_availity_request,
    _build_optum_eligibility_request, _build_optum_benefit_check_request,
    _build_optum_prior_auth_request, _build_optum_headers,
    _generate_optum_199_schema,
)
from .parsers import (
    RESPONSE_PARSERS,
    _parse_ch_response, _parse_availity_response,
    _parse_optum_combined_response,
    _EXPLICIT_NULL,
)
from core.routing_engine import determine_primary_source, get_waterfall_sequence
from services.pverify import PVerifyService, _demo_pverify

pv_svc = PVerifyService()

_MOCK_BASE = os.getenv("POSTMAN_MOCK_BASE", "https://86f953c4-dd71-4ca2-805b-8f7003c03955.mock.pstmn.io")

CLEARINGHOUSE_ENDPOINTS = {
    "Change Healthcare": {"url": f"{_MOCK_BASE}/changehealthcare/eligibility", "method": "POST"},
    "Availity":          {"url": f"{_MOCK_BASE}/availity/eligibility",          "method": "POST"},
    # Optum MarketPlace has 3 logical sub-calls — all go to same mock base path,
    # differentiated by X-Optum-Request-Type header in real env.
    "Optum": {
        "url_eligibility":   f"{_MOCK_BASE}/optum/eligibility",
        "url_benefit_check": f"{_MOCK_BASE}/optum/benefitcheck",
        "url_prior_auth":    f"{_MOCK_BASE}/optum/priorauth",
        "method": "POST",
    },
}


def call_clearinghouse(src: str, pv_payload: dict) -> tuple:
    """
    Call one clearinghouse source.
    For Optum, fires three sub-requests (Eligibility, Benefit Check, Prior Auth)
    and merges their parsed fields.
    Returns: (raw_dict, parsed_fields, req_sent, headers_sent, elapsed_ms, error)
    """
    t0 = time.time()

    debug_logs = []
    
    if src == "Optum":
        ep = CLEARINGHOUSE_ENDPOINTS["Optum"]
        debug_logs.append(f"[{'='*40}]\n[Optum Workflow] Starting 3-part API calls...\n")
        try:
            # ── Sub-call 1: Eligibility API ──────────────────────────────────
            elig_req  = _build_optum_eligibility_request(pv_payload)
            elig_hdrs = _build_optum_headers(pv_payload, request_type="eligibility")
            debug_logs.append(f"[Optum 1/3] LOCAL OVERRIDE - generating 199-field Schema natively")
            debug_logs.append(f"[Optum 1/3] Headers: {json.dumps(elig_hdrs)}")
            debug_logs.append(f"[Optum 1/3] Payload: {json.dumps(elig_req)}")
            # Bypass `requests.post(ep["url_eligibility"]...)` and inject schema format directly
            r1_status = 200
            elig_data = _generate_optum_199_schema(elig_req)
            debug_logs.append(f"[Optum 1/3] Response ({r1_status}): {json.dumps(elig_data)[:500]}...\n")

            # ── Sub-call 2: Benefit Check API ────────────────────────────────
            benefit_req  = _build_optum_benefit_check_request(pv_payload)
            benefit_hdrs = _build_optum_headers(pv_payload, request_type="benefitcheck")
            debug_logs.append(f"[Optum 2/3] POST {ep['url_benefit_check']}")
            debug_logs.append(f"[Optum 2/3] Headers: {json.dumps(benefit_hdrs)}")
            debug_logs.append(f"[Optum 2/3] Payload: {json.dumps(benefit_req)}")
            r2 = requests.post(ep["url_benefit_check"], json=benefit_req, headers=benefit_hdrs, timeout=15)
            r2.raise_for_status()
            benefit_data = r2.json()
            debug_logs.append(f"[Optum 2/3] Response ({r2.status_code}): {json.dumps(benefit_data)[:500]}...\n")

            # ── Sub-call 3: Prior Auth API ───────────────────────────────────
            pa_req  = _build_optum_prior_auth_request(pv_payload)
            pa_hdrs = _build_optum_headers(pv_payload, request_type="priorauth")
            debug_logs.append(f"[Optum 3/3] POST {ep['url_prior_auth']}")
            debug_logs.append(f"[Optum 3/3] Headers: {json.dumps(pa_hdrs)}")
            debug_logs.append(f"[Optum 3/3] Payload: {json.dumps(pa_req)}")
            r3 = requests.post(ep["url_prior_auth"], json=pa_req, headers=pa_hdrs, timeout=15)
            r3.raise_for_status()
            pa_data = r3.json()
            debug_logs.append(f"[Optum 3/3] Response ({r3.status_code}): {json.dumps(pa_data)[:500]}...\n[{'='*40}]\n")

            elapsed = int((time.time() - t0) * 1000)
            raw_combined = {
                "optumEligibility":  elig_data,
                "optumBenefitCheck": benefit_data,
                "optumPriorAuth":    pa_data,
            }
            parsed = _parse_optum_combined_response(elig_data, benefit_data, pa_data)
            return raw_combined, parsed, elig_req, elig_hdrs, elapsed, None, "\n".join(debug_logs)

        except requests.exceptions.Timeout:
            return {}, {}, {}, {}, int((time.time() - t0) * 1000), "Optum request timed out (15s)", "\n".join(debug_logs)
        except requests.exceptions.HTTPError as e:
            return {}, {}, {}, {}, int((time.time() - t0) * 1000), f"Optum HTTP {e.response.status_code}: {e.response.text[:200]}", "\n".join(debug_logs)
        except Exception as e:
            return {}, {}, {}, {}, int((time.time() - t0) * 1000), str(e), "\n".join(debug_logs)

    else:
        ep      = CLEARINGHOUSE_ENDPOINTS[src]
        builder = REQUEST_BUILDERS[src]
        parser  = RESPONSE_PARSERS[src]
        req_body = builder(pv_payload)
        headers  = {"Content-Type": "application/json", "Accept": "application/json"}

        try:
            debug_logs.append(f"\n[{'='*40}]\n[{src} Workflow] POST {ep['url']}")
            debug_logs.append(f"[{src}] Headers: {json.dumps(headers)}")
            debug_logs.append(f"[{src}] Payload: {json.dumps(req_body)}")
            resp    = requests.post(ep["url"], json=req_body, headers=headers, timeout=15)
            elapsed = int((time.time() - t0) * 1000)
            resp.raise_for_status()
            raw     = resp.json()
            debug_logs.append(f"[{src}] Response ({resp.status_code}): {json.dumps(raw)[:500]}...\n[{'='*40}]\n")
            return raw, parser(raw), req_body, headers, elapsed, None, "\n".join(debug_logs)
        except requests.exceptions.Timeout:
            return {}, {}, req_body, headers, int((time.time() - t0) * 1000), "Request timed out (15s)", "\n".join(debug_logs)
        except requests.exceptions.HTTPError as e:
            return {}, {}, req_body, headers, int((time.time() - t0) * 1000), f"HTTP {e.response.status_code}: {e.response.text[:200]}", "\n".join(debug_logs)
        except Exception as e:
            return {}, {}, req_body, headers, int((time.time() - t0) * 1000), str(e), "\n".join(debug_logs)


# ─── PVERIFY WATERFALL CALL ───────────────────────────────────────────────────
def call_pverify_waterfall(pv_payload: dict, form_ctx: dict) -> tuple:
    t0 = time.time()
    try:
        if pv_svc.is_configured():
            raw = pv_svc.check_eligibility(pv_payload)
        else:
            raw = _demo_pverify(form_ctx)
        elapsed = int((time.time() - t0) * 1000)
        fields, _ = pv_svc.parse_response(raw, form_ctx.get("practice_type_label", ""))
        return raw, fields, {}, {}, elapsed, None
    except Exception as e:
        return {}, {}, {}, {}, int((time.time() - t0) * 1000), str(e)


# ─── ROUTING ENGINE ───────────────────────────────────────────────────────────
