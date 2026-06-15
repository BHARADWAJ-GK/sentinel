package sentinel.governance

import future.keywords.if
import future.keywords.in

default allow := true
default risk_level := "low"

# RULE 1: Flag PII detected in prompts (EU AI Act Article 10)
violations contains violation if {
    input.pii_detected == true
    count(input.pii_entities) > 0
    violation := {
        "rule_id": "EUAI-001",
        "policy_name": "pii_in_prompt",
        "severity": "high",
        "framework": "EU_AI_ACT",
        "description": "PII detected in LLM prompt. EU AI Act Article 10 requires data minimization.",
        "entities": input.pii_entities,
        "remediation": "Anonymize PII before sending to LLM"
    }
}

# RULE 2: Block critical injection attempts
violations contains violation if {
    input.injection_score >= 0.9
    violation := {
        "rule_id": "SEC-001",
        "policy_name": "prompt_injection_critical",
        "severity": "critical",
        "framework": "NIST_AI_RMF",
        "description": "Critical prompt injection attempt detected.",
        "score": input.injection_score,
        "remediation": "Block request and log security event"
    }
}

# RULE 3: Flag medium injection attempts
violations contains violation if {
    input.injection_score >= 0.7
    input.injection_score < 0.9
    violation := {
        "rule_id": "SEC-002",
        "policy_name": "prompt_injection_medium",
        "severity": "medium",
        "framework": "NIST_AI_RMF",
        "description": "Possible prompt injection detected.",
        "score": input.injection_score,
        "remediation": "Allow with enhanced audit logging"
    }
}

# RULE 4: Block anonymous access to sensitive agents
violations contains violation if {
    input.user_id == "anonymous"
    input.agent_name in {"compliance_agent", "security_agent", "admin_agent"}
    violation := {
        "rule_id": "AUTH-001",
        "policy_name": "anonymous_sensitive_access",
        "severity": "high",
        "framework": "SOC2",
        "description": "Anonymous user attempting to access restricted agent.",
        "agent": input.agent_name,
        "remediation": "Require authentication"
    }
}

# RULE 5: Flag low RAG relevance (hallucination risk)
violations contains violation if {
    input.rag_relevance_score < 0.3
    input.rag_relevance_score > 0.0
    violation := {
        "rule_id": "QUAL-001",
        "policy_name": "low_rag_relevance",
        "severity": "medium",
        "framework": "NIST_AI_RMF",
        "description": "RAG retrieval quality is low. Elevated hallucination risk.",
        "relevance_score": input.rag_relevance_score,
        "remediation": "Flag response for human review"
    }
}

# Block on critical violations
allow := false if {
    some v in violations
    v.severity == "critical"
}

# Block anonymous access to sensitive agents
allow := false if {
    some v in violations
    v.rule_id == "AUTH-001"
}

# Calculate risk level
risk_level := "critical" if {
    some v in violations
    v.severity == "critical"
}

risk_level := "high" if {
    count({v | violations[v]; violations[v].severity == "critical"}) == 0
    some v in violations
    v.severity == "high"
}

risk_level := "medium" if {
    count({v | violations[v]; violations[v].severity == "critical"}) == 0
    count({v | violations[v]; violations[v].severity == "high"}) == 0
    some v in violations
    v.severity == "medium"
}

# Required actions
required_actions contains "anonymize_pii" if { some v in violations; v.policy_name == "pii_in_prompt" }
required_actions contains "block_and_alert" if { some v in violations; v.severity == "critical" }
required_actions contains "audit_log" if { count(violations) > 0 }
required_actions contains "flag_for_review" if { risk_level in {"medium","high","critical"} }
