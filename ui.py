"""Interface Gradio du prototype NEXA."""
import os
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")
import gradio as gr
from agent import AssistantAgent
from security import PROFILES
from data_quality import dashboard

agent=AssistantAgent()
CSS=""".gradio-container{max-width:1180px!important;background:#f7f7fb}.hero{background:linear-gradient(120deg,#24104f,#442184);color:white;padding:24px;border-radius:16px}.mint{color:#24c7a3}.card{border:1px solid #e6e3f1;border-radius:12px;padding:12px}footer{display:none}"""
EXAMPLES=[["Combien d'étudiants par promotion ?"],["Quels dossiers sont incomplets ?"],["Quels contrats arrivent à échéance ?"],["Y a-t-il des conflits de salles ou d'intervenants ?"],["Quels justificatifs sont en attente et quel est le délai ?"],["Quelles notes ne sont pas saisies ?"],["Quelles visites de tuteur sont en retard ?"],["Quelles demandes sont en retard ?"]]

def reply(message, history, profile):
    answer,sources=agent.ask(message,profile)
    source_text="\n".join(sources) or "Aucune source"
    history=(history or [])+[{"role":"user","content":message},{"role":"assistant","content":answer+"\n\n**Sources**\n"+source_text}]
    return "",history,source_text
def reset(): return [],""
def quality(profile):
    try:
        data=dashboard(profile)
        table=[[r['control_id'],r['dimension'],r['status'],r['anomalies'],r['recommendation']] for r in data['results']]
        return table, f"{data['critical']} contrôle(s) critique(s). Calculs en lecture seule."
    except PermissionError as e: return [],str(e)

with gr.Blocks(title="NEXA — Assistant administratif") as demo:
    gr.HTML("<div class='hero'><h1>NEXA <span class='mint'>Intelligent Administrative Assistant</span></h1><p>Prototype IA explicable • données fictives • vérifiez toute information importante</p></div>")
    with gr.Tabs():
        with gr.Tab("Assistant administratif"):
            with gr.Row():
                profile=gr.Dropdown(PROFILES,value="Direction",label="Profil simulé (ce n'est pas une authentification réelle)")
                gr.Markdown("L'assistant ne modifie jamais la base et ne réalise aucun envoi automatique.")
            chat=gr.Chatbot(type="messages",height=420,label="Conversation")
            with gr.Row():
                message=gr.Textbox(label="Votre question",placeholder="Ex. Quels justificatifs sont en attente ?",scale=8)
                send=gr.Button("Envoyer",variant="primary",scale=1)
                clear=gr.Button("Réinitialiser",scale=1)
            sources=gr.Textbox(label="Sources utilisées",interactive=False)
            gr.Examples(EXAMPLES,message,label="Questions d'exemple")
            send.click(reply,[message,chat,profile],[message,chat,sources]); message.submit(reply,[message,chat,profile],[message,chat,sources]); clear.click(reset,outputs=[chat,sources])
        with gr.Tab("Qualité des données & Explicabilité"):
            gr.Markdown("Diagnostic reproductible par dimension. Les anomalies sont des suggestions, jamais des corrections automatiques.")
            run=gr.Button("Relancer le diagnostic",variant="primary")
            qtable=gr.Dataframe(headers=["Contrôle","Dimension","Statut","Anomalies","Recommandation"],interactive=False)
            qstatus=gr.Textbox(label="Statut",interactive=False)
            run.click(quality,[profile],[qtable,qstatus])
        with gr.Tab("Documentation et fonctionnement"):
            gr.Markdown("""### Capacités et limites
Cette IA répond à partir de la base SQLite fictive, des documents métier et de calculs déterministes. Les profils sont simulés et les droits sont contrôlés côté Python ; une authentification réelle (SSO) serait indispensable en production. La clé Gemini éventuelle reste dans `GEMINI_API_KEY`, jamais dans le projet. Les brouillons demandent toujours une validation humaine.""")

if __name__=="__main__": demo.launch(server_name="0.0.0.0",server_port=int(os.getenv("PORT", "7860")),css=CSS)

