"""Orifice Calculator - Android (Kivy) app for steam flow through an orifice."""
from kivy.app import App
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.checkbox import CheckBox
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.uix.togglebutton import ToggleButton

from orifice_core import (ATM_BAR, DP_TO_PA, PRESSURE_TO_BAR,
                          calc_steam_flow)

Window.softinput_mode = "below_target"
Window.clearcolor = (0.97, 0.98, 0.99, 1)

INK = (0.1, 0.13, 0.2, 1)
ACCENT = (0.05, 0.4, 0.75, 1)
H = dp(44)


def wrap_label(text="", **kw):
    lbl = Label(text=text, color=kw.pop("color", INK), size_hint_y=None,
                halign=kw.pop("halign", "left"), valign="middle",
                markup=True, **kw)
    lbl.bind(width=lambda i, w: setattr(i, "text_size", (w, None)))
    lbl.bind(texture_size=lambda i, ts: setattr(i, "height", max(ts[1], H)))
    return lbl


def section(text):
    lbl = wrap_label(f"[b]{text}[/b]", color=ACCENT, font_size="17sp")
    lbl.height = dp(36)
    return lbl


def num_input(text="", hint=""):
    return TextInput(text=text, hint_text=hint, multiline=False,
                     input_filter="float", input_type="number",
                     write_tab=False, size_hint_x=0.5, padding=[dp(8)] * 4,
                     font_size="16sp")


class OrificeApp(App):
    title = "Orifice Calculator"

    def build(self):
        root = BoxLayout(orientation="vertical")
        scroll = ScrollView(do_scroll_x=False)
        self.grid = GridLayout(cols=1, spacing=dp(6), padding=dp(12),
                               size_hint_y=None)
        self.grid.bind(minimum_height=self.grid.setter("height"))
        scroll.add_widget(self.grid)
        root.add_widget(scroll)
        g = self.grid

        title = wrap_label("[b]Orifice Calculator[/b]", font_size="24sp",
                           halign="center")
        g.add_widget(title)
        g.add_widget(wrap_label("Steam flow through an orifice plate "
                                "(ISO 5167-2)", halign="center",
                                font_size="13sp"))

        # Mode
        g.add_widget(section("Calculation mode"))
        mrow = BoxLayout(size_hint_y=None, height=H, spacing=dp(6))
        self.b_dp = ToggleButton(text="dP given", group="mode", state="down")
        self.b_pp = ToggleButton(text="P1 & P2 given", group="mode")
        for b in (self.b_dp, self.b_pp):
            b.bind(on_release=self.mode_changed)
            mrow.add_widget(b)
        g.add_widget(mrow)

        # Geometry
        g.add_widget(section("Pipe & orifice"))
        self.D = self.add_row("Pipe inside dia. D (mm)", num_input("100"))
        self.d = self.add_row("Orifice bore d (mm)", num_input("50"))
        self.taps = self.add_row("Tapping type", self.spinner(
            "Flange", ["Flange", "Corner", "D and D/2"]))
        self.cd = self.add_row("Fixed Cd (blank = auto)", num_input("", "auto"))

        # Steam
        g.add_widget(section("Steam conditions"))
        self.p_unit = self.add_row("Pressure unit", self.spinner(
            "bar", list(PRESSURE_TO_BAR)))
        self.p_type = self.add_row("Pressure type", self.spinner(
            "Gauge", ["Gauge", "Absolute"]))
        self.p1 = self.add_row("Upstream pressure P1", num_input("10"))

        self.dp_unit = self.spinner("mbar", list(DP_TO_PA))
        self.dp_unit.size_hint_x = 0.2
        self.dp = num_input("250")
        self.dp.size_hint_x = 0.3
        r = BoxLayout(size_hint_y=None, height=H, spacing=dp(4))
        r.add_widget(wrap_label("Differential pressure dP", size_hint_x=0.5))
        r.add_widget(self.dp)
        r.add_widget(self.dp_unit)
        g.add_widget(r)

        self.p2 = self.add_row("Downstream pressure P2", num_input("9.7"))

        sat_row = BoxLayout(size_hint_y=None, height=H)
        sat_row.add_widget(wrap_label("Saturated steam (T from P1)",
                                      size_hint_x=0.8))
        self.sat = CheckBox(size_hint_x=0.2, color=ACCENT)
        self.sat.bind(active=self.sat_changed)
        sat_row.add_widget(self.sat)
        g.add_widget(sat_row)

        self.t = self.add_row("Temperature (°C)", num_input("200"))
        self.k = self.add_row("Isentropic exp. κ (blank = auto)",
                              num_input("", "auto"))

        # Buttons
        brow = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
        calc = Button(text="Calculate", background_normal="",
                      background_color=ACCENT, bold=True, font_size="17sp")
        calc.bind(on_release=lambda *_: self.calculate())
        clr = Button(text="Clear results", size_hint_x=0.5)
        clr.bind(on_release=lambda *_: self.show(""))
        brow.add_widget(calc)
        brow.add_widget(clr)
        g.add_widget(brow)

        g.add_widget(section("Results"))
        self.out = wrap_label("")
        g.add_widget(self.out)
        g.add_widget(wrap_label(
            "Steam tables: IAPWS-IF97 (built in). Gauge pressure uses "
            f"atmosphere = {ATM_BAR} bar.", font_size="12sp",
            color=(0.4, 0.45, 0.5, 1)))

        self.mode_changed()
        return root

    # ---- helpers
    def spinner(self, text, values):
        return Spinner(text=text, values=values, size_hint_x=0.5,
                       background_normal="", background_color=(0.88, 0.92, 0.97, 1),
                       color=INK)

    def add_row(self, label, widget):
        r = BoxLayout(size_hint_y=None, height=H, spacing=dp(4))
        r.add_widget(wrap_label(label, size_hint_x=0.5))
        r.add_widget(widget)
        self.grid.add_widget(r)
        return widget

    def mode_changed(self, *_):
        dp_mode = self.b_dp.state == "down"
        if self.b_dp.state == "normal" and self.b_pp.state == "normal":
            self.b_dp.state = "down"
            dp_mode = True
        self.dp.disabled = not dp_mode
        self.dp_unit.disabled = not dp_mode
        self.p2.disabled = dp_mode

    def sat_changed(self, _cb, active):
        self.t.disabled = active

    def num(self, widget, name, blank_ok=False):
        s = widget.text.strip().replace(",", ".")
        if not s:
            if blank_ok:
                return None
            raise ValueError(f"Enter a value for: {name}")
        try:
            return float(s)
        except ValueError:
            raise ValueError(f"Invalid number for: {name}")

    def p_abs(self, value):
        bar = value * PRESSURE_TO_BAR[self.p_unit.text]
        return bar + ATM_BAR if self.p_type.text == "Gauge" else bar

    def show(self, text):
        self.out.text = text

    # ---- calculate
    def calculate(self):
        try:
            D = self.num(self.D, "Pipe diameter")
            d = self.num(self.d, "Orifice bore")
            p1 = self.p_abs(self.num(self.p1, "P1"))
            kappa = self.num(self.k, "κ", True)
            cd = self.num(self.cd, "Fixed Cd", True)
            sat = self.sat.active
            t = 0.0 if sat else self.num(self.t, "Temperature")
            if self.b_dp.state == "down":
                dp_pa = self.num(self.dp, "dP") * DP_TO_PA[self.dp_unit.text]
                r = calc_steam_flow(D, d, self.taps.text, p1, t, kappa,
                                    dp_pa=dp_pa, saturated=sat, fixed_cd=cd)
            else:
                p2 = self.p_abs(self.num(self.p2, "P2"))
                r = calc_steam_flow(D, d, self.taps.text, p1, t, kappa,
                                    p2_abs_bar=p2, saturated=sat, fixed_cd=cd)
        except ValueError as e:
            self.show(f"[color=b91c1c][b]Input error:[/b] {e}[/color]")
            return
        except Exception as e:
            self.show(f"[color=b91c1c][b]Error:[/b] {e}[/color]")
            return

        lines = [
            f"[size=22sp][b]{r['qm_kg_h']:,.1f} kg/h[/b][/size]",
            f"{r['qm_t_h']:.3f} t/h   |   {r['qm_kg_s']:.4f} kg/s",
            "",
            f"Steam temperature: {r['t_c']:.1f} °C (Tsat {r['tsat_c']:.1f} °C)",
            f"Steam density: {r['rho']:.4f} kg/m³",
            f"Discharge coeff. C: {r['C']:.4f}",
            f"Expansibility ε: {r['eps']:.4f}   (κ = {r['kappa']:.3f})",
            f"Beta ratio β: {r['beta']:.4f}",
            f"Reynolds no. Re_D: {r['Re']:,.0f}",
            f"Pipe velocity: {r['velocity']:.2f} m/s",
            f"dP used: {r['dp_pa'] / 100:.2f} mbar",
            f"P2 absolute: {r['p2_abs_bar']:.4f} bar",
        ]
        if r["warnings"]:
            lines.append("")
            lines += [f"[color=b45309]⚠ {w}[/color]" for w in r["warnings"]]
        self.show("\n".join(lines))


if __name__ == "__main__":
    OrificeApp().run()
