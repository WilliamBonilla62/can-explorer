from __future__ import annotations

import enum

import can
from can.bus import BusABC

from can_explorer.configs import Default
from can_explorer.models import PlotModel, SignalPlotModel, CustomPlotModel
from can_explorer.views import MainView
from can_explorer.dbc_loader import DbcDatabase

class State(enum.Flag):
    RUNNING = True
    STOPPED = False


class Controller:
    def __init__(
        self,
        model: PlotModel,
        signal_model: SignalPlotModel,
        view: MainView,
        bus: BusABC | None = None,
        refresh_rate: float | None = Default.REFRESH_RATE,
    ) -> None:
        self.model = model
        self.signal_model = signal_model
        self.custom_plot_model = CustomPlotModel()
        self.view = view
        self.notififer: can.Notifier | None = None

        self._bus = bus
        self._rate = refresh_rate
        self._state = State.STOPPED
        self.dbc = DbcDatabase()
        self._available_signals: list[str] = []

    @property
    def state(self) -> State:
        return self._state

    @property
    def bus(self) -> BusABC:
        if self._bus is None:
            raise RuntimeError("Must apply settings before starting")
        return self._bus

    def is_active(self) -> bool:
        return bool(self.state)

    def set_bus(self, bus: BusABC) -> None:
        """
        Set CAN bus to use during controller loop.
        """
        self._bus = bus

    def start(self) -> None:
        """
        Initialize and start the controller loop.

        Raises:
            Exception: If CAN bus does not exist.
        """

        if self.state == State.RUNNING:
            raise RuntimeError("App is already running")

        self.notifier = can.Notifier(self.bus, [self._on_message_received])
        self.view.set_main_button_label(True)
        self._state = State.RUNNING

    def stop(self) -> None:
        """
        Stop the controller loop.
        """
        if self.state == State.STOPPED:
            return

        self.notifier.stop()
        self.view.set_main_button_label(False)
        self._state = State.STOPPED

    def _on_message_received(self, message: can.Message):
        self.model.add_message(message)
        plot_data = self.model.get_data(message.arbitration_id)
        self.view.plot.update(message.arbitration_id, plot_data)

        # Decode signals if DBC is loaded
        if self.dbc.has_db():
            decoded = self.dbc.try_decode(message.arbitration_id, message.data)
            if decoded:
                _, msg_def, signals = decoded
                for signal_name, value in signals.items():
                    full_name = f"{msg_def.name}.{signal_name}"
                    signal_value = value.value if hasattr(value, 'value') else value
                    self.signal_model.add_signal(full_name, float(signal_value))
                    plot_data = self.signal_model.get_data(full_name)
                    self.view.signals.update(full_name, plot_data)
                    
                    # Add to custom plot model if signal is selected
                    if self.custom_plot_model.is_signal_selected(full_name):
                        self.custom_plot_model.add_signal(full_name, float(signal_value))
                
                # Update custom plot with selected signals
                self._update_custom_plot()

    def start_stop_button_callback(self, *args, **kwargs) -> None:
        self.stop() if self.is_active() else self.start()

    def clear_button_callback(self, *args, **kwargs) -> None:
        self.view.plot.clear()
        self.view.signals.clear()
        self.view.custom_plot.clear()
        self.custom_plot_model.clear_data()

    def plot_buffer_slider_callback(self, *args, **kwargs) -> None:
        self.model.set_limit(self.view.get_plot_buffer())
        for can_id in self.view.plot.get_rows():
            plot_data = self.model.get_data(can_id)
            self.view.plot.update(can_id, plot_data)
        self.signal_model.set_limit(self.view.get_plot_buffer())
        for signal_name in self.view.signals.get_rows():
            plot_data = self.signal_model.get_data(signal_name)
            self.view.signals.update(signal_name, plot_data)
        self.custom_plot_model.set_limit(self.view.get_plot_buffer())
        self._update_custom_plot()

    def plot_height_slider_callback(self, *args, **kwargs) -> None:
        self.view.plot.set_height(self.view.get_plot_height())
        self.view.signals.set_height(self.view.get_plot_height())
        self.view.custom_plot.set_height(self.view.get_plot_height())

    def settings_apply_button_callback(self, *args, **kwargs) -> None:
        if self.is_active():
            raise RuntimeError("App must be stopped before applying new settings")

        user_settings = dict(
            interface=self.view.settings.get_interface(),
            channel=self.view.settings.get_channel(),
            baudrate=self.view.settings.get_baudrate(),
        )

        bus = can.Bus(**{k: v for k, v in user_settings.items() if v})  # type: ignore [arg-type]
        self.set_bus(bus)

        # Load/clear DBC based on settings
        try:
            dbc_path = self.view.settings.get_dbc()
            if dbc_path:
                self.dbc.load(dbc_path)
                self._update_available_signals()
                self.view.settings.create_signal_selection(
                    self._available_signals, 
                    self.update_custom_plot_selection
                )
            else:
                self.dbc.clear()
                self._available_signals = []
                self.view.settings.create_signal_selection([], None)
        except Exception as e:
            # Non-fatal: keep running with ID labels if DBC fails
            self.view.popup_error(name="DBC load error", info=str(e))

        # Refresh plot labels with DBC-preferred formatter
        base = self.view.settings.get_id_format()  # hex or int
        self.view.plot.set_format(self._labeler_with_dbc(base))

    def settings_can_id_format_callback(self, *args, **kwargs) -> None:
        base = self.view.settings.get_id_format()
        self.view.plot.set_format(self._labeler_with_dbc(base))

    def _labeler_with_dbc(self, base_format):
        """
        Return a function: int(can_id) -> str(label)
        Prefers DBC names; falls back to base_format (hex/int).
        """
        def fmt(can_id: int) -> str:
            msg = None
            try:
                msg = self.dbc.get_message(can_id)
            except Exception:
                msg = None
            if msg:
                # If exactly one signal, show Message.Signal; else just Message
                if getattr(msg, "signals", None) and len(msg.signals) == 1:
                    return f"{msg.name}.{msg.signals[0].name}"
                return msg.name
            return base_format(can_id)

        return fmt

    def _update_available_signals(self) -> None:
        """Update the list of available signals from the loaded DBC"""
        self._available_signals = []
        if self.dbc.has_db():
            for message in self.dbc.db.messages:
                for signal in message.signals:
                    full_name = f"{message.name}.{signal.name}"
                    self._available_signals.append(full_name)
            self._available_signals.sort()

    def _update_custom_plot(self) -> None:
        """Update the custom plot with selected signals"""
        selected_signals = self.view.settings.get_selected_signals()
        self.custom_plot_model.set_selected_signals(selected_signals)
        
        # Get plot data for selected signals
        signal_data = {}
        for signal_name in selected_signals:
            if signal_name in self.custom_plot_model.get_all_signals():
                plot_data = self.custom_plot_model.get_data(signal_name)
                signal_data[signal_name] = plot_data
        
        # Update the view
        self.view.custom_plot.update_plot(signal_data)

    def update_custom_plot_selection(self, *args, **kwargs) -> None:
        """Callback for when signal selection changes"""
        self._update_custom_plot()

    def setup_custom_plot_callbacks(self) -> None:
        """Setup callbacks for custom plot functionality"""
        # This method can be used for any additional setup if needed
        pass
