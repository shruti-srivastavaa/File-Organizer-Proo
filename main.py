"""
main.py — Tkinter GUI for File Organizer Pro.

Features:
  - Dark mode theme with modern aesthetics
  - Folder selection (button + drag-and-drop if tkinterdnd2 is available)
  - Organize mode selector (Extension / Date / Size)
  - Recursive scan toggle
  - Preview, Organize, and Undo buttons
  - Real-time progress bar and status display
  - Auto-scheduling (organize every N minutes)
  - Summary dialog on completion
"""

import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext

# Ensure the project root is on the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from organizer import FileOrganizer

# ─────────────────────────────────────────────
# Color Palette — Dark Mode
# ─────────────────────────────────────────────

COLORS = {
    "bg":           "#1a1b26",   # Deep navy background
    "bg_card":      "#24283b",   # Card / panel background
    "bg_input":     "#1f2335",   # Input field background
    "fg":           "#c0caf5",   # Primary text
    "fg_dim":       "#565f89",   # Dimmed / secondary text
    "accent":       "#7aa2f7",   # Blue accent
    "accent_hover": "#89b4fa",   # Accent hover state
    "green":        "#9ece6a",   # Success / positive
    "red":          "#f7768e",   # Error / destructive
    "orange":       "#ff9e64",   # Warning
    "yellow":       "#e0af68",   # Highlight
    "border":       "#3b4261",   # Subtle borders
    "progress_bg":  "#3b4261",   # Progress bar track
    "progress_fg":  "#7aa2f7",   # Progress bar fill
}

FONT_FAMILY = "Segoe UI"  # Falls back gracefully on macOS/Linux


class FileOrganizerApp:
    """Main Tkinter application window for File Organizer Pro."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("File Organizer Pro")
        self.root.geometry("820x720")
        self.root.minsize(720, 620)
        self.root.configure(bg=COLORS["bg"])

        # State
        self.selected_dir = tk.StringVar(value="")
        self.mode_var = tk.StringVar(value="extension")
        self.recursive_var = tk.BooleanVar(value=False)
        self.scheduler_running = False
        self._scheduler_timer = None

        # Try to enable drag-and-drop
        self._dnd_enabled = False
        self._try_enable_dnd()

        # Build the UI
        self._build_ui()

    # ─────────────────────────────────────────────
    # Drag-and-Drop support
    # ─────────────────────────────────────────────

    def _try_enable_dnd(self):
        """Attempt to enable tkinterdnd2 for drag-and-drop folder selection."""
        try:
            import tkinterdnd2
            self._dnd_enabled = True
        except ImportError:
            self._dnd_enabled = False

    # ─────────────────────────────────────────────
    # UI Construction
    # ─────────────────────────────────────────────

    def _build_ui(self):
        """Create the full application interface."""
        # ── Header ──
        header = tk.Frame(self.root, bg=COLORS["bg"], pady=16)
        header.pack(fill="x")

        title_label = tk.Label(
            header, text="📁  File Organizer Pro",
            font=(FONT_FAMILY, 22, "bold"), bg=COLORS["bg"], fg=COLORS["accent"],
        )
        title_label.pack()

        subtitle = tk.Label(
            header, text="Organize your files intelligently",
            font=(FONT_FAMILY, 11), bg=COLORS["bg"], fg=COLORS["fg_dim"],
        )
        subtitle.pack()

        # ── Main Content Card ──
        card = tk.Frame(self.root, bg=COLORS["bg_card"], padx=24, pady=20)
        card.pack(fill="both", expand=True, padx=20, pady=(0, 12))

        # Section 1 — Folder Selection
        self._section_label(card, "SELECT FOLDER")

        dir_frame = tk.Frame(card, bg=COLORS["bg_card"])
        dir_frame.pack(fill="x", pady=(4, 12))

        self.dir_entry = tk.Entry(
            dir_frame, textvariable=self.selected_dir,
            font=(FONT_FAMILY, 11), bg=COLORS["bg_input"], fg=COLORS["fg"],
            insertbackground=COLORS["fg"], relief="flat", bd=0,
            highlightthickness=1, highlightbackground=COLORS["border"],
            highlightcolor=COLORS["accent"],
        )
        self.dir_entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 8))

        # Enable DnD on entry if available
        if self._dnd_enabled:
            try:
                self.dir_entry.drop_target_register("DND_Files")
                self.dir_entry.dnd_bind("<<Drop>>", self._on_drop)
            except Exception:
                pass

        browse_btn = self._create_button(dir_frame, "Browse…", self._browse_folder, style="accent")
        browse_btn.pack(side="right")

        if self._dnd_enabled:
            hint = tk.Label(
                card, text="💡 Tip: Drag & drop a folder onto the field above",
                font=(FONT_FAMILY, 9), bg=COLORS["bg_card"], fg=COLORS["fg_dim"],
            )
            hint.pack(anchor="w", pady=(0, 8))

        # Section 2 — Options
        self._section_label(card, "OPTIONS")

        opts_frame = tk.Frame(card, bg=COLORS["bg_card"])
        opts_frame.pack(fill="x", pady=(4, 12))

        # Mode selector
        mode_label = tk.Label(
            opts_frame, text="Organize by:", font=(FONT_FAMILY, 11),
            bg=COLORS["bg_card"], fg=COLORS["fg"],
        )
        mode_label.pack(side="left", padx=(0, 8))

        for text, value in [("Extension", "extension"), ("Date", "date"), ("Size", "size")]:
            rb = tk.Radiobutton(
                opts_frame, text=text, variable=self.mode_var, value=value,
                font=(FONT_FAMILY, 10), bg=COLORS["bg_card"], fg=COLORS["fg"],
                selectcolor=COLORS["bg_input"], activebackground=COLORS["bg_card"],
                activeforeground=COLORS["accent"], indicatoron=True,
                highlightthickness=0,
            )
            rb.pack(side="left", padx=(0, 12))

        # Recursive checkbox
        recursive_cb = tk.Checkbutton(
            opts_frame, text="Recursive", variable=self.recursive_var,
            font=(FONT_FAMILY, 10), bg=COLORS["bg_card"], fg=COLORS["fg"],
            selectcolor=COLORS["bg_input"], activebackground=COLORS["bg_card"],
            activeforeground=COLORS["accent"], highlightthickness=0,
        )
        recursive_cb.pack(side="right")

        # Section 3 — Action Buttons
        self._section_label(card, "ACTIONS")

        btn_frame = tk.Frame(card, bg=COLORS["bg_card"])
        btn_frame.pack(fill="x", pady=(4, 12))

        self._create_button(btn_frame, "👁  Preview", self._preview, style="secondary").pack(side="left", padx=(0, 8))
        self._create_button(btn_frame, "✨  Organize", self._organize, style="accent").pack(side="left", padx=(0, 8))
        self._create_button(btn_frame, "↩  Undo", self._undo, style="secondary").pack(side="left", padx=(0, 8))

        # Scheduling
        sched_frame = tk.Frame(btn_frame, bg=COLORS["bg_card"])
        sched_frame.pack(side="right")

        tk.Label(
            sched_frame, text="Auto every", font=(FONT_FAMILY, 10),
            bg=COLORS["bg_card"], fg=COLORS["fg_dim"],
        ).pack(side="left")

        self.interval_entry = tk.Entry(
            sched_frame, width=4, font=(FONT_FAMILY, 10),
            bg=COLORS["bg_input"], fg=COLORS["fg"], insertbackground=COLORS["fg"],
            relief="flat", highlightthickness=1,
            highlightbackground=COLORS["border"], highlightcolor=COLORS["accent"],
        )
        self.interval_entry.insert(0, "30")
        self.interval_entry.pack(side="left", padx=4, ipady=4)

        tk.Label(
            sched_frame, text="min", font=(FONT_FAMILY, 10),
            bg=COLORS["bg_card"], fg=COLORS["fg_dim"],
        ).pack(side="left", padx=(0, 6))

        self.schedule_btn = self._create_button(sched_frame, "⏱ Start", self._toggle_scheduler, style="secondary")
        self.schedule_btn.pack(side="left")

        # Section 4 — Progress
        self.progress_var = tk.DoubleVar(value=0)
        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "Custom.Horizontal.TProgressbar",
            troughcolor=COLORS["progress_bg"],
            background=COLORS["progress_fg"],
            thickness=8,
        )

        self.progress_bar = ttk.Progressbar(
            card, variable=self.progress_var, maximum=100,
            style="Custom.Horizontal.TProgressbar",
        )
        self.progress_bar.pack(fill="x", pady=(0, 8))

        # Section 5 — Output / Log area
        self._section_label(card, "OUTPUT")

        self.output_text = scrolledtext.ScrolledText(
            card, height=12, font=("Menlo", 10), wrap="word",
            bg=COLORS["bg_input"], fg=COLORS["fg"],
            insertbackground=COLORS["fg"], relief="flat", bd=0,
            highlightthickness=1, highlightbackground=COLORS["border"],
            highlightcolor=COLORS["accent"],
        )
        self.output_text.pack(fill="both", expand=True)

        # ── Status Bar ──
        self.status_var = tk.StringVar(value="Ready")
        status_bar = tk.Label(
            self.root, textvariable=self.status_var,
            font=(FONT_FAMILY, 10), bg=COLORS["bg_card"], fg=COLORS["fg_dim"],
            anchor="w", padx=12, pady=6,
        )
        status_bar.pack(fill="x", side="bottom")

    # ─────────────────────────────────────────────
    # UI Helpers
    # ─────────────────────────────────────────────

    def _section_label(self, parent, text):
        """Create a styled section header label."""
        lbl = tk.Label(
            parent, text=text, font=(FONT_FAMILY, 9, "bold"),
            bg=COLORS["bg_card"], fg=COLORS["fg_dim"], anchor="w",
        )
        lbl.pack(fill="x", pady=(8, 2))

    def _create_button(self, parent, text, command, style="accent"):
        """Create a styled button."""
        if style == "accent":
            bg, fg = COLORS["accent"], "#1a1b26"
            hover_bg = COLORS["accent_hover"]
        else:
            bg, fg = COLORS["bg_input"], COLORS["fg"]
            hover_bg = COLORS["border"]

        btn = tk.Button(
            parent, text=text, command=command,
            font=(FONT_FAMILY, 10, "bold"), bg=bg, fg=fg,
            activebackground=hover_bg, activeforeground=fg,
            relief="flat", cursor="hand2", padx=14, pady=6,
            highlightthickness=0, bd=0,
        )

        # Hover effects
        btn.bind("<Enter>", lambda e, b=btn, c=hover_bg: b.configure(bg=c))
        btn.bind("<Leave>", lambda e, b=btn, c=bg: b.configure(bg=c))

        return btn

    def _log(self, message: str, tag: str = "info"):
        """Append a message to the output text area."""
        self.output_text.configure(state="normal")
        self.output_text.insert("end", message + "\n")
        self.output_text.see("end")
        self.output_text.configure(state="disabled")

    def _clear_log(self):
        """Clear the output text area."""
        self.output_text.configure(state="normal")
        self.output_text.delete("1.0", "end")
        self.output_text.configure(state="disabled")

    # ─────────────────────────────────────────────
    # Actions
    # ─────────────────────────────────────────────

    def _browse_folder(self):
        """Open a directory picker dialog."""
        path = filedialog.askdirectory(title="Select a directory to organize")
        if path:
            self.selected_dir.set(path)
            self.status_var.set(f"Selected: {path}")

    def _on_drop(self, event):
        """Handle drag-and-drop folder selection."""
        path = event.data.strip("{}")  # Tk wraps paths with spaces in braces
        if os.path.isdir(path):
            self.selected_dir.set(path)
            self.status_var.set(f"Selected (drop): {path}")
        else:
            self.status_var.set("⚠ Dropped item is not a folder.")

    def _get_organizer(self) -> FileOrganizer:
        """Validate the selected directory and return a FileOrganizer instance."""
        directory = self.selected_dir.get().strip()
        if not directory:
            messagebox.showwarning("No Folder", "Please select a folder first.")
            raise ValueError("No directory selected")
        if not os.path.isdir(directory):
            messagebox.showerror("Invalid Path", f"Not a valid directory:\n{directory}")
            raise FileNotFoundError(f"Invalid directory: {directory}")

        log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
        return FileOrganizer(directory, recursive=self.recursive_var.get(), log_dir=log_dir)

    def _preview(self):
        """Preview planned moves in the output area."""
        try:
            org = self._get_organizer()
        except (ValueError, FileNotFoundError):
            return

        self._clear_log()
        self.status_var.set("Generating preview…")
        mode = self.mode_var.get()

        def run():
            try:
                moves = org.preview(mode)
                self.root.after(0, lambda: self._display_preview(moves))
            except Exception as e:
                self.root.after(0, lambda: self._log(f"❌ Error: {e}"))
                self.root.after(0, lambda: self.status_var.set("Error"))

        threading.Thread(target=run, daemon=True).start()

    def _display_preview(self, moves):
        """Render preview results in the output area."""
        self._clear_log()
        if not moves:
            self._log("  No files found to organize.")
            self.status_var.set("Preview complete — nothing to do")
            return

        self._log(f"{'─' * 60}")
        self._log(f"  PREVIEW — {len(moves)} file(s) will be organized")
        self._log(f"{'─' * 60}")

        # Group by category
        categories = {}
        for m in moves:
            categories.setdefault(m["category"], []).append(m)

        for cat, files in sorted(categories.items()):
            self._log(f"\n  📂 {cat}/  ({len(files)} file{'s' if len(files) > 1 else ''})")
            for f in files:
                self._log(f"     ├─ {os.path.basename(f['source'])}  ({f['size']})")

        self._log(f"\n{'─' * 60}")
        self.status_var.set(f"Preview: {len(moves)} file(s) across {len(categories)} categories")

    def _organize(self):
        """Execute file organization in a background thread."""
        try:
            org = self._get_organizer()
        except (ValueError, FileNotFoundError):
            return

        self._clear_log()
        self.progress_var.set(0)
        self.status_var.set("Organizing…")
        mode = self.mode_var.get()

        def progress_cb(current, total):
            pct = (current / total) * 100 if total else 100
            self.root.after(0, lambda: self.progress_var.set(pct))
            self.root.after(0, lambda: self.status_var.set(
                f"Moving file {current}/{total}…"
            ))

        def run():
            try:
                summary = org.organize(mode=mode, progress_callback=progress_cb)
                self.root.after(0, lambda: self._display_summary(summary))
            except Exception as e:
                self.root.after(0, lambda: self._log(f"❌ Error: {e}"))
                self.root.after(0, lambda: self.status_var.set("Error"))

        threading.Thread(target=run, daemon=True).start()

    def _display_summary(self, summary):
        """Show a completion summary in the output area and a dialog."""
        self._clear_log()
        self.progress_var.set(100)

        moved = summary["moved"]
        skipped = summary["skipped"]
        errors = summary["errors"]

        self._log(f"{'═' * 60}")
        self._log(f"  ✅  ORGANIZATION COMPLETE")
        self._log(f"{'═' * 60}")
        self._log(f"  Files moved  :  {moved}")
        self._log(f"  Skipped      :  {skipped}")
        self._log(f"  Errors       :  {errors}")
        self._log(f"{'═' * 60}")

        if summary.get("details"):
            categories = {}
            for m in summary["details"]:
                categories.setdefault(m["category"], []).append(m)
            self._log("")
            for cat, files in sorted(categories.items()):
                self._log(f"  📂 {cat}/  ({len(files)} file{'s' if len(files) > 1 else ''})")

        self.status_var.set(f"Done — {moved} moved, {errors} errors")
        messagebox.showinfo(
            "Organization Complete",
            f"✅ Moved: {moved}\n⏭ Skipped: {skipped}\n❌ Errors: {errors}",
        )

    def _undo(self):
        """Undo the last organize operation."""
        try:
            org = self._get_organizer()
        except (ValueError, FileNotFoundError):
            return

        if not messagebox.askyesno("Confirm Undo", "Restore all files to their original locations?"):
            return

        self._clear_log()
        self.progress_var.set(0)
        self.status_var.set("Undoing…")

        def progress_cb(current, total):
            pct = (current / total) * 100 if total else 100
            self.root.after(0, lambda: self.progress_var.set(pct))

        def run():
            try:
                result = org.undo(progress_callback=progress_cb)
                self.root.after(0, lambda: self._display_undo_result(result))
            except Exception as e:
                self.root.after(0, lambda: self._log(f"❌ Undo error: {e}"))
                self.root.after(0, lambda: self.status_var.set("Undo failed"))

        threading.Thread(target=run, daemon=True).start()

    def _display_undo_result(self, result):
        """Show undo results."""
        self._clear_log()
        self.progress_var.set(100)
        self._log(f"{'═' * 60}")
        self._log(f"  ↩  UNDO COMPLETE")
        self._log(f"{'═' * 60}")
        self._log(f"  Restored : {result['restored']}")
        self._log(f"  Errors   : {result['errors']}")
        self._log(f"{'═' * 60}")
        self.status_var.set(f"Undo done — {result['restored']} restored")

    def _toggle_scheduler(self):
        """Start or stop the auto-organize scheduler."""
        if self.scheduler_running:
            self.scheduler_running = False
            if self._scheduler_timer:
                self._scheduler_timer.cancel()
                self._scheduler_timer = None
            self.schedule_btn.configure(text="⏱ Start")
            self.status_var.set("Scheduler stopped")
            self._log("⏹  Auto-scheduler stopped.")
        else:
            try:
                interval = int(self.interval_entry.get())
                if interval < 1:
                    raise ValueError
            except ValueError:
                messagebox.showwarning("Invalid Interval", "Enter a positive integer for minutes.")
                return

            self.scheduler_running = True
            self.schedule_btn.configure(text="⏱ Stop")
            self.status_var.set(f"Scheduler active — every {interval} min")
            self._log(f"⏱  Auto-scheduler started — organizing every {interval} minute(s).")
            self._schedule_next(interval)

    def _schedule_next(self, interval_minutes: int):
        """Schedule the next auto-organize run."""
        if not self.scheduler_running:
            return

        def run_and_reschedule():
            if not self.scheduler_running:
                return
            self.root.after(0, self._organize)
            self._schedule_next(interval_minutes)

        self._scheduler_timer = threading.Timer(interval_minutes * 60, run_and_reschedule)
        self._scheduler_timer.daemon = True
        self._scheduler_timer.start()


# ─────────────────────────────────────────────
# Entry Point
# ─────────────────────────────────────────────

def main():
    """Launch the File Organizer Pro GUI."""
    # Try to use TkinterDnD root if available for drag-and-drop
    try:
        import tkinterdnd2
        root = tkinterdnd2.Tk()
    except ImportError:
        root = tk.Tk()

    # Application icon (skip if not available)
    try:
        root.iconbitmap(default="")
    except Exception:
        pass

    app = FileOrganizerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
