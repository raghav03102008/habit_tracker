import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import json
import os
import datetime
import re
from collections import defaultdict
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

# ── Theme ──────────────────────────────────────────────────────────────────
BG        = "#1a1a2e"
SIDEBAR   = "#16213e"
CARD      = "#0f3460"
ACCENT    = "#f0a500"
ACCENT2   = "#e94560"
TEXT      = "#e0e0e0"
SUBTEXT   = "#9a9ab0"
SUCCESS   = "#4caf50"
CHART_BG  = "#0d2137"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

DATA_FILE = os.path.join(os.path.dirname(__file__), "habit_data.json")

# ── Data Layer ─────────────────────────────────────────────────────────────
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {"habits": ["Exercise", "Reading", "Sleep 8h", "Drink Water", "Study"],
            "completions": {}, "reflections": {}}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def today():
    return datetime.date.today().isoformat()

def last_n_days(n=30):
    base = datetime.date.today()
    return [(base - datetime.timedelta(days=i)).isoformat() for i in range(n-1, -1, -1)]

# ── Reusable UI Helpers ────────────────────────────────────────────────────
def clear_frame(frame):
    for w in frame.winfo_children():
        w.destroy()

def make_card(parent, **kwargs):
    kw = dict(fg_color=CARD, corner_radius=12)
    kw.update(kwargs)
    return ctk.CTkFrame(parent, **kw)

def section_header(parent, text, size=18):
    ctk.CTkLabel(parent, text=text, font=ctk.CTkFont(size=size, weight="bold"),
                 text_color=ACCENT).pack(anchor="w", pady=(0, 8))

def gold_button(parent, text, command, width=140, fg=ACCENT):
    return ctk.CTkButton(parent, text=text, command=command, width=width,
                         fg_color=fg, hover_color="#c98a00",
                         text_color="#1a1a2e", font=ctk.CTkFont(weight="bold"),
                         corner_radius=8)

def embed_chart(parent, fig):
    canvas = FigureCanvasTkAgg(fig, master=parent)
    canvas.draw()
    canvas.get_tk_widget().configure(bg=CHART_BG)
    canvas.get_tk_widget().pack(fill="both", expand=True, padx=4, pady=4)
    return canvas

def chart_style(fig, axes):
    fig.patch.set_facecolor(CHART_BG)
    for ax in (axes if isinstance(axes, list) else [axes]):
        ax.set_facecolor(CHART_BG)
        ax.tick_params(colors=SUBTEXT, labelsize=8)
        ax.xaxis.label.set_color(SUBTEXT)
        ax.yaxis.label.set_color(SUBTEXT)
        for spine in ax.spines.values():
            spine.set_edgecolor("#2a3a5a")

# ── Main App ───────────────────────────────────────────────────────────────
class HabitTrackerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Habit Tracker")
        self.geometry("1200x750")
        self.minsize(900, 600)
        self.configure(fg_color=BG)
        self.data = load_data()
        self._build_layout()
        self.show_page("dashboard")

    def _build_layout(self):
        # Sidebar
        self.sidebar = ctk.CTkFrame(self, fg_color=SIDEBAR, width=200, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        ctk.CTkLabel(self.sidebar, text="◈ HabitFlow",
                     font=ctk.CTkFont(size=20, weight="bold"),
                     text_color=ACCENT).pack(pady=(28, 30), padx=16, anchor="w")

        self._nav_buttons = {}
        pages = [("dashboard","⬡  Dashboard"), ("habits","☑  Habits"),
                 ("reflection","✎  Reflection"), ("insights","⚡  Insights"),
                 ("settings","⚙  Settings")]
        for key, label in pages:
            btn = ctk.CTkButton(self.sidebar, text=label, anchor="w",
                                font=ctk.CTkFont(size=14),
                                fg_color="transparent", hover_color="#1e2d50",
                                text_color=TEXT, corner_radius=8, height=40,
                                command=lambda k=key: self.show_page(k))
            btn.pack(fill="x", padx=10, pady=3)
            self._nav_buttons[key] = btn

        # Date pill at bottom
        ctk.CTkLabel(self.sidebar,
                     text=datetime.date.today().strftime("%d %b %Y"),
                     font=ctk.CTkFont(size=11), text_color=SUBTEXT).pack(
                         side="bottom", pady=16)

        # Main content
        self.content = ctk.CTkScrollableFrame(self, fg_color=BG, corner_radius=0)
        self.content.pack(side="left", fill="both", expand=True)

    def show_page(self, name):
        # Highlight active nav
        for k, b in self._nav_buttons.items():
            b.configure(fg_color=CARD if k == name else "transparent",
                        text_color=ACCENT if k == name else TEXT)
        clear_frame(self.content)
        getattr(self, f"page_{name}")()

    # ── DASHBOARD ─────────────────────────────────────────────────────────
    def page_dashboard(self):
        p = self.content
        ctk.CTkLabel(p, text="Dashboard", font=ctk.CTkFont(size=26, weight="bold"),
                     text_color=TEXT).pack(anchor="w", padx=28, pady=(24, 4))
        ctk.CTkLabel(p, text=f"Today is {datetime.date.today().strftime('%A, %d %B %Y')}",
                     font=ctk.CTkFont(size=13), text_color=SUBTEXT).pack(anchor="w", padx=28, pady=(0,16))

        # Stat cards row
        row = ctk.CTkFrame(p, fg_color="transparent")
        row.pack(fill="x", padx=24, pady=(0,16))
        stats = self._compute_stats()
        for label, val, color in stats:
            c = make_card(row, width=160, height=90)
            c.pack(side="left", padx=6, pady=4)
            c.pack_propagate(False)
            ctk.CTkLabel(c, text=str(val), font=ctk.CTkFont(size=28, weight="bold"),
                         text_color=color).place(relx=0.5, rely=0.38, anchor="center")
            ctk.CTkLabel(c, text=label, font=ctk.CTkFont(size=11),
                         text_color=SUBTEXT).place(relx=0.5, rely=0.74, anchor="center")

        # Today's habits quick view
        card = make_card(p)
        card.pack(fill="x", padx=24, pady=(0,16))
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=14)
        section_header(inner, "Today's Progress")
        td = today()
        done = self.data["completions"].get(td, [])
        habits = self.data["habits"]
        pct = int(len(done)/len(habits)*100) if habits else 0
        ctk.CTkProgressBar(inner, progress_color=ACCENT, fg_color="#1e2d50",
                           height=14, corner_radius=7).pack(fill="x", pady=(0,8))
        self.content.after(50, lambda: None)  # force redraw
        bar = ctk.CTkProgressBar(inner, progress_color=ACCENT, fg_color="#1e2d50",
                                 height=14, corner_radius=7)
        bar.set(pct/100)
        # replace the first dummy bar
        for w in inner.winfo_children():
            if isinstance(w, ctk.CTkProgressBar):
                w.destroy()
                break
        bar.pack(fill="x", pady=(0,8))
        ctk.CTkLabel(inner, text=f"{pct}% complete — {len(done)}/{len(habits)} habits done today",
                     text_color=SUBTEXT, font=ctk.CTkFont(size=12)).pack(anchor="w")

        # Embed 30-day chart
        chart_card = make_card(p)
        chart_card.pack(fill="x", padx=24, pady=(0,20))
        ci = ctk.CTkFrame(chart_card, fg_color="transparent")
        ci.pack(fill="x", padx=12, pady=12)
        section_header(ci, "30-Day Completion Rate")
        self._chart_completion_rate(ci)

    def _compute_stats(self):
        comps = self.data["completions"]
        habits = self.data["habits"]
        td = today()
        done_today = len(comps.get(td, []))
        # streak
        streak = 0
        base = datetime.date.today()
        for i in range(60):
            d = (base - datetime.timedelta(days=i)).isoformat()
            if comps.get(d):
                streak += 1
            else:
                break
        # weekly avg
        days7 = last_n_days(7)
        total = sum(len(comps.get(d,[])) for d in days7)
        avg = round(total / (len(habits)*7)*100) if habits else 0
        reflections = len(self.data.get("reflections", {}))
        return [
            ("Done Today", done_today, ACCENT),
            ("Day Streak 🔥", streak, ACCENT2),
            ("Weekly Avg", f"{avg}%", SUCCESS),
            ("Reflections", reflections, "#64b5f6"),
        ]

    def _chart_completion_rate(self, parent):
        days = last_n_days(30)
        habits = self.data["habits"]
        comps = self.data["completions"]
        rates = [len(comps.get(d,[]))/len(habits)*100 if habits else 0 for d in days]
        dates = [datetime.date.fromisoformat(d) for d in days]

        fig = Figure(figsize=(8, 2.6), dpi=96)
        ax = fig.add_subplot(111)
        ax.fill_between(dates, rates, alpha=0.25, color=ACCENT)
        ax.plot(dates, rates, color=ACCENT, linewidth=2)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
        ax.xaxis.set_major_locator(mdates.WeekdayLocator(interval=1))
        ax.set_ylim(0, 105)
        ax.set_ylabel("% Complete")
        fig.autofmt_xdate(rotation=30)
        fig.tight_layout(pad=1)
        chart_style(fig, ax)
        embed_chart(parent, fig)

    # ── HABITS ────────────────────────────────────────────────────────────
    def page_habits(self):
        p = self.content
        ctk.CTkLabel(p, text="Habits", font=ctk.CTkFont(size=26, weight="bold"),
                     text_color=TEXT).pack(anchor="w", padx=28, pady=(24,4))
        ctk.CTkLabel(p, text="Check off what you've completed today.",
                     text_color=SUBTEXT, font=ctk.CTkFont(size=13)).pack(anchor="w", padx=28, pady=(0,16))

        td = today()
        done = self.data["completions"].get(td, [])
        self._habit_vars = {}

        card = make_card(p)
        card.pack(fill="x", padx=24, pady=(0,12))
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=14)
        section_header(inner, f"Today — {datetime.date.today().strftime('%A, %d %b')}")

        for habit in self.data["habits"]:
            row = ctk.CTkFrame(inner, fg_color="#0a2540", corner_radius=8, height=44)
            row.pack(fill="x", pady=4)
            row.pack_propagate(False)
            var = ctk.BooleanVar(value=habit in done)
            self._habit_vars[habit] = var
            cb = ctk.CTkCheckBox(row, text=habit, variable=var,
                                 font=ctk.CTkFont(size=14), text_color=TEXT,
                                 fg_color=ACCENT, hover_color="#c98a00",
                                 checkmark_color="#1a1a2e",
                                 command=self._save_habits)
            cb.pack(side="left", padx=14, pady=10)

        # Add habit row
        add_row = ctk.CTkFrame(inner, fg_color="transparent")
        add_row.pack(fill="x", pady=(12,0))
        self._new_habit_entry = ctk.CTkEntry(add_row, placeholder_text="New habit name…",
                                             width=260, fg_color="#0a2540",
                                             border_color=ACCENT, text_color=TEXT)
        self._new_habit_entry.pack(side="left", padx=(0,10))
        gold_button(add_row, "+ Add Habit", self._add_habit, width=120).pack(side="left")

        # Save button
        gold_button(p, "✓ Save Today", self._save_habits, width=160, fg=SUCCESS).pack(pady=10)

        # Habit heatmap
        chart_card = make_card(p)
        chart_card.pack(fill="x", padx=24, pady=(8,20))
        ci = ctk.CTkFrame(chart_card, fg_color="transparent")
        ci.pack(fill="x", padx=12, pady=12)
        section_header(ci, "Last 14 Days — Per Habit")
        self._chart_habit_heatmap(ci)

    def _save_habits(self):
        td = today()
        done = [h for h, v in self._habit_vars.items() if v.get()]
        self.data["completions"][td] = done
        save_data(self.data)

    def _add_habit(self):
        name = self._new_habit_entry.get().strip()
        if name and name not in self.data["habits"]:
            self.data["habits"].append(name)
            save_data(self.data)
            self.show_page("habits")

    def _chart_habit_heatmap(self, parent):
        days = last_n_days(14)
        habits = self.data["habits"]
        comps = self.data["completions"]
        if not habits:
            return

        matrix = [[1 if h in comps.get(d, []) else 0 for d in days] for h in habits]
        fig = Figure(figsize=(9, max(2.2, len(habits)*0.55)), dpi=96)
        ax = fig.add_subplot(111)
        cmap = plt.cm.YlOrRd
        for i, row in enumerate(matrix):
            for j, val in enumerate(row):
                color = ACCENT if val else "#1e2d50"
                ax.add_patch(plt.Rectangle((j, i), 0.9, 0.7, color=color, lw=0))
        ax.set_xlim(0, len(days))
        ax.set_ylim(-0.2, len(habits))
        ax.set_yticks([i+0.35 for i in range(len(habits))])
        ax.set_yticklabels(habits, fontsize=9)
        ax.set_xticks([j+0.45 for j in range(len(days))])
        ax.set_xticklabels([d[5:] for d in days], fontsize=8, rotation=40)
        fig.tight_layout(pad=1)
        chart_style(fig, ax)
        embed_chart(parent, fig)

    # ── REFLECTION ────────────────────────────────────────────────────────
    def page_reflection(self):
        p = self.content
        ctk.CTkLabel(p, text="Daily Reflection", font=ctk.CTkFont(size=26, weight="bold"),
                     text_color=TEXT).pack(anchor="w", padx=28, pady=(24,4))
        ctk.CTkLabel(p, text="Write freely. Your entries are private and stored locally.",
                     text_color=SUBTEXT, font=ctk.CTkFont(size=13)).pack(anchor="w", padx=28, pady=(0,16))

        card = make_card(p)
        card.pack(fill="x", padx=24, pady=(0,12))
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", padx=16, pady=14)
        section_header(inner, f"Entry for {datetime.date.today().strftime('%A, %d %B %Y')}")

        existing = self.data.get("reflections", {}).get(today(), "")
        self._reflection_box = ctk.CTkTextbox(inner, height=220, fg_color="#0a2540",
                                               text_color=TEXT, font=ctk.CTkFont(size=14),
                                               border_color=ACCENT, border_width=1,
                                               corner_radius=8)
        self._reflection_box.pack(fill="x", pady=(0,10))
        if existing:
            self._reflection_box.insert("1.0", existing)

        prompts = ["What went well today?  •  What was challenging?  •  How did you feel?  •  What will you do differently tomorrow?"]
        ctk.CTkLabel(inner, text=prompts[0], text_color=SUBTEXT,
                     font=ctk.CTkFont(size=11), wraplength=600).pack(anchor="w", pady=(0,10))

        gold_button(inner, "💾 Save Reflection", self._save_reflection, width=180).pack(anchor="w")

        # Past entries
        refl = self.data.get("reflections", {})
        if refl:
            past_card = make_card(p)
            past_card.pack(fill="x", padx=24, pady=(0,20))
            pi = ctk.CTkFrame(past_card, fg_color="transparent")
            pi.pack(fill="x", padx=16, pady=14)
            section_header(pi, "Past Entries")
            for date in sorted(refl.keys(), reverse=True)[:5]:
                if date == today():
                    continue
                row = ctk.CTkFrame(pi, fg_color="#0a2540", corner_radius=8)
                row.pack(fill="x", pady=3)
                d_fmt = datetime.date.fromisoformat(date).strftime("%d %b %Y")
                preview = refl[date][:120].replace("\n"," ") + ("…" if len(refl[date])>120 else "")
                ctk.CTkLabel(row, text=d_fmt, font=ctk.CTkFont(size=12, weight="bold"),
                             text_color=ACCENT, width=90).pack(side="left", padx=12, pady=8)
                ctk.CTkLabel(row, text=preview, text_color=SUBTEXT,
                             font=ctk.CTkFont(size=11), anchor="w",
                             wraplength=550).pack(side="left", padx=4, pady=8)

    def _save_reflection(self):
        text = self._reflection_box.get("1.0", "end").strip()
        if text:
            if "reflections" not in self.data:
                self.data["reflections"] = {}
            self.data["reflections"][today()] = text
            save_data(self.data)
            messagebox.showinfo("Saved", "Reflection saved ✓")

    # ── INSIGHTS ──────────────────────────────────────────────────────────
    def page_insights(self):
        p = self.content
        ctk.CTkLabel(p, text="Insights", font=ctk.CTkFont(size=26, weight="bold"),
                     text_color=TEXT).pack(anchor="w", padx=28, pady=(24,4))
        ctk.CTkLabel(p, text="AI-powered analysis of your habits and reflections.",
                     text_color=SUBTEXT, font=ctk.CTkFont(size=13)).pack(anchor="w", padx=28, pady=(0,16))

        # AI Summary card
        ai_card = make_card(p)
        ai_card.pack(fill="x", padx=24, pady=(0,12))
        ai_inner = ctk.CTkFrame(ai_card, fg_color="transparent")
        ai_inner.pack(fill="x", padx=16, pady=14)
        section_header(ai_inner, "⚡ Pattern Analysis")
        analysis = self._analyse()
        for line in analysis:
            emoji, text = line[0], line[1:]
            row = ctk.CTkFrame(ai_inner, fg_color="#0a2540", corner_radius=8)
            row.pack(fill="x", pady=3)
            ctk.CTkLabel(row, text=emoji, font=ctk.CTkFont(size=18), width=36).pack(side="left", padx=10, pady=8)
            ctk.CTkLabel(row, text=text.strip(), text_color=TEXT,
                         font=ctk.CTkFont(size=13), anchor="w",
                         wraplength=700).pack(side="left", padx=4, pady=8)

        gold_button(p, "↻ Refresh Analysis",
                    lambda: self.show_page("insights"), width=180).pack(pady=(4,12))

        # Charts row
        charts_row = ctk.CTkFrame(p, fg_color="transparent")
        charts_row.pack(fill="x", padx=24, pady=(0,12))

        left = make_card(charts_row)
        left.pack(side="left", fill="both", expand=True, padx=(0,6))
        li = ctk.CTkFrame(left, fg_color="transparent")
        li.pack(fill="both", padx=12, pady=12)
        section_header(li, "Habit Consistency")
        self._chart_habit_bar(li)

        right = make_card(charts_row)
        right.pack(side="left", fill="both", expand=True, padx=(6,0))
        ri = ctk.CTkFrame(right, fg_color="transparent")
        ri.pack(fill="both", padx=12, pady=12)
        section_header(ri, "Weekly Streaks")
        self._chart_weekly_streaks(ri)

        # Mood trend
        mood_card = make_card(p)
        mood_card.pack(fill="x", padx=24, pady=(0,20))
        mi = ctk.CTkFrame(mood_card, fg_color="transparent")
        mi.pack(fill="x", padx=12, pady=12)
        section_header(mi, "Reflection Mood Trend (keyword analysis)")
        self._chart_mood_trend(mi)

    def _analyse(self):
        comps = self.data["completions"]
        habits = self.data["habits"]
        refl = self.data.get("reflections", {})
        days30 = last_n_days(30)
        days7  = last_n_days(7)
        results = []

        if not habits:
            return ["📭 No habits tracked yet. Add some on the Habits page!"]

        # Consistency per habit
        counts = {h: sum(1 for d in days30 if h in comps.get(d,[])) for h in habits}
        if counts:
            best = max(counts, key=counts.get)
            worst = min(counts, key=counts.get)
            results.append(f"🏆 Best habit (last 30 days): {best} — completed {counts[best]}/30 days ({int(counts[best]/30*100)}% rate)")
            results.append(f"⚠️  Needs attention: {worst} — only {counts[worst]}/30 days. Try pairing it with {best}.")

        # Streak
        streak = 0
        base = datetime.date.today()
        for i in range(60):
            d = (base - datetime.timedelta(days=i)).isoformat()
            if comps.get(d):
                streak += 1
            else:
                break
        if streak >= 7:
            results.append(f"🔥 You're on a {streak}-day streak! Keep going — consistency beats intensity.")
        elif streak > 0:
            results.append(f"📅 Current streak: {streak} day(s). Aim for 7 to build momentum.")
        else:
            results.append("💡 No active streak yet. Complete at least one habit today to start one.")

        # Weekly avg
        week_total = sum(len(comps.get(d,[])) for d in days7)
        week_pct = int(week_total / (len(habits)*7)*100) if habits else 0
        emoji = "🟢" if week_pct >= 70 else ("🟡" if week_pct >= 40 else "🔴")
        results.append(f"{emoji} This week's average completion: {week_pct}%. {'Great discipline!' if week_pct>=70 else 'Room to improve — start small.'}")

        # Missed days
        missed = [d for d in days7 if not comps.get(d)]
        if missed:
            results.append(f"📉 You missed all habits on {len(missed)} day(s) this week. Monday or rest days are common culprits.")

        # Reflection analysis
        if refl:
            all_text = " ".join(refl.values()).lower()
            pos = sum(all_text.count(w) for w in ["good","great","happy","productive","achieved","win","calm","excited","grateful","proud","motivated"])
            neg = sum(all_text.count(w) for w in ["bad","sad","tired","fail","missed","stressed","anxious","low","difficult","overwhelmed","unmotivated"])
            total_words = pos + neg
            if total_words > 0:
                mood_pct = int(pos / total_words * 100)
                emoji = "😊" if mood_pct >= 60 else ("😐" if mood_pct >= 40 else "😔")
                results.append(f"{emoji} Reflection mood: {mood_pct}% positive tone across {len(refl)} entries. {'Keep up the positive framing!' if mood_pct>=60 else 'Consider a gratitude practice to shift tone.'}")
            results.append(f"📝 You've written {len(refl)} reflection(s). Writing daily improves self-awareness.")
        else:
            results.append("📝 No reflections yet. Even 2 sentences a day builds powerful self-awareness.")

        # Suggestion
        results.append("💡 Tip: Complete your highest-priority habit before noon — morning completion predicts full-day success.")
        return results

    def _chart_habit_bar(self, parent):
        days30 = last_n_days(30)
        habits = self.data["habits"]
        comps = self.data["completions"]
        if not habits:
            return
        counts = [sum(1 for d in days30 if h in comps.get(d,[])) for h in habits]
        colors = [ACCENT if c == max(counts) else ("#4caf50" if c >= 15 else ACCENT2) for c in counts]

        fig = Figure(figsize=(4.5, 3), dpi=96)
        ax = fig.add_subplot(111)
        bars = ax.barh(habits, counts, color=colors, height=0.55)
        ax.set_xlim(0, 31)
        ax.set_xlabel("Days completed (last 30)")
        ax.bar_label(bars, padding=4, color=TEXT, fontsize=9)
        fig.tight_layout(pad=1)
        chart_style(fig, ax)
        embed_chart(parent, fig)

    def _chart_weekly_streaks(self, parent):
        comps = self.data["completions"]
        habits = self.data["habits"]
        weeks = []
        for w in range(8):
            start = datetime.date.today() - datetime.timedelta(days=7*(w+1)-1)
            days = [(start + datetime.timedelta(days=i)).isoformat() for i in range(7)]
            avg = sum(len(comps.get(d,[])) for d in days) / (len(habits)*7)*100 if habits else 0
            weeks.append((f"W-{w+1}", round(avg)))
        weeks.reverse()
        labels = [w[0] for w in weeks]
        vals   = [w[1] for w in weeks]
        colors = [ACCENT if v >= 70 else ("#4caf50" if v >= 40 else ACCENT2) for v in vals]

        fig = Figure(figsize=(4.5, 3), dpi=96)
        ax = fig.add_subplot(111)
        ax.bar(labels, vals, color=colors, width=0.6)
        ax.set_ylim(0, 110)
        ax.set_ylabel("% completion")
        ax.axhline(70, color=SUCCESS, linestyle="--", linewidth=1, alpha=0.6)
        fig.tight_layout(pad=1)
        chart_style(fig, ax)
        embed_chart(parent, fig)

    def _chart_mood_trend(self, parent):
        refl = self.data.get("reflections", {})
        if not refl:
            ctk.CTkLabel(parent, text="No reflection data yet.", text_color=SUBTEXT).pack()
            return
        POS = ["good","great","happy","productive","achieved","calm","excited","grateful","proud","motivated"]
        NEG = ["bad","sad","tired","fail","missed","stressed","anxious","difficult","overwhelmed","unmotivated"]
        dates, scores = [], []
        for d in sorted(refl.keys())[-30:]:
            text = refl[d].lower()
            p = sum(text.count(w) for w in POS)
            n = sum(text.count(w) for w in NEG)
            score = p - n
            dates.append(datetime.date.fromisoformat(d))
            scores.append(score)

        fig = Figure(figsize=(8, 2.4), dpi=96)
        ax = fig.add_subplot(111)
        colors = [SUCCESS if s >= 0 else ACCENT2 for s in scores]
        ax.bar(dates, scores, color=colors, width=0.8)
        ax.axhline(0, color=SUBTEXT, linewidth=0.8)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
        ax.set_ylabel("Mood score")
        fig.autofmt_xdate(rotation=30)
        fig.tight_layout(pad=1)
        chart_style(fig, ax)
        embed_chart(parent, fig)

    # ── SETTINGS ──────────────────────────────────────────────────────────
    def page_settings(self):
        p = self.content
        ctk.CTkLabel(p, text="Settings", font=ctk.CTkFont(size=26, weight="bold"),
                     text_color=TEXT).pack(anchor="w", padx=28, pady=(24,4))
        ctk.CTkLabel(p, text="Manage your habits and data.",
                     text_color=SUBTEXT, font=ctk.CTkFont(size=13)).pack(anchor="w", padx=28, pady=(0,16))

        card = make_card(p)
        card.pack(fill="x", padx=24, pady=(0,12))
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=14)
        section_header(inner, "Habit Management")

        for habit in list(self.data["habits"]):
            row = ctk.CTkFrame(inner, fg_color="#0a2540", corner_radius=8, height=42)
            row.pack(fill="x", pady=3)
            row.pack_propagate(False)
            ctk.CTkLabel(row, text=habit, text_color=TEXT, font=ctk.CTkFont(size=13),
                         anchor="w").pack(side="left", padx=14, pady=10, fill="x", expand=True)
            h = habit
            ctk.CTkButton(row, text="Remove", width=80, height=28,
                          fg_color=ACCENT2, hover_color="#c0392b",
                          font=ctk.CTkFont(size=11),
                          command=lambda x=h: self._remove_habit(x)).pack(side="right", padx=10, pady=6)

        # Data info
        data_card = make_card(p)
        data_card.pack(fill="x", padx=24, pady=(0,12))
        di = ctk.CTkFrame(data_card, fg_color="transparent")
        di.pack(fill="x", padx=16, pady=14)
        section_header(di, "Data Storage")
        ctk.CTkLabel(di, text=f"📁 Data file: {DATA_FILE}",
                     text_color=SUBTEXT, font=ctk.CTkFont(size=12)).pack(anchor="w")
        ctk.CTkLabel(di, text=f"📊 Completion records: {len(self.data['completions'])} days",
                     text_color=SUBTEXT, font=ctk.CTkFont(size=12)).pack(anchor="w", pady=2)
        ctk.CTkLabel(di, text=f"📝 Reflections: {len(self.data.get('reflections',{}))} entries",
                     text_color=SUBTEXT, font=ctk.CTkFont(size=12)).pack(anchor="w")

        gold_button(p, "⚠ Clear All Data", self._clear_data, width=180, fg=ACCENT2).pack(pady=14, anchor="w", padx=28)

    def _remove_habit(self, habit):
        if messagebox.askyesno("Remove", f"Remove '{habit}'?"):
            self.data["habits"].remove(habit)
            save_data(self.data)
            self.show_page("settings")

    def _clear_data(self):
        if messagebox.askyesno("Clear All", "This will delete ALL data permanently. Continue?"):
            self.data = {"habits": ["Exercise","Reading","Sleep 8h","Drink Water","Study"],
                         "completions": {}, "reflections": {}}
            save_data(self.data)
            self.show_page("dashboard")

if __name__ == "__main__":
    app = HabitTrackerApp()
    app.mainloop()
