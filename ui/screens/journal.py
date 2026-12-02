"""Quest Journal — the original Goals bullet journal (create, save, read, rename, delete)."""
from __future__ import annotations

import tkinter as tk

import addfocus_core as core
from .. import theme as T
from ..widgets import PixelButton, kicker, label, scrolled, style_entry
from .base import Screen


class JournalScreen(Screen):
    key = "journal"
    title = "Quest Journal"
    original_name = "Goals bullet journal"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        th = self.theme
        self.current = None
        self.names = []
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # left: quest list + actions
        kicker(self, th, "Your quests").grid(row=0, column=0, sticky="w")
        lf, self.listbox = scrolled(self, tk.Listbox, th, height=10, width=24)
        style_entry(self.listbox, th)
        lf.grid(row=1, column=0, sticky="nsew", pady=(th.px(6), th.px(8)))
        self.listbox.bind("<<ListboxSelect>>", self._on_select)
        self.listbox.bind("<Delete>", lambda e: self.delete())
        self.listbox.bind("<F2>", lambda e: self.rename())
        btns = tk.Frame(self, bg=T.WOOD)
        btns.grid(row=2, column=0, sticky="w")
        self.new_btn = PixelButton(btns, th, "New quest", self.new_quest, variant="grass")
        self.rename_btn = PixelButton(btns, th, "Rename", self.rename)
        self.delete_btn = PixelButton(btns, th, "Delete", self.delete, variant="danger")
        for b in (self.new_btn, self.rename_btn, self.delete_btn):
            b.pack(side="left", padx=(0, th.px(4)))

        # right: editor
        right = tk.Frame(self, bg=T.WOOD)
        right.grid(row=0, column=1, rowspan=3, sticky="nsew", padx=(th.px(18), 0))
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(2, weight=1)
        self.name_lbl = label(right, th, font=th.h1)
        self.name_lbl.grid(row=0, column=0, sticky="w")
        self.status_lbl = label(right, th, fg=T.MUTED, font=th.small)
        self.status_lbl.grid(row=0, column=1, sticky="e")
        label(right, th, "Write your goals for this session, one per line.", fg=T.MUTED).grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(th.px(2), th.px(6)))
        ef, self.editor = scrolled(right, tk.Text, th, height=12)
        style_entry(self.editor, th, font=th.reading)
        ef.grid(row=2, column=0, columnspan=2, sticky="nsew")
        self.editor.bind("<<Modified>>", self._on_modified)
        self.editor.bind("<Control-s>", lambda e: (self.save(), "break")[1])
        self.editor.bind("<Command-s>", lambda e: (self.save(), "break")[1])
        bottom = tk.Frame(right, bg=T.WOOD)
        bottom.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(th.px(8), 0))
        self.save_btn = PixelButton(bottom, th, "Save quest", self.save, variant="grass")
        self.save_btn.pack(side="left")
        label(bottom, th, "  Ctrl+S to save · F2 rename · Delete key removes", fg=T.MUTED,
              font=th.small).pack(side="left")
        self._show_entry(None, "")

    # -- helpers -------------------------------------------------------------
    @property
    def dirty(self) -> bool:
        return self.current is not None and bool(self.editor.edit_modified())

    def _on_modified(self, _e=None):
        self._update_status()

    def _update_status(self):
        if self.current is None:
            self.status_lbl.configure(text="")
        elif self.dirty:
            self.status_lbl.configure(text="● Unsaved changes", fg=T.GOLD)
        else:
            self.status_lbl.configure(text="Saved ✓", fg=T.MUTED)

    def _show_entry(self, name, text):
        self.current = name
        self.editor.configure(state="normal")
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", text)
        self.editor.edit_reset()
        self.editor.edit_modified(False)
        if name is None:
            self.editor.insert("1.0", "Create a quest with “New quest” to start writing your goals.")
            self.editor.edit_modified(False)
            self.editor.configure(state="disabled")
            self.name_lbl.configure(text="No quest selected")
        else:
            self.name_lbl.configure(text=name)
        for b in (self.rename_btn, self.delete_btn, self.save_btn):
            b.set_enabled(name is not None)
        self._update_status()

    def _reload_list(self, select=None):
        self.names = self.app.journal.list()
        self.listbox.delete(0, "end")
        for n in self.names:
            self.listbox.insert("end", f"  {n}")
        if select in self.names:
            i = self.names.index(select)
            self.listbox.selection_clear(0, "end")
            self.listbox.selection_set(i)
            self.listbox.activate(i)
            self.listbox.see(i)

    def refresh(self):
        self._reload_list(select=self.current)
        if self.current is not None and self.current not in self.names:
            self._show_entry(None, "")

    def first_focus(self):
        return self.listbox if self.names else self.new_btn

    # -- unsaved changes -----------------------------------------------------
    def resolve_unsaved(self) -> bool:
        """True if it's OK to move on (saved, discarded, or nothing to save)."""
        if not self.dirty:
            return True
        choice = self.app.ask_choice(
            "Unsaved changes", f"Save your changes to “{self.current}” first?",
            [("cancel", "Cancel", "stone"), ("discard", "Don't save", "danger"), ("save", "Save", "grass")],
            default="save", cancel="cancel")
        if choice == "save":
            return self.save()
        if choice == "discard":
            self.editor.edit_modified(False)
            return True
        return False

    # -- actions -------------------------------------------------------------
    def _on_select(self, _e=None):
        sel = self.listbox.curselection()
        if not sel:
            return
        name = self.names[sel[0]]
        if name == self.current:
            return
        if not self.resolve_unsaved():
            self._reload_list(select=self.current)
            return
        self.open(name)

    def open(self, name):
        try:
            text = self.app.journal.read(name)
        except core.StorageError as exc:
            self.app.notify("Couldn't open quest", str(exc))
            self.refresh()
            return
        self._show_entry(name, text)
        self._reload_list(select=name)

    def new_quest(self):
        if not self.resolve_unsaved():
            return
        name = self.app.ask_text("New quest", "Name this journal entry (for example: Monday goals).")
        if name is None:
            return
        try:
            name = self.app.journal.create(name)
        except core.StorageError as exc:
            self.app.notify("Couldn't create quest", str(exc))
            return
        self.open(name)
        self.editor.focus_set()
        self.app.refresh_all()

    def save(self) -> bool:
        if self.current is None:
            return False
        text = self.editor.get("1.0", "end-1c")
        try:
            self.app.journal.save(self.current, text)
        except core.StorageError as exc:
            self.app.notify("Couldn't save", str(exc) + "\n\nYour text is still in the editor.")
            return False
        self.editor.edit_modified(False)
        self._update_status()
        return True

    def rename(self):
        if self.current is None:
            return
        new = self.app.ask_text("Rename quest", f"New name for “{self.current}”:", self.current)
        if new is None or new.strip() == self.current:
            return
        try:
            new = self.app.journal.rename(self.current, new)
        except core.StorageError as exc:
            self.app.notify("Couldn't rename", str(exc))
            return
        self.current = new
        self.name_lbl.configure(text=new)
        self._reload_list(select=new)
        self.app.refresh_all()

    def delete(self):
        if self.current is None:
            return
        if not self.app.confirm("Delete quest?",
                                f"Delete “{self.current}”? This removes the entry and can't be undone.",
                                ok="Delete", danger=True):
            return
        try:
            self.app.journal.delete(self.current)
        except core.StorageError as exc:
            self.app.notify("Couldn't delete", str(exc))
            return
        self._show_entry(None, "")
        self._reload_list()
        self.app.refresh_all()
        self.first_focus().focus_set()
