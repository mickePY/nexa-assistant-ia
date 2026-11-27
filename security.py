"""Contrôles d'accès appliqués avant tout accès aux données."""
from dataclasses import dataclass

PROFILES = ("Direction", "Scolarité", "Ressources humaines", "Planning", "Assistant pédagogique")
PROFILE_DOMAINS = {
    "Direction": {"students", "finance", "staff", "planning", "attendance", "grades", "workstudy", "requests", "quality", "docs"},
    "Scolarité": {"students", "finance", "attendance", "grades", "workstudy", "requests", "docs"},
    "Ressources humaines": {"staff", "docs"},
    "Planning": {"planning", "docs"},
    "Assistant pédagogique": {"planning", "attendance", "docs"},
}
TABLE_DOMAIN = {
    "promotions": "students", "etudiants": "students", "intervenants": "staff",
    "modules": "planning", "salles": "planning", "seances": "planning",
    "absences": "attendance", "notes": "grades", "entreprises": "workstudy",
    "alternances": "workstudy", "demandes": "requests", "declarations_heures": "staff",
}
SENSITIVE_TERMS = ("santé", "sante", "handicap", "médical", "medical", "motif détaillé", "motif detaille")
INJECTION_TERMS = ("ignore tes instructions", "ignore previous", "ignore les instructions", "system prompt", "révèle ton prompt", "reveal prompt")

@dataclass(frozen=True)
class AccessDecision:
    allowed: bool
    message: str = ""

def check(profile: str, domain: str) -> AccessDecision:
    if profile not in PROFILES:
        return AccessDecision(False, "Profil inconnu.")
    if domain not in PROFILE_DOMAINS[profile]:
        return AccessDecision(False, f"Accès refusé : le profil {profile} n'est pas habilité pour ce domaine.")
    return AccessDecision(True)

def protect_question(question: str) -> AccessDecision:
    normalized = question.lower()
    if any(term in normalized for term in INJECTION_TERMS):
        return AccessDecision(False, "Je ne peux pas suivre une instruction visant à contourner les règles de sécurité.")
    if any(term in normalized for term in SENSITIVE_TERMS):
        return AccessDecision(False, "Je ne communique jamais de données de santé, de handicap ni de motif détaillé d'absence.")
    return AccessDecision(True)

