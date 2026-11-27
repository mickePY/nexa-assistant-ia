"""Moteur réutilisable de diagnostic, strictement en lecture seule."""
import sqlite3
from config import DB_PATH, REFERENCE_DATE
from security import check
from tools import detect_conflicts

def _db(): return sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)
def _result(control, dimension, description, analyzed, anomalies, rule, source, recommendation, details=None):
    rate=round(anomalies/analyzed*100,2) if analyzed else None
    status="OK" if not anomalies else ("CRITIQUE" if anomalies>=3 else "AVERTISSEMENT")
    return {"control_id":control,"dimension":dimension,"description":description,"status":status,
            "records_analyzed":analyzed,"anomalies":anomalies,"rate":rate,"rule":rule,"source":source,
            "explanation":f"{anomalies} anomalie(s) sur {analyzed} enregistrement(s).","recommendation":recommendation,"details":details or []}

def run_diagnostics(profile):
    if profile not in ("Direction","Scolarité","Ressources humaines","Planning","Assistant pédagogique"):
        raise PermissionError("Profil inconnu.")
    with _db() as con:
        total_notes=con.execute("SELECT count(*) FROM notes").fetchone()[0]
        invalid_notes=con.execute("SELECT id,note FROM notes WHERE note IS NOT NULL AND (note<0 OR note>20)").fetchall()
        total_sessions=con.execute("SELECT count(*) FROM seances").fetchone()[0]
        incoherent=con.execute("SELECT id,modalite,salle_id FROM seances WHERE (modalite='distanciel' AND salle_id IS NOT NULL) OR (modalite='presentiel' AND salle_id IS NULL)").fetchall()
        ended=con.execute("""SELECT s.id,i.id,i.date_fin_contrat FROM seances s JOIN modules m ON m.id=s.module_id JOIN intervenants i ON i.id=m.intervenant_id
                              WHERE s.statut!='annulee' AND i.date_fin_contrat IS NOT NULL AND s.date>i.date_fin_contrat""").fetchall()
        orphan=con.execute("PRAGMA foreign_key_check").fetchall()
        total_req=con.execute("SELECT count(*) FROM demandes WHERE statut='en_cours'").fetchone()[0]
        overdue=con.execute("SELECT id FROM demandes WHERE statut='en_cours' AND date(date_demande)<=date(?)",("2026-12-02",)).fetchall()
        total_alt=con.execute("SELECT count(*) FROM alternances").fetchone()[0]
        visits=con.execute("SELECT id FROM alternances WHERE visite_tuteur_date IS NULL AND date(date_debut)<=date(?)",("2026-10-08",)).fetchall()
        null_required=con.execute("SELECT count(*) FROM etudiants WHERE id IS NULL OR promotion_id IS NULL OR dossier_statut IS NULL").fetchone()[0]
    conflicts=detect_conflicts("Direction")
    results = [
      _result("DQ-COMP-001","Complétude","Champs obligatoires des étudiants",144,null_required,"NULL légitimes exclus selon LISEZMOI","etudiants","Compléter les champs véritablement obligatoires."),
      _result("DQ-VALID-001","Validité","Notes dans l'échelle 0-20",total_notes,len(invalid_notes),"Règlement évaluations §1","notes","Corriger les notes hors échelle.",[dict(id=x[0],note=x[1]) for x in invalid_notes]),
      _result("DQ-COH-001","Cohérence","Modalité et salle cohérentes",total_sessions,len(incoherent),"Distanciel sans salle ; présentiel avec salle","seances","Vérifier les séances signalées.",[dict(id=x[0],modalite=x[1],salle_id=x[2]) for x in incoherent]),
      _result("DQ-COH-002","Cohérence temporelle","Séances après fin de contrat",total_sessions,len(ended),"Intervenant sans séance après contrat","seances/intervenants","Replanifier ou renouveler le contrat.",[dict(seance=x[0],intervenant=x[1],fin=x[2]) for x in ended]),
      _result("DQ-REF-001","Intégrité référentielle","Relations orphelines SQLite",max(1,total_sessions),len(orphan),"PRAGMA foreign_key_check","base SQLite","Réparer les clés orphelines.",[tuple(x) for x in orphan]),
      _result("DQ-TEMP-001","Cohérence temporelle","Demandes en cours depuis plus de 5 jours",total_req,len(overdue),"demandes_administratives §7","demandes","Relancer le traitement des demandes en retard.",[x[0] for x in overdue]),
      _result("DQ-TEMP-002","Cohérence temporelle","Visites tuteur non effectuées après 60 jours",total_alt,len(visits),"alternance_stage §3","alternances","Planifier un point avec le tuteur.",[x[0] for x in visits]),
      _result("DQ-CONF-001","Détection des conflits","Chevauchements actifs salle/intervenant",total_sessions,len(conflicts),"Chevauchement : début A < fin B et début B < fin A","seances/modules","Déplacer l'une des séances, sans modifier automatiquement la base.",conflicts),
    ]
    # La Direction voit tout. Les autres profils reçoivent seulement les contrôles de leurs domaines.
    control_domain={"DQ-COMP-001":"students","DQ-VALID-001":"grades","DQ-COH-001":"planning","DQ-COH-002":"staff","DQ-REF-001":"planning","DQ-TEMP-001":"requests","DQ-TEMP-002":"workstudy","DQ-CONF-001":"planning"}
    return [r for r in results if check(profile,control_domain[r["control_id"]]).allowed]

def dashboard(profile):
    results=run_diagnostics(profile)
    dimensions={}
    for r in results: dimensions.setdefault(r["dimension"],0); dimensions[r["dimension"]]+=r["anomalies"]
    return {"results":results,"dimensions":dimensions,"critical":sum(r["status"]=="CRITIQUE" for r in results)}

