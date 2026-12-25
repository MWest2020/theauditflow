"""Management-system topics that claims are labelled with (configuration, not model output)."""

TOPICS: dict[str, str] = {
    "policy_approval": "Policy approval and review",
    "access_review": "Access rights, privileged accounts and access review",
    "backup_retention": "Backup, retention and deletion of data",
    "incident_reporting": "Incident reporting",
    "password_rules": "Password rules",
    "security_awareness": "Security awareness",
    "risk_assessment": "Risk assessment",
    "management_review": "Management review",
    "supplier_management": "Supplier management",
    "cryptography": "Cryptography",
    "logging": "Logging and monitoring",
    "continuity": "ICT continuity",
    "secure_development": "Secure development",
    "complaint_handling": "Complaint handling",
    "quality_objectives": "Quality objectives",
    "competence": "Competence and qualifications",
    "document_control": "Document control",
    "customer_satisfaction": "Customer satisfaction",
    "internal_audit": "Internal audit",
    "nonconforming_output": "Faulty or damaged deliveries",
    "personal_data": "Personal data and data subject rights",
    "data_location": "Data location and transfers",
    "vulnerability_management": "Patching and vulnerabilities",
}

# Claims that fit no topic. They are compared with each other as one more group, so a contradiction on a
# subject the list does not name (a customer's own standard has its own subjects) is still looked for.
OTHER = "other"
OTHER_LABEL = "Other subjects"


def topic_label(key: str) -> str:
    return TOPICS.get(key, OTHER_LABEL)


ROLES: dict[str, str] = {
    "management": "Management",
    "security_officer": "Security officer",
    "hr": "HR",
    "it": "IT",
    "process_owner": "Process owner",
    "supplier_manager": "Supplier manager",
    "quality_coordinator": "Quality coordinator",
    "operations": "Operations (planning and drivers)",
}
