"""Trade logging to CSV (always) and Google Sheets (optional).

The CSV logger has no external dependencies and works immediately. The Sheets
logger is best-effort: if gspread or credentials are missing it logs a warning
and the bot keeps running on CSV alone.
"""
from __future__ import annotations

import csv
import os
from datetime import datetime, timezone
from typing import Any

_HEADERS = [
    "timestamp", "coin", "side", "entry_price", "exit_price",
    "quantity", "strategy", "pnl_usd", "pnl_pct", "reason",
]


class TradeLogger:
    def __init__(self, csv_file: str, sheets_cfg: dict[str, Any] | None = None) -> None:
        self.csv_file = csv_file
        self._init_csv()
        self._sheet = None
        if sheets_cfg and sheets_cfg.get("enabled"):
            self._init_sheets(sheets_cfg)

    def _init_csv(self) -> None:
        if not os.path.exists(self.csv_file):
            with open(self.csv_file, "w", newline="", encoding="utf-8") as fh:
                csv.writer(fh).writerow(_HEADERS)

    def _init_sheets(self, cfg: dict[str, Any]) -> None:
        try:
            import gspread
            from google.oauth2.service_account import Credentials

            scopes = [
                "https://www.googleapis.com/auth/spreadsheets",
                "https://www.googleapis.com/auth/drive",
            ]
            creds = Credentials.from_service_account_file(
                cfg["credentials_file"], scopes=scopes
            )
            client = gspread.authorize(creds)
            try:
                sh = client.open(cfg["spreadsheet_name"])
            except gspread.SpreadsheetNotFound:
                sh = client.create(cfg["spreadsheet_name"])
            self._sheet = sh.sheet1
            if not self._sheet.row_values(1):
                self._sheet.append_row(_HEADERS)
        except Exception as exc:  # noqa: BLE001 - never let logging crash the bot
            print(f"[logger] Google Sheets disabled ({exc}); using CSV only.")
            self._sheet = None

    def log(self, record: dict[str, Any]) -> None:
        """Append one completed trade. Missing fields default to empty."""
        record.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
        row = [record.get(h, "") for h in _HEADERS]
        with open(self.csv_file, "a", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerow(row)
        if self._sheet is not None:
            try:
                self._sheet.append_row(row)
            except Exception as exc:  # noqa: BLE001
                print(f"[logger] Sheets append failed ({exc}); CSV still written.")
