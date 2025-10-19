from __future__ import annotations

from collections.abc import Callable, Collection
from typing import cast

import dearpygui.dearpygui as dpg
from wrapt import synchronized

from can_explorer.configs import Default
from can_explorer.plotting import PlotData, PlotRow
from can_explorer.resources import Percentage
from can_explorer.tags import Tag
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


class CustomPlotView:
    """
    View for displaying a single plot with multiple selected signals
    """
    _height: int = Default.PLOT_HEIGHT

    def __init__(self, parent: MainView) -> None:
        self._parent = parent
        self._selected_signals: set[str] = set()

    @property
    def tag(self) -> Tag:
        return self._parent.tag

    def clear(self) -> None:
        """Clear the custom plot"""
        with dpg.mutex():
            if dpg.does_item_exist(self.tag.custom_plot_area):
                dpg.delete_item(self.tag.custom_plot_area, children_only=True)

    def update_plot(self, signal_data: dict[str, PlotData]) -> None:
        """
        Update the custom plot with selected signals
        
        Args:
            signal_data: Dictionary mapping signal names to their plot data
        """
        with dpg.mutex():
            if not dpg.does_item_exist(self.tag.custom_plot_area):
                return

            # Clear existing plot
            dpg.delete_item(self.tag.custom_plot_area, children_only=True)

            if not signal_data:
                with dpg.child_window(parent=self.tag.custom_plot_area):
                    dpg.add_text("No signals selected. Go to Settings to select signals for plotting.")
                return

            # Create plot with multiple signals
            with dpg.plot(
                parent=self.tag.custom_plot_area,
                height=self._height,
                label="Custom Signal Plot",
                width=-1
            ) as plot_id:
                # Add X and Y axes
                dpg.add_plot_axis(dpg.mvXAxis, label="Time")
                
                with dpg.plot_axis(dpg.mvYAxis, label="Value") as y_axis:
                    # Add each selected signal as a separate line
                    colors = [
                        (255, 0, 0, 255),    # Red
                        (0, 255, 0, 255),    # Green
                        (0, 0, 255, 255),    # Blue
                        (255, 255, 0, 255),  # Yellow
                        (255, 0, 255, 255),  # Magenta
                        (0, 255, 255, 255),  # Cyan
                        (255, 128, 0, 255),  # Orange
                        (128, 0, 255, 255),  # Purple
                    ]
                    
                    for i, (signal_name, plot_data) in enumerate(signal_data.items()):
                        color = colors[i % len(colors)]
                        dpg.add_line_series(
                            plot_data.x,
                            plot_data.y,
                            label=signal_name,
                            parent=y_axis,
                            tag=f"custom_plot_line_{i}",
                        )
                        dpg.bind_colormap(f"custom_plot_line_{i}", dpg.mvPlotColormap_Default)

            # Add legend
            with dpg.child_window(parent=self.tag.custom_plot_area, height=50, no_scrollbar=True):
                dpg.add_text("Selected Signals:")
                for signal_name in signal_data.keys():
                    dpg.add_text(f"  • {signal_name}")

    def set_height(self, height: int) -> None:
        """Set the height of the custom plot"""
        self._height = height


class SettingsView:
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

    def create_signal_selection(self, signals: list[str], callback: Callable = None) -> None:
        """Create checkboxes for signal selection in the custom plot"""
        if not dpg.does_item_exist(self.tag.signal_selection_group):
            return
            
        # Clear existing signal selection widgets
        dpg.delete_item(self.tag.signal_selection_group, children_only=True)
        
        if not signals:
            with dpg.group(parent=self.tag.signal_selection_group):
                dpg.add_text("No signals available. Load a DBC file first.")
            return
            
        with dpg.group(parent=self.tag.signal_selection_group):
            dpg.add_text("Select signals for custom plot:")
            dpg.add_separator()
            
            for signal in signals:
                # Create a unique tag for each checkbox
                checkbox_tag = f"signal_checkbox_{hash(signal)}"
                dpg.add_checkbox(
                    label=signal,
                    tag=checkbox_tag,
                    default_value=False,
                    callback=callback if callback else lambda: None
                )

    def get_selected_signals(self) -> set[str]:
        """Get the currently selected signals from checkboxes"""
        selected = set()
        if not dpg.does_item_exist(self.tag.signal_selection_group):
            return selected
            
        # Find all checkboxes in the signal selection group
        for child in dpg.get_item_children(self.tag.signal_selection_group, slot=1):
            for widget in child:
                if dpg.get_item_type(widget) == "mvAppItemType::mvCheckbox":
                    if dpg.get_value(widget):
                        label = dpg.get_item_label(widget)
                        selected.add(label)
        return selected


class MainView:
    def __init__(self, tags: Tag | None = None) -> None:
        self.tag = tags or Tag()
        self.ui = UIBuilder(self)
        self.plot = PlotView(self)
        self.signals = SignalPlotView(self)
        self.custom_plot = CustomPlotView(self)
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
