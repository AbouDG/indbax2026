"""Rôle 4. La page de chat. Lancer : python app.py puis ouvrir http://localhost:7860"""
import html
from collections import Counter
from pathlib import Path
from urllib.parse import quote
import gradio as gr
from agent import AVERTISSEMENT, LLM_MODEL, LLM_URL, mettre_en_forme, repondre
from rag import Recherche

DOCUMENTS = (Path(__file__).parent / "documents").resolve()
recherche = Recherche()

EXEMPLES = [["Quelles sont les règles du CDD ?", False],
            ["Quel nom porte l'enfant légitime ?", False],
            ["Que disait la loi sur le CDD avant, et que dit-elle maintenant ?", True],
            ["Quelle est la recette du thiéboudienne ?", False]]

PANNEAU_VIDE = "<div class='vide'>Les articles utilisés pour répondre s'afficheront ici, avec leur page dans le PDF.</div>"


def textes_charges():
    """« Code du travail (loi n° 2026-18) : 462 articles », pour chaque texte de articles.jsonl."""
    compte = Counter((a["titre"], a["statut"]) for a in recherche.articles)
    return "".join(f"<span class='texte'>{html.escape(t)} · {n} articles · {html.escape(s)}</span>"
                   for (t, s), n in compte.items())


def lien_pdf(a):
    """Lien qui ouvre le PDF directement à la page de l'article."""
    chemin = (DOCUMENTS / a["fichier"]).as_posix()
    return f"/gradio_api/file={quote(chemin)}#page={a['page']}"


def fiches(res):
    """Le panneau de droite : une fiche par article envoyé au modèle."""
    if not res["sources"]:
        return "<div class='vide'>Aucun article utilisé : la réponse n'est pas dans les textes fournis.</div>"
    alerte = f"<div class='alerte'>⚠️ {html.escape(res['alerte'])}</div>" if res["alerte"] else ""
    cartes = []
    for a in res["sources"]:
        classe = "vigueur" if a["statut"] == "en vigueur" else "abroge"
        extrait = a["texte"][:350] + ("…" if len(a["texte"]) > 350 else "")
        cartes.append(
            f"<div class='fiche'>"
            f"<div class='haut'><b>Article {html.escape(a['article'])}</b>"
            f"<span class='badge {classe}'>{html.escape(a['statut'])}</span></div>"
            f"<div class='titre'>{html.escape(a['titre'])} · page {a['page']}</div>"
            f"<div class='extrait'>{html.escape(extrait)}</div>"
            f"<a href='{lien_pdf(a)}' target='_blank'>Ouvrir le PDF à la page {a['page']} ↗</a></div>")
    return alerte + "".join(cartes)


def envoyer(question, historique, comparer):
    question = (question or "").strip()
    if not question:
        yield "", historique, gr.update()
        return
    historique = (historique or []) + [{"role": "user", "content": question},
                                       {"role": "assistant", "content": "⏳ Je cherche dans les textes…"}]
    yield "", historique, gr.update()
    try:
        res = repondre(question, recherche, comparer)
        historique[-1] = {"role": "assistant", "content": mettre_en_forme(res)}
        yield "", historique, fiches(res)
    except Exception as e:
        historique[-1] = {"role": "assistant", "content":
                          f"Le modèle ne répond pas ({type(e).__name__}). Vérifie que `{LLM_MODEL}` tourne sur `{LLM_URL}`."}
        yield "", historique, gr.update()


THEME = gr.themes.Soft(primary_hue="emerald", secondary_hue="amber", neutral_hue="slate",
                       font=[gr.themes.Font(f) for f in ("system-ui", "Segoe UI", "Arial", "sans-serif")],
                       font_mono=[gr.themes.Font(f) for f in ("Consolas", "monospace")])  # polices du PC, rien à télécharger

CSS = """
.entete {padding: 18px 22px; border-radius: 14px; background: linear-gradient(120deg, #065f46, #047857);
         color: #fff; margin-bottom: 6px;}
.entete h1 {margin: 0; font-size: 1.6rem; color: #fff;}
.entete p {margin: 6px 0 10px; opacity: .92;}
.entete .texte {display: inline-block; margin: 3px 6px 0 0; padding: 3px 10px; border-radius: 999px;
                background: rgba(255,255,255,.16); font-size: .82rem;}
.fiche {border: 1px solid var(--border-color-primary); border-radius: 10px; padding: 10px 12px; margin-bottom: 10px;
        background: var(--block-background-fill);}
.fiche .haut {display: flex; justify-content: space-between; align-items: center;}
.fiche .titre {font-size: .82rem; color: var(--body-text-color-subdued); margin: 2px 0 6px;}
.fiche .extrait {font-size: .86rem; line-height: 1.4; margin-bottom: 6px;}
.fiche a {font-size: .84rem; font-weight: 600;}
.badge {font-size: .72rem; padding: 2px 8px; border-radius: 999px; font-weight: 600;}
.badge.vigueur {background: #d1fae5; color: #065f46;}
.badge.abroge {background: #fef3c7; color: #92400e;}
.alerte {border-left: 4px solid #d97706; background: #fffbeb; color: #78350f; padding: 8px 10px;
         border-radius: 6px; margin-bottom: 10px; font-size: .88rem;}
.vide {color: var(--body-text-color-subdued); font-size: .9rem; padding: 14px 4px;}
.pied {text-align: center; font-size: .82rem; color: var(--body-text-color-subdued); margin-top: 8px;}
"""

with gr.Blocks(title="Assistant juridique sénégalais") as demo:
    gr.HTML(f"<div class='entete'><h1>⚖️ Assistant juridique sénégalais</h1>"
            f"<p>Posez votre question sur le droit du travail ou de la famille. "
            f"Chaque réponse cite ses articles et leur page dans le PDF.</p>{textes_charges()}</div>")
    with gr.Row(equal_height=False):
        with gr.Column(scale=3):
            chat = gr.Chatbot(height=520, show_label=False,
                              placeholder="Posez une question, par exemple : « Quelles sont les règles du CDD ? »")
            with gr.Row():
                question = gr.Textbox(placeholder="Votre question…", show_label=False, scale=5, autofocus=True)
                bouton = gr.Button("Envoyer", variant="primary", scale=1)
            with gr.Row():
                comparer = gr.Checkbox(label="Comparer avec l'ancien texte (abrogé)", value=False)
                effacer = gr.Button("Nouvelle conversation", variant="secondary", size="sm")
            gr.Examples(EXEMPLES, inputs=[question, comparer], label="Exemples")
        with gr.Column(scale=2):
            gr.Markdown("### 📚 Articles consultés")
            sources = gr.HTML(PANNEAU_VIDE)
    gr.HTML(f"<div class='pied'>{html.escape(AVERTISSEMENT)}</div>")

    for evenement in (question.submit, bouton.click):
        evenement(envoyer, [question, chat, comparer], [question, chat, sources])
    effacer.click(lambda: ([], PANNEAU_VIDE), None, [chat, sources])

if __name__ == "__main__":
    demo.launch(theme=THEME, css=CSS, allowed_paths=[str(DOCUMENTS)])
