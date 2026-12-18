"""Rôle 4. La page de chat. Lancer : python app.py puis ouvrir http://localhost:7860"""
import html
import re
from collections import Counter
from pathlib import Path
from urllib.parse import quote
import gradio as gr
from agent import AVERTISSEMENT, LLM_MODEL, LLM_URL, mettre_en_forme, repondre
from rag import Recherche

DOSSIER = Path(__file__).parent
DOCUMENTS = (DOSSIER / "documents").resolve()
AVATAR = str(DOSSIER / "assets" / "assistant.svg")
recherche = Recherche()

# (étiquette affichée sur la carte, question envoyée)
EXEMPLES = [("💼  Travail", "Quelles sont les règles du CDD ?"),
            ("👪  Famille", "Quel nom porte l'enfant légitime ?"),
            ("🕰️  Avant / maintenant", "Que disait la loi sur le CDD avant, et que dit-elle maintenant ?"),
            ("🚫  Hors sujet", "Quelle est la recette du thiéboudienne ?")]

# Icône « balance » (dessin Lucide, licence ISC)
BALANCE = ("<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.7' "
           "stroke-linecap='round' stroke-linejoin='round'>"
           "<path d='m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z'/>"
           "<path d='m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z'/>"
           "<path d='M7 21h10'/><path d='M12 3v18'/><path d='M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2'/></svg>")
LIVRE = ("<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.6' "
         "stroke-linecap='round' stroke-linejoin='round'>"
         "<path d='M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20'/>"
         "<path d='M9 7h7'/><path d='M9 11h5'/></svg>")


# ---------- Contenu ----------

def textes_charges():
    """Une pastille par texte présent dans articles.jsonl."""
    compte = Counter((a["titre"], a["statut"]) for a in recherche.articles)
    pastilles = []
    for (titre, statut), n in compte.items():
        classe = "vigueur" if statut == "en vigueur" else "abroge"
        pastilles.append(f"<span class='aj-chip'><i class='{classe}'></i><b>{html.escape(titre)}</b>"
                         f"<span>{n} articles · {html.escape(statut)}</span></span>")
    return "".join(pastilles)


def lien_pdf(a):
    """Lien qui ouvre le PDF directement à la page de l'article."""
    return f"/gradio_api/file={quote((DOCUMENTS / a['fichier']).as_posix())}#page={a['page']}"


def sans_entete(texte):
    """« Article 3 Enfant légitime L'enfant… » devient « Enfant légitime L'enfant… »."""
    return re.sub(r"^(?:Article|ARTICLE|Art\.)\s*\S+\s*[.\-–—’:]*\s*", "", texte)


def panneau(contenu, nombre=None):
    titre = "Articles consultés" + (f" <span class='aj-count'>{nombre}</span>" if nombre else "")
    return f"<div class='aj-side-head'>{LIVRE}<span>{titre}</span></div>{contenu}"


PANNEAU_VIDE = panneau(
    f"<div class='aj-empty'><div class='aj-empty-icon'>{BALANCE}</div>"
    "<b>Aucun article pour l'instant</b>"
    "<p>Après chaque réponse, les articles utilisés s'affichent ici avec leur statut, "
    "leur page et un lien vers le PDF officiel.</p></div>")


def fiches(res):
    """Le panneau de droite : une fiche par article envoyé au modèle."""
    if not res["sources"]:
        return panneau("<div class='aj-empty'><b>Aucun article utilisé</b>"
                       "<p>La réponse ne se trouve pas dans les textes chargés : "
                       "l'assistant préfère ne rien inventer.</p></div>")
    alerte = f"<div class='aj-alert'>⚠️ {html.escape(res['alerte'])}</div>" if res["alerte"] else ""
    cartes = []
    for a in res["sources"]:
        classe = "vigueur" if a["statut"] == "en vigueur" else "abroge"
        texte = sans_entete(a["texte"])
        extrait = texte[:260] + ("…" if len(texte) > 260 else "")
        complet = (f"<details><summary>Lire l'article complet</summary><p>{html.escape(texte)}</p></details>"
                   if len(texte) > 260 else "")
        cartes.append(
            f"<article class='aj-card {classe}'>"
            f"<header><span class='aj-num'>Article {html.escape(a['article'])}</span>"
            f"<span class='aj-badge {classe}'>{html.escape(a['statut'])}</span></header>"
            f"<div class='aj-meta'>{html.escape(a['titre'])} · page {a['page']}</div>"
            f"<p class='aj-ext'>{html.escape(extrait)}</p>{complet}"
            f"<a class='aj-open' href='{lien_pdf(a)}' target='_blank'>Ouvrir le PDF · page {a['page']} →</a>"
            f"</article>")
    return panneau(alerte + "".join(cartes), len(res["sources"]))


# ---------- Actions ----------

def envoyer(question, historique, comparer):
    question = (question or "").strip()
    if not question:
        yield "", historique, gr.update()
        return
    historique = (historique or []) + [{"role": "user", "content": question},
                                       {"role": "assistant", "content": "⏳ *Je cherche dans les textes…*"}]
    yield "", historique, gr.update()
    try:
        res = repondre(question, recherche, comparer)
        historique[-1] = {"role": "assistant", "content": mettre_en_forme(res)}
        yield "", historique, fiches(res)
    except Exception as e:
        historique[-1] = {"role": "assistant", "content":
                          f"Le modèle ne répond pas ({type(e).__name__}). Vérifie que `{LLM_MODEL}` tourne sur `{LLM_URL}`."}
        yield "", historique, gr.update()


def choisir_exemple(evt: gr.SelectData):
    return evt.value["text"]


# ---------- Apparence ----------

THEME = gr.themes.Soft(
    primary_hue="emerald", neutral_hue="slate", radius_size="lg",
    font=[gr.themes.Font(f) for f in ("system-ui", "Segoe UI", "Arial", "sans-serif")],
    font_mono=[gr.themes.Font(f) for f in ("Consolas", "monospace")],  # polices du PC, rien à télécharger
).set(
    body_background_fill="#f4f5f0",
    block_background_fill="#ffffff",
    block_border_color="#e4e7df",
    block_shadow="none",
    button_primary_background_fill="#0b6b4f",
    button_primary_background_fill_hover="#09583f",
    button_primary_text_color="#ffffff",
    color_accent_soft="#e3f1ea",
)

CSS = """
:root {--aj-green:#0b6b4f; --aj-green-dark:#07442f; --aj-ink:#14201b; --aj-muted:#5f6b66;
       --aj-line:#e4e7df; --aj-gold:#b98b2c; --aj-serif: Georgia, 'Times New Roman', serif;}
.gradio-container {max-width: 1280px !important; margin: 0 auto !important; padding-top: 0 !important;}
footer {display: none !important;}

/* Bandeau */
.aj-flag {display: flex; height: 5px; border-radius: 0 0 4px 4px; overflow: hidden;}
.aj-flag i {flex: 1;} .aj-flag i:nth-child(1){background:#00853f;} .aj-flag i:nth-child(2){background:#fdef42;}
.aj-flag i:nth-child(3){background:#e31b23;}
.aj-top {display: flex; justify-content: space-between; align-items: center; padding: 18px 4px 8px;}
.aj-brand {display: flex; align-items: center; gap: 12px;}
.aj-logo {width: 42px; height: 42px; border-radius: 12px; background: var(--aj-green); color: #fff;
          display: grid; place-items: center;}
.aj-logo svg {width: 24px; height: 24px;}
.aj-name {font-family: var(--aj-serif); font-size: 1.25rem; font-weight: 700; color: var(--aj-ink); line-height: 1.1;}
.aj-tag {font-size: .78rem; color: var(--aj-muted); letter-spacing: .04em; text-transform: uppercase; margin-top: 2px;}
.aj-pill {font-size: .8rem; color: var(--aj-green-dark); background: #e3f1ea; border: 1px solid #cfe6da;
          padding: 6px 12px; border-radius: 999px; font-weight: 600;}
.aj-hero {padding: 14px 4px 18px;}
.aj-hero h1 {font-family: var(--aj-serif) !important; font-size: 2.1rem !important; line-height: 1.15 !important;
             color: var(--aj-ink) !important; margin: 0 0 8px !important; font-weight: 700 !important;}
.aj-hero h1 em {color: var(--aj-green); font-style: italic;}
.aj-hero p {color: var(--aj-muted) !important; font-size: 1rem !important; max-width: 760px; margin: 0 0 14px !important;}
.aj-chip {display: inline-flex; align-items: center; gap: 8px; margin: 0 8px 8px 0; padding: 7px 14px;
          background: #fff; border: 1px solid var(--aj-line); border-radius: 999px; font-size: .85rem; color: var(--aj-ink);}
.aj-chip i {width: 8px; height: 8px; border-radius: 50%;}
.aj-chip i.vigueur {background: #16a34a;} .aj-chip i.abroge {background: #d97706;}
.aj-chip span {color: var(--aj-muted);}

/* Panneaux */
.aj-panel {background: #fff; border: 1px solid var(--aj-line) !important; border-radius: 18px !important;
           padding: 14px !important; box-shadow: 0 1px 2px rgba(20,32,27,.04), 0 8px 24px -12px rgba(20,32,27,.12);}
.aj-panel .block {border: none !important; box-shadow: none !important;}
#aj-chat {border: none !important;}
#aj-input textarea {font-size: 1rem !important;}
#aj-input {border: 1px solid var(--aj-line) !important; border-radius: 14px !important; background: #fafbf8 !important;}
#aj-input button {background: var(--aj-green) !important; color: #fff !important; border-radius: 10px !important;
                  font-weight: 600 !important; padding: 0 18px !important;}
.aj-options {align-items: center !important; margin-top: 4px;}
.aj-options label span {color: var(--aj-muted) !important; font-size: .9rem !important;}
.aj-reset {max-width: 210px; margin-left: auto;}
.aj-reset button, button.aj-reset {background: transparent !important; border: 1px solid var(--aj-line) !important;
                   color: var(--aj-muted) !important; font-weight: 500 !important;}

/* Accueil du chat */
.aj-welcome {text-align: center; padding: 10px 20px;}
.aj-welcome h3 {font-family: var(--aj-serif); font-size: 1.35rem; color: var(--aj-ink); margin: 6px 0;}
.aj-welcome p {color: var(--aj-muted); margin: 0;}
#aj-chat .placeholder-content {display: flex !important; flex-direction: column !important;
                               justify-content: center !important; gap: 22px !important; height: 100%;}
#aj-chat .examples {display: grid !important; grid-template-columns: 1fr 1fr; gap: 10px !important;
                    max-width: 620px; width: 100%; margin: 0 auto !important; padding: 0 12px !important;}
#aj-chat button.example {border: 1px solid var(--aj-line) !important; background: #fafbf8 !important;
                         border-radius: 14px !important; padding: 12px 14px !important; text-align: left !important;
                         transition: border-color .15s, background .15s, transform .15s; width: 100% !important;
                         max-width: none !important; min-height: 74px;}
#aj-chat button.example:hover {border-color: #9fd3bb !important; background: #f0f8f4 !important; transform: translateY(-1px);}
#aj-chat .placeholder {flex: 0 0 auto !important; height: auto !important; min-height: 0 !important;}
#aj-chat .example-content, #aj-chat .example-text-content {display: block !important; width: 100%;}
#aj-chat .example-text {display: block !important; white-space: pre-line !important; font-size: .9rem !important;
                        color: var(--aj-ink) !important; line-height: 1.45 !important; overflow: visible !important;
                        text-overflow: clip !important; -webkit-line-clamp: unset !important;}
#aj-chat .example-text::first-line {font-size: .74rem; font-weight: 700; color: var(--aj-green);
                                    letter-spacing: .03em; text-transform: uppercase;}
@media (max-width: 640px) {
  .gradio-container {padding: 0 10px !important;}
  .aj-row {flex-direction: column !important;}
  .aj-row > .aj-panel {width: 100% !important; min-width: 0 !important;}
  .aj-panel {padding: 10px !important;}
  .aj-chip {flex-wrap: wrap;}
  #aj-chat .examples {grid-template-columns: 1fr;}
  .aj-hero h1 {font-size: 1.6rem !important;}
  .aj-top .aj-pill {display: none;}
}

/* Panneau des sources */
.aj-side-head {display: flex; align-items: center; gap: 8px; font-weight: 700; color: var(--aj-ink);
               padding: 4px 4px 12px; border-bottom: 1px solid var(--aj-line); margin-bottom: 12px;}
.aj-side-head svg {width: 18px; height: 18px; color: var(--aj-green);}
.aj-count {background: var(--aj-green); color: #fff; border-radius: 999px; font-size: .72rem; padding: 1px 8px; margin-left: 4px;}
.aj-empty {text-align: center; padding: 40px 18px; color: var(--aj-muted);}
.aj-empty b {display: block; color: var(--aj-ink); margin: 10px 0 6px;}
.aj-empty p {font-size: .9rem; line-height: 1.5; margin: 0;}
.aj-empty-icon {width: 54px; height: 54px; margin: 0 auto; border-radius: 16px; background: #e3f1ea;
                color: var(--aj-green); display: grid; place-items: center;}
.aj-empty-icon svg {width: 28px; height: 28px;}
.aj-sources {max-height: 640px; overflow-y: auto;}
.aj-card {border: 1px solid var(--aj-line); border-left: 4px solid #16a34a; border-radius: 12px;
          padding: 12px 14px; margin-bottom: 10px; background: #fff; transition: box-shadow .15s;}
.aj-card:hover {box-shadow: 0 6px 18px -10px rgba(20,32,27,.35);}
.aj-card.abroge {border-left-color: #d97706; background: #fffdf7;}
.aj-card header {display: flex; justify-content: space-between; align-items: center;}
.aj-num {font-family: var(--aj-serif); font-weight: 700; font-size: 1.05rem; color: var(--aj-ink);}
.aj-badge {font-size: .7rem; font-weight: 700; text-transform: uppercase; letter-spacing: .04em;
           padding: 3px 8px; border-radius: 999px;}
.aj-badge.vigueur {background: #dcfce7; color: #166534;} .aj-badge.abroge {background: #fef3c7; color: #92400e;}
.aj-meta {font-size: .8rem; color: var(--aj-muted); margin: 2px 0 8px;}
.aj-ext {font-size: .88rem; line-height: 1.5; color: #2c3a34; margin: 0 0 8px;}
.aj-card details {margin-bottom: 8px;}
.aj-card summary {cursor: pointer; font-size: .82rem; color: var(--aj-green); font-weight: 600;}
.aj-card details p {font-size: .85rem; line-height: 1.55; color: #2c3a34; max-height: 260px; overflow-y: auto;
                    background: #f7f8f5; padding: 10px; border-radius: 8px; margin: 8px 0 0;}
.aj-open {display: inline-block; font-size: .82rem; font-weight: 600; color: var(--aj-green) !important;
          text-decoration: none !important; border: 1px solid #cfe6da; background: #f0f8f4;
          padding: 5px 10px; border-radius: 8px;}
.aj-open:hover {background: #e3f1ea;}
.aj-alert {border: 1px solid #f5d08a; background: #fffbeb; color: #78350f; padding: 10px 12px;
           border-radius: 10px; margin-bottom: 12px; font-size: .86rem;}

/* Pied de page */
.aj-foot {display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; padding: 18px 4px 26px;
          font-size: .82rem; color: var(--aj-muted);}
.aj-foot b {color: #92400e;}
"""

# La page reste en mode clair, même si Windows est en mode sombre.
JS = "() => { document.documentElement.classList.remove('dark'); document.body.classList.remove('dark'); }"

nb_articles = len(recherche.articles)
ACCUEIL = ("<div class='aj-welcome'><h3>Bonjour, quelle est votre question ?</h3>"
           "<p>Écrivez-la simplement, comme vous la poseriez à un juriste. Ou choisissez un exemple :</p></div>")

with gr.Blocks(title="Assistant juridique sénégalais") as demo:
    gr.HTML(
        "<div class='aj-flag'><i></i><i></i><i></i></div>"
        f"<div class='aj-top'><div class='aj-brand'><div class='aj-logo'>{BALANCE}</div>"
        "<div><div class='aj-name'>Assistant juridique</div>"
        "<div class='aj-tag'>Droit sénégalais · Réponses sourcées</div></div></div>"
        f"<span class='aj-pill'>{nb_articles} articles indexés</span></div>"
        "<div class='aj-hero'><h1>Le droit sénégalais, <em>article par article.</em></h1>"
        "<p>Posez votre question en français. L'assistant répond uniquement à partir des textes officiels "
        "ci-dessous, et cite chaque article avec sa page dans le PDF.</p>"
        f"{textes_charges()}</div>")

    with gr.Row(equal_height=False, elem_classes="aj-row"):
        with gr.Column(scale=7, elem_classes="aj-panel"):
            chat = gr.Chatbot(elem_id="aj-chat", height=560, show_label=False, avatar_images=(None, AVATAR),
                              placeholder=ACCUEIL,
                              examples=[{"text": q, "display_text": f"{e}\n{q}"} for e, q in EXEMPLES])
            question = gr.Textbox(elem_id="aj-input", placeholder="Ex. : Combien de temps peut durer une période d'essai ?",
                                  show_label=False, container=False, lines=1, max_lines=4,
                                  submit_btn="Envoyer")
            with gr.Row(elem_classes="aj-options"):
                comparer = gr.Checkbox(label="Comparer avec l'ancien texte (abrogé)", value=False, container=False)
                effacer = gr.Button("↺  Nouvelle conversation", size="sm", elem_classes="aj-reset")
        with gr.Column(scale=5, elem_classes="aj-panel"):
            sources = gr.HTML(PANNEAU_VIDE, elem_classes="aj-sources")

    gr.HTML(f"<div class='aj-foot'><span><b>⚠ {html.escape(AVERTISSEMENT)}</b> "
            "Vérifiez toujours l'article dans le PDF officiel.</span>"
            "<span>Recherche locale dans les textes · Aucune réponse sans source</span></div>")

    question.submit(envoyer, [question, chat, comparer], [question, chat, sources])
    chat.example_select(choisir_exemple, None, question).then(
        envoyer, [question, chat, comparer], [question, chat, sources])
    effacer.click(lambda: ([], PANNEAU_VIDE), None, [chat, sources])

if __name__ == "__main__":
    demo.launch(theme=THEME, css=CSS, js=JS, allowed_paths=[str(DOCUMENTS), str(DOSSIER / "assets")])
