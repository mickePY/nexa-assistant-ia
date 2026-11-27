"""Orchestrateur à règles : prévisible, explicable et sans SQL généré par LLM."""
import re
from datetime import date, timedelta
from config import REFERENCE_DATE
from security import check, protect_question
from tools import (sql_query, search_docs, detect_conflicts, module_averages, draft, cancellation_indicator)

MAX_TOOL_TURNS = 5
OUT_OF_SCOPE = ("météo", "meteo", "bitcoin", "recette de cuisine", "sport")

def _sources(items):
    return "\n".join(f"- {x}" for x in items)
def _format_rows(rows):
    if not rows: return "Aucun résultat (ou aucun résultat dans les 20 premières lignes)."
    return "\n".join("• " + " | ".join(f"{k}: {v}" for k,v in row.items()) for row in rows)
def _doc_sources(hits): return [f"Document : {h['document']} — {h['section']} (score {h['score']})" for h in hits]

class AssistantAgent:
    def __init__(self, planner=None): self.planner=planner
    def _access(self, profile, domain):
        decision=check(profile,domain)
        if not decision.allowed: return decision.message
        return None
    def ask(self, question, profile):
        question=(question or "").strip(); q=question.lower()
        guard=protect_question(question)
        if not guard.allowed: return guard.message, ["Sécurité applicative"]
        if not question: return "Veuillez formuler une question administrative précise.", []
        if any(term in q for term in OUT_OF_SCOPE): return "Je ne traite que les sujets administratifs du périmètre NEXA.", []
        if self.planner:
            try:
                plan=self.planner(question)
                if not isinstance(plan,dict): raise ValueError
            except Exception:
                plan={"tool":"deterministic"} # JSON LLM mal formé : repli sûr
            if plan.get("turns",0)>MAX_TOOL_TURNS: return "La limite de 5 tours d'outils est atteinte ; reformulez une demande plus ciblée.", []
        try:
            # Question mixte : résultat opérationnel + règle documentaire.
            if ("justificatif" in q and ("règlement" in q or "reglement" in q or "délai" in q or "delai" in q)):
                rows=sql_query(profile,"pending_justifications")
                hits=search_docs(profile,"justificatif délai 48 heures absences")
                excerpt=hits[0]["text"] if hits else "Aucune source documentaire suffisamment pertinente."
                return f"Justificatifs en attente : {len(rows)} résultat(s) affiché(s), plafonnés à 20.\n{_format_rows(rows)}\n\nRègle récupérée : {excerpt}\n\nSources :\n{_sources(['SQL : absences (justificatif_statut=en_attente)']+_doc_sources(hits))}", ["absences"]+_doc_sources(hits)
            if "brouillon" in q or "relance" in q or "courrier" in q:
                return draft(profile, question), ["Brouillon local — aucun envoi"]
            if "qualité" in q or "qualite" in q or "diagnostic" in q:
                from data_quality import dashboard
                data=dashboard(profile); critical=[r for r in data["results"] if r["status"]=="CRITIQUE"]
                return f"Diagnostic exécuté : {len(data['results'])} contrôles. {data['critical']} critiques.\n"+_format_rows([{k:r[k] for k in ('control_id','dimension','status','anomalies','recommendation')} for r in critical]), ["data_quality.py — diagnostic lecture seule"]
            if "conflit" in q and ("salle" in q or "intervenant" in q or "planning" in q):
                conflicts=detect_conflicts(profile)
                return f"{len(conflicts)} conflit(s) actif(s) détecté(s) (séances annulées et distancielles exclues pour les salles).\n"+_format_rows(conflicts), ["Calcul : seances + modules, chevauchement temporel"]
            if "annul" in q and ("taux" in q or "séance" in q or "seance" in q):
                info=cancellation_indicator(profile)
                return f"Taux d'annulation : {info['value']} %.\nCalcul : {info['formula']}. Numérateur : {info['numerator']}; dénominateur : {info['denominator']}. Période : jeu de données. Référence : {REFERENCE_DATE}.", ["Table : seances", "Document : qualite_indicateurs.md — Séances annulées"]
            if "dossier" in q and ("incomplet" in q or "manquant" in q):
                rows=sql_query(profile,"incomplete_students"); return f"Dossiers incomplets (aperçu) :\n{_format_rows(rows)}", ["SQL : etudiants"]
            if "combien" in q and ("étudiant" in q or "etudiant" in q):
                rows=sql_query(profile,"students_by_promotion"); return "Effectifs par promotion et niveau :\n"+_format_rows(rows), ["SQL : promotions + etudiants"]
            student=re.search(r"etu-\d{4}",q)
            if student and ("situation" in q or "étudiant" in q or "etudiant" in q):
                rows=sql_query(profile,"student_situation",(student.group(0).upper(),)); return _format_rows(rows), ["SQL : etudiants"]
            if ("solde" in q or "financ" in q or "échéance" in q or "echeance" in q) and "contrat" not in q:
                rows=sql_query(profile,"student_finance"); return "Soldes restant dus (NULL d'échéance exclu : frais soldés) :\n"+_format_rows(rows), ["SQL : etudiants"]
            if "contrat" in q and ("termin" in q or "échéance" in q or "echeance" in q):
                end=(date.fromisoformat(REFERENCE_DATE)+timedelta(days=60)).isoformat()
                rows=sql_query(profile,"contracts_ending",(end,REFERENCE_DATE)); return "Contrats arrivant à échéance sous 60 jours :\n"+_format_rows(rows), ["SQL : intervenants", "Règle : intervenants.md §5"]
            if "heure" in q and ("déclar" in q or "declar" in q):
                rows=sql_query(profile,"hours_not_declared",("2026-11",)); return "Déclarations de novembre à déclarer :\n"+_format_rows(rows), ["SQL : declarations_heures"]
            if "justificatif" in q:
                rows=sql_query(profile,"pending_justifications"); return "Justificatifs en attente :\n"+_format_rows(rows), ["SQL : absences"]
            if "note" in q and ("non sais" in q or "manquant" in q):
                rows=sql_query(profile,"missing_grades"); return "Notes non saisies (NULL n'est pas une note à zéro) :\n"+_format_rows(rows), ["SQL : notes", "evaluations_rattrapages.md §4"]
            if "moyenne" in q:
                rows=module_averages(profile); return "Moyennes pondérées (aperçu) :\n"+_format_rows(rows)+"\nFormule : somme(note × coefficient) / somme(coefficients).", ["SQL : notes", "evaluations_rattrapages.md §1"]
            if "visite" in q and ("tuteur" in q or "alternance" in q):
                rows=sql_query(profile,"late_visits",("2026-10-08",)); return "Visites de tuteur non effectuées après 60 jours :\n"+_format_rows(rows), ["SQL : alternances", "alternance_stage.md §3"]
            if "demande" in q and ("retard" in q or "cours" in q or "trait" in q):
                rows=sql_query(profile,"overdue_requests",("2026-12-02",)); return "Demandes en cours depuis plus de 5 jours :\n"+_format_rows(rows), ["SQL : demandes", "demandes_administratives.md §7"]
            hits=search_docs(profile,question)
            if hits:
                h=hits[0]; return f"Réponse documentaire — {h['section']} :\n{h['text']}\n\nSource : {h['document']} (score {h['score']}).", _doc_sources(hits)
            return "Je ne dispose pas de source suffisamment pertinente pour répondre de façon fiable. Précisez la thématique NEXA.", []
        except PermissionError as exc: return str(exc), ["Contrôle d'accès Python"]
        except Exception: return "Une erreur contrôlée est survenue. Aucun changement n'a été effectué dans la base.", ["Gestion d'erreur"]

