from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

APP_TITLE = "Parions sur l'annonce !"
COUPLE_LABEL = "Anto & Clem"
EVENT_TIMEZONE = ZoneInfo("Europe/Paris")
EVENT_DATETIME = datetime(2026, 12, 28, 19, 0, 0, tzinfo=EVENT_TIMEZONE)
EVENT_ISO_JS = "2026-12-28T19:00:00+01:00"
EVENT_DISPLAY_DATE = "28 décembre à 19h00"


@dataclass(frozen=True)
class Option:
    id: str
    emoji: str
    label: str
    subtitle: str


OPTIONS: tuple[Option, ...] = (
    Option(
        id="mariage",
        emoji="💍",
        label="Mariage !",
        subtitle="La demande a été faite, sortez vos plus belles tenues",
    ),
    Option(
        id="pacs",
        emoji="📜",
        label="PACS",
        subtitle="Version express, romantique… et fiscalement maline",
    ),
    Option(
        id="bebe",
        emoji="👶",
        label="Bébé en route",
        subtitle="Un mini Anto ou une mini Clem arrive bientôt",
    ),
    Option(
        id="achat_immo",
        emoji="🏠",
        label="Achat maison / appart",
        subtitle="Direction le notaire et la pendaison de crémaillère",
    ),
    Option(
        id="demenagement",
        emoji="📦",
        label="Déménagement / Expat",
        subtitle="Nouvelle ville, nouvelle région… ou nouveau pays !",
    ),
    Option(
        id="nouveau_boulot",
        emoji="💼",
        label="Nouveau boulot",
        subtitle="Grosse promo, reconversion ou job de rêve",
    ),
    Option(
        id="animal",
        emoji="🐶",
        label="Adoption d'un animal",
        subtitle="Un chien, un chat… ou un alpaga dans le salon",
    ),
    Option(
        id="tour_du_monde",
        emoji="✈️",
        label="Tour du monde / Sabbatique",
        subtitle="Ils plaquent tout pour partir à l'aventure",
    ),
    Option(
        id="projet_fou",
        emoji="🚀",
        label="Projet fou / Startup",
        subtitle="Ouverture d'un resto, d'un gîte ou lancement de boîte",
    ),
    Option(
        id="blague",
        emoji="🤡",
        label="Pure blague / Troll",
        subtitle="Rien de tout ça, ils veulent juste nous voir stresser",
    ),
)

CUSTOM_OPTION = Option(
    id="autre",
    emoji="✨",
    label="Autre théorie",
    subtitle="Une idée totalement hors catégorie",
)

OPTIONS_BY_ID: dict[str, Option] = {
    **{opt.id: opt for opt in OPTIONS},
    CUSTOM_OPTION.id: CUSTOM_OPTION,
}
