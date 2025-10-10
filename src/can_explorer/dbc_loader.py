from __future__ import annotations
from pathlib import Path
from typing import Optional, Tuple, Dict, Any

import cantools


class DbcDatabase:
    """
    Thin wrapper around cantools to:
      - load a .dbc
      - fast lookup by frame_id
      - decode frames to {signal_name: value}
    """
    def __init__(self) -> None:
        self.db: Optional[cantools.database.can.Database] = None
        self._by_id: dict[int, cantools.database.can.Message] = {}

    def clear(self) -> None:
        self.db = None
        self._by_id.clear()

    def load(self, path: str | Path) -> None:
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(p)
        self.db = cantools.database.load_file(str(p))
        self._by_id = {m.frame_id: m for m in self.db.messages}  # type: ignore[attr-defined]

    def has_db(self) -> bool:
        return self.db is not None

    def get_message(self, arbitration_id: int):
        if not self.db:
            return None
        msg = self._by_id.get(arbitration_id)
        if msg is None:
            try:
                msg = self.db.get_message_by_frame_id(arbitration_id)
            except KeyError:
                return None
        return msg

    def try_decode(self, arbitration_id: int, data: bytes
                   ) -> Optional[Tuple[str, "cantools.database.can.Message", Dict[str, Any]]]:
        """
        Returns (message_name, message_def, decoded_signals) or None if unknown/not decodable.
        """
        msg = self.get_message(arbitration_id)
        if msg is None:
            return None
        try:
            decoded = msg.decode(data)
        except Exception:
            return None
        return msg.name, msg, decoded
