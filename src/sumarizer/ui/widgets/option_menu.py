"""Custom OptionMenu with CTk popup instead of native tk.Menu."""

from __future__ import annotations

from collections.abc import Callable, Sequence
import tkinter as tk
import tkinter.font as tkfont

import customtkinter as ctk

from sumarizer.ui.theme import (
    ACCENT,
    BG_HOVER,
    BG_INPUT,
    BG_SELECTED,
    BG_SIDEBAR,
    TEXT_BODY,
)

_ITEM_HEIGHT = 30
_MAX_VISIBLE_ITEMS = 8
_POPUP_PAD = 4
_POPUP_BORDER = 1
# Trigger chrome: label padx L+R + chevron width + chevron padx R
_TRIGGER_CHROME_PX = 12 + 4 + 20 + 10
# Item button horizontal padding approx (CTk internal)
_ITEM_CHROME_PX = 24
# CTkScrollbar default unscaled width contribution inside ScrollableFrame
_SCROLLBAR_CTK = 16


def _ellipsize(text: str, max_width_px: int, font: tkfont.Font) -> str:
    """Truncate ``text`` with '...' so measured width fits ``max_width_px``."""
    if max_width_px <= 0 or not text:
        return text
    if font.measure(text) <= max_width_px:
        return text
    ellipsis = "..."
    ellipsis_w = font.measure(ellipsis)
    if ellipsis_w >= max_width_px:
        return ellipsis
    budget = max_width_px - ellipsis_w
    low, high = 0, len(text)
    best = 0
    while low <= high:
        mid = (low + high) // 2
        if font.measure(text[:mid]) <= budget:
            best = mid
            low = mid + 1
        else:
            high = mid - 1
    return text[:best] + ellipsis if best > 0 else ellipsis


class StyledOptionMenu(ctk.CTkFrame):
    """Discord-styled select: rounded trigger + CTkToplevel list (not tk.Menu)."""

    def __init__(
        self,
        master,
        *,
        variable: ctk.StringVar | None = None,
        values: Sequence[str] | None = None,
        command: Callable[[str], None] | None = None,
        height: int = 32,
        corner_radius: int = 8,
        **_kwargs: object,
    ) -> None:
        super().__init__(master, fg_color="transparent")

        self._variable = variable or ctk.StringVar(master=self)
        self._values: list[str] = list(values or [])
        self._command = command
        self._height = height
        self._corner_radius = corner_radius
        self._popup: tk.Toplevel | None = None
        self._outside_bind_id: str | None = None
        self._label_font = ctk.CTkFont(size=13)
        self._tk_font = tkfont.Font(family=self._label_font.cget("family"), size=13)

        self._shell = ctk.CTkFrame(
            self,
            height=height,
            corner_radius=corner_radius,
            fg_color=BG_INPUT,
            border_width=0,
        )
        self._shell.pack(fill="both", expand=True)
        self._shell.pack_propagate(False)
        self._shell.grid_columnconfigure(0, weight=1)
        self._shell.grid_rowconfigure(0, weight=1)

        self._label = ctk.CTkLabel(
            self._shell,
            text="",
            anchor="w",
            text_color=TEXT_BODY,
            font=self._label_font,
            width=1,
        )
        self._label.grid(row=0, column=0, sticky="ew", padx=(12, 4))

        self._chevron = ctk.CTkLabel(
            self._shell,
            text="▼",
            width=20,
            text_color=TEXT_BODY,
            font=ctk.CTkFont(size=10),
        )
        self._chevron.grid(row=0, column=1, sticky="e", padx=(0, 10))

        for widget in (self._shell, self._label, self._chevron):
            widget.bind("<Button-1>", self._on_trigger)
            widget.configure(cursor="hand2")

        self._shell.bind("<Configure>", self._on_shell_configure)

        self._variable.trace_add("write", lambda *_: self._sync_label())
        if self._values and not self._variable.get():
            self._variable.set(self._values[0])
        self._sync_label()

    def configure(self, **kwargs: object) -> None:  # type: ignore[override]
        if "values" in kwargs:
            self._values = list(kwargs.pop("values"))  # type: ignore[arg-type]
            current = self._variable.get()
            if self._values and current not in self._values:
                self._variable.set(self._values[0])
            self._sync_label()
        if "variable" in kwargs:
            self._variable = kwargs.pop("variable")  # type: ignore[assignment]
            self._variable.trace_add("write", lambda *_: self._sync_label())
            self._sync_label()
        if "command" in kwargs:
            self._command = kwargs.pop("command")  # type: ignore[assignment]
        if kwargs:
            super().configure(**kwargs)

    def cget(self, attribute_name: str) -> object:
        if attribute_name == "values":
            return list(self._values)
        if attribute_name == "variable":
            return self._variable
        return super().cget(attribute_name)

    def _label_max_width_px(self) -> int:
        shell_w = self._shell.winfo_width()
        if shell_w <= 1:
            return 0
        return max(0, shell_w - _TRIGGER_CHROME_PX)

    def _on_shell_configure(self, _event=None) -> None:
        self._sync_label()

    def _sync_label(self) -> None:
        label_px = self._label_max_width_px()
        if label_px > 0:
            label_ctk = max(1, int(self._reverse_widget_scaling(label_px)))
            self._label.configure(width=label_ctk)
        text = self._variable.get() or (self._values[0] if self._values else "")
        display = _ellipsize(text, label_px, self._tk_font)
        self._label.configure(text=display)

    def _on_trigger(self, _event=None) -> None:
        if self._popup is not None and self._popup.winfo_exists():
            self._close_popup()
            return
        self._open_popup()

    def _make_item_button(self, master, value: str, selected: bool, item_text_px: int) -> ctk.CTkButton:
        display = _ellipsize(value, item_text_px, self._tk_font)
        return ctk.CTkButton(
            master,
            text=display,
            anchor="w",
            height=_ITEM_HEIGHT,
            corner_radius=6,
            fg_color=BG_SELECTED if selected else "transparent",
            hover_color=BG_HOVER,
            text_color=TEXT_BODY,
            border_width=1 if selected else 0,
            border_color=ACCENT if selected else BG_SIDEBAR,
            font=self._label_font,
            command=lambda v=value: self._select(v),
        )

    def _open_popup(self) -> None:
        if not self._values:
            return

        self.update_idletasks()
        width_px = int(self._shell.winfo_width())
        if width_px <= 1:
            width_px = max(int(self.winfo_width()), 160)

        width_ctk = max(1.0, float(self._reverse_widget_scaling(width_px)))
        needs_scroll = len(self._values) > _MAX_VISIBLE_ITEMS
        visible = min(len(self._values), _MAX_VISIBLE_ITEMS)
        list_height_ctk = visible * _ITEM_HEIGHT + 2 * _POPUP_PAD
        popup_h_px = int(round(float(self._apply_widget_scaling(list_height_ctk + 2 * _POPUP_BORDER))))

        inner_pad = 2 * _POPUP_PAD + 2 * _POPUP_BORDER
        item_text_px = max(
            20,
            width_px - int(self._apply_widget_scaling(inner_pad + _ITEM_CHROME_PX)),
        )

        popup = tk.Toplevel(self)
        popup.withdraw()
        popup.overrideredirect(True)
        popup.configure(bg=BG_SIDEBAR)
        try:
            popup.attributes("-topmost", True)
        except tk.TclError:
            pass
        self._popup = popup

        frame = ctk.CTkFrame(
            popup,
            corner_radius=8,
            fg_color=BG_SIDEBAR,
            border_width=_POPUP_BORDER,
            border_color=BG_HOVER,
            width=width_ctk,
            height=list_height_ctk + 2 * _POPUP_BORDER,
        )
        frame.pack(fill="both", expand=True)
        frame.pack_propagate(False)

        current = self._variable.get()

        if needs_scroll:
            list_width_ctk = max(1.0, width_ctk - 2 * _POPUP_PAD - _SCROLLBAR_CTK)
            container: ctk.CTkBaseClass = ctk.CTkScrollableFrame(
                frame,
                fg_color=BG_SIDEBAR,
                width=list_width_ctk,
                height=list_height_ctk,
                corner_radius=0,
            )
            container.pack(fill="both", expand=True, padx=_POPUP_PAD, pady=_POPUP_PAD)
            for value in self._values:
                self._make_item_button(
                    container, value, value == current, item_text_px
                ).pack(fill="x", pady=1)
        else:
            container = ctk.CTkFrame(frame, fg_color=BG_SIDEBAR, corner_radius=0)
            container.pack(fill="both", expand=True, padx=_POPUP_PAD, pady=_POPUP_PAD)
            for value in self._values:
                self._make_item_button(
                    container, value, value == current, item_text_px
                ).pack(fill="x", pady=1)

        x = self._shell.winfo_rootx()
        y = self._shell.winfo_rooty() + self._shell.winfo_height() + 2
        popup.geometry(f"{width_px}x{popup_h_px}+{x}+{y}")
        popup.minsize(width_px, popup_h_px)
        popup.maxsize(width_px, popup_h_px)
        popup.deiconify()
        popup.focus_force()
        popup.update_idletasks()
        popup.geometry(f"{width_px}x{popup_h_px}+{x}+{y}")

        popup.bind("<Escape>", lambda _e: self._close_popup())
        self.after(80, self._bind_outside_click)

    def _bind_outside_click(self) -> None:
        if self._popup is None or not self._popup.winfo_exists():
            return
        root = self.winfo_toplevel()
        self._outside_bind_id = root.bind("<Button-1>", self._on_global_click, add="+")

    def _widget_is_descendant(self, widget, ancestor) -> bool:
        w = widget
        while w is not None:
            if w == ancestor:
                return True
            w = getattr(w, "master", None)
        return False

    def _on_global_click(self, event) -> None:
        if self._popup is None or not self._popup.winfo_exists():
            return
        widget = event.widget
        try:
            if self._widget_is_descendant(widget, self._popup) or self._widget_is_descendant(
                widget, self
            ):
                return
        except Exception:
            pass
        self._close_popup()

    def _select(self, value: str) -> None:
        self._variable.set(value)
        self._close_popup()
        if self._command is not None:
            self._command(value)

    def _close_popup(self) -> None:
        root = self.winfo_toplevel()
        if self._outside_bind_id is not None:
            try:
                root.unbind("<Button-1>", self._outside_bind_id)
            except Exception:
                pass
            self._outside_bind_id = None
        if self._popup is not None:
            try:
                if self._popup.winfo_exists():
                    self._popup.destroy()
            except Exception:
                pass
            self._popup = None

    def destroy(self) -> None:
        self._close_popup()
        super().destroy()
