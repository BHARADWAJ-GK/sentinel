package sentinel.compliance

import future.keywords.if
import future.keywords.in

default is_high_risk := false
default eu_ai_act_compliant := true
default nist_compliant := true
default soc2_compliant := true
default audit_required := false

# High-risk AI system classification (EU AI Act Annex III)
is_high_risk := true if {
    input.agent_name in {
        "hiring_agent", "credit_agent", "medical_agent",
        "law_enforcement_agent", "biometric_agent", "education_agent"
    }
}

# EU AI Act Article 13: Transparency for high-risk systems
eu_ai_act_compliant := false if {
    is_high_risk
    not input.context.transparency_disclosure
}

# NIST AI RMF: Model must be identified
nist_compliant := false if { input.model_name == "unknown" }
nist_compliant := false if { input.model_name == "" }

# SOC2 CC6: All actions attributable to an identified actor
soc2_compliant := false if {
    input.user_id == ""
    input.actor_type != "system"
}

# Audit is required for high-risk or PII scenarios
audit_required := true if { is_high_risk }
audit_required := true if { input.pii_detected }
audit_required := true if { count(input.pii_entities) > 0 }
audit_required := true if { input.injection_score > 0.5 }

default all_compliant := false
# Overall compliance check
all_compliant if {
    eu_ai_act_compliant
    nist_compliant
    soc2_compliant
}
