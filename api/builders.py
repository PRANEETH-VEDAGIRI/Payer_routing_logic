import uuid
import random
import string
import json
import os

def _rnd_id(prefix: str, n: int = 5) -> str:
    return prefix + "".join(random.choices(string.digits, k=n))

def _new_correlation_id() -> str:
    return str(uuid.uuid4())

def _generate_optum_199_schema(req: dict) -> dict:
    """
    Auto-generates the full 221-field Optum Eligibility API response schema locally.
    Injects dynamic variables from the request (memberId, names, DOB, NPI) to simulate a real API hit.
    """
    control_num = req.get("controlNumber", _rnd_id("CTRL", 9))
    member_id   = req.get("subscriber", {}).get("memberId", "UNKNOWN")
    f_name      = req.get("subscriber", {}).get("firstName", "JOHN").upper()
    l_name      = req.get("subscriber", {}).get("lastName", "DOE").upper()
    gender      = req.get("subscriber", {}).get("gender", "M")
    dob         = req.get("subscriber", {}).get("dateOfBirth", "19800101")
    npi         = req.get("provider", {}).get("npi", "0000000000")
    org_name    = req.get("provider", {}).get("organizationName", "Medical Provider Inc")
    trading_id  = req.get("tradingPartnerServiceId", "000049")
    svc_codes   = req.get("serviceTypeCodes", ["30"])

    return {
        "meta": {
            "senderId":        "ValueHealth",
            "applicationMode": "sandbox",
            "traceId":         str(uuid.uuid4())
        },
        "controlNumber":            control_num,
        "reassociationKey":         _rnd_id("REK", 10),
        "tradingPartnerServiceId":  trading_id,
        "provider": {
            "providerName":     org_name,
            "entityIdentifier": "Provider",
            "entityType":       "Non-Person Entity",
            "npi":              npi,
            "address": {
                "address1":   "123 Health Way",
                "address2":   "",
                "city":       "Nashville",
                "state":      "TN",
                "postalCode": "37203"
            },
            "aaaErrors": []
        },
        "subscriber": {
            "healthCareDiagnosisCodes": [
                {"diagnosisTypeCode": "BK", "diagnosisCode": "E11.9"}
            ],
            "memberId":     member_id,
            "firstName":    f_name,
            "lastName":     l_name,
            "gender":       gender,
            "entityIdentifier": "Insured or Subscriber",
            "entityType":       "Person",
            "dateOfBirth":  dob,
            "relationToSubscriber": "Self",
            "insuredIndicator":      "Y",
            "maintenanceTypeCode":   "021",
            "maintenanceReasonCode": "28",
            "birthSequenceNumber":   "1",
            "ssn":          "***-**-1234",
            "address": {
                "address1":   "456 Private Dr",
                "city":       "Franklin",
                "state":      "TN",
                "postalCode": "37067"
            },
            "informationStatusCode":            "Latest",
            "employmentStatusCode":             "Active",
            "governmentServiceAffiliationCode": "None",
            "militaryServiceRankCode":          "None",
            "middleName":          "",
            "groupNumber":         "GRP998877",
            "planNumber":          "PLN554433",
            "planNetworkIdNumber": "NET2211",
            "aaaErrors":    [],
            "allAAAErrors": []
        },
        "subscriberTraceNumbers": [
            {
                "traceTypeCode":            "1",
                "traceType":               "Current Transaction Trace Numbers",
                "referenceIdentification": "REF" + member_id,
                "originatingCompanyIdentifier": "OPTUM"
            }
        ],
        "payer": {
            "entityIdentifier":    "Payer",
            "entityType":          "Non-Person Entity",
            "name":                "United Healthcare OptumRx",
            "payorIdentification": "UHC001",
            "contactInformation": {
                "name": "UHC Member Services",
                "contacts": [
                    {"communicationMode": "Telephone",                      "communicationNumber": "1-800-555-1234"},
                    {"communicationMode": "Uniform Resource Locator (URL)", "communicationNumber": "www.uhc.com"}
                ]
            },
            "aaaErrors": []
        },
        "planInformation": {
            "policyNumber":                         "POL-" + member_id,
            "socialSecurityNumber":                 "***-**-1234",
            "submitterIdentificationNumber":        "SUB8877",
            "familyUnitNumber":                     "FAM1",
            "groupNumber":                          "GRP998877",
            "groupDescription":                     "Commercial EPO Plan",
            "planNumber":                           "PLN554433",
            "planNetworkIdNumber":                  "NET2211",
            "federalTaxpayersIdentificationNumber": "TAX123",
            "medicalRecordIdentificationNumber":    "MRN555",
            "patientAccountNumber":                 "PAT999",
            "idCardNumber":                         member_id
        },
        "planDateInformation": {
            "plan":             "20250101-20251231",
            "planBegin":        "20250101",
            "eligibilityEnd":   "20251231",
            "eligibilityBegin": "20250101",
            "service":          "20250101",
            "dateOfLastUpdate": "20250115",
            "eligibility":      "20250101-20251231"
        },
        "planStatus": [
            {
                "statusCode":     "1",
                "status":         "Active Coverage",
                "planDetails":    "Participant is active.",
                "serviceTypeCode":  svc_codes,
                "serviceTypeCodes": svc_codes
            }
        ],
        "benefitsInformation": [
            {
                "code": "1", "name": "Active Coverage",
                "serviceTypeCodes": svc_codes,
                "serviceTypes": ["Health Benefit Plan Coverage"],
                "coverageLevelCode": "IND", "coverageLevel": "Individual",
                "insuranceTypeCode": "PR", "insuranceType": "Preferred Provider Organization (PPO)",
                "inPlanNetworkIndicatorCode": "Y", "inPlanNetworkIndicator": "Yes",
                "authOrCertIndicator": "N",
                "additionalInformation": [{"description": "Participant is active under employer-sponsored group plan."}],
                "benefitsAdditionalInformation": {
                    "planNumber": "PLN554433", "drugFormularyNumber": "FORM001",
                    "planNetworkIdNumber": "NET2211", "groupNumber": "GRP998877",
                    "insurancePolicyNumber": "POL-" + member_id
                },
                "benefitsDateInformation": {
                    "plan": "20250101-20251231", "benefit": "20250101-20251231",
                    "planBegin": "20250101", "benefitBegin": "20250101",
                    "eligibility": "20250101-20251231", "coordinationOfBenefits": "20250101",
                    "admission": "", "admissions": []
                },
                "headerLoopIdentifierCode": "2000C", "trailerLoopIdentifierCode": "2000C",
                "benefitsRelatedEntity": {
                    "entityIdentifier": "Utilization Management Organization",
                    "entityType": "Non-Person Entity",
                    "entityName": "UHC Utilization Management",
                    "address": {"address1": "PO Box 30432", "address2": "", "city": "Salt Lake City", "state": "UT", "postalCode": "84130"},
                    "contactInformation": {
                        "name": "UM Department",
                        "contacts": [
                            {"communicationMode": "Telephone", "communicationNumber": "1-888-866-6705"},
                            {"communicationMode": "Facsimile", "communicationNumber": "1-866-889-8054"}
                        ]
                    },
                    "entityIdentification": "NPI", "entityIdentificationValue": "1234567890",
                    "entityFirstname": "", "entityMiddlename": ""
                },
                "benefitsRelatedEntities": [],
                "eligibilityAdditionalInformation": {"codeListQualifierCode": "ZZ", "industryCode": "30"},
                "eligibilityAdditionalInformationList": [{"codeListQualifierCode": "ZZ", "industryCode": "30"}],
                "benefitsServiceDelivery": []
            },
            {
                "code": "B", "name": "Co-Payment",
                "serviceTypeCodes": svc_codes, "serviceTypes": ["Health Benefit Plan Coverage"],
                "coverageLevelCode": "IND", "coverageLevel": "Individual",
                "timeQualifierCode": "27", "timeQualifier": "Visit",
                "benefitAmount": "30.00",
                "inPlanNetworkIndicatorCode": "Y", "inPlanNetworkIndicator": "Yes",
                "benefitsRelatedEntity": None, "benefitsRelatedEntities": [],
                "eligibilityAdditionalInformation": None, "eligibilityAdditionalInformationList": [],
                "benefitsServiceDelivery": []
            },
            {
                "code": "A", "name": "Co-Insurance",
                "serviceTypeCodes": svc_codes, "serviceTypes": ["Health Benefit Plan Coverage"],
                "coverageLevelCode": "IND", "coverageLevel": "Individual",
                "timeQualifierCode": "23", "timeQualifier": "Calendar Year",
                "benefitPercent": "20",
                "inPlanNetworkIndicatorCode": "Y", "inPlanNetworkIndicator": "Yes",
                "additionalInformation": [{"description": "20% after deductible (in-network)"}],
                "benefitsRelatedEntity": None, "benefitsRelatedEntities": [],
                "eligibilityAdditionalInformation": None, "eligibilityAdditionalInformationList": [],
                "benefitsServiceDelivery": []
            },
            {
                "code": "C", "name": "Deductible",
                "serviceTypeCodes": svc_codes, "serviceTypes": ["Health Benefit Plan Coverage"],
                "coverageLevelCode": "IND", "coverageLevel": "Individual",
                "timeQualifierCode": "23", "timeQualifier": "Calendar Year",
                "benefitAmount": "1500.00",
                "inPlanNetworkIndicatorCode": "Y", "inPlanNetworkIndicator": "Yes",
                "benefitsRelatedEntity": None, "benefitsRelatedEntities": [],
                "eligibilityAdditionalInformation": None, "eligibilityAdditionalInformationList": [],
                "benefitsServiceDelivery": [
                    {
                        "quantityQualifierCode": "CA", "quantityQualifier": "Covered - Actual",
                        "quantity": "850.00", "timePeriodQualifierCode": "23",
                        "timePeriodQualifier": "Calendar Year", "numOfPeriods": "1",
                        "unitForMeasurementCode": "DA", "unitForMeasurementQualifierCode": "DA",
                        "unitForMeasurementQualifier": "Days", "sampleSelectionModulus": ""
                    }
                ]
            },
            {
                "code": "G", "name": "Out of Pocket (Stop Loss)",
                "serviceTypeCodes": svc_codes, "serviceTypes": ["Health Benefit Plan Coverage"],
                "coverageLevelCode": "IND", "coverageLevel": "Individual",
                "timeQualifierCode": "23", "timeQualifier": "Calendar Year",
                "benefitAmount": "5000.00",
                "inPlanNetworkIndicatorCode": "Y", "inPlanNetworkIndicator": "Yes",
                "benefitsRelatedEntity": None, "benefitsRelatedEntities": [],
                "eligibilityAdditionalInformation": None, "eligibilityAdditionalInformationList": [],
                "benefitsServiceDelivery": []
            },
            {
                "code": "G", "name": "Out of Pocket (Stop Loss)",
                "serviceTypeCodes": svc_codes, "serviceTypes": ["Health Benefit Plan Coverage"],
                "coverageLevelCode": "FAM", "coverageLevel": "Family",
                "timeQualifierCode": "23", "timeQualifier": "Calendar Year",
                "benefitAmount": "10000.00",
                "inPlanNetworkIndicatorCode": "Y", "inPlanNetworkIndicator": "Yes",
                "benefitsRelatedEntity": None, "benefitsRelatedEntities": [],
                "eligibilityAdditionalInformation": None, "eligibilityAdditionalInformationList": [],
                "benefitsServiceDelivery": []
            }
        ],
        "x12": (
            "ISA*00*          *00*          *ZZ*OPTUM          *ZZ*RECEIVER       "
            "*250101*1200*^*00501*000000001*0*P*:~GS*HB*OPTUM*RECEIVER*20250101*1200*1*X*005010X279A1~ST*271*0001~..."
        ),
        "errors": [],
        "otherSubscribers": [],
        "dependents": [
            {
                "firstName": "JANE", "lastName": l_name, "suffix": "",
                "gender": "F", "entityType": "Person", "dateOfBirth": "20050615",
                "informationStatusCode": "Latest", "employmentStatusCode": "Full-time Student",
                "governmentServiceAffiliationCode": "None", "militaryServiceRankCode": "None",
                "relationToSubscriber": "Child", "relationToSubscriberCode": "19",
                "insuredIndicator": "Y", "maintenanceTypeCode": "021", "maintenanceReasonCode": "28",
                "groupNumber": "GRP998877", "planNumber": "PLN554433",
                "address": {"address1": "456 Private Dr", "city": "Franklin", "state": "TN", "postalCode": "37067"}
            }
        ]
    }

def _build_ch_request(pv_payload: dict) -> dict:
    sub = pv_payload.get("subscriber", {})
    prv = pv_payload.get("provider", {})
    return {
        "payerCode": pv_payload.get("payerCode", ""),
        "subscriber": {
            "firstName": sub.get("firstName", ""), "lastName": sub.get("lastName", ""),
            "dateOfBirth": sub.get("dob", ""), "memberId": sub.get("memberID", ""),
        },
        "provider": {"npi": prv.get("npi", "")},
        "serviceType": "Pharmacy",
        "doS_StartDate": pv_payload.get("doS_StartDate", ""),
        "doS_EndDate": pv_payload.get("doS_EndDate", ""),
        "requestSource": "RestAPI",
    }


def _build_availity_request(pv_payload: dict) -> dict:
    sub = pv_payload.get("subscriber", {})
    prv = pv_payload.get("provider", {})
    return {
        "controlNumber": _rnd_id("AVI", 9),
        "tradingPartnerId": pv_payload.get("payerCode", ""),
        "provider": {"npi": prv.get("npi", "")},
        "subscriber": {
            "memberId": sub.get("memberID", ""), "firstName": sub.get("firstName", ""),
            "lastName": sub.get("lastName", ""), "birthDate": sub.get("dob", ""),
        },
        "serviceTypes": ["88"],
        "serviceBeginDate": pv_payload.get("doS_StartDate", ""),
    }


# ─── OPTUM MARKETPLACE API REQUEST BUILDERS ────────────────────────────────────
# Based on Optum MarketPlace API field mapping table.
# Three distinct sub-requests are sent to the Optum mock:
#   1. Eligibility API   → subscriber group, plan info, plan status, dates, cost share, OOP
#   2. Benefit Check API → formulary, specialty pharmacy, copay, coinsurance, deductible, days supply
#   3. Prior Auth API    → PA on file, auth number, auth dates, certification criteria

def _build_optum_eligibility_request(pv_payload: dict) -> dict:
    """
    Real Optum Eligibility v3 API request matching the exact input format:
      controlNumber              <- unique request ID
      tradingPartnerServiceId    <- payer code (e.g., "000049")
      provider.organizationName  <- practice/org name
      provider.npi               <- NPI number
      subscriber.memberId        <- member ID
      subscriber.firstName       <- first name
      subscriber.lastName        <- last name
      subscriber.gender          <- M/F
      subscriber.dateOfBirth     <- YYYYMMDD format
      serviceTypeCodes           <- ["30","98","47"] etc.
    """
    sub = pv_payload.get("subscriber", {})
    prv = pv_payload.get("provider", {})

    # Convert DOB from MM/DD/YYYY to YYYYMMDD format
    dob_raw = sub.get("dob", "")
    dob_formatted = dob_raw
    if dob_raw and "/" in dob_raw:
        try:
            parts = dob_raw.split("/")
            if len(parts) == 3:
                dob_formatted = f"{parts[2]}{parts[0].zfill(2)}{parts[1].zfill(2)}"
        except Exception:
            dob_formatted = dob_raw

    # Build organization name from provider first/last or use a default
    org_name = prv.get("organizationName", "")
    if not org_name:
        f_name = prv.get("firstName", "")
        l_name = prv.get("lastName", "")
        if f_name or l_name:
            org_name = f"{f_name} {l_name}".strip()

    return {
        "controlNumber":           str(uuid.uuid4().hex[:9]),
        "tradingPartnerServiceId": pv_payload.get("payerCode", ""),
        "provider": {
            "organizationName": org_name,
            "npi":              prv.get("npi", ""),
        },
        "subscriber": {
            "memberId":    sub.get("memberID", ""),
            "firstName":   sub.get("firstName", ""),
            "lastName":    sub.get("lastName", ""),
            "gender":      sub.get("gender", ""),
            "dateOfBirth": dob_formatted,
        },
        "serviceTypeCodes": ["30", "98", "47"],
    }

def _build_optum_benefit_check_request(pv_payload: dict) -> dict:
    """
    Optum MarketPlace Benefit Check API request.
    Field mapping from table:
      coverageStatus / formularyStatus   ← returned in response
      costShare.copayment                ← returned in response
      costShare.coinsurance              ← returned in response
      costShare.deductible.*             ← returned in response
      benefitInformation.outOfPocket*    ← returned in response
      limitations.daysSupply             ← returned in response
      limitations.refillLimit            ← returned in response
      limitations.benefitMaximum         ← returned in response
      specialtyPharmacyRequired          ← returned in response
      specialtyPharmacyName              ← returned in response
    """
    sub = pv_payload.get("subscriber", {})
    prv = pv_payload.get("provider", {})
    return {
        "payer": {
            "payerId": pv_payload.get("payerCode", ""),
        },
        "subscriber": {
            "memberId":    sub.get("memberID", ""),
            "firstName":   sub.get("firstName", ""),
            "lastName":    sub.get("lastName", ""),
            "dateOfBirth": sub.get("dob", ""),
            "groupNumber": pv_payload.get("groupNumber", ""),
        },
        "provider": {
            "npi":   prv.get("npi", ""),
            "taxId": pv_payload.get("providerTaxId", ""),
        },
        "drug": {
            "procedureCode":     pv_payload.get("procedureCode", ""),
            "procedureCodeType": pv_payload.get("codeType", "CPT"),
            "diagnosisCode":     pv_payload.get("diagnosisCode", ""),
            "diagnosisCodeType": pv_payload.get("optum_diag_type", "ABK"),
        },
        "serviceDate": {
            "beginDate": pv_payload.get("doS_StartDate", ""),
            "endDate":   pv_payload.get("doS_EndDate", ""),
        },
        "placeOfServiceCode": pv_payload.get("optum_pos_code", "11"),
        "claimType":          pv_payload.get("optum_claim_type", "P"),
        "providerRole":       pv_payload.get("optum_role", "SJ"),
        "correlationId":      _new_correlation_id(),
    }


def _build_optum_prior_auth_request(pv_payload: dict) -> dict:
    """
    Optum MarketPlace Real Prior Auth API (278 Inquiry) request.
    Field mapping from table:
      priorAuthorizationOnFile      ← returned in response
      authorizationNumber           ← returned in response
      authorizationEffectiveDate    ← returned in response
      authorizationExpirationDate   ← returned in response
      certificationCriteria         ← returned in response
    """
    sub = pv_payload.get("subscriber", {})
    prv = pv_payload.get("provider", {})
    return {
        "payer": {
            "payerId": pv_payload.get("payerCode", ""),
        },
        "subscriber": {
            "memberId":    sub.get("memberID", ""),
            "firstName":   sub.get("firstName", ""),
            "lastName":    sub.get("lastName", ""),
            "dateOfBirth": sub.get("dob", ""),
            "groupNumber": pv_payload.get("groupNumber", ""),
        },
        "provider": {
            "npi":          prv.get("npi", ""),
            "taxId":        pv_payload.get("providerTaxId", ""),
            "firstName":    prv.get("firstName", ""),
            "lastName":     prv.get("lastName", ""),
            "providerType": pv_payload.get("optum_provider_type", "Physician"),
        },
        "drug": {
            "procedureCode":     pv_payload.get("procedureCode", ""),
            "procedureCodeType": pv_payload.get("codeType", "CPT"),
            "diagnosisCode":     pv_payload.get("diagnosisCode", ""),
            "diagnosisCodeType": pv_payload.get("optum_diag_type", "ABK"),
        },
        "serviceDate": {
            "beginDate": pv_payload.get("doS_StartDate", ""),
            "endDate":   pv_payload.get("doS_EndDate", ""),
        },
        "correlationId": _new_correlation_id(),
    }


def _build_optum_headers(pv_payload: dict, request_type: str = "eligibility") -> dict:
    """Common headers for all Optum MarketPlace API calls."""
    return {
        "Content-Type":                    "application/json",
        "Accept":                          "application/json",
        "X-Optum-TaxId":                   pv_payload.get("providerTaxId", ""),
        "X-Optum-Request-Type":            request_type,          # eligibility | benefitcheck | priorauth
        "X-Optum-Environment":             os.getenv("OPTUM_ENVIRONMENT", "sandbox"),
        "X-Optum-Consumer-Correlation-Id": _new_correlation_id(),
    }


REQUEST_BUILDERS = {
    "Change Healthcare": _build_ch_request,
    "Availity":          _build_availity_request,
    # Optum uses three sub-builders — handled separately in call_clearinghouse
}


# ─── RESPONSE PARSERS ─────────────────────────────────────────────────────────
