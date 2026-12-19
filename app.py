"""Rôle 4. La page de chat. Lancer : python app.py puis ouvrir http://localhost:7860"""
import html
import json
import re
import uuid
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
import gradio as gr
from agent import AVERTISSEMENT, LLM_MODEL, LLM_URL, mettre_en_forme, repondre
from rag import Recherche

DOSSIER = Path(__file__).parent
DOCUMENTS = (DOSSIER / "documents").resolve()
HISTORIQUE_FICHIER = DOSSIER / "data" / "historique.json"
AVATAR = str(DOSSIER / "assets" / "assistant.svg")
SCEAU_URL = f"/gradio_api/file={quote((DOSSIER / 'assets' / 'sceau_senegal.png').resolve().as_posix())}"
recherche = Recherche()

# Cartes d'accueil (3 cartes épurées sous la barre de saisie)
CARTES_ACCUEIL = [
    {
        "titre": "Règles du CDD",
        "desc": "Durée maximale, renouvellement et forme écrite.",
        "question": "Quelles sont les règles du CDD ?",
        "comparer": False,
        "icone": (
            "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.75' "
            "stroke-linecap='round' stroke-linejoin='round'>"
            "<path d='M12 3l1.9 4.7L18.5 9.5l-4.6 1.8L12 16l-1.9-4.7L5.5 9.5l4.6-1.8Z'/>"
            "<path d='M5 19l.8 2 .8-2 2-.8-2-.8-.8-2-.8 2-2 .8Z'/></svg>"
        ),
    },
    {
        "titre": "Code de la famille",
        "desc": "Nom de l'enfant légitime, filiation et état civil.",
        "question": "Quel nom porte l'enfant légitime ?",
        "comparer": False,
        "icone": (
            "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.75' "
            "stroke-linecap='round' stroke-linejoin='round'>"
            "<path d='M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2'/>"
            "<circle cx='9' cy='7' r='4'/>"
            "<path d='M22 21v-2a4 4 0 0 0-3-3.87'/>"
            "<path d='M16 3.13a4 4 0 0 1 0 7.75'/></svg>"
        ),
    },
    {
        "titre": "Comparer 1997 vs 2026",
        "desc": "Évolution des règles du CDD entre les deux codes.",
        "question": "Que disait la loi sur le CDD avant, et que dit-elle maintenant ?",
        "comparer": True,
        "icone": (
            "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.75' "
            "stroke-linecap='round' stroke-linejoin='round'>"
            "<path d='M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8'/>"
            "<path d='M3 3v5h5'/><path d='M12 7v5l4 2'/></svg>"
        ),
    },
]

# Icônes SVG
LOGO_MARQUE = f"<img class='aj-seal-sb' src='{SCEAU_URL}' alt='Armoiries du Sénégal' />"
ICONE_SIDEBAR = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.8' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<rect x='3' y='4' width='18' height='16' rx='3'/><path d='M9 4v16'/></svg>"
)
ICONE_CHAT = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.75' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<path d='M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z'/></svg>"
)
ICONE_CHAT_PLEIN = (
    "<svg viewBox='0 0 24 24' fill='currentColor'>"
    "<path d='M20 2H4a2 2 0 0 0-2 2v18l4-4h14a2 2 0 0 0 2-2V4a2 2 0 0 0-2-2z'/></svg>"
)
ICONE_POUBELLE = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.8' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<path d='M3 6h18'/><path d='M8 6V4h8v2'/><path d='M19 6l-1 14H6L5 6'/></svg>"
)
ICONE_LIVRE = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.75' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<path d='M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20'/>"
    "<path d='M9 7h7'/><path d='M9 11h5'/></svg>"
)
ICONE_PLUS = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.9' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<path d='M12 5v14'/><path d='M5 12h14'/></svg>"
)
ICONE_BALANCE = (
    "<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.7' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<path d='m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z'/>"
    "<path d='m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z'/>"
    "<path d='M7 21h10'/><path d='M12 3v18'/><path d='M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2'/></svg>"
)
ORBE_IRIDESCENT = """
<div class="aj-orb-wrap" aria-hidden="true">
  <div class="aj-orb-glow"></div>
  <svg class="aj-orb" viewBox="0 0 96 96" fill="none">
    <defs>
      <radialGradient id="ajFlagShade" cx="35%" cy="28%" r="72%">
        <stop offset="0%" stop-color="#ffffff" stop-opacity="0.34"/>
        <stop offset="55%" stop-color="#ffffff" stop-opacity="0"/>
        <stop offset="100%" stop-color="#091510" stop-opacity="0.22"/>
      </radialGradient>
      <linearGradient id="ajFlagShine" x1="20" y1="14" x2="64" y2="50" gradientUnits="userSpaceOnUse">
        <stop offset="0%" stop-color="#ffffff" stop-opacity="0.62"/>
        <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
      </linearGradient>
      <clipPath id="ajOrbClip"><circle cx="48" cy="48" r="36"/></clipPath>
    </defs>
    <g clip-path="url(#ajOrbClip)">
      <rect x="12" y="12" width="24" height="72" fill="#00853f"/>
      <rect x="36" y="12" width="24" height="72" fill="#fdef42"/>
      <rect x="60" y="12" width="24" height="72" fill="#e31b23"/>
      <polygon points="48,37 50.9,45 59.4,45.2 52.6,50.3 55,58.4 48,53.6 41,58.4 43.4,50.3 36.6,45.2 45.1,45" fill="#00853f"/>
      <circle cx="48" cy="48" r="36" fill="url(#ajFlagShade)"/>
      <ellipse cx="38" cy="28" rx="20" ry="10" transform="rotate(-20 38 28)" fill="url(#ajFlagShine)"/>
    </g>
    <circle cx="48" cy="48" r="35.2" stroke="rgba(255,255,255,0.88)" stroke-width="1.6"/>
  </svg>
</div>
"""


# ---------- Persistance de l'historique ----------

def texte_message(contenu):
    """Extrait le texte brut d'un message Gradio (chaîne ou liste de blocs)."""
    if isinstance(contenu, str):
        return contenu.strip()
    if isinstance(contenu, list):
        morceaux = [b.get("text", "") if isinstance(b, dict) else str(b) for b in contenu]
        return " ".join(morceaux).strip()
    return str(contenu or "").strip()


def replier_articles_md(texte):
    """Convertit un ancien bloc « **Articles consultés** » en accordéon replié par défaut."""
    m = re.search(r"\*\*Articles consultés\*\*\n((?:- .+\n?)+)", texte)
    if not m or "<details>" in texte:
        return texte
    lignes = m.group(1).strip()
    n = len([l for l in lignes.splitlines() if l.strip()])
    bloc = f"<details>\n<summary>Articles consultés ({n})</summary>\n\n{lignes}\n\n</details>\n"
    return texte[:m.start()] + bloc + texte[m.end():]


def normaliser_historique(historique):
    """Normalise les messages en chaînes simples pour la sauvegarde JSON et le rechargement."""
    propre = []
    for m in historique or []:
        if isinstance(m, dict) and "role" in m:
            txt = texte_message(m.get("content", ""))
            if m["role"] == "assistant":
                txt = replier_articles_md(txt)
            propre.append({"role": m["role"], "content": txt})
    return propre


def charger_historique():
    if not HISTORIQUE_FICHIER.exists():
        return []
    try:
        data = json.loads(HISTORIQUE_FICHIER.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            return []
        propre, vus = [], set()
        def _collecter(items):
            for s in items:
                if not isinstance(s, dict):
                    continue
                if isinstance(s.get("id"), list):
                    _collecter(s["id"])
                    if isinstance(s.get("historique"), list) and s["historique"]:
                        propre.append({
                            "id": str(uuid.uuid4())[:8],
                            "titre": str(s.get("titre") or titre_discussion(s["historique"])),
                            "date": str(s.get("date") or ""),
                            "historique": normaliser_historique(s["historique"]),
                            "sources_html": str(s.get("sources_html") or ""),
                        })
                    continue
                sid = s.get("id")
                if isinstance(sid, str) and sid and sid not in vus and isinstance(s.get("titre"), str):
                    vus.add(sid)
                    propre.append(s)
        _collecter(data)
        return propre
    except Exception:
        return []


def sauvegarder_historique(sessions):
    HISTORIQUE_FICHIER.parent.mkdir(parents=True, exist_ok=True)
    HISTORIQUE_FICHIER.write_text(
        json.dumps(sessions[:50], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def date_libelle(iso):
    if not iso:
        return "Récent"
    try:
        dt = datetime.fromisoformat(iso).date()
        diff = (datetime.now().date() - dt).days
        if diff == 0:
            return "Aujourd'hui"
        if diff == 1:
            return "Hier"
        return dt.strftime("%d/%m/%Y")
    except Exception:
        return "Récent"


# ---------- Helpers contenu ----------

TITRES_COURTS = {
    "Code du travail (loi n° 2026-18)": "Travail 2026",
    "Ancien Code du travail (loi n° 97-17)": "Travail 1997 (abrogé)",
    "Code de la famille": "Famille",
    "Code pénal": "Pénal",
    "Code de procédure pénale": "Procédure pénale",
    "Code général des impôts (CGI 2025)": "Impôts (CGI)",
}


def corpus_resume():
    compte = Counter((a["titre"], a["statut"]) for a in recherche.articles)
    if not compte:
        return "<span class='aj-code-chip'>Aucun document</span>"
    puces = []
    for (titre, statut), n in compte.items():
        court = TITRES_COURTS.get(titre, titre)
        info = f"{titre} · {n} articles ({statut})"
        puces.append(f"<span class='aj-code-chip' title='{html.escape(info)}'>{html.escape(court)}</span>")
    return "".join(puces)


def lien_pdf(a):
    return f"/gradio_api/file={quote((DOCUMENTS / a['fichier']).as_posix())}#page={a['page']}"


def sans_entete(texte):
    return re.sub(r"^(?:Article|ARTICLE|Art\.)\s*\S+\s*[.\-–—’:]*\s*", "", texte)


def panneau(contenu, nombre=None):
    badge = f"<span class='aj-count'>{nombre}</span>" if nombre else ""
    return (
        "<div class='aj-side-head'>"
        f"<div class='aj-side-title'>{ICONE_LIVRE}<span>Articles consultés</span>{badge}</div>"
        "<button type='button' class='aj-close-sources' title='Masquer le panneau'>✕</button>"
        "</div>"
        f"{contenu}"
    )


PANNEAU_VIDE = panneau(
    f"<div class='aj-empty'><div class='aj-empty-icon'>{ICONE_BALANCE}</div>"
    "<b>Aucun article pour l'instant</b>"
    "<p>Après chaque réponse juridique, les articles cités s'affichent ici avec leur statut, "
    "leur page et un lien vers le PDF officiel.</p></div>"
)


def fiches(res):
    if not res["sources"]:
        return panneau(
            "<div class='aj-empty'><b>Aucun article cité</b>"
            "<p>Aucun extrait juridique n'a été utilisé pour cette réponse.</p></div>"
        )
    alerte = f"<div class='aj-alert'>⚠️ {html.escape(res['alerte'])}</div>" if res["alerte"] else ""
    cartes = []
    for a in res["sources"]:
        classe = "vigueur" if a["statut"] == "en vigueur" else "abroge"
        texte = sans_entete(a["texte"])
        extrait = texte[:250] + ("…" if len(texte) > 250 else "")
        complet = (
            f"<details><summary>Lire l'article complet</summary><p>{html.escape(texte)}</p></details>"
            if len(texte) > 250 else ""
        )
        cartes.append(
            f"<article class='aj-card {classe}'>"
            f"<header><span class='aj-num'>Article {html.escape(a['article'])}</span>"
            f"<span class='aj-badge {classe}'>{html.escape(a['statut'])}</span></header>"
            f"<div class='aj-meta'>{html.escape(a['titre'])} · page {a['page']}</div>"
            f"<p class='aj-ext'>{html.escape(extrait)}</p>{complet}"
            f"<a class='aj-open' href='{lien_pdf(a)}' target='_blank'>Ouvrir le PDF · page {a['page']} →</a>"
            "</article>"
        )
    return panneau(alerte + "".join(cartes), len(res["sources"]))


def carte_accueil_html(c):
    return (
        "<div class='aj-qcard' role='button' tabindex='0'>"
        f"<div class='aj-qcard-icon'>{c['icone']}</div>"
        f"<div class='aj-qcard-title'>{html.escape(c['titre'])}</div>"
        f"<div class='aj-qcard-desc'>{html.escape(c['desc'])}</div>"
        "</div>"
    )


def titre_discussion(historique):
    for m in historique or []:
        if m.get("role") == "user":
            txt = texte_message(m.get("content", ""))
            return (txt[:32] + "…") if len(txt) > 32 else (txt or "Nouvelle discussion")
    return "Nouvelle discussion"


def compter_sources(sources_html):
    return len(re.findall(r"class='aj-card\b", sources_html or ""))


def rendu_topbar(nb_sources=0):
    badge = f"<span class='aj-top-badge'>{nb_sources}</span>" if nb_sources else ""
    return (
        "<div class='aj-topbar-inner'>"
        "<div class='aj-top-left'>"
        f"<button type='button' class='aj-icon-btn aj-reopen-btn' title='Afficher le menu'>{ICONE_SIDEBAR}</button>"
        f"<div class='aj-top-model'><img class='aj-seal-top' src='{SCEAU_URL}' alt='' /><b>Assistant Juridique</b><span class='aj-top-sep'>·</span>"
        f"<span class='aj-top-sub'>{nb_articles} articles</span></div>"
        f"<div class='aj-code-chips'>{RESEAU_CORPUS}</div>"
        "</div>"
        "<div class='aj-top-actions'>"
        f"<button type='button' class='aj-circle-html-btn' data-action='toggle_sources' title='Articles consultés'>{ICONE_LIVRE}{badge}</button>"
        "</div>"
        "</div>"
    )


def rendu_historique(sessions, session_active):
    """Affiche l'historique persistant groupé par date dans la barre latérale."""
    items = []
    if sessions:
        dernier_groupe = None
        for s in sessions:
            groupe = date_libelle(s.get("date"))
            if groupe != dernier_groupe:
                items.append(f"<div class='aj-hist-section'>{html.escape(groupe)}</div>")
                dernier_groupe = groupe
            actif = s["id"] == session_active
            cls = "aj-hist-item active" if actif else "aj-hist-item"
            ico = ICONE_CHAT_PLEIN if actif else ICONE_CHAT
            nb_msg = sum(1 for m in s.get("historique", []) if m.get("role") == "user")
            items.append(
                f"<div class='aj-hist-row'>"
                f"<button type='button' class='{cls}' data-kind='session' data-id='{html.escape(s['id'])}' title='{html.escape(s['titre'])}'>"
                f"<span class='aj-hist-ico'>{ico}</span>"
                f"<span class='aj-hist-txt'>{html.escape(s['titre'])}</span>"
                f"<span class='aj-hist-meta'>{nb_msg}</span>"
                "</button>"
                f"<button type='button' class='aj-hist-del' data-kind='delete' data-id='{html.escape(s['id'])}' title='Supprimer'>{ICONE_POUBELLE}</button>"
                "</div>"
            )
    else:
        items.append("<div class='aj-hist-empty'>Aucune discussion enregistrée</div>")

    return "".join(items)


# ---------- Actions ----------

def initialiser_page():
    sessions = charger_historique()
    return sessions, rendu_historique(sessions, None), rendu_topbar(0)


def envoyer(question, historique, comparer):
    question = (question or "").strip()
    if not question:
        yield "", historique, gr.update()
        return
    historique = normaliser_historique(historique) + [
        {"role": "user", "content": question},
        {"role": "assistant", "content": "⏳ *Je cherche dans les textes…*"},
    ]
    yield "", historique, gr.update()
    try:
        res = repondre(question, recherche, comparer)
        historique[-1] = {"role": "assistant", "content": mettre_en_forme(res, repliable=True)}
        yield "", historique, fiches(res)
    except Exception as e:
        historique[-1] = {
            "role": "assistant",
            "content": f"Le modèle ne répond pas ({type(e).__name__}). Vérifie que `{LLM_MODEL}` tourne sur `{LLM_URL}`.",
        }
        yield "", historique, gr.update()


def synchroniser_apres_reponse(historique, sources_html, sessions, session_active):
    """Sauvegarde la discussion sur disque, met à jour la barre latérale et le tiroir sources."""
    historique_propre = normaliser_historique(historique)
    a_messages = bool(historique_propre)
    sessions = list(sessions or [])
    if a_messages:
        sid = session_active if isinstance(session_active, str) and session_active else str(uuid.uuid4())[:8]
        titre = titre_discussion(historique_propre)
        maintenant = datetime.now().isoformat(timespec="seconds")
        existant = next((s for s in sessions if s["id"] == sid), None)
        if existant:
            existant["titre"] = titre
            existant["date"] = maintenant
            existant["historique"] = historique_propre
            existant["sources_html"] = sources_html
            sessions = [existant] + [s for s in sessions if s["id"] != sid]
        else:
            sessions.insert(0, {
                "id": sid,
                "titre": titre,
                "date": maintenant,
                "historique": historique_propre,
                "sources_html": sources_html,
            })
        session_active = sid
        sauvegarder_historique(sessions)
    nb_src = compter_sources(sources_html)
    a_sources = nb_src > 0 or "aj-alert" in (sources_html or "")
    ouvrir = a_messages and a_sources
    return (
        gr.update(visible=not a_messages),
        gr.update(visible=not a_messages),
        gr.update(visible=a_messages),
        gr.update(visible=ouvrir),
        ouvrir,
        sessions,
        session_active,
        rendu_historique(sessions, session_active),
        rendu_topbar(nb_src if a_messages else 0),
    )


def nouvelle_discussion(sessions):
    return (
        "",
        gr.update(value=[], visible=False),
        PANNEAU_VIDE,
        gr.update(visible=True),
        gr.update(visible=True),
        gr.update(visible=False),
        False,
        None,
        rendu_historique(sessions, None),
        rendu_topbar(0),
    )


def lancer_carte(idx, historique, comparer):
    c = CARTES_ACCUEIL[idx]
    yield from envoyer(c["question"], historique, c["comparer"] or comparer)


def action_interface(payload, sessions, historique, sources_open, session_active):
    """Gère les actions de la barre latérale (ouvrir, supprimer) et du bandeau haut."""
    payload = (payload or "").strip()
    sessions = list(sessions or [])

    if payload == "ui:toggle_sources":
        nouveau = not bool(sources_open)
        yield (
            gr.update(), gr.update(), gr.update(), gr.update(), gr.update(),
            gr.update(visible=nouveau), nouveau, sessions, session_active,
            gr.update(), gr.update(),
        )
        return

    if payload == "ui:new_chat":
        q, c, s, h, cr, sc, so, sa, hh, tb = nouvelle_discussion(sessions)
        yield q, c, s, h, cr, sc, so, sessions, sa, hh, tb
        return

    if payload.startswith("delete:"):
        sid = payload.split(":", 1)[1]
        sessions = [s for s in sessions if s["id"] != sid]
        sauvegarder_historique(sessions)
        if sid == session_active:
            q, c, s, h, cr, sc, so, sa, hh, tb = nouvelle_discussion(sessions)
            yield q, c, s, h, cr, sc, so, sessions, sa, hh, tb
        else:
            yield (
                gr.update(), gr.update(), gr.update(), gr.update(), gr.update(),
                gr.update(), sources_open, sessions, session_active,
                rendu_historique(sessions, session_active), gr.update(),
            )
        return

    if payload.startswith("session:"):
        sid = payload.split(":", 1)[1]
        cible = next((s for s in sessions if s["id"] == sid), None)
        if cible:
            hist = normaliser_historique(cible.get("historique", []))
            src = cible.get("sources_html") or PANNEAU_VIDE
            nb_src = compter_sources(src)
            a_src = nb_src > 0 or "aj-alert" in src
            yield (
                "",
                gr.update(value=hist, visible=True),
                src,
                gr.update(visible=False),
                gr.update(visible=False),
                gr.update(visible=a_src),
                a_src,
                sessions,
                sid,
                rendu_historique(sessions, sid),
                rendu_topbar(nb_src),
            )
            return


# ---------- Apparence ----------

THEME = gr.themes.Soft(
    primary_hue="emerald",
    neutral_hue="slate",
    radius_size="lg",
    font=[gr.themes.Font(f) for f in ("Segoe UI", "system-ui", "Arial", "sans-serif")],
    font_mono=[gr.themes.Font(f) for f in ("Consolas", "monospace")],  # polices locales uniquement
).set(
    body_background_fill="#fafbfe",
    block_background_fill="transparent",
    block_border_color="transparent",
    block_shadow="none",
)

CSS = """
:root {
  --aj-ink: #111318;
  --aj-muted: #5f6775;
  --aj-line: rgba(15, 23, 42, 0.08);
  --aj-green: #0b6b4f;
}

/* Plein écran façon Gemini sur fond pastel iridescent doux */
html, body {
  height: 100vh !important;
  margin: 0 !important;
  overflow: hidden !important;
  background:
    radial-gradient(48% 58% at 18% 42%, rgba(255, 224, 235, 0.52) 0%, rgba(255, 224, 235, 0) 70%),
    radial-gradient(44% 52% at 54% 16%, rgba(227, 230, 255, 0.50) 0%, rgba(227, 230, 255, 0) 72%),
    radial-gradient(50% 56% at 84% 80%, rgba(214, 247, 233, 0.54) 0%, rgba(214, 247, 233, 0) 70%),
    #fafbfe !important;
  color: var(--aj-ink);
}
gradio-app, .gradio-container, .gradio-container > .main, .gradio-container > .main > .wrap {
  height: 100vh !important;
  max-height: 100vh !important;
  max-width: 100% !important;
  width: 100% !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
  background: transparent !important;
  scrollbar-width: none !important;
}
html::-webkit-scrollbar, body::-webkit-scrollbar,
.gradio-container::-webkit-scrollbar, #aj-scroll-area::-webkit-scrollbar, #aj-history-wrap::-webkit-scrollbar {
  display: none !important;
  width: 0 !important;
  height: 0 !important;
}
.gradio-container .block,
.gradio-container .form,
.gradio-container .panel {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
}
footer { display: none !important; }

/* Coque plein écran 3 zones */
.aj-shell {
  display: flex !important;
  flex-direction: row !important;
  flex-wrap: nowrap !important;
  width: 100vw !important;
  height: 100vh !important;
  gap: 0 !important;
  padding: 10px !important;
  box-sizing: border-box !important;
  overflow: hidden !important;
}

/* ---------- 1. Barre latérale gauche (flottante plein hauteur) ---------- */
#aj-sidebar {
  flex: 0 0 280px !important;
  width: 280px !important;
  min-width: 280px !important;
  max-width: 280px !important;
  height: 100% !important;
  max-height: 100% !important;
  background: rgba(255, 255, 255, 0.92) !important;
  backdrop-filter: blur(18px);
  border: 1px solid rgba(15, 23, 42, 0.07) !important;
  border-radius: 20px !important;
  padding: 14px 12px !important;
  box-shadow: 0 10px 36px -18px rgba(15, 23, 42, 0.12) !important;
  display: flex !important;
  flex-direction: column !important;
  gap: 8px !important;
  overflow: hidden !important;
  transition: width .22s ease, min-width .22s ease, opacity .18s ease, padding .22s ease, margin .22s ease;
}
.aj-shell.sidebar-collapsed #aj-sidebar {
  flex: 0 0 0 !important;
  width: 0 !important;
  min-width: 0 !important;
  padding: 0 !important;
  border: none !important;
  opacity: 0 !important;
  pointer-events: none !important;
}
.aj-sb-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 2px 4px 4px;
}
.aj-sb-brand {
  display: flex;
  align-items: center;
  gap: 9px;
  font-weight: 700;
  font-size: 0.95rem;
  letter-spacing: -0.02em;
  color: var(--aj-ink);
}
.aj-sb-brand svg { width: 24px; height: 24px; color: var(--aj-ink); }
.aj-seal-sb {
  width: 36px;
  height: 36px;
  object-fit: contain;
  mix-blend-mode: multiply;
  flex: 0 0 auto;
}
.aj-seal-top {
  width: 20px;
  height: 20px;
  object-fit: contain;
  mix-blend-mode: multiply;
  flex: 0 0 auto;
}
.aj-sb-sub {
  font-size: 0.67rem;
  font-weight: 700;
  color: var(--aj-green);
  background: #e7f6ef;
  padding: 2px 7px;
  border-radius: 999px;
}
.aj-icon-btn {
  width: 32px;
  height: 32px;
  border-radius: 9px;
  border: none;
  background: transparent;
  color: #5f6775;
  display: grid;
  place-items: center;
  cursor: pointer;
}
.aj-icon-btn:hover { background: #f2f4f8; color: var(--aj-ink); }
.aj-icon-btn svg { width: 18px; height: 18px; }

#aj-new-chat { width: 100% !important; flex: 0 0 auto !important; }
#aj-new-chat button, button#aj-new-chat {
  width: 100% !important;
  background: linear-gradient(135deg, rgba(243, 240, 255, 0.95), rgba(235, 250, 243, 0.9)) !important;
  border: 1px solid rgba(139, 92, 246, 0.22) !important;
  color: #24214d !important;
  border-radius: 12px !important;
  font-weight: 600 !important;
  font-size: 0.88rem !important;
  padding: 9px 12px !important;
  cursor: pointer !important;
}
#aj-new-chat button:hover, button#aj-new-chat:hover {
  box-shadow: 0 6px 16px -6px rgba(139, 92, 246, 0.28) !important;
}

#aj-search-chats {
  background: #f4f5f8 !important;
  border-radius: 10px !important;
  padding: 0 10px 0 32px !important;
  position: relative;
  flex: 0 0 auto !important;
}
#aj-search-chats::before {
  content: "";
  position: absolute;
  left: 11px;
  top: 50%;
  transform: translateY(-50%);
  width: 14px;
  height: 14px;
  opacity: 0.5;
  background-color: #475467;
  -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.2'%3E%3Ccircle cx='11' cy='11' r='7'/%3E%3Cpath d='m20 20-3.5-3.5'/%3E%3C/svg%3E") no-repeat center / contain;
  mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.2'%3E%3Ccircle cx='11' cy='11' r='7'/%3E%3Cpath d='m20 20-3.5-3.5'/%3E%3C/svg%3E") no-repeat center / contain;
  pointer-events: none;
}
#aj-search-chats input {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  font-size: 0.84rem !important;
  padding: 7px 2px !important;
  color: var(--aj-ink) !important;
}

#aj-history-wrap {
  flex: 1 1 auto !important;
  min-height: 0 !important;
  overflow-y: auto !important;
  padding-right: 2px;
}
.aj-hist-section {
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: #98a2b3;
  padding: 10px 8px 4px;
}
.aj-hist-empty {
  font-size: 0.8rem;
  color: #98a2b3;
  padding: 8px 10px;
}
.aj-hist-row {
  position: relative;
  display: flex;
  align-items: center;
  gap: 2px;
}
.aj-hist-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 9px;
  border-radius: 10px;
  border: none;
  background: transparent;
  color: #344054;
  font-size: 0.83rem;
  font-weight: 500;
  text-align: left;
  cursor: pointer;
  min-width: 0;
}
.aj-hist-item:hover { background: #f3f5f9; color: var(--aj-ink); }
.aj-hist-item.active { background: #eceff6; color: var(--aj-ink); font-weight: 600; }
.aj-hist-ico { display: grid; place-items: center; flex: 0 0 15px; opacity: 0.8; }
.aj-hist-ico svg { width: 14px; height: 14px; }
.aj-hist-txt { flex: 1 1 auto; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.aj-hist-meta {
  font-size: 0.7rem;
  color: #98a2b3;
  background: #f2f4f7;
  padding: 1px 6px;
  border-radius: 999px;
  flex: 0 0 auto;
}
.aj-hist-del {
  opacity: 0;
  flex: 0 0 26px;
  height: 26px;
  border: none;
  border-radius: 7px;
  background: transparent;
  color: #98a2b3;
  display: grid;
  place-items: center;
  cursor: pointer;
  transition: opacity .12s, background .12s, color .12s;
}
.aj-hist-del svg { width: 13px; height: 13px; }
.aj-hist-row:hover .aj-hist-del { opacity: 1; }
.aj-hist-del:hover { background: #fee2e2; color: #b91c1c; }

.aj-sb-foot {
  flex: 0 0 auto;
  padding: 9px 8px 2px;
  border-top: 1px solid rgba(15, 23, 42, 0.06);
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.73rem;
  color: var(--aj-muted);
}
.aj-dot-live { display: inline-flex; align-items: center; gap: 6px; font-weight: 600; color: var(--aj-green); }
.aj-dot-live i {
  width: 7px; height: 7px; border-radius: 50%; background: #16a34a;
  box-shadow: 0 0 0 3px rgba(22, 163, 74, 0.18);
}

/* ---------- 2. Zone centrale plein écran façon Gemini ---------- */
#aj-main {
  flex: 1 1 0% !important;
  min-width: 0 !important;
  height: 100% !important;
  max-height: 100% !important;
  display: flex !important;
  flex-direction: column !important;
  flex-wrap: nowrap !important;
  justify-content: flex-start !important;
  gap: 4px !important;
  padding: 2px 14px 0 !important;
  overflow: hidden !important;
}

/* Barre supérieure fixe et propre */
#aj-topbar-wrap { flex: 0 0 auto !important; width: 100% !important; }
.aj-topbar-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  height: 48px;
  padding: 0 4px;
}
.aj-top-left { display: flex; align-items: center; gap: 8px; min-width: 0; flex: 1 1 auto; overflow: hidden; }
.aj-reopen-btn { display: none; flex: 0 0 auto; }
.aj-shell.sidebar-collapsed .aj-reopen-btn { display: grid; }
.aj-top-model {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 6px 13px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.84);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(255, 255, 255, 0.96);
  box-shadow: 0 3px 14px -8px rgba(15, 23, 42, 0.12);
  font-size: 0.8rem;
  color: #475467;
  white-space: nowrap;
  flex: 0 0 auto;
}
.aj-top-model b { color: var(--aj-ink); font-weight: 700; letter-spacing: -0.01em; }
.aj-top-sep { opacity: 0.35; }
.aj-top-sub { font-size: 0.75rem; color: var(--aj-green); font-weight: 600; }
.aj-code-chips {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  overflow-x: auto;
  scrollbar-width: none;
}
.aj-code-chips::-webkit-scrollbar { display: none; }
.aj-code-chip {
  flex: 0 0 auto;
  padding: 4px 10px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.62);
  border: 1px solid rgba(15, 23, 42, 0.06);
  font-size: 0.73rem;
  font-weight: 500;
  color: #475467;
  white-space: nowrap;
}
.aj-top-actions { display: flex; align-items: center; gap: 8px; flex: 0 0 auto; }
.aj-circle-html-btn {
  position: relative;
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.92);
  border: 1px solid rgba(15, 23, 42, 0.08);
  color: var(--aj-ink);
  box-shadow: 0 4px 12px -6px rgba(15, 23, 42, 0.14);
  display: grid;
  place-items: center;
  cursor: pointer;
  transition: transform .14s, background .14s;
}
.aj-circle-html-btn:hover { transform: translateY(-1px); background: #ffffff; }
.aj-circle-html-btn svg { width: 17px; height: 17px; }
.aj-top-badge {
  position: absolute;
  top: -4px;
  right: -4px;
  min-width: 17px;
  height: 17px;
  padding: 0 4px;
  border-radius: 999px;
  background: var(--aj-green);
  color: #ffffff;
  font-size: 0.66rem;
  font-weight: 700;
  display: grid;
  place-items: center;
  border: 2px solid #fafbfe;
}

/* Zone centrale scrollable (accueil ou conversation Gemini) */
#aj-scroll-area {
  flex: 1 1 0% !important;
  min-height: 0 !important;
  width: 100% !important;
  overflow-y: auto !important;
  scrollbar-width: none !important;
  -ms-overflow-style: none !important;
  display: flex !important;
  flex-direction: column !important;
  flex-wrap: nowrap !important;
  align-items: center !important;
  padding: 2px 0 4px !important;
}

#aj-hero {
  text-align: center;
  width: 100%;
  max-width: 720px;
  margin: auto auto 10px !important;
}
.aj-orb-wrap {
  position: relative;
  width: 64px;
  height: 64px;
  margin: 0 auto 8px;
  animation: ajFloat 5.5s ease-in-out infinite;
}
.aj-orb-glow {
  position: absolute;
  inset: -8px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(0, 133, 63, 0.24), rgba(253, 239, 66, 0.22) 48%, rgba(227, 27, 35, 0.16) 70%, transparent 80%);
  filter: blur(10px);
}
.aj-orb { position: relative; width: 64px; height: 64px; filter: drop-shadow(0 10px 20px rgba(0, 133, 63, 0.18)); }
@keyframes ajFloat { 0%, 100% { transform: translateY(0px); } 50% { transform: translateY(-5px); } }
.aj-greeting { font-size: 0.94rem; color: #5f6775; font-weight: 500; margin-bottom: 6px; }
.aj-headline {
  font-size: clamp(1.85rem, 3.1vw, 2.45rem);
  font-weight: 700;
  letter-spacing: -0.035em;
  line-height: 1.12;
  color: var(--aj-ink);
  margin: 0;
}

/* Conversation plein hauteur façon Gemini (sans boîte rigide) */
#aj-chat {
  width: 100% !important;
  max-width: 780px !important;
  margin: 0 auto !important;
  flex: 1 1 0% !important;
  height: 100% !important;
  max-height: 100% !important;
  min-height: 0 !important;
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  padding: 0 4px !important;
}
#aj-chat > .wrapper {
  height: 100% !important;
  width: 100% !important;
}
#aj-chat .top-panel { display: none !important; }
#aj-chat .wrapper,
#aj-chat .bubble-wrap,
#aj-chat .message-wrap {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
}
/* Bulle utilisateur style Gemini : pilule claire, contraste fort */
#aj-chat .message.user,
#aj-chat [data-testid="user"] {
  background: #eaeff6 !important;
  color: #111318 !important;
  border: 1px solid rgba(15, 23, 42, 0.05) !important;
  border-radius: 18px 18px 4px 18px !important;
  padding: 10px 16px !important;
  box-shadow: none !important;
}
#aj-chat .message.user *,
#aj-chat [data-testid="user"] * {
  color: #111318 !important;
}
/* Réponse assistant style Gemini : directe sur le fond, lisible */
#aj-chat .message.bot,
#aj-chat [data-testid="bot"] {
  background: rgba(255, 255, 255, 0.65) !important;
  backdrop-filter: blur(10px);
  color: #18202c !important;
  border: 1px solid rgba(255, 255, 255, 0.85) !important;
  border-radius: 18px !important;
  padding: 12px 16px !important;
  box-shadow: 0 4px 18px -12px rgba(15, 23, 42, 0.08) !important;
}
#aj-chat .message.bot *,
#aj-chat [data-testid="bot"] * {
  color: #18202c !important;
}
#aj-chat .message.bot a { color: var(--aj-green) !important; }
#aj-chat .message.bot details,
#aj-chat [data-testid="bot"] details {
  margin: 10px 0 6px !important;
  border: 1px solid rgba(15, 23, 42, 0.08) !important;
  border-radius: 12px !important;
  background: rgba(248, 250, 252, 0.85) !important;
  padding: 6px 12px !important;
}
#aj-chat .message.bot summary,
#aj-chat [data-testid="bot"] summary {
  cursor: pointer !important;
  font-size: 0.84rem !important;
  font-weight: 600 !important;
  color: var(--aj-green) !important;
  list-style: disclosure-closed !important;
  padding: 2px 0 !important;
}
#aj-chat .message.bot details[open] summary,
#aj-chat [data-testid="bot"] details[open] summary {
  list-style: disclosure-open !important;
  margin-bottom: 6px !important;
}

/* 3 Cartes en verre dépoli */
#aj-cards-row {
  width: 100% !important;
  max-width: 720px !important;
  margin: 10px auto auto !important;
  display: grid !important;
  grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
  gap: 12px !important;
  flex: 0 0 auto !important;
}
#aj-cards-row > div { min-width: 0 !important; width: 100% !important; }
.aj-qcard {
  background: rgba(255, 255, 255, 0.74);
  backdrop-filter: blur(14px);
  border: 1px solid rgba(255, 255, 255, 0.96);
  border-radius: 16px;
  padding: 14px 15px;
  cursor: pointer;
  box-shadow: 0 8px 24px -14px rgba(15, 23, 42, 0.10);
  transition: transform .16s ease, background .16s ease, box-shadow .16s ease;
  height: 100%;
}
.aj-qcard:hover {
  transform: translateY(-2px);
  background: rgba(255, 255, 255, 0.96);
  box-shadow: 0 14px 30px -14px rgba(99, 102, 241, 0.22);
}
.aj-qcard-icon {
  width: 28px; height: 28px; border-radius: 8px;
  background: #f3f4f8; color: #344054;
  display: grid; place-items: center; margin-bottom: 10px;
}
.aj-qcard-icon svg { width: 15px; height: 15px; }
.aj-qcard-title { font-size: 0.89rem; font-weight: 700; color: var(--aj-ink); margin-bottom: 3px; }
.aj-qcard-desc { font-size: 0.77rem; line-height: 1.4; color: var(--aj-muted); }

/* ---------- Compositeur ancré en bas façon Gemini ---------- */
#aj-bottom-dock {
  flex: 0 0 auto !important;
  width: 100% !important;
  max-width: 640px !important;
  margin: 4px auto 0 !important;
  padding: 0 !important;
  display: flex !important;
  flex-direction: column !important;
  flex-wrap: nowrap !important;
}
#aj-composer-ring {
  flex: 0 0 auto !important;
  width: 100% !important;
  padding: 1.5px !important;
  border-radius: 19px !important;
  background: linear-gradient(100deg,
    #f472b6 0%, #fb923c 20%, #facc15 40%,
    #34d399 62%, #60a5fa 82%, #a78bfa 100%) !important;
  box-shadow: 0 12px 32px -18px rgba(99, 102, 241, 0.22), 0 6px 16px -12px rgba(16, 185, 129, 0.14) !important;
}
#aj-composer-inner {
  flex: 0 0 auto !important;
  background: #ffffff !important;
  border-radius: 17.5px !important;
  padding: 7px 12px 6px !important;
  gap: 0 !important;
}
#aj-composer-inner > div { gap: 2px !important; }
#aj-input textarea {
  font-size: 0.92rem !important;
  line-height: 1.4 !important;
  min-height: 26px !important;
  color: var(--aj-ink) !important;
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  padding: 2px 4px !important;
  resize: none !important;
}
#aj-input textarea::placeholder { color: #98a2b3 !important; }

#aj-composer-bar {
  display: flex !important;
  flex-direction: row !important;
  flex-wrap: nowrap !important;
  align-items: center !important;
  justify-content: space-between !important;
  width: 100% !important;
  padding-top: 2px !important;
}

#aj-plus-btn, #aj-plus-btn button {
  flex: 0 0 32px !important;
  width: 32px !important;
  min-width: 32px !important;
  max-width: 32px !important;
  height: 32px !important;
  padding: 0 !important;
  margin-right: auto !important;
  border-radius: 50% !important;
  background: #f4f5f8 !important;
  border: 1px solid rgba(15, 23, 42, 0.06) !important;
  color: var(--aj-ink) !important;
  font-size: 1rem !important;
}
#aj-plus-btn button:hover { background: #eaecf2 !important; }

#aj-send-btn {
  flex: 0 0 44px !important;
  width: 44px !important;
  min-width: 44px !important;
  max-width: 44px !important;
  margin-left: auto !important;
}
#aj-send-btn button, button#aj-send-btn {
  width: 44px !important;
  min-width: 44px !important;
  max-width: 44px !important;
  height: 32px !important;
  padding: 0 !important;
  margin-left: auto !important;
  border-radius: 999px !important;
  background: #111318 !important;
  border: none !important;
  color: #ffffff !important;
  display: grid !important;
  place-items: center !important;
  font-size: 0 !important;
  cursor: pointer !important;
  box-shadow: 0 4px 12px -4px rgba(17, 19, 24, 0.38) !important;
  transition: transform .14s ease, background .14s ease !important;
}
#aj-send-btn button::after, button#aj-send-btn::after {
  content: "";
  width: 14px;
  height: 14px;
  background-color: #ffffff;
  -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m22 2-7 20-4-9-9-4Z'/%3E%3Cpath d='M22 2 11 13'/%3E%3C/svg%3E") no-repeat center / contain;
  mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m22 2-7 20-4-9-9-4Z'/%3E%3Cpath d='M22 2 11 13'/%3E%3C/svg%3E") no-repeat center / contain;
}
#aj-send-btn button:hover { background: #262a36 !important; transform: scale(1.03); }

.aj-foot {
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 4px 6px 0;
  font-size: 0.72rem;
  color: var(--aj-muted);
  text-align: center;
}
.aj-foot b { color: #92400e; }

/* ---------- 3. Tiroir des sources à droite ---------- */
#aj-sources-col {
  flex: 0 0 340px !important;
  width: 340px !important;
  min-width: 340px !important;
  max-width: 340px !important;
  height: 100% !important;
  max-height: 100% !important;
  background: rgba(255, 255, 255, 0.94) !important;
  backdrop-filter: blur(18px);
  border: 1px solid rgba(15, 23, 42, 0.07) !important;
  border-radius: 20px !important;
  padding: 14px !important;
  box-shadow: 0 10px 36px -18px rgba(15, 23, 42, 0.12) !important;
  overflow-y: auto !important;
}
.aj-side-head {
  display: flex; align-items: center; justify-content: space-between;
  padding: 2px 2px 10px; border-bottom: 1px solid rgba(15, 23, 42, 0.07); margin-bottom: 12px;
}
.aj-side-title { display: flex; align-items: center; gap: 8px; font-weight: 700; font-size: 0.92rem; color: var(--aj-ink); }
.aj-side-title svg { width: 17px; height: 17px; color: var(--aj-green); }
.aj-count { background: var(--aj-green); color: #fff; border-radius: 999px; font-size: 0.7rem; padding: 1px 7px; }
.aj-close-sources {
  width: 28px; height: 28px; border-radius: 8px; border: none;
  background: #f4f5f8; color: #5f6775; cursor: pointer;
}
.aj-close-sources:hover { background: #e8eaef; color: var(--aj-ink); }
.aj-empty { text-align: center; padding: 36px 14px; color: var(--aj-muted); }
.aj-empty b { display: block; color: var(--aj-ink); margin: 10px 0 6px; }
.aj-empty p { font-size: 0.85rem; line-height: 1.5; margin: 0; }
.aj-empty-icon {
  width: 48px; height: 48px; margin: 0 auto; border-radius: 14px;
  background: #e7f6ef; color: var(--aj-green); display: grid; place-items: center;
}
.aj-empty-icon svg { width: 22px; height: 22px; }
.aj-card {
  border: 1px solid rgba(15, 23, 42, 0.07); border-left: 3.5px solid #16a34a;
  border-radius: 13px; padding: 11px 12px; margin-bottom: 10px; background: #ffffff;
}
.aj-card.abroge { border-left-color: #d97706; background: #fffdf7; }
.aj-card header { display: flex; justify-content: space-between; align-items: center; }
.aj-num { font-weight: 700; font-size: 0.94rem; color: var(--aj-ink); }
.aj-badge { font-size: 0.66rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; padding: 2px 8px; border-radius: 999px; }
.aj-badge.vigueur { background: #dcfce7; color: #166534; }
.aj-badge.abroge { background: #fef3c7; color: #92400e; }
.aj-meta { font-size: 0.77rem; color: var(--aj-muted); margin: 3px 0 6px; }
.aj-ext { font-size: 0.83rem; line-height: 1.5; color: #344054; margin: 0 0 8px; }
.aj-card details { margin-bottom: 8px; }
.aj-card summary { cursor: pointer; font-size: 0.79rem; color: var(--aj-green); font-weight: 600; }
.aj-card details p {
  font-size: 0.81rem; line-height: 1.55; color: #344054; max-height: 220px; overflow-y: auto;
  background: #f8f9fb; padding: 10px; border-radius: 10px; margin: 8px 0 0;
}
.aj-open {
  display: inline-block; font-size: 0.78rem; font-weight: 600; color: var(--aj-green) !important;
  text-decoration: none !important; border: 1px solid #cce7da; background: #eff9f4; padding: 5px 10px; border-radius: 9px;
}
.aj-open:hover { background: #e1f4eb; }
.aj-alert {
  border: 1px solid #f5d08a; background: #fffbeb; color: #78350f;
  padding: 10px 12px; border-radius: 12px; margin-bottom: 12px; font-size: 0.82rem;
}

.aj-hidden {
  position: absolute !important; width: 1px !important; height: 1px !important;
  overflow: hidden !important; opacity: 0 !important; pointer-events: none !important;
}

@media (max-width: 960px) {
  html, body, gradio-app, .gradio-container { height: auto !important; overflow: auto !important; }
  .aj-shell { flex-direction: column !important; height: auto !important; overflow: visible !important; }
  #aj-sidebar, #aj-main, #aj-sources-col {
    flex: none !important; width: 100% !important; min-width: 0 !important; max-width: none !important; height: auto !important;
  }
  #aj-cards-row { grid-template-columns: 1fr !important; }
  .aj-code-chips { display: none; }
}
"""

JS = """
() => {
  document.documentElement.classList.remove('dark');
  document.body.classList.remove('dark');

  function declencher(val) {
    const box = document.querySelector('#aj-action-payload textarea, #aj-action-payload input');
    const trigger = document.querySelector('#aj-action-trigger button, button#aj-action-trigger');
    if (!box || !trigger) return;
    const setter = Object.getOwnPropertyDescriptor(box.constructor.prototype, 'value')?.set;
    if (setter) setter.call(box, val);
    else box.value = val;
    box.dispatchEvent(new Event('input', { bubbles: true }));
    setTimeout(() => trigger.click(), 25);
  }

  document.addEventListener('click', (e) => {
    if (e.target.closest('.aj-sb-toggle') || e.target.closest('.aj-reopen-btn')) {
      const shell = document.querySelector('.aj-shell');
      if (shell) shell.classList.toggle('sidebar-collapsed');
      return;
    }

    if (e.target.closest('.aj-close-sources')) {
      declencher('ui:toggle_sources');
      return;
    }

    const topBtn = e.target.closest('.aj-circle-html-btn');
    if (topBtn) {
      declencher(`ui:${topBtn.getAttribute('data-action')}`);
      return;
    }

    const del = e.target.closest('.aj-hist-del');
    if (del) {
      e.stopPropagation();
      declencher(`delete:${del.getAttribute('data-id')}`);
      return;
    }

    const item = e.target.closest('.aj-hist-item');
    if (item) {
      declencher(`${item.getAttribute('data-kind')}:${item.getAttribute('data-id')}`);
    }
  });

  document.addEventListener('input', (e) => {
    if (e.target.closest('#aj-search-chats')) {
      const q = (e.target.value || '').trim().toLowerCase();
      document.querySelectorAll('.aj-hist-row').forEach((row) => {
        const txt = (row.textContent || '').toLowerCase();
        row.style.display = !q || txt.includes(q) ? 'flex' : 'none';
      });
    }
  });
}
"""

nb_articles = len(recherche.articles)
RESEAU_CORPUS = corpus_resume()
SESSIONS_INIT = charger_historique()

with gr.Blocks(title="Assistant juridique sénégalais") as demo:
    sessions_state = gr.State(SESSIONS_INIT)
    session_active_state = gr.State(None)
    sources_open_state = gr.State(False)

    with gr.Row(elem_classes="aj-shell"):
        # ---------- 1. Barre latérale gauche ----------
        with gr.Column(elem_id="aj-sidebar", scale=0, min_width=280):
            gr.HTML(
                "<div class='aj-sb-head'>"
                f"<div class='aj-sb-brand'>{LOGO_MARQUE}<span>Juridique</span>"
                "<span class='aj-sb-sub'>SN</span></div>"
                f"<button type='button' class='aj-icon-btn aj-sb-toggle' title='Réduire le menu'>{ICONE_SIDEBAR}</button>"
                "</div>"
            )
            nouveau_btn = gr.Button("+  Nouvelle discussion", elem_id="aj-new-chat")
            rechercher_chats = gr.Textbox(
                placeholder="Rechercher...",
                show_label=False,
                container=False,
                lines=1,
                elem_id="aj-search-chats",
            )
            history_html = gr.HTML(rendu_historique(SESSIONS_INIT, None), elem_id="aj-history-wrap")
            gr.HTML(
                "<div class='aj-sb-foot'>"
                f"<span class='aj-dot-live'><i></i>{nb_articles} articles</span>"
                "<span>Historique local</span>"
                "</div>"
            )

        # ---------- 2. Zone centrale plein écran Gemini ----------
        with gr.Column(elem_id="aj-main", scale=1):
            topbar_html = gr.HTML(rendu_topbar(0), elem_id="aj-topbar-wrap")

            with gr.Column(elem_id="aj-scroll-area", scale=1):
                hero_wrap = gr.HTML(
                    ORBE_IRIDESCENT
                    + f"<div class='aj-greeting'>Bonjour 👋 · Droit sénégalais · {nb_articles} articles indexés</div>"
                    + "<h1 class='aj-headline'>Posez votre question juridique.</h1>",
                    elem_id="aj-hero",
                    visible=True,
                )

                chat = gr.Chatbot(
                    elem_id="aj-chat",
                    height="100%",
                    show_label=False,
                    avatar_images=(None, AVATAR),
                    buttons=[],
                    visible=False,
                )

                with gr.Row(elem_id="aj-cards-row", visible=True) as cards_row:
                    carte_0 = gr.HTML(carte_accueil_html(CARTES_ACCUEIL[0]))
                    carte_1 = gr.HTML(carte_accueil_html(CARTES_ACCUEIL[1]))
                    carte_2 = gr.HTML(carte_accueil_html(CARTES_ACCUEIL[2]))

            with gr.Column(elem_id="aj-bottom-dock", scale=0):
                with gr.Column(elem_id="aj-composer-ring", scale=0):
                    with gr.Column(elem_id="aj-composer-inner", scale=0):
                        question = gr.Textbox(
                            elem_id="aj-input",
                            placeholder="Posez votre question sur le droit sénégalais…",
                            show_label=False,
                            container=False,
                            lines=1,
                            max_lines=5,
                        )
                        with gr.Row(elem_id="aj-composer-bar"):
                            plus_btn = gr.Button("+", elem_id="aj-plus-btn", scale=0, min_width=32)
                            envoyer_btn = gr.Button("Envoyer", elem_id="aj-send-btn", scale=0, min_width=44)

                gr.HTML(f"<div class='aj-foot'><b>⚠ {html.escape(AVERTISSEMENT)}</b></div>")

        # ---------- 3. Tiroir des sources à droite ----------
        with gr.Column(elem_id="aj-sources-col", visible=False, scale=0, min_width=340) as sources_col:
            sources = gr.HTML(PANNEAU_VIDE)

    comparer = gr.Checkbox(value=False, show_label=False, container=False, elem_classes="aj-hidden")
    action_payload = gr.Textbox(elem_id="aj-action-payload", elem_classes="aj-hidden", show_label=False, container=False)
    action_trigger = gr.Button("go", elem_id="aj-action-trigger", elem_classes="aj-hidden")

    # ---------- Événements ----------
    etats_ui = [
        hero_wrap, cards_row, chat, sources_col, sources_open_state,
        sessions_state, session_active_state, history_html, topbar_html,
    ]

    demo.load(initialiser_page, None, [sessions_state, history_html, topbar_html])

    question.submit(
        envoyer, [question, chat, comparer], [question, chat, sources], api_name="envoyer"
    ).then(
        synchroniser_apres_reponse,
        [chat, sources, sessions_state, session_active_state],
        etats_ui,
    )
    envoyer_btn.click(
        envoyer, [question, chat, comparer], [question, chat, sources]
    ).then(
        synchroniser_apres_reponse,
        [chat, sources, sessions_state, session_active_state],
        etats_ui,
    )

    chat.change(
        lambda h: (gr.update(visible=not bool(h)), gr.update(visible=not bool(h)), gr.update(visible=bool(h))),
        [chat],
        [hero_wrap, cards_row, chat],
    )

    for idx, carte in enumerate((carte_0, carte_1, carte_2)):
        carte.click(
            lambda h, c, i=idx: (yield from lancer_carte(i, h, c)),
            [chat, comparer],
            [question, chat, sources],
        ).then(
            synchroniser_apres_reponse,
            [chat, sources, sessions_state, session_active_state],
            etats_ui,
        )

    for btn in (nouveau_btn, plus_btn):
        btn.click(
            nouvelle_discussion,
            [sessions_state],
            [
                question, chat, sources, hero_wrap, cards_row,
                sources_col, sources_open_state, session_active_state, history_html, topbar_html,
            ],
        )

    action_trigger.click(
        action_interface,
        [action_payload, sessions_state, chat, sources_open_state, session_active_state],
        [
            question, chat, sources, hero_wrap, cards_row,
            sources_col, sources_open_state, sessions_state, session_active_state, history_html, topbar_html,
        ],
    )


if __name__ == "__main__":
    demo.launch(theme=THEME, css=CSS, js=JS, allowed_paths=[str(DOCUMENTS), str(DOSSIER / "assets")])
