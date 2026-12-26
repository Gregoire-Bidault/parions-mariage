from __future__ import annotations

import csv
import html
import io
import logging
from collections import defaultdict
from datetime import datetime

logger = logging.getLogger(__name__)

import streamlit as st
import streamlit.components.v1 as components

from config import (
    APP_TITLE,
    COUPLE_LABEL,
    CUSTOM_OPTION,
    EVENT_DISPLAY_DATE,
    EVENT_ISO_JS,
    EVENT_TIMEZONE,
    OPTIONS,
    OPTIONS_BY_ID,
)
from storage import (
    LOCAL_DEV_ADMIN_PASSWORD,
    AppState,
    Vote,
    clear_all_caches,
    get_configured_admin_password,
    get_storage_backend,
    load_state,
    load_votes,
    save_state,
    save_vote,
    verify_admin_password,
)

st.set_page_config(
    page_title=f"{APP_TITLE} — {COUPLE_LABEL}",
    page_icon="💍",
    layout="centered",
    initial_sidebar_state="collapsed",
)


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,600;0,700;1,500&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

        :root {
            --bg: #FAF7F2;
            --surface: #FFFFFF;
            --surface-soft: #F3ECE0;
            --ink: #2B2118;
            --muted: #706050;
            --burgundy: #8B2635;
            --burgundy-dark: #6E1C28;
            --gold: #C99A49;
            --gold-soft: #F6ECDA;
            --border: #E8DEC9;
        }

        html, body, [data-testid="stAppViewContainer"] {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
            background:
                radial-gradient(circle at 12% 8%, rgba(201, 154, 73, 0.14), transparent 36%),
                radial-gradient(circle at 88% 12%, rgba(139, 38, 53, 0.08), transparent 34%),
                var(--bg);
            color: var(--ink);
        }

        [data-testid="stHeader"] {
            background: transparent;
        }

        .block-container {
            max-width: 780px;
            padding-top: 2.2rem;
            padding-bottom: 3.5rem;
        }

        /* Hero */
        .hero {
            text-align: center !important;
            display: flex;
            flex-direction: column;
            align-items: center;
            margin-bottom: 0.75rem;
            width: 100%;
        }
        .hero-kicker {
            display: inline-block;
            font-size: 0.74rem;
            font-weight: 700;
            letter-spacing: 0.2em;
            text-transform: uppercase;
            color: var(--burgundy);
            background: var(--gold-soft);
            border: 1px solid rgba(201, 154, 73, 0.45);
            padding: 0.34rem 0.9rem;
            border-radius: 999px;
            margin: 0 auto 0.9rem auto;
        }
        .hero-title {
            font-family: 'Playfair Display', Georgia, serif;
            font-size: clamp(2.45rem, 6vw, 3.6rem);
            font-weight: 700;
            line-height: 1.08;
            color: var(--ink);
            margin: 0 auto 0.45rem auto !important;
            padding: 0 !important;
            text-align: center !important;
            width: 100%;
        }
        .hero-title span {
            color: var(--burgundy);
            font-style: italic;
        }
        .hero-sub,
        div[data-testid="stMarkdownContainer"] p.hero-sub {
            font-size: 1.02rem;
            color: var(--muted);
            margin: 0 auto !important;
            max-width: 580px;
            width: 100%;
            line-height: 1.55;
            text-align: center !important;
        }
        .hero-divider {
            width: 64px;
            height: 2px;
            background: linear-gradient(90deg, transparent, var(--gold), transparent);
            margin: 1.15rem auto 0.2rem auto;
        }

        /* Section headings */
        .section-heading {
            font-family: 'Playfair Display', Georgia, serif;
            font-size: 1.45rem;
            font-weight: 600;
            color: var(--ink);
            margin: 0.6rem 0 0.2rem 0;
        }
        .section-hint {
            font-size: 0.93rem;
            color: var(--muted);
            margin: 0 0 1rem 0;
        }

        /* Vote counter pill */
        .votes-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            font-size: 0.85rem;
            font-weight: 600;
            color: var(--muted);
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 999px;
            padding: 0.35rem 0.9rem;
            box-shadow: 0 2px 10px rgba(43, 33, 24, 0.04);
        }

        /* Text inputs */
        div[data-testid="stTextInput"] input,
        div[data-testid="stTextArea"] textarea {
            background: var(--surface) !important;
            border: 1.5px solid var(--border) !important;
            border-radius: 12px !important;
            color: var(--ink) !important;
            padding: 0.68rem 0.9rem !important;
            font-family: 'Plus Jakarta Sans', sans-serif !important;
            box-shadow: 0 2px 8px rgba(43, 33, 24, 0.03) !important;
        }
        div[data-testid="stTextInput"] input:focus,
        div[data-testid="stTextArea"] textarea:focus {
            border-color: var(--burgundy) !important;
            box-shadow: 0 0 0 3px rgba(139, 38, 53, 0.12) !important;
        }
        div[data-testid="stTextInput"] label p,
        div[data-testid="stTextArea"] label p,
        div[data-testid="stSelectbox"] label p {
            font-weight: 600 !important;
            color: var(--ink) !important;
            font-size: 0.92rem !important;
        }

        /* Option card buttons */
        .st-key-options-grid button {
            min-height: 82px !important;
            border-radius: 16px !important;
            padding: 0.85rem 1rem !important;
            text-align: left !important;
            justify-content: flex-start !important;
            align-items: center !important;
            transition: transform 0.14s ease, border-color 0.14s ease, box-shadow 0.14s ease, background 0.14s ease !important;
        }
        .st-key-options-grid button[kind="secondary"] {
            background: var(--surface) !important;
            border: 1.5px solid var(--border) !important;
            color: var(--ink) !important;
            box-shadow: 0 4px 14px rgba(43, 33, 24, 0.04) !important;
        }
        .st-key-options-grid button[kind="secondary"]:hover {
            border-color: var(--gold) !important;
            background: #FFFDF8 !important;
            transform: translateY(-2px);
            box-shadow: 0 8px 20px rgba(201, 154, 73, 0.16) !important;
        }
        .st-key-options-grid button[kind="primary"] {
            background: linear-gradient(135deg, #FDF2F3 0%, #F9EFE0 100%) !important;
            border: 2px solid var(--burgundy) !important;
            color: var(--burgundy-dark) !important;
            box-shadow: 0 8px 22px rgba(139, 38, 53, 0.16) !important;
            transform: translateY(-1px);
        }
        .st-key-options-grid button[kind="primary"]:hover {
            border-color: var(--burgundy-dark) !important;
        }
        .st-key-options-grid button div[data-testid="stMarkdownContainer"] {
            text-align: left !important;
            width: 100% !important;
        }
        .st-key-options-grid button p {
            margin: 0 !important;
            line-height: 1.38 !important;
            font-size: 0.9rem !important;
            color: var(--muted) !important;
        }
        .st-key-options-grid button p strong {
            font-size: 1.02rem !important;
            color: var(--ink) !important;
            font-weight: 700 !important;
        }
        .st-key-options-grid button[kind="primary"] p strong {
            color: var(--burgundy-dark) !important;
        }

        /* Primary & secondary action buttons */
        .st-key-submit-bar button[kind="primary"],
        .st-key-confirm-actions button[kind="primary"],
        .st-key-admin-actions button[kind="primary"] {
            background: linear-gradient(135deg, var(--burgundy) 0%, var(--burgundy-dark) 100%) !important;
            border: none !important;
            border-radius: 999px !important;
            padding: 0.72rem 1.4rem !important;
            font-weight: 700 !important;
            font-size: 0.98rem !important;
            letter-spacing: 0.01em !important;
            color: #FFFFFF !important;
            box-shadow: 0 8px 22px rgba(139, 38, 53, 0.28) !important;
        }
        .st-key-submit-bar button[kind="primary"]:hover,
        .st-key-confirm-actions button[kind="primary"]:hover,
        .st-key-admin-actions button[kind="primary"]:hover {
            transform: translateY(-1px);
            box-shadow: 0 10px 26px rgba(139, 38, 53, 0.36) !important;
        }
        .st-key-confirm-actions button[kind="secondary"],
        .st-key-admin-actions button[kind="secondary"] {
            background: var(--surface) !important;
            border: 1.5px solid var(--border) !important;
            border-radius: 999px !important;
            font-weight: 600 !important;
            color: var(--ink) !important;
            padding: 0.65rem 1.2rem !important;
        }
        .st-key-confirm-actions button[kind="secondary"]:hover,
        .st-key-admin-actions button[kind="secondary"]:hover {
            border-color: var(--gold) !important;
            background: #FFFDF8 !important;
        }

        /* Confirmation / locked / verdict cards */
        .confirm-card {
            background: linear-gradient(135deg, #FFFFFF 0%, #FDF8EE 100%);
            border: 1.5px solid rgba(201, 154, 73, 0.55);
            border-radius: 20px;
            padding: 1.5rem 1.4rem;
            margin: 0.6rem 0 1.2rem 0;
            box-shadow: 0 10px 28px rgba(43, 33, 24, 0.06);
            text-align: center;
        }
        .confirm-card.verdict {
            background: linear-gradient(135deg, #FDF2F3 0%, #FAF0DD 100%);
            border: 2px solid var(--burgundy);
        }
        .confirm-card.closed {
            background: var(--surface);
            border: 1.5px solid var(--border);
        }
        .confirm-label {
            font-size: 0.78rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.16em;
            color: var(--gold);
            margin-bottom: 0.35rem;
        }
        .confirm-card.verdict .confirm-label {
            color: var(--burgundy);
        }
        .confirm-main {
            font-family: 'Playfair Display', Georgia, serif;
            font-size: 1.55rem;
            font-weight: 700;
            color: var(--ink);
            margin: 0;
            line-height: 1.25;
        }
        .confirm-main span {
            color: var(--burgundy);
        }
        .confirm-sub {
            font-size: 0.94rem;
            color: var(--muted);
            margin-top: 0.5rem;
            line-height: 1.45;
        }
        .secret-lock-badge {
            display: inline-block;
            margin-top: 0.9rem;
            font-size: 0.84rem;
            font-weight: 600;
            color: var(--burgundy-dark);
            background: #FBECEF;
            border: 1px solid rgba(139, 38, 53, 0.2);
            padding: 0.42rem 0.95rem;
            border-radius: 999px;
        }

        /* Winners card */
        .winners-card {
            background: linear-gradient(135deg, #FFFDF8 0%, #FBF0D9 100%);
            border: 1.5px solid var(--gold);
            border-radius: 18px;
            padding: 1.15rem 1.25rem;
            margin: 0.2rem 0 1.2rem 0;
            text-align: center;
            box-shadow: 0 6px 20px rgba(201, 154, 73, 0.15);
        }
        .winners-title {
            font-family: 'Playfair Display', Georgia, serif;
            font-size: 1.25rem;
            font-weight: 700;
            color: #7A5412;
            margin-bottom: 0.5rem;
        }
        .winner-chip {
            display: inline-block;
            font-size: 0.92rem;
            font-weight: 700;
            color: var(--burgundy-dark);
            background: #FFFFFF;
            border: 1.5px solid var(--gold);
            padding: 0.32rem 0.85rem;
            border-radius: 999px;
            margin: 0.2rem;
            box-shadow: 0 2px 6px rgba(43, 33, 24, 0.05);
        }

        /* KPI cards */
        .kpi-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.75rem;
            margin-bottom: 1.3rem;
        }
        .kpi-card {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 0.95rem 0.9rem;
            text-align: center;
            box-shadow: 0 4px 14px rgba(43, 33, 24, 0.04);
        }
        .kpi-value {
            font-family: 'Playfair Display', Georgia, serif;
            font-size: 1.6rem;
            font-weight: 700;
            color: var(--burgundy);
            line-height: 1.15;
            word-break: break-word;
        }
        .kpi-value-small {
            font-size: 1.08rem;
            line-height: 1.25;
        }
        .kpi-label {
            font-size: 0.74rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: var(--muted);
            margin-top: 0.28rem;
        }

        /* Poll result bars */
        .poll-card {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 0.9rem 1.05rem;
            margin-bottom: 0.7rem;
            box-shadow: 0 3px 12px rgba(43, 33, 24, 0.035);
        }
        .poll-card.is-leader {
            border-color: rgba(201, 154, 73, 0.85);
            background: linear-gradient(180deg, #FFFDF8 0%, #FFFFFF 100%);
        }
        .poll-card.is-official {
            border: 2px solid var(--burgundy);
            background: linear-gradient(180deg, #FDF4F5 0%, #FFFFFF 100%);
        }
        .poll-top {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 0.6rem;
            margin-bottom: 0.45rem;
        }
        .poll-name {
            font-weight: 700;
            font-size: 0.97rem;
            color: var(--ink);
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 0.4rem;
        }
        .badge {
            font-size: 0.68rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            padding: 0.16rem 0.5rem;
            border-radius: 999px;
        }
        .badge-leader {
            background: var(--gold-soft);
            color: #8A621B;
            border: 1px solid rgba(201, 154, 73, 0.45);
        }
        .badge-official {
            background: var(--burgundy);
            color: #FFFFFF;
        }
        .badge-mine {
            background: #FBECEF;
            color: var(--burgundy);
            border: 1px solid rgba(139, 38, 53, 0.25);
        }
        .poll-stats {
            font-size: 0.9rem;
            font-weight: 700;
            color: var(--ink);
            white-space: nowrap;
        }
        .poll-stats span {
            color: var(--muted);
            font-weight: 500;
            font-size: 0.82rem;
            margin-left: 0.25rem;
        }
        .bar-track {
            width: 100%;
            height: 11px;
            background: var(--surface-soft);
            border-radius: 999px;
            overflow: hidden;
        }
        .bar-fill {
            height: 100%;
            border-radius: 999px;
            background: linear-gradient(90deg, #B57F50 0%, #C99A49 100%);
        }
        .bar-fill.is-leader,
        .bar-fill.is-official {
            background: linear-gradient(90deg, var(--burgundy) 0%, #B44455 100%);
        }
        .voters-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.35rem;
            margin-top: 0.55rem;
        }
        .voter-chip {
            font-size: 0.78rem;
            font-weight: 600;
            color: var(--ink);
            background: var(--surface-soft);
            padding: 0.2rem 0.6rem;
            border-radius: 999px;
        }
        .voter-chip.is-mine {
            background: #FBECEF;
            color: var(--burgundy);
        }

        /* Custom theories wall */
        .theory-card {
            background: var(--surface);
            border-left: 3.5px solid var(--gold);
            border-top: 1px solid var(--border);
            border-right: 1px solid var(--border);
            border-bottom: 1px solid var(--border);
            border-radius: 12px;
            padding: 0.75rem 1rem;
            margin-bottom: 0.55rem;
            box-shadow: 0 2px 8px rgba(43, 33, 24, 0.03);
        }
        .theory-text {
            font-size: 0.94rem;
            color: var(--ink);
            font-style: italic;
            margin: 0 0 0.28rem 0;
        }
        .theory-meta {
            font-size: 0.78rem;
            color: var(--muted);
            font-weight: 600;
        }

        /* Admin status bar */
        .admin-banner {
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 0.5rem;
            background: #F3ECE0;
            border: 1px solid var(--gold);
            border-radius: 12px;
            padding: 0.6rem 0.9rem;
            margin-bottom: 0.8rem;
            font-size: 0.86rem;
            font-weight: 600;
            color: var(--ink);
        }

        /* Footer & subtle local mode badge */
        .local-note {
            text-align: center;
            font-size: 0.78rem;
            color: #8A621B;
            background: #FDF6E6;
            border: 1px dashed rgba(201, 154, 73, 0.6);
            border-radius: 10px;
            padding: 0.45rem 0.8rem;
            margin-bottom: 1rem;
        }
        .footer {
            text-align: center;
            font-size: 0.8rem;
            color: var(--muted);
            margin-top: 2.2rem;
            padding-top: 1rem;
            border-top: 1px solid var(--border);
        }

        /* Admin expander polish */
        div[data-testid="stExpander"] {
            margin-top: 1.5rem;
            border: 1px solid var(--border) !important;
            border-radius: 14px !important;
            background: rgba(255, 255, 255, 0.75) !important;
        }

        @media (max-width: 640px) {
            .block-container {
                padding-top: 1.2rem;
                padding-left: 0.9rem;
                padding-right: 0.9rem;
            }
            .kpi-grid {
                grid-template-columns: 1fr;
                gap: 0.55rem;
            }
            .st-key-options-grid button {
                min-height: 70px !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero(state: AppState) -> None:
    if state.revealed:
        kicker = "🎉 Verdict officiel"
        subtitle = (
            f"Le mystère est levé ! Voici ce qu'<strong>{html.escape(COUPLE_LABEL)}</strong> "
            "nous réservaient — et qui avait vu juste."
        )
    else:
        kicker = "✨ Grande Annonce"
        subtitle = (
            f"Le <strong>{html.escape(EVENT_DISPLAY_DATE)}</strong>, ils ont une grande nouvelle "
            "à nous annoncer.<br/>Les votes restent <strong>secrets</strong> jusqu'à la révélation !"
        )

    st.markdown(
        f"""
        <div class="hero">
            <div class="hero-kicker">{kicker}</div>
            <h1 class="hero-title">Anto <span>&amp;</span> Clem</h1>
            <p class="hero-sub">{subtitle}</p>
            <div class="hero-divider"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_countdown() -> None:
    countdown_html = f"""
        <!DOCTYPE html>
        <html lang="fr">
        <head>
        <meta charset="utf-8" />
        <link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@700&family=Plus+Jakarta+Sans:wght@600;700&display=swap" rel="stylesheet" />
        <style>
            * {{ box-sizing: border-box; margin: 0; padding: 0; }}
            body {{
                background: transparent;
                font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
                display: flex;
                justify-content: center;
                align-items: center;
                padding: 8px 0;
            }}
            .wrap {{
                display: flex;
                gap: 10px;
                justify-content: center;
                align-items: center;
                flex-wrap: nowrap;
            }}
            .tile {{
                min-width: 72px;
                background: #FFFFFF;
                border: 1px solid #E8DEC9;
                border-radius: 14px;
                padding: 10px 12px 9px;
                text-align: center;
                box-shadow: 0 4px 14px rgba(43, 33, 24, 0.05);
            }}
            .num {{
                font-family: 'Playfair Display', Georgia, serif;
                font-size: 1.7rem;
                font-weight: 700;
                color: #8B2635;
                line-height: 1.05;
            }}
            .lbl {{
                font-size: 0.65rem;
                font-weight: 700;
                letter-spacing: 0.14em;
                text-transform: uppercase;
                color: #706050;
                margin-top: 3px;
            }}
            .sep {{
                color: #C99A49;
                font-size: 1.15rem;
                font-weight: 700;
                user-select: none;
            }}
            .live {{
                background: linear-gradient(135deg, #8B2635, #6E1C28);
                color: #FFFFFF;
                padding: 12px 22px;
                border-radius: 999px;
                font-weight: 700;
                font-size: 0.98rem;
                box-shadow: 0 6px 18px rgba(139, 38, 53, 0.25);
                text-align: center;
            }}
            @media (max-width: 420px) {{
                .wrap {{ gap: 6px; }}
                .tile {{ min-width: 62px; padding: 8px 8px 7px; }}
                .num {{ font-size: 1.4rem; }}
                .sep {{ font-size: 0.95rem; }}
            }}
        </style>
        </head>
        <body>
            <div id="cd" class="wrap">
                <div class="tile"><div class="num" id="d">--</div><div class="lbl">Jours</div></div>
                <div class="sep">·</div>
                <div class="tile"><div class="num" id="h">--</div><div class="lbl">Heures</div></div>
                <div class="sep">·</div>
                <div class="tile"><div class="num" id="m">--</div><div class="lbl">Min</div></div>
                <div class="sep">·</div>
                <div class="tile"><div class="num" id="s">--</div><div class="lbl">Sec</div></div>
            </div>
            <script>
                const target = new Date("{EVENT_ISO_JS}").getTime();
                function pad(n) {{ return String(n).padStart(2, '0'); }}
                function tick() {{
                    const diff = target - Date.now();
                    const root = document.getElementById("cd");
                    if (diff <= 0) {{
                        root.innerHTML = '<div class="live">🎉 C\\'est l\\'heure de la grande annonce !</div>';
                        return;
                    }}
                    const days = Math.floor(diff / 86400000);
                    const hours = Math.floor((diff % 86400000) / 3600000);
                    const mins = Math.floor((diff % 3600000) / 60000);
                    const secs = Math.floor((diff % 60000) / 1000);
                    document.getElementById("d").textContent = pad(days);
                    document.getElementById("h").textContent = pad(hours);
                    document.getElementById("m").textContent = pad(mins);
                    document.getElementById("s").textContent = pad(secs);
                }}
                tick();
                setInterval(tick, 1000);
            </script>
        </body>
        </html>
        """
    if hasattr(st, "iframe"):
        st.iframe(countdown_html, height=96)
    else:
        components.html(countdown_html, height=96)


def render_storage_notice() -> None:
    if get_storage_backend() == "local":
        st.markdown(
            '<div class="local-note">🧪 <strong>Mode local (démo)</strong> — '
            "votes stockés dans <code>data/votes.json</code>. "
            f"Mot de passe admin de démo : <code>{html.escape(LOCAL_DEV_ADMIN_PASSWORD)}</code>.</div>",
            unsafe_allow_html=True,
        )


def render_vote_confirmation(votes: list[Vote]) -> None:
    """Confirmation shown to a guest BEFORE the reveal — strictly hides other votes."""
    if st.session_state.pop("just_voted", False):
        st.balloons()

    last_vote = st.session_state.get("last_vote")
    if not last_vote:
        st.session_state["show_confirmation"] = False
        st.rerun()
        return

    opt = OPTIONS_BY_ID.get(last_vote["option_id"])
    emoji = opt.emoji if opt else "✨"
    verb = "mis à jour" if last_vote.get("is_update") else "enregistré"
    extra_html = (
        f'<div class="confirm-sub">Ta précision : « {html.escape(last_vote["theorie_libre"])} »</div>'
        if last_vote.get("theorie_libre")
        else ""
    )
    total = len(votes)
    plural = "s" if total > 1 else ""

    st.markdown(
        (
            f'<div class="confirm-card">'
            f'<div class="confirm-label">✅ Pari {verb} !</div>'
            f'<p class="confirm-main">'
            f'Merci {html.escape(last_vote["prenom"])}, tu mises sur<br/>'
            f'<span>{emoji} {html.escape(last_vote["option_label"])}</span>'
            f"</p>"
            f"{extra_html}"
            f'<div class="secret-lock-badge">'
            f"🔒 Les votes des autres restent secrets jusqu'à l'annonce officielle ({total} pari{plural} enregistré{plural})"
            f"</div>"
            f"</div>"
        ),
        unsafe_allow_html=True,
    )

    with st.container(key="confirm-actions"):
        if st.button("✏️ Modifier mon pari", type="secondary", use_container_width=True):
            st.session_state["show_confirmation"] = False
            st.rerun()


def render_betting_closed_view(votes: list[Vote]) -> None:
    total = len(votes)
    plural = "s" if total > 1 else ""
    st.markdown(
        f"""
        <div class="confirm-card closed">
            <div class="confirm-label">🔒 Paris clôturés</div>
            <p class="confirm-main">Les jeux sont faits !</p>
            <p class="confirm-sub">
                {total} pari{plural} enregistré{plural}. Plus qu'à attendre que l'administrateur
                dévoile la grande annonce et les résultats officiels…
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_voting_view(votes: list[Vote]) -> None:
    if votes:
        plural = "s" if len(votes) > 1 else ""
        st.markdown(
            f'<div style="text-align:center; margin-bottom: 0.9rem;">'
            f'<span class="votes-pill">🤫 Déjà {len(votes)} pari{plural} dans l\'enveloppe scellée</span>'
            f"</div>",
            unsafe_allow_html=True,
        )

    st.markdown(
        '<div class="section-heading">Fais ton pari</div>'
        '<div class="section-hint">'
        "Entre ton prénom, choisis ce que tu penses le plus probable, puis valide. "
        "Personne ne verra les réponses avant la grande annonce !"
        "</div>",
        unsafe_allow_html=True,
    )

    prenom = st.text_input(
        "Ton prénom",
        value=st.session_state.get("prenom_draft", ""),
        placeholder="Ex : Léa, Lucas, Maman…",
        max_chars=40,
        key="prenom_input",
    )
    st.session_state["prenom_draft"] = prenom

    st.markdown("<div style='height: 0.35rem;'></div>", unsafe_allow_html=True)

    selected_id: str | None = st.session_state.get("selected_option_id")

    with st.container(key="options-grid"):
        for i in range(0, len(OPTIONS), 2):
            cols = st.columns(2, gap="small")
            for col, opt in zip(cols, OPTIONS[i : i + 2]):
                is_selected = selected_id == opt.id
                check = "  ✓" if is_selected else ""
                label = f"{opt.emoji} **{opt.label}**{check}  \n{opt.subtitle}"
                with col:
                    if st.button(
                        label,
                        key=f"opt_{opt.id}",
                        type="primary" if is_selected else "secondary",
                        use_container_width=True,
                    ):
                        st.session_state["selected_option_id"] = opt.id
                        st.rerun()

        # Full-width card for "Autre théorie" so the grid stays balanced
        is_custom_selected = selected_id == CUSTOM_OPTION.id
        custom_check = "  ✓" if is_custom_selected else ""
        custom_label = (
            f"{CUSTOM_OPTION.emoji} **{CUSTOM_OPTION.label}**{custom_check}  \n"
            f"{CUSTOM_OPTION.subtitle}"
        )
        if st.button(
            custom_label,
            key=f"opt_{CUSTOM_OPTION.id}",
            type="primary" if is_custom_selected else "secondary",
            use_container_width=True,
        ):
            st.session_state["selected_option_id"] = CUSTOM_OPTION.id
            st.rerun()

    st.markdown("<div style='height: 0.45rem;'></div>", unsafe_allow_html=True)

    is_custom_chosen = st.session_state.get("selected_option_id") == CUSTOM_OPTION.id
    theorie_label = (
        "✨ Décris ton autre théorie (obligatoire)"
        if is_custom_chosen
        else "💡 Une précision sur ton pari ? (optionnel)"
    )
    theorie_placeholder = (
        "Ex : Ils ouvrent un food truck de crêpes, ils adoptent un lama, ils partent vivre à Lisbonne…"
        if is_custom_chosen
        else "Ex : Un mariage surprise en Italie, un déménagement à Bordeaux, des jumeaux…"
    )
    theorie = st.text_area(
        theorie_label,
        value=st.session_state.get("theorie_draft", ""),
        placeholder=theorie_placeholder,
        max_chars=240,
        height=82,
        key="theorie_input",
    )
    st.session_state["theorie_draft"] = theorie

    st.markdown("<div style='height: 0.4rem;'></div>", unsafe_allow_html=True)

    with st.container(key="submit-bar"):
        submit_clicked = st.button(
            "📩 Glisser mon pari dans l'enveloppe",
            type="primary",
            use_container_width=True,
        )

    if submit_clicked:
        clean_name = " ".join(prenom.strip().split())
        clean_theory = theorie.strip()
        chosen_id = selected_id

        if not clean_name:
            st.warning("Ajoute d'abord ton prénom pour qu'on sache qui avait raison le 28/12 😉")
            return

        if not chosen_id:
            if clean_theory:
                chosen_id = CUSTOM_OPTION.id
            else:
                st.warning("Clique sur l'une des propositions ci-dessus !")
                return
        elif chosen_id == CUSTOM_OPTION.id and not clean_theory:
            st.warning("Précise ton « Autre théorie » dans le champ juste au-dessus pour valider 😉")
            return

        try:
            with st.spinner("Enregistrement secret de ton pari…"):
                saved_vote, is_update = save_vote(clean_name, chosen_id, clean_theory)
        except Exception:
            st.error(
                "Oups, impossible d'enregistrer ton pari pour le moment. "
                "Réessaie dans quelques secondes !"
            )
            return

        st.session_state["last_vote"] = {
            "prenom": saved_vote.prenom,
            "option_id": saved_vote.option_id,
            "option_label": saved_vote.option_label,
            "theorie_libre": saved_vote.theorie_libre,
            "is_update": is_update,
        }
        st.session_state["selected_option_id"] = saved_vote.option_id
        st.session_state["just_voted"] = True
        st.session_state["show_confirmation"] = True
        st.rerun()


def _official_label(state: AppState) -> tuple[str, str]:
    """Return (emoji, label) for the official answer, if set."""
    if not state.official_option_id:
        return "", ""
    if state.official_option_id == CUSTOM_OPTION.id and state.official_custom_label:
        return CUSTOM_OPTION.emoji, state.official_custom_label
    opt = OPTIONS_BY_ID.get(state.official_option_id)
    if opt:
        return opt.emoji, opt.label
    return "🎉", state.official_option_id


def render_results_dashboard(
    votes: list[Vote],
    state: AppState,
    *,
    is_admin_preview: bool = False,
) -> None:
    last_vote = st.session_state.get("last_vote")
    my_name_key = (
        " ".join(str(last_vote["prenom"]).strip().split()).casefold()
        if last_vote
        else ""
    )

    if state.revealed and not is_admin_preview:
        celebrate_key = f"celebrated_{state.revealed_at or 'yes'}"
        if not st.session_state.get(celebrate_key):
            st.balloons()
            st.session_state[celebrate_key] = True

    if state.revealed and state.official_option_id:
        off_emoji, off_label = _official_label(state)
        st.markdown(
            f"""
            <div class="confirm-card verdict">
                <div class="confirm-label">🎉 La vraie annonce d'Anto &amp; Clem</div>
                <p class="confirm-main"><span>{off_emoji} {html.escape(off_label)}</span></p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        winners = [v for v in votes if v.option_id == state.official_option_id]
        if winners:
            chips = "".join(
                f'<span class="winner-chip">🏆 {html.escape(w.prenom)}</span>'
                for w in winners
            )
            title = (
                "Bravo à notre champion !" if len(winners) == 1 else f"Bravo aux {len(winners)} gagnants !"
            )
            st.markdown(
                f"""
                <div class="winners-card">
                    <div class="winners-title">{title}</div>
                    <div>{chips}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                """
                <div class="winners-card">
                    <div class="winners-title">Personne n'avait deviné !</div>
                    <div style="font-size:0.9rem; color:#706050;">Anto &amp; Clem ont réussi à surprendre absolument tout le monde 🤭</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    if not votes:
        st.info("Aucun pari enregistré pour l'instant.")
        return

    grouped: dict[str, list[Vote]] = defaultdict(list)
    for v in votes:
        grouped[v.option_id].append(v)

    all_options = list(OPTIONS)
    if grouped.get(CUSTOM_OPTION.id) or state.official_option_id == CUSTOM_OPTION.id:
        all_options.append(CUSTOM_OPTION)

    ranked = sorted(
        enumerate(all_options),
        key=lambda pair: (-len(grouped.get(pair[1].id, [])), pair[0]),
    )

    total_votes = len(votes)
    top_count = max(len(grouped.get(opt.id, [])) for _, opt in ranked)
    leaders = [opt for _, opt in ranked if len(grouped.get(opt.id, [])) == top_count and top_count > 0]
    theories = [v for v in votes if v.theorie_libre]

    leader_text = (
        f"{leaders[0].emoji} {leaders[0].label}"
        if len(leaders) == 1
        else f"Égalité ({len(leaders)})"
    )

    st.markdown(
        f"""
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-value">{total_votes}</div>
                <div class="kpi-label">Pari{'s' if total_votes > 1 else ''}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-value kpi-value-small">{html.escape(leader_text)}</div>
                <div class="kpi-label">Le plus voté</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-value">{len(theories)}</div>
                <div class="kpi-label">Théorie{'s' if len(theories) > 1 else ''} bonus</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    heading = "Aperçu confidentiel des votes" if is_admin_preview else "Résultats des paris"
    hint = (
        "Visible uniquement par toi tant que tu n'as pas cliqué sur « Révéler »."
        if is_admin_preview
        else "Voici comment toute la famille avait parié !"
    )
    st.markdown(
        f'<div class="section-heading">{heading}</div>'
        f'<div class="section-hint">{hint}</div>',
        unsafe_allow_html=True,
    )

    for _, opt in ranked:
        opt_votes = grouped.get(opt.id, [])
        count = len(opt_votes)
        pct = (count / total_votes * 100) if total_votes else 0.0
        is_official = state.revealed and state.official_option_id == opt.id
        is_leader = count == top_count and count > 0 and not is_official
        is_mine = bool(not is_admin_preview and last_vote and last_vote["option_id"] == opt.id)

        card_classes = ["poll-card"]
        if is_official:
            card_classes.append("is-official")
        elif is_leader:
            card_classes.append("is-leader")

        badges = ""
        if is_official:
            badges += '<span class="badge badge-official">Vraie annonce</span>'
        elif is_leader:
            badges += '<span class="badge badge-leader">En tête</span>'
        if is_mine:
            badges += '<span class="badge badge-mine">Ton pari</span>'

        voters_html = ""
        if opt_votes:
            chips = []
            for v in opt_votes:
                v_is_mine = (
                    not is_admin_preview
                    and my_name_key
                    and " ".join(v.prenom.strip().split()).casefold() == my_name_key
                )
                chip_cls = "voter-chip is-mine" if v_is_mine else "voter-chip"
                chips.append(f'<span class="{chip_cls}">{html.escape(v.prenom)}</span>')
            voters_html = f'<div class="voters-row">{"".join(chips)}</div>'

        bar_cls = "bar-fill is-official" if is_official else ("bar-fill is-leader" if is_leader else "bar-fill")

        st.markdown(
            (
                f'<div class="{" ".join(card_classes)}">'
                f'<div class="poll-top">'
                f'<div class="poll-name">{opt.emoji} {html.escape(opt.label)} {badges}</div>'
                f'<div class="poll-stats">{pct:.0f}%<span>({count} vote{"s" if count > 1 else ""})</span></div>'
                f"</div>"
                f'<div class="bar-track">'
                f'<div class="{bar_cls}" style="width: {pct:.1f}%;"></div>'
                f"</div>"
                f"{voters_html}"
                f"</div>"
            ),
            unsafe_allow_html=True,
        )

    if theories:
        st.markdown("<div style='height: 0.6rem;'></div>", unsafe_allow_html=True)
        st.markdown(
            '<div class="section-heading">💡 Les autres théories de la famille</div>'
            '<div class="section-hint">Idées bonus, précisions et théories les plus folles :</div>',
            unsafe_allow_html=True,
        )
        for v in reversed(theories):
            opt = OPTIONS_BY_ID.get(v.option_id)
            opt_tag = f"{opt.emoji} {opt.label}" if opt else v.option_label
            st.markdown(
                f"""
                <div class="theory-card">
                    <p class="theory-text">« {html.escape(v.theorie_libre)} »</p>
                    <div class="theory-meta">— {html.escape(v.prenom)} · {html.escape(opt_tag)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def _votes_to_csv(votes: list[Vote]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["timestamp", "prenom", "option_id", "option_label", "theorie_libre"])
    for v in votes:
        writer.writerow([v.timestamp, v.prenom, v.option_id, v.option_label, v.theorie_libre])
    return buf.getvalue().encode("utf-8")


def render_admin_panel(votes: list[Vote], state: AppState) -> None:
    is_admin = bool(st.session_state.get("is_admin", False))
    expected_pw, is_local_fallback = get_configured_admin_password()

    expander_label = "🔓 Espace admin (connecté)" if is_admin else "🔒 Espace admin"
    with st.expander(expander_label, expanded=is_admin):
        if not is_admin:
            if not expected_pw:
                st.warning(
                    "Aucun mot de passe admin n'est configuré. "
                    "Ajoute une section `[admin]` avec `password = \"...\"` dans les Secrets Streamlit."
                )
                return

            if is_local_fallback:
                st.caption(
                    f"Mode démo local : mot de passe par défaut `{LOCAL_DEV_ADMIN_PASSWORD}`. "
                    "En ligne, configure `[admin] password` dans les Secrets Streamlit."
                )

            with st.form("admin_login_form", clear_on_submit=True):
                pw = st.text_input("Mot de passe administrateur", type="password")
                login_btn = st.form_submit_button("Se connecter")

            if login_btn:
                if verify_admin_password(pw):
                    st.session_state["is_admin"] = True
                    st.rerun()
                else:
                    st.error("Mot de passe incorrect.")
            return

        # Authenticated admin controls
        visibility_label = "🟢 Résultats PUBLICS (révélés)" if state.revealed else "🔒 Résultats SECRETS (admin seul)"
        betting_label = "⛔ Paris fermés" if state.betting_closed else "🟢 Paris ouverts"
        st.markdown(
            f'<div class="admin-banner"><span>{visibility_label}</span><span>{betting_label}</span></div>',
            unsafe_allow_html=True,
        )

        all_choices = list(OPTIONS) + [CUSTOM_OPTION]
        choice_ids = [o.id for o in all_choices]
        choice_labels = {o.id: f"{o.emoji} {o.label}" for o in all_choices}
        default_idx = (
            choice_ids.index(state.official_option_id)
            if state.official_option_id in choice_ids
            else 0
        )

        chosen_official_id = st.selectbox(
            "Quelle est la vraie grande annonce ?",
            options=choice_ids,
            index=default_idx,
            format_func=lambda oid: choice_labels[oid],
            key="admin_official_select",
        )

        custom_official_label = ""
        if chosen_official_id == CUSTOM_OPTION.id:
            custom_official_label = st.text_input(
                "Précise la vraie annonce hors liste",
                value=state.official_custom_label,
                placeholder="Ex : Ils partent vivre à Lisbonne !",
                key="admin_custom_official",
            )

        with st.container(key="admin-actions"):
            col_reveal, col_lock, col_refresh = st.columns([1.4, 1.1, 0.9], gap="small")
            with col_reveal:
                if not state.revealed:
                    if st.button("🎉 Révéler à tous", type="primary", use_container_width=True):
                        if chosen_official_id == CUSTOM_OPTION.id and not custom_official_label.strip():
                            st.warning("Précise d'abord le texte de la vraie annonce hors liste.")
                        else:
                            new_state = AppState(
                                revealed=True,
                                betting_closed=True,
                                official_option_id=chosen_official_id,
                                official_custom_label=custom_official_label.strip(),
                                revealed_at=datetime.now(EVENT_TIMEZONE).isoformat(timespec="seconds"),
                            )
                            save_state(new_state)
                            st.rerun()
                else:
                    if st.button("🔒 Remettre en secret", type="secondary", use_container_width=True):
                        new_state = AppState(
                            revealed=False,
                            betting_closed=state.betting_closed,
                            official_option_id=chosen_official_id,
                            official_custom_label=custom_official_label.strip(),
                            revealed_at="",
                        )
                        save_state(new_state)
                        st.rerun()

            with col_lock:
                lock_label = "🟢 Rouvrir paris" if state.betting_closed else "⛔ Clore paris"
                if st.button(lock_label, type="secondary", use_container_width=True):
                    new_state = AppState(
                        revealed=state.revealed,
                        betting_closed=not state.betting_closed,
                        official_option_id=state.official_option_id,
                        official_custom_label=state.official_custom_label,
                        revealed_at=state.revealed_at,
                    )
                    save_state(new_state)
                    st.rerun()

            with col_refresh:
                if st.button("🔄 Actualiser", type="secondary", use_container_width=True):
                    clear_all_caches()
                    st.rerun()

        if state.revealed and (
            chosen_official_id != state.official_option_id
            or custom_official_label.strip() != state.official_custom_label
        ):
            if st.button("💾 Mettre à jour la vraie annonce affichée", use_container_width=True):
                new_state = AppState(
                    revealed=True,
                    betting_closed=state.betting_closed,
                    official_option_id=chosen_official_id,
                    official_custom_label=custom_official_label.strip(),
                    revealed_at=state.revealed_at or datetime.now(EVENT_TIMEZONE).isoformat(timespec="seconds"),
                )
                save_state(new_state)
                st.rerun()

        st.divider()
        render_results_dashboard(votes, state, is_admin_preview=True)

        col_dl, col_logout = st.columns([1.4, 1], gap="small")
        with col_dl:
            if votes:
                st.download_button(
                    "⬇️ Exporter les paris (CSV)",
                    data=_votes_to_csv(votes),
                    file_name="paris-anto-et-clem.csv",
                    mime="text/csv",
                    use_container_width=True,
                )
        with col_logout:
            if st.button("Se déconnecter", key="admin_logout_btn", use_container_width=True):
                st.session_state["is_admin"] = False
                st.rerun()


def _describe_gsheets_error(exc: Exception) -> str:
    """Return a concise, secret-safe diagnostic label for Streamlit Cloud debugging."""
    err_name = type(exc).__name__
    msg = str(exc)
    msg_lower = msg.lower()
    if isinstance(exc, PermissionError) or "403" in msg or "permission" in msg_lower or "does not have permission" in msg_lower:
        return f"Accès refusé ({err_name}) — vérifie que la Google Sheet est bien partagée en Éditeur avec le client_email du compte de service et que les APIs Sheets/Drive sont activées."
    if "404" in msg or "not found" in msg_lower or "spreadsheetnotfound" in err_name.lower():
        return f"Feuille introuvable ({err_name}) — vérifie spreadsheet_url et que la feuille est partagée avec client_email."
    if "private" in msg_lower or "pem" in msg_lower or "padding" in msg_lower or "deserialize" in msg_lower or "key" in msg_lower and "value" in err_name.lower():
        return f"Clé privée invalide ({err_name}) — vérifie le champ private_key dans [gcp_service_account] (guillemets et \\n)."
    if "invalid_grant" in msg_lower or "jwt" in msg_lower:
        return f"Authentification Google refusée ({err_name}) — vérifie private_key et client_email."
    if "api has not been used" in msg_lower or "disabled" in msg_lower:
        return f"API Google désactivée ({err_name}) — active Google Sheets API et Google Drive API sur le projet GCP."
    safe_msg = "" if "PRIVATE KEY" in msg else msg[:180]
    return f"Détail technique : {err_name}" + (f" ({safe_msg})" if safe_msg else "")


def main() -> None:
    inject_styles()

    load_error: str | None = None
    try:
        state = load_state()
    except Exception as exc:
        logger.exception("Failed to load app state from Google Sheets")
        load_error = _describe_gsheets_error(exc)
        state = AppState()

    try:
        votes = load_votes()
    except Exception as exc:
        logger.exception("Failed to load votes from Google Sheets")
        if load_error is None:
            load_error = _describe_gsheets_error(exc)
        votes = []

    if load_error:
        st.error(
            "Impossible de se connecter à Google Sheets pour le moment.\n\n"
            f"{load_error}"
        )

    render_hero(state)
    if not state.revealed:
        render_countdown()
    render_storage_notice()

    if state.revealed:
        render_results_dashboard(votes, state, is_admin_preview=False)
    elif state.betting_closed:
        render_betting_closed_view(votes)
    elif st.session_state.get("show_confirmation") and st.session_state.get("last_vote"):
        render_vote_confirmation(votes)
    else:
        render_voting_view(votes)

    render_admin_panel(votes, state)

    st.markdown(
        '<div class="footer">Parions-Mariage · Rendez-vous le 28 décembre à 19h00 pour le verdict au Whitefield pour les plus chanceux🥂</div>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
