from collections import defaultdict, deque
from typing import DefaultDict, Set

import can

from can_explorer.configs import Default
from can_explorer.plotting import PlotData, convert_payloads


class PayloadBuffer(deque):
    def __init__(self):
        self.MIN = Default.BUFFER_MIN
        self.MAX = Default.BUFFER_MAX
        super().__init__([0] * self.MAX, maxlen=self.MAX)

    def __getitem__(self, index) -> tuple:  # type: ignore [override]
        # Add ability to utilize slicing
        # Note: must convert deque to avoid runtime error
        if isinstance(index, slice):
            return tuple(self)[index.start : index.stop : index.step]
        return tuple(deque.__getitem__(self, index))


class PlotModel:
    def __init__(self) -> None:
        self._data: DefaultDict[int, PayloadBuffer] = defaultdict(PayloadBuffer)
        self._len = Default.BUFFER_SIZE

    def add_message(self, message: can.Message) -> None:
        can_id = message.arbitration_id
        val = int.from_bytes(message.data, byteorder="big")
        self._data[can_id].append(val)

    def get_data(self, can_id: int) -> PlotData:
        return convert_payloads(self._data[can_id][-self._len :])

class SignalPlotModel:
    def __init__(self) -> None:
        self._data: DefaultDict[str, PayloadBuffer] = defaultdict(PayloadBuffer)
        self._len = Default.BUFFER_SIZE

    def add_signal(self, signal_name: str, value: float) -> None:
        self._data[signal_name].append(value)

    def get_data(self, signal_name: str) -> PlotData:
        return convert_payloads(self._data[signal_name][-self._len :])

    def set_limit(self, limit: int) -> None:
        """
        Set the number of values to plot on the x axis.

        Args:
            limit (int): N values
        """
        self._len = limit


class CustomPlotModel:
    """
    Model for handling a single custom plot with multiple selected signals
    """
    def __init__(self) -> None:
        self._data: DefaultDict[str, PayloadBuffer] = defaultdict(PayloadBuffer)
        self._len = Default.BUFFER_SIZE
        self._selected_signals: Set[str] = set()

    def add_signal(self, signal_name: str, value: float) -> None:
        """Add a signal value to the buffer"""
        self._data[signal_name].append(value)

    def get_data(self, signal_name: str) -> PlotData:
        """Get plot data for a specific signal"""
        return convert_payloads(self._data[signal_name][-self._len :])

    def set_limit(self, limit: int) -> None:
        """Set the number of values to plot on the x axis"""
        self._len = limit

    def set_selected_signals(self, signals: Set[str]) -> None:
        """Set which signals should be plotted"""
        self._selected_signals = signals.copy()

    def get_selected_signals(self) -> Set[str]:
        """Get the currently selected signals"""
        return self._selected_signals.copy()

    def is_signal_selected(self, signal_name: str) -> bool:
        """Check if a signal is selected for plotting"""
        return signal_name in self._selected_signals

    def clear_data(self) -> None:
        """Clear all signal data"""
        self._data.clear()

    def get_all_signals(self) -> Set[str]:
        """Get all signal names that have data"""
        return set(self._data.keys())
