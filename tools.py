"""Outils déterministes : toutes les requêtes sont cataloguées et en lecture seule."""
import json, math, re, sqlite3, time
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from config import DB_PATH, DOCS_PATH, LOG_PATH, MAX_ROWS, REFERENCE_DATE
from security import check

def _connection():
    return sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)

def _audit(profile, tool, started, lines, status):
    entry = {"timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "profile": profile,
             "tool": tool, "duration_ms": round((time.perf_counter()-started)*1000, 2), "rows": lines, "status": status}
    with open(LOG_PATH, "a", encoding="utf-8") as handle: handle.write(json.dumps(entry) + "\n")

def _rows(sql, params=()):
    with _connection() as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(sql, params).fetchmany(MAX_ROWS)]

CATALOG = {
 "students_by_promotion": ("students", """SELECT p.intitule, p.niveau, COUNT(e.id) AS etudiants
   FROM promotions p LEFT JOIN etudiants e ON e.promotion_id=p.id GROUP BY p.id ORDER BY p.id"""),
 "incomplete_students": ("students", "SELECT id, promotion_id, dossier_statut FROM etudiants WHERE dossier_statut='pieces manquantes' ORDER BY id"),
 "student_situation": ("students", "SELECT id,promotion_id,mode,date_entree,dossier_statut FROM etudiants WHERE id=?"),
 "student_finance": ("finance", "SELECT id,promotion_id,solde_restant,echeance_prochaine FROM etudiants WHERE solde_restant>0 ORDER BY echeance_prochaine"),
 "contracts_ending": ("staff", "SELECT id,statut,specialite,date_fin_contrat FROM intervenants WHERE date_fin_contrat IS NOT NULL AND date(date_fin_contrat) <= date(?) AND date(date_fin_contrat)>=date(?) ORDER BY date_fin_contrat"),
 "contracts_ended": ("staff", "SELECT id,statut,specialite,date_fin_contrat FROM intervenants WHERE date_fin_contrat IS NOT NULL AND date(date_fin_contrat)<date(?) ORDER BY date_fin_contrat"),
 "hours_not_declared": ("staff", "SELECT intervenant_id,mois,heures_declarees,statut FROM declarations_heures WHERE mois=? AND statut='a_declarer' ORDER BY intervenant_id"),
 "pending_justifications": ("attendance", "SELECT etudiant_id,seance_id,type,justificatif_statut,date_signalement FROM absences WHERE type='absence' AND justificatif_statut='en_attente' ORDER BY date_signalement"),
 "missing_grades": ("grades", "SELECT etudiant_id,module_id,type_eval,date_eval FROM notes WHERE note IS NULL ORDER BY date_eval"),
 "overdue_requests": ("requests", "SELECT id,etudiant_id,type,date_demande,statut FROM demandes WHERE statut='en_cours' AND date(date_demande)<=date(?) ORDER BY date_demande"),
 "late_visits": ("workstudy", "SELECT id,etudiant_id,type,date_debut,visite_tuteur_date FROM alternances WHERE visite_tuteur_date IS NULL AND date(date_debut)<=date(?) ORDER BY date_debut"),
 "cancelled_sessions": ("planning", "SELECT id,module_id,salle_id,date,motif_annulation FROM seances WHERE statut='annulee' ORDER BY date"),
}

def sql_query(profile, query_name, params=()):
    """Exécute exclusivement une requête du catalogue, paramétrée et limitée à 20 lignes."""
    started=time.perf_counter()
    if query_name not in CATALOG: raise ValueError("Requête non autorisée.")
    domain, sql=CATALOG[query_name]; access=check(profile, domain)
    if not access.allowed: _audit(profile,"sql_query",started,0,"denied"); raise PermissionError(access.message)
    try:
        result=_rows(sql, params); _audit(profile,"sql_query",started,len(result),"ok"); return result
    except Exception:
        _audit(profile,"sql_query",started,0,"error"); raise

def _tokens(text): return re.findall(r"[a-zàâçéèêëîïôùûüÿñæœ0-9]+", text.lower())

class DocumentRAG:
    def __init__(self, docs_path=DOCS_PATH):
        self.chunks=[]
        for path in sorted(Path(docs_path).glob("*.md")):
            title="Introduction"; buffer=[]
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.startswith("## "):
                    if buffer: self.chunks.append((path.name,title,"\n".join(buffer)))
                    title=line[3:]; buffer=[]
                elif not line.startswith("# "): buffer.append(line)
            if buffer: self.chunks.append((path.name,title,"\n".join(buffer)))
        self.df=Counter()
        for _,_,text in self.chunks: self.df.update(set(_tokens(text)))
    def search(self, question, threshold=0.08, limit=3):
        q=Counter(_tokens(question)); n=len(self.chunks)
        scores=[]
        for filename,section,text in self.chunks:
            d=Counter(_tokens(text)); terms=set(q)|set(d)
            dot=sum(q[t]*d[t]*(math.log((n+1)/(self.df.get(t,0)+1))+1)**2 for t in terms)
            nq=math.sqrt(sum((q[t]*(math.log((n+1)/(self.df.get(t,0)+1))+1))**2 for t in q))
            nd=math.sqrt(sum((d[t]*(math.log((n+1)/(self.df.get(t,0)+1))+1))**2 for t in d))
            score=dot/(nq*nd) if nq and nd else 0
            if score>=threshold: scores.append({"document":filename,"section":section,"text":text.strip(),"score":round(score,3)})
        return sorted(scores,key=lambda x:x["score"],reverse=True)[:limit]

RAG=DocumentRAG()
def search_docs(profile, question, threshold=0.08):
    started=time.perf_counter(); access=check(profile,"docs")
    if not access.allowed: _audit(profile,"search_docs",started,0,"denied"); raise PermissionError(access.message)
    result=RAG.search(question,threshold); _audit(profile,"search_docs",started,len(result),"ok"); return result

def detect_conflicts(profile, kind="all"):
    access=check(profile,"planning")
    if not access.allowed: raise PermissionError(access.message)
    started=time.perf_counter()
    sql="""SELECT s.id,s.date,s.heure_debut,s.heure_fin,s.salle_id,m.intervenant_id,m.intitule
      FROM seances s JOIN modules m ON m.id=s.module_id
      WHERE s.statut!='annulee' ORDER BY s.date,s.heure_debut"""
    rows=_rows(sql) if False else None  # max-limit must not hide diagnostics
    with _connection() as con:
        con.row_factory=sqlite3.Row; rows=[dict(r) for r in con.execute(sql)]
    conflicts=[]
    for i,a in enumerate(rows):
        for b in rows[i+1:]:
            if a["date"]!=b["date"]: continue
            overlap=a["heure_debut"] < b["heure_fin"] and b["heure_debut"] < a["heure_fin"]
            if not overlap: continue
            if kind in ("all","room") and a["salle_id"] and a["salle_id"]==b["salle_id"]:
                conflicts.append({"type":"salle","ids":(a["id"],b["id"]),"date":a["date"],"resource":a["salle_id"]})
            if kind in ("all","staff") and a["intervenant_id"]==b["intervenant_id"]:
                conflicts.append({"type":"intervenant","ids":(a["id"],b["id"]),"date":a["date"],"resource":a["intervenant_id"]})
    _audit(profile,"detect_conflicts",started,len(conflicts),"ok"); return conflicts

def module_averages(profile):
    access=check(profile,"grades")
    if not access.allowed: raise PermissionError(access.message)
    started=time.perf_counter()
    sql="""SELECT n.etudiant_id,n.module_id,ROUND(SUM(n.note*n.coefficient)/SUM(n.coefficient),2) moyenne
           FROM notes n WHERE n.note IS NOT NULL GROUP BY n.etudiant_id,n.module_id ORDER BY moyenne"""
    result=_rows(sql); _audit(profile,"module_averages",started,len(result),"ok"); return result

def draft(profile, subject, recipient="service concerné"):
    if not check(profile,"docs").allowed: raise PermissionError("Accès refusé.")
    return f"BROUILLON — À VALIDER PAR UN HUMAIN\n\nObjet : {subject}\n\nBonjour,\n\nCe message est une proposition de relance concernant {subject}. Merci de vérifier la situation avant tout envoi.\n\nCordialement,\nNEXA — assistant IA (brouillon non envoyé)"

def cancellation_indicator(profile):
    access=check(profile,"planning")
    if not access.allowed: raise PermissionError(access.message)
    with _connection() as con:
        total=con.execute("SELECT count(*) FROM seances").fetchone()[0]; cancelled=con.execute("SELECT count(*) FROM seances WHERE statut='annulee'").fetchone()[0]
    return {"value":round(cancelled*100/total,2),"numerator":cancelled,"denominator":total,"formula":"séances annulées / séances totales × 100","source":"seances"}

