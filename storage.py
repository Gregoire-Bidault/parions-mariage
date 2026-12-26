from __future__ import annotations

import hmac
import json
import os
import re
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

from config import EVENT_TIMEZONE, OPTIONS_BY_ID

VOTES_HEADERS = ["timestamp", "prenom", "option_id", "option_label", "theorie_libre"]
CONFIG_HEADERS = ["key", "value"]
CONFIG_WORKSHEET_NAME = "Config"

LOCAL_DATA_DIR = Path(__file__).parent / "data"
LOCAL_DB_PATH = LOCAL_DATA_DIR / "votes.json"
LOCAL_STATE_PATH = LOCAL_DATA_DIR / "state.json"

LOCAL_DEV_ADMIN_PASSWORD = "demo-admin"


@dataclass
class Vote:
    timestamp: str
    prenom: str
    option_id: str
    option_label: str
    theorie_libre: str = ""


@dataclass
class AppState:
    revealed: bool = False
    betting_closed: bool = False
    official_option_id: str = ""
    official_custom_label: str = ""
    revealed_at: str = ""


def _read_secrets() -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Return (gsheets_cfg, service_account_info) if configured, else (None, None)."""
    try:
        has_gsheets = "gsheets" in st.secrets
        has_sa = "gcp_service_account" in st.secrets
        if has_gsheets and has_sa:
            return dict(st.secrets["gsheets"]), dict(st.secrets["gcp_service_account"])
    except Exception:
        return None, None
    return None, None


def get_configured_admin_password() -> tuple[str | None, bool]:
    """Return (password, is_local_dev_fallback).

    In production (Google Sheets configured), an explicit [admin] password
    in st.secrets (or ADMIN_PASSWORD env var) is strictly required.
    """
    try:
        if "admin" in st.secrets and st.secrets["admin"].get("password"):
            return str(st.secrets["admin"]["password"]), False
    except Exception:
        pass

    env_pw = os.environ.get("ADMIN_PASSWORD", "").strip()
    if env_pw:
        return env_pw, False

    if not is_gsheets_configured():
        return LOCAL_DEV_ADMIN_PASSWORD, True

    return None, False


def verify_admin_password(candidate: str) -> bool:
    expected, _ = get_configured_admin_password()
    if not expected or not candidate:
        return False
    return hmac.compare_digest(candidate, expected)


def is_gsheets_configured() -> bool:
    gsheets_cfg, sa_info = _read_secrets()
    if not gsheets_cfg or not sa_info:
        return False
    return bool(gsheets_cfg.get("spreadsheet_url") or gsheets_cfg.get("spreadsheet_id"))


def get_storage_backend() -> str:
    return "gsheets" if is_gsheets_configured() else "local"


def _extract_spreadsheet_id(spreadsheet_url: str, spreadsheet_id: str) -> str:
    if spreadsheet_id:
        return spreadsheet_id.strip()
    match = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", spreadsheet_url)
    if match:
        return match.group(1)
    return ""


@st.cache_resource(show_spinner=False)
def _get_spreadsheet(
    sa_key: tuple[tuple[str, Any], ...],
    spreadsheet_url: str,
    spreadsheet_id: str,
):
    import gspread
    from google.oauth2.service_account import Credentials

    sa_dict = dict(sa_key)
    if "private_key" in sa_dict and isinstance(sa_dict["private_key"], str):
        sa_dict["private_key"] = sa_dict["private_key"].replace("\\n", "\n").strip()
    # Guard against the common oauth2.google.com typo (correct endpoint is oauth2.googleapis.com)
    if sa_dict.get("token_uri") == "https://oauth2.google.com/token":
        sa_dict["token_uri"] = "https://oauth2.googleapis.com/token"

    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    creds = Credentials.from_service_account_info(sa_dict, scopes=scopes)
    client = gspread.authorize(creds)

    parsed_id = _extract_spreadsheet_id(spreadsheet_url, spreadsheet_id)
    if parsed_id:
        return client.open_by_key(parsed_id)
    if spreadsheet_url:
        return client.open_by_url(spreadsheet_url)
    raise ValueError("Missing spreadsheet_url or spreadsheet_id in [gsheets] secrets.")


def _open_spreadsheet():
    gsheets_cfg, sa_info = _read_secrets()
    if not gsheets_cfg or not sa_info:
        raise RuntimeError("Google Sheets secrets are not configured.")
    spreadsheet = _get_spreadsheet(
        sa_key=tuple(sorted(sa_info.items())),
        spreadsheet_url=str(gsheets_cfg.get("spreadsheet_url", "")).strip(),
        spreadsheet_id=str(gsheets_cfg.get("spreadsheet_id", "")).strip(),
    )
    votes_ws_name = str(gsheets_cfg.get("worksheet_name", "Votes")).strip() or "Votes"
    return spreadsheet, votes_ws_name


def _ensure_worksheet(spreadsheet, title: str, headers: list[str], rows: int = 200):
    import gspread

    try:
        ws = spreadsheet.worksheet(title)
    except gspread.WorksheetNotFound:
        ws = spreadsheet.add_worksheet(title=title, rows=rows, cols=len(headers))

    existing_values = ws.get_all_values()
    if not existing_values:
        ws.append_row(headers, value_input_option="USER_ENTERED")
    elif existing_values[0] != headers:
        end_col = chr(ord("A") + len(headers) - 1)
        ws.update(range_name=f"A1:{end_col}1", values=[headers])
    return ws


def _normalize_row(raw: dict[str, Any]) -> Vote:
    option_id = str(raw.get("option_id", "")).strip()
    fallback_label = OPTIONS_BY_ID[option_id].label if option_id in OPTIONS_BY_ID else option_id
    return Vote(
        timestamp=str(raw.get("timestamp", "")).strip(),
        prenom=str(raw.get("prenom", "")).strip(),
        option_id=option_id,
        option_label=str(raw.get("option_label", fallback_label)).strip() or fallback_label,
        theorie_libre=str(raw.get("theorie_libre", "")).strip(),
    )


def _load_local_votes() -> list[Vote]:
    if not LOCAL_DB_PATH.exists():
        return []
    try:
        data = json.loads(LOCAL_DB_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            return []
        return [_normalize_row(row) for row in data if isinstance(row, dict)]
    except (json.JSONDecodeError, OSError):
        return []


def _save_local_votes(votes: list[Vote]) -> None:
    LOCAL_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOCAL_DB_PATH.write_text(
        json.dumps([asdict(v) for v in votes], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"true", "1", "yes", "oui"}


def _state_from_dict(data: dict[str, Any]) -> AppState:
    return AppState(
        revealed=_parse_bool(data.get("revealed", False)),
        betting_closed=_parse_bool(data.get("betting_closed", False)),
        official_option_id=str(data.get("official_option_id", "")).strip(),
        official_custom_label=str(data.get("official_custom_label", "")).strip(),
        revealed_at=str(data.get("revealed_at", "")).strip(),
    )


def _load_local_state() -> AppState:
    if not LOCAL_STATE_PATH.exists():
        return AppState()
    try:
        data = json.loads(LOCAL_STATE_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return AppState()
        return _state_from_dict(data)
    except (json.JSONDecodeError, OSError):
        return AppState()


def _save_local_state(state: AppState) -> None:
    LOCAL_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOCAL_STATE_PATH.write_text(
        json.dumps(asdict(state), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


@st.cache_data(ttl=10, show_spinner=False)
def _load_gsheets_votes_cached() -> list[dict[str, str]]:
    spreadsheet, votes_ws_name = _open_spreadsheet()
    ws = _ensure_worksheet(spreadsheet, votes_ws_name, VOTES_HEADERS)
    records = ws.get_all_records(expected_headers=VOTES_HEADERS)
    return [asdict(_normalize_row(r)) for r in records if str(r.get("prenom", "")).strip()]


@st.cache_data(ttl=10, show_spinner=False)
def _load_gsheets_state_cached() -> dict[str, str]:
    spreadsheet, _ = _open_spreadsheet()
    ws = _ensure_worksheet(spreadsheet, CONFIG_WORKSHEET_NAME, CONFIG_HEADERS, rows=40)
    rows = ws.get_all_values()
    result: dict[str, str] = {}
    for row in rows[1:]:
        if len(row) >= 2 and row[0].strip():
            result[row[0].strip()] = row[1].strip()
    return result


def load_votes() -> list[Vote]:
    if is_gsheets_configured():
        return [_normalize_row(r) for r in _load_gsheets_votes_cached()]
    return _load_local_votes()


def load_state() -> AppState:
    if is_gsheets_configured():
        return _state_from_dict(_load_gsheets_state_cached())
    return _load_local_state()


def clear_all_caches() -> None:
    _load_gsheets_votes_cached.clear()
    _load_gsheets_state_cached.clear()


def save_state(state: AppState) -> AppState:
    if is_gsheets_configured():
        spreadsheet, _ = _open_spreadsheet()
        ws = _ensure_worksheet(spreadsheet, CONFIG_WORKSHEET_NAME, CONFIG_HEADERS, rows=40)
        payload = [
            CONFIG_HEADERS,
            ["revealed", "true" if state.revealed else "false"],
            ["betting_closed", "true" if state.betting_closed else "false"],
            ["official_option_id", state.official_option_id],
            ["official_custom_label", state.official_custom_label],
            ["revealed_at", state.revealed_at],
        ]
        ws.clear()
        ws.update(range_name=f"A1:B{len(payload)}", values=payload)
        _load_gsheets_state_cached.clear()
        return state

    _save_local_state(state)
    return state


def save_vote(prenom: str, option_id: str, theorie_libre: str = "") -> tuple[Vote, bool]:
    """Save or update a vote by normalized first name.

    Returns (saved_vote, is_update).
    """
    clean_name = " ".join(prenom.strip().split())
    clean_theory = theorie_libre.strip()
    opt = OPTIONS_BY_ID[option_id]
    now_iso = datetime.now(EVENT_TIMEZONE).isoformat(timespec="seconds")

    vote = Vote(
        timestamp=now_iso,
        prenom=clean_name,
        option_id=opt.id,
        option_label=opt.label,
        theorie_libre=clean_theory,
    )
    name_key = clean_name.casefold()

    if is_gsheets_configured():
        spreadsheet, votes_ws_name = _open_spreadsheet()
        ws = _ensure_worksheet(spreadsheet, votes_ws_name, VOTES_HEADERS)
        all_rows = ws.get_all_values()
        match_row_index: int | None = None
        for idx, row in enumerate(all_rows[1:], start=2):
            if len(row) >= 2 and " ".join(row[1].strip().split()).casefold() == name_key:
                match_row_index = idx
                break

        row_values = [
            vote.timestamp,
            vote.prenom,
            vote.option_id,
            vote.option_label,
            vote.theorie_libre,
        ]
        if match_row_index is not None:
            ws.update(range_name=f"A{match_row_index}:E{match_row_index}", values=[row_values])
            is_update = True
        else:
            ws.append_row(row_values, value_input_option="USER_ENTERED")
            is_update = False

        _load_gsheets_votes_cached.clear()
        return vote, is_update

    votes = _load_local_votes()
    is_update = False
    for i, existing in enumerate(votes):
        if " ".join(existing.prenom.strip().split()).casefold() == name_key:
            votes[i] = vote
            is_update = True
            break
    if not is_update:
        votes.append(vote)

    _save_local_votes(votes)
    return vote, is_update
