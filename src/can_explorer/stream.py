from __future__ import annotations

from time import time
import can

from .dbc_loader import DbcDatabase


class DecodingListener(can.Listener):
    """
    If a DBC is present, decode frames and forward per-signal samples via on_signal(...).
    Fallback to no-op (returning control to other listeners) if no DBC/match.
    """
    def __init__(self, dbc_db: DbcDatabase, on_signal) -> None:
        """
        on_signal: callback(msg_name, sig_name, unit, t, value)
        """
        self.dbc = dbc_db
        self.on_signal = on_signal

    def on_message_received(self, msg: can.Message) -> None:
        if not self.dbc or not self.dbc.has_db():
            return

        out = self.dbc.try_decode(msg.arbitration_id, bytes(msg.data))
        if not out:
            return

        msg_name, msg_def, decoded = out
        ts = msg.timestamp if getattr(msg, "timestamp", None) else time()
        for sig in msg_def.signals:
            name = sig.name
            if name in decoded:
                unit = sig.unit or ""
                self.on_signal(msg_name, name, unit, ts, decoded[name])
