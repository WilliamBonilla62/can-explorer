from __future__ import annotations

from collections.abc import Callable, Collection
from typing import cast, Any

import dearpygui.dearpygui as dpg
from wrapt import synchronized

from can_explorer.configs import Default
from can_explorer.plotting import PlotData, PlotRow
from can_explorer.resources import Percentage
from can_explorer.tags import Tag, generate_tag
from can_explorer.ui_builder import UIBuilder

# The synchronized decorator is used to provide
# the instance with a lock for thread safety
# https://github.com/GrahamDumpleton/wrapt/blob/develop/blog/07-the-missing-synchronized-decorator.md


class PlotView:
    _format: Callable = Default.ID_FORMAT
    _height: int = Default.PLOT_HEIGHT

    def __init__(self, parent: MainView) -> None:
        self._parent = parent
        self._row_keys: list[int] = []
        self._row_values: list[PlotRow] = []

    @property
    def tag(self) -> Tag:
        return self._parent.tag

    @synchronized
    def add_row(self, can_id: int) -> None:
        self._row_keys.append(can_id)
        self._row_keys.sort()
        self._row_values.append(PlotRow(self.tag.plot_tab))
        dpg.bind_item_font(self._row_values[-1].label, self._parent.font.large)  # type: ignore

    @synchronized
    def clear(self) -> None:
        while self._row_keys:
            self.remove(self._row_keys[0])

    def get_rows(self) -> dict:
        return dict(zip(self._row_keys, self._row_values, strict=False))

    @synchronized
    def remove(self, can_id: int) -> None:
        self._row_keys.remove(can_id)
        self._sync_rows()

    @synchronized
    def update(self, can_id: int, plot_data: PlotData) -> None:
        if can_id not in self._row_keys:
            self.add_row(can_id)
            self._sync_rows()

        index = self._row_keys.index(can_id)
        self._row_values[index].update(
            label=self._format(can_id), data=plot_data, height=self._height
        )

    def _sync_rows(self) -> None:
        """
        Automatically hide's any rows not being used.
        """

        for index, row in enumerate(self._row_values):
            try:
                self._row_keys[index]
                row.show()
            except IndexError:
                row.hide()

    def set_format(self, id_format: Callable) -> None:
        """
        Set the format CAN id's will be displayed as.

        Args:
            id_format (Callable)
        """
        for can_id, row in self.get_rows().items():
            row.update(label=id_format(can_id))

        self._format = id_format

    def set_height(self, height: int) -> None:
        """
        Set the height of all plots.

        Args:
            height (int)
        """
        for row in self._row_values:
            row.update(height=height)

        self._height = height


class SignalPlotView:
    _format: Callable = str  # Signal names are strings
    _height: int = Default.PLOT_HEIGHT

    def __init__(self, parent: MainView) -> None:
        self._parent = parent
        self._row_keys: list[str] = []
        self._row_values: list[PlotRow] = []

    @property
    def tag(self) -> Tag:
        return self._parent.tag

    @synchronized
    def add_row(self, signal_name: str) -> None:
        self._row_keys.append(signal_name)
        self._row_keys.sort()
        self._row_values.append(PlotRow(self.tag.signals_tab))
        dpg.bind_item_font(self._row_values[-1].label, self._parent.font.large)  # type: ignore

    @synchronized
    def clear(self) -> None:
        while self._row_keys:
            self.remove(self._row_keys[0])

    def get_rows(self) -> dict:
        return dict(zip(self._row_keys, self._row_values, strict=False))

    @synchronized
    def remove(self, signal_name: str) -> None:
        self._row_keys.remove(signal_name)
        self._sync_rows()

    @synchronized
    def update(self, signal_name: str, plot_data: PlotData) -> None:
        if signal_name not in self._row_keys:
            self.add_row(signal_name)
            self._sync_rows()

        index = self._row_keys.index(signal_name)
        self._row_values[index].update(
            label=self._format(signal_name), data=plot_data, height=self._height
        )

    def _sync_rows(self) -> None:
        """
        Automatically hide's any rows not being used.
        """

        for index, row in enumerate(self._row_values):
            try:
                self._row_keys[index]
                row.show()
            except IndexError:
                row.hide()

    def set_height(self, height: int) -> None:
        """
        Set the height of all plots.

        Args:
            height (int)
        """
        for row in self._row_values:
            row.update(height=height)

        self._height = height


class SettingsView:

    @property
    def tag(self) -> Tag:
        return self._parent.tag

    def update_message(self, can_id: int, message_name: str, signals: dict[str, Any]) -> None:
        import time
        current_time = time.time()
        msg_key = f"msg_{can_id}"
        
        if msg_key not in self._message_nodes:
            with dpg.parent(self.tag.pcan_tab):
                with dpg.tree_node(label=f"0x{can_id:03X} - {message_name}", tag=generate_tag()) as node:
                    self._message_nodes[can_id] = node
                    # Add header for signals
                    dpg.add_text("Signals:")
        
        # Update message frequency
        if msg_key not in self._last_times:
            self._last_times[msg_key] = current_time
            self._counts[msg_key] = 1
            self._frequencies[msg_key] = 0.0
        else:
            dt = current_time - self._last_times[msg_key]
            self._counts[msg_key] += 1
            self._frequencies[msg_key] = self._counts[msg_key] / dt if dt > 0 else 0.0
            self._last_times[msg_key] = current_time
        
        # Update label with frequency
        freq = self._frequencies[msg_key]
        dpg.set_item_label(self._message_nodes[can_id], f"0x{can_id:03X} - {message_name} (Freq: {freq:.1f} Hz)")
        
        # Update signals
        for signal_name, value in signals.items():
            sig_key = f"{message_name}.{signal_name}"
            val_str = str(value)
            self._last_values[sig_key] = val_str
            
            if sig_key not in self._signal_items:
                self._signal_items[sig_key] = {}
                with dpg.parent(self._message_nodes[can_id]):
                    with dpg.group(horizontal=True):
                        dpg.add_text(f"{signal_name}: ")
                        text_tag = dpg.add_text(val_str)
                        freq_tag = dpg.add_text(" (Freq: 0.0 Hz)")
                        self._signal_items[sig_key]['value'] = text_tag
                        self._signal_items[sig_key]['freq'] = freq_tag
            else:
                dpg.set_value(self._signal_items[sig_key]['value'], val_str)
            
            # Update signal frequency
            if sig_key not in self._last_times:
                self._last_times[sig_key] = current_time
                self._counts[sig_key] = 1
                self._frequencies[sig_key] = 0.0
            else:
                dt = current_time - self._last_times[sig_key]
                self._counts[sig_key] += 1
                self._frequencies[sig_key] = self._counts[sig_key] / dt if dt > 0 else 0.0
                self._last_times[sig_key] = current_time
            
            freq_str = f" (Freq: {self._frequencies[sig_key]:.1f} Hz)"
            dpg.set_value(self._signal_items[sig_key]['freq'], freq_str)

    def clear(self) -> None:
        for node in self._message_nodes.values():
            dpg.delete_item(node)
        self._message_nodes.clear()
        self._signal_items.clear()
        self._last_values.clear()
        self._frequencies.clear()
        self._last_times.clear()
        self._counts.clear()
    def __init__(self, parent: MainView) -> None:
        self._parent = parent

    @property
    def tag(self) -> Tag:
        return self._parent.tag

    def get_interface(self) -> str:
        return dpg.get_value(self.tag.settings_interface)

    def get_channel(self) -> str:
        return dpg.get_value(self.tag.settings_channel)

    def get_baudrate(self) -> int:
        return dpg.get_value(self.tag.settings_baudrate)

    def get_dbc(self) -> str:
        return dpg.get_value(self.tag.dbc_path)

    def get_id_format(self) -> Callable:
        return cast(
            Callable,
            hex if dpg.get_value(self.tag.settings_id_format).lower() == "hex" else int,
        )

    def set_apply_button_callback(self, callback: Callable) -> None:
        dpg.configure_item(self.tag.settings_apply, callback=callback)

    def set_can_id_format_callback(self, callback: Callable) -> None:
        dpg.configure_item(self.tag.settings_id_format, callback=callback)

    def set_interface_options(
        self, iterable: Collection[str], default: str = ""
    ) -> None:
        dpg.configure_item(
            self.tag.settings_interface, items=iterable, default_value=default
        )

    def set_channel(self, channel: str = "") -> None:
        dpg.configure_item(self.tag.settings_channel, default_value=channel)

    def set_baudrate_options(
        self, iterable: Collection[str], default: str = ""
    ) -> None:
        dpg.configure_item(
            self.tag.settings_baudrate, items=iterable, default_value=default
        )


class PCANView:
    def __init__(self, parent: MainView) -> None:
        self._parent = parent
        self._message_nodes: dict[int, int] = {}  # can_id -> tree_node tag
        self._signal_items: dict[str, dict[str, int]] = {}  # full_name -> {signal_name: text_tag}
        self._last_values: dict[str, str] = {}  # full_name -> last value str
        self._frequencies: dict[str, float] = {}  # full_name -> freq
        self._last_times: dict[str, float] = {}  # full_name -> last time
        self._counts: dict[str, int] = {}  # full_name -> count

    @property
    def tag(self) -> Tag:
        return self._parent.tag

    def update_message(self, can_id: int, message_name: str, signals: dict[str, Any]) -> None:
        import time
        current_time = time.time()
        msg_key = f"msg_{can_id}"
        
        if msg_key not in self._message_nodes:
            with dpg.parent(self.tag.pcan_tab):
                with dpg.tree_node(label=f"0x{can_id:03X} - {message_name}", tag=generate_tag()) as node:
                    self._message_nodes[can_id] = node
                    # Add header for signals
                    dpg.add_text("Signals:")
        
        # Update message frequency
        if msg_key not in self._last_times:
            self._last_times[msg_key] = current_time
            self._counts[msg_key] = 1
            self._frequencies[msg_key] = 0.0
        else:
            dt = current_time - self._last_times[msg_key]
            self._counts[msg_key] += 1
            self._frequencies[msg_key] = self._counts[msg_key] / dt if dt > 0 else 0.0
            self._last_times[msg_key] = current_time
        
        # Update label with frequency
        freq = self._frequencies[msg_key]
        dpg.set_item_label(self._message_nodes[can_id], f"0x{can_id:03X} - {message_name} (Freq: {freq:.1f} Hz)")
        
        # Update signals
        for signal_name, value in signals.items():
            sig_key = f"{message_name}.{signal_name}"
            val_str = str(value)
            self._last_values[sig_key] = val_str
            
            if sig_key not in self._signal_items:
                self._signal_items[sig_key] = {}
                with dpg.parent(self._message_nodes[can_id]):
                    with dpg.group(horizontal=True):
                        dpg.add_text(f"{signal_name}: ")
                        text_tag = dpg.add_text(val_str)
                        freq_tag = dpg.add_text(" (Freq: 0.0 Hz)")
                        self._signal_items[sig_key]['value'] = text_tag
                        self._signal_items[sig_key]['freq'] = freq_tag
            else:
                dpg.set_value(self._signal_items[sig_key]['value'], val_str)
            
            # Update signal frequency
            if sig_key not in self._last_times:
                self._last_times[sig_key] = current_time
                self._counts[sig_key] = 1
                self._frequencies[sig_key] = 0.0
            else:
                dt = current_time - self._last_times[sig_key]
                self._counts[sig_key] += 1
                self._frequencies[sig_key] = self._counts[sig_key] / dt if dt > 0 else 0.0
                self._last_times[sig_key] = current_time
            
            freq_str = f" (Freq: {self._frequencies[sig_key]:.1f} Hz)"
            dpg.set_value(self._signal_items[sig_key]['freq'], freq_str)

    def clear(self) -> None:
        for node in self._message_nodes.values():
            dpg.delete_item(node)
        self._message_nodes.clear()
        self._signal_items.clear()
        self._last_values.clear()
        self._frequencies.clear()
        self._last_times.clear()
        self._counts.clear()


class MainView:
    def __init__(self, tags: Tag | None = None) -> None:
        self.tag = tags or Tag()
        self.ui = UIBuilder(self)
        self.plot = PlotView(self)
        self.signals = SignalPlotView(self)
        self.pcan = PCANView(self)
        self.settings = SettingsView(self)
        self.font = None
        self.theme = None

    def resize(self) -> None:
        dpg.set_item_height(
            self.tag.body,
            (
                dpg.get_viewport_height()
                - dpg.get_item_height(self.tag.footer)
                - Default.FOOTER_OFFSET
            ),
        )
        dpg.set_item_width(self.tag.settings_apply, dpg.get_viewport_width() // 4)

    @staticmethod
    def popup_error(name: str | Exception, info: str | Exception) -> None:
        # https://github.com/hoffstadt/DearPyGui/discussions/1308

        # guarantee these commands happen in the same frame
        with dpg.mutex():
            viewport_width = dpg.get_viewport_client_width()
            viewport_height = dpg.get_viewport_client_height()

            with dpg.window(label="ERROR", modal=True, no_close=True) as modal_id:
                dpg.add_text(name, color=(255, 0, 0))  # red
                dpg.add_separator()
                dpg.add_text(info)
                with dpg.group():
                    dpg.add_button(
                        label="Close",
                        width=-1,
                        user_data=(modal_id, True),
                        callback=lambda sender, app_data, user_data: dpg.delete_item(
                            user_data[0]
                        ),
                    )

        # guarantee these commands happen in another frame
        dpg.split_frame()
        width = dpg.get_item_width(modal_id)
        height = dpg.get_item_height(modal_id)
        dpg.set_item_pos(
            modal_id,
            [viewport_width // 2 - width // 2, viewport_height // 2 - height // 2],
        )

    def get_plot_buffer(self) -> int:
        percentage = dpg.get_value(self.tag.plot_buffer_slider)
        return Percentage.reverse(percentage, Default.BUFFER_MAX)

    def get_plot_height(self) -> int:
        percentage = dpg.get_value(self.tag.plot_height_slider)
        return Percentage.reverse(percentage, Default.PLOT_HEIGHT_MAX)

    def set_main_button_label(self, state: bool) -> None:
        dpg.set_item_label(self.tag.main_button, ("Stop", "Start")[not state])

    def set_main_button_callback(self, callback: Callable) -> None:
        dpg.configure_item(self.tag.main_button, callback=callback)

    def set_clear_button_callback(self, callback: Callable) -> None:
        dpg.configure_item(self.tag.clear_button, callback=callback)

    def set_plot_buffer_slider_callback(self, callback: Callable) -> None:
        dpg.configure_item(self.tag.plot_buffer_slider, callback=callback)

    def set_plot_height_slider_callback(self, callback: Callable) -> None:
        dpg.configure_item(self.tag.plot_height_slider, callback=callback)
