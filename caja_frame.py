"""
caja_frame.py
Modulo de control de caja: abrir la caja al inicio del turno con un fondo
inicial, y cerrarla al final contando el efectivo real para compararlo
contra lo que el sistema esperaba (corte de caja).
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

import database as db
import theme
from tooltip import add_tooltip


class CajaFrame(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self._build_ui()

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self.status_frame = ttk.Frame(self, padding=20, style="Card.TFrame")
        self.status_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=20)
        self.status_frame.columnconfigure(1, weight=1)

        history_frame = ttk.Frame(self, padding=(20, 0, 20, 20))
        history_frame.grid(row=1, column=0, sticky="nsew")
        history_frame.rowconfigure(1, weight=1)
        history_frame.columnconfigure(0, weight=1)

        ttk.Label(history_frame, text="Historial de cortes de caja", style="Subtitle.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 8))

        columns = ("apertura", "cierre", "fondo", "esperado", "real", "diferencia", "usuario")
        self.tree = ttk.Treeview(history_frame, columns=columns, show="headings")
        headers = {"apertura": "Apertura", "cierre": "Cierre", "fondo": "Fondo inicial",
                   "esperado": "Esperado", "real": "Contado", "diferencia": "Diferencia",
                   "usuario": "Usuario"}
        for col in columns:
            self.tree.heading(col, text=headers[col])
            self.tree.column(col, width=120)
        self.tree.grid(row=1, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(history_frame, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=1, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)

    def on_show(self):
        self._refresh()

    def _refresh(self):
        for widget in self.status_frame.winfo_children():
            widget.destroy()

        reg = db.get_open_cash_register()
        currency = db.get_setting("currency_symbol", "$")

        if reg:
            ttk.Label(self.status_frame, text="Estado de caja:", style="Subtitle.TLabel",
                      background=theme.COLOR_WHITE).grid(row=0, column=0, sticky="w")
            ttk.Label(self.status_frame, text="ABIERTA", foreground=theme.COLOR_SUCCESS,
                      font=theme.FONT_BOLD, background=theme.COLOR_WHITE).grid(row=0, column=1, sticky="w")

            opened_at = datetime.fromisoformat(reg["open_datetime"]).strftime("%d/%m/%Y %H:%M")
            ttk.Label(self.status_frame, text=f"Abierta desde: {opened_at}",
                      background=theme.COLOR_WHITE).grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))
            ttk.Label(self.status_frame, text=f"Fondo inicial: {currency}{reg['opening_amount']:.2f}",
                      background=theme.COLOR_WHITE).grid(row=2, column=0, columnspan=2, sticky="w", pady=(4, 15))

            btn = ttk.Button(self.status_frame, text="🔒 Cerrar caja (corte)", style="Danger.TButton",
                              command=lambda: self._open_close_dialog(reg))
            btn.grid(row=3, column=0, columnspan=2, sticky="w")
            add_tooltip(btn, "Cierra la caja, cuenta el efectivo real y genera el corte del turno")
        else:
            ttk.Label(self.status_frame, text="Estado de caja:", style="Subtitle.TLabel",
                      background=theme.COLOR_WHITE).grid(row=0, column=0, sticky="w")
            ttk.Label(self.status_frame, text="CERRADA", foreground=theme.COLOR_DANGER,
                      font=theme.FONT_BOLD, background=theme.COLOR_WHITE).grid(row=0, column=1, sticky="w")

            ttk.Label(self.status_frame, text="Debes abrir la caja para poder registrar ventas.",
                      background=theme.COLOR_WHITE).grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 15))

            btn = ttk.Button(self.status_frame, text="🔓 Abrir caja", style="Success.TButton",
                              command=self._open_open_dialog)
            btn.grid(row=2, column=0, columnspan=2, sticky="w")
            add_tooltip(btn, "Inicia el turno de caja capturando el efectivo inicial (fondo)")

        self.app.refresh_caja_indicator()
        self._refresh_history()

    def _refresh_history(self):
        self.tree.delete(*self.tree.get_children())
        currency = db.get_setting("currency_symbol", "$")
        for reg in db.get_cash_register_history():
            apertura = datetime.fromisoformat(reg["open_datetime"]).strftime("%d/%m/%Y %H:%M")
            cierre = datetime.fromisoformat(reg["close_datetime"]).strftime("%d/%m/%Y %H:%M") \
                if reg["close_datetime"] else "—"
            esperado = f"{currency}{reg['closing_amount_expected']:.2f}" if reg["closing_amount_expected"] is not None else "—"
            real = f"{currency}{reg['closing_amount_actual']:.2f}" if reg["closing_amount_actual"] is not None else "—"
            diff = f"{currency}{reg['difference']:.2f}" if reg["difference"] is not None else "—"
            tag = ()
            if reg["difference"] is not None and abs(reg["difference"]) > 0.01:
                tag = ("diff",)
            self.tree.insert("", "end", values=(
                apertura, cierre, f"{currency}{reg['opening_amount']:.2f}", esperado, real, diff,
                reg["user_name"] or ""
            ), tags=tag)
        self.tree.tag_configure("diff", foreground=theme.COLOR_WARNING)

    def _open_open_dialog(self):
        dialog = tk.Toplevel(self)
        dialog.title("Abrir caja")
        dialog.geometry("320x180")
        dialog.transient(self)
        dialog.grab_set()

        ttk.Label(dialog, text="Fondo inicial de efectivo:").pack(padx=15, pady=(20, 5), anchor="w")
        entry = ttk.Entry(dialog)
        entry.pack(padx=15, fill="x")
        entry.insert(0, "0")
        entry.focus()

        def confirm():
            try:
                amount = float(entry.get())
            except ValueError:
                messagebox.showwarning("Dato invalido", "Captura un monto valido.")
                return
            db.open_cash_register(self.app.user["id"], amount)
            dialog.destroy()
            self._refresh()

        ttk.Button(dialog, text="Abrir caja", style="Success.TButton", command=confirm).pack(
            padx=15, pady=20, fill="x")

    def _open_close_dialog(self, reg):
        dialog = tk.Toplevel(self)
        dialog.title("Cerrar caja")
        dialog.geometry("360x260")
        dialog.transient(self)
        dialog.grab_set()

        currency = db.get_setting("currency_symbol", "$")
        ttk.Label(dialog, text=f"Fondo inicial: {currency}{reg['opening_amount']:.2f}").pack(
            padx=15, pady=(20, 5), anchor="w")
        ttk.Label(dialog, text="Cuenta el efectivo que tienes ahora en caja\ny capturalo aqui:",
                  justify="left").pack(padx=15, pady=(5, 5), anchor="w")
        entry = ttk.Entry(dialog)
        entry.pack(padx=15, fill="x")
        entry.focus()

        ttk.Label(dialog, text="Notas (opcional):").pack(padx=15, pady=(15, 5), anchor="w")
        entry_notes = ttk.Entry(dialog)
        entry_notes.pack(padx=15, fill="x")

        def confirm():
            try:
                actual = float(entry.get())
            except ValueError:
                messagebox.showwarning("Dato invalido", "Captura un monto valido.")
                return
            expected, difference = db.close_cash_register(reg["id"], actual, entry_notes.get().strip())
            dialog.destroy()

            if abs(difference) < 0.01:
                messagebox.showinfo("Caja cerrada", "El corte de caja coincide exactamente. ¡Bien hecho!")
            elif difference > 0:
                messagebox.showwarning("Caja cerrada", f"Hay un sobrante de {currency}{difference:.2f} "
                                                         f"respecto a lo esperado ({currency}{expected:.2f}).")
            else:
                messagebox.showwarning("Caja cerrada", f"Hay un faltante de {currency}{abs(difference):.2f} "
                                                         f"respecto a lo esperado ({currency}{expected:.2f}).")
            self._refresh()

        ttk.Button(dialog, text="Cerrar caja", style="Danger.TButton", command=confirm).pack(
            padx=15, pady=20, fill="x")
