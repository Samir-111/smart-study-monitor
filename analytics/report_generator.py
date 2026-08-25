import matplotlib
matplotlib.use("Agg")  # Use non-interactive backend for Tkinter embedding
import matplotlib.pyplot as plt

from typing import Dict, Any, List


def format_duration(seconds: float) -> str:
    secs = int(seconds)
    hours = secs // 3600
    minutes = (secs % 3600) // 60
    remainder = secs % 60
    return f"{hours:02d}:{minutes:02d}:{remainder:02d}"


class ReportGenerator:
    """Generates text summaries and Matplotlib analytic charts for study sessions."""

    @staticmethod
    def generate_text_report(session: Dict[str, Any], events: List[Dict[str, Any]]) -> str:
        """Generates structured session text report."""
        s_id = session.get("session_id", "N/A")
        start_time = session.get("start_time", "Unknown")
        end_time = session.get("end_time", "Unknown")
        total_dur = session.get("total_duration_sec", 0.0)
        focused_dur = session.get("focused_time_sec", 0.0)
        distracted_dur = session.get("distraction_time_sec", 0.0)
        score = session.get("focus_score", 100.0)
        grade = session.get("performance_grade", "GOOD")

        # Count events
        counts = {"phone": 0, "drowsiness": 0, "looking_away": 0, "absence": 0}
        for ev in events:
            ev_type = ev.get("event_type", "").lower()
            if ev_type in counts:
                counts[ev_type] += 1

        report = f"""==================================================
              AI SMART STUDY MONITOR
               STUDY SESSION REPORT
==================================================

Session ID:           #{s_id}
Start Time:           {start_time}
End Time:             {end_time}

Total Duration:       {format_duration(total_dur)}
Focused Time:         {format_duration(focused_dur)}
Distraction Time:     {format_duration(distracted_dur)}

Focus Score:          {score:.1f}% / 100%
Overall Performance:  {grade}

--------------------------------------------------
BEHAVIORAL DISTRACTION EVENTS SUMMARY
--------------------------------------------------
Mobile Phone Usage:   {counts['phone']} event(s)
Looking Away Events:  {counts['looking_away']} event(s)
Drowsiness Warnings:  {counts['drowsiness']} event(s)
Student Absence:      {counts['absence']} event(s)
Total Events:         {len(events)}

==================================================
Camera processing was performed 100% locally.
No webcam video was stored or transmitted.
==================================================
"""
        return report

    @staticmethod
    def create_analytics_figure(session: Dict[str, Any], events: List[Dict[str, Any]]) -> plt.Figure:
        """
        Creates Matplotlib Figure with dark theme suitable for embedding in CustomTkinter.
        Figure contains 2 subplots:
        1. Time Allocation Breakdown (Pie chart)
        2. Distraction Event Counts (Bar chart)
        """
        fig = plt.Figure(figsize=(8, 3.5), facecolor='#1e293b')

        # Subplot 1: Time Allocation
        ax1 = fig.add_subplot(121)
        ax1.set_facecolor('#1e293b')

        focused_sec = session.get("focused_time_sec", 0.0)
        distraction_sec = session.get("distraction_time_sec", 0.0)

        if focused_sec == 0 and distraction_sec == 0:
            focused_sec = 1.0  # Default non-zero for graph rendering

        labels = ['Focused Study', 'Distraction Time']
        sizes = [focused_sec, distraction_sec]
        colors = ['#22c55e', '#ef4444']

        ax1.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%',
                startangle=90, textprops={'color': '#f8fafc', 'fontsize': 9})
        ax1.set_title("Time Allocation", color='#f8fafc', fontsize=11, fontweight='bold')

        # Subplot 2: Distraction Event Breakdown
        ax2 = fig.add_subplot(122)
        ax2.set_facecolor('#1e293b')

        event_categories = ['Phone', 'Look Away', 'Drowsy', 'Absent']
        counts_map = {"phone": 0, "looking_away": 0, "drowsiness": 0, "absence": 0}
        for ev in events:
            ev_type = ev.get("event_type", "").lower()
            if ev_type in counts_map:
                counts_map[ev_type] += 1

        counts = [counts_map["phone"], counts_map["looking_away"],
                  counts_map["drowsiness"], counts_map["absence"]]
        bar_colors = ['#ef4444', '#f59e0b', '#3b82f6', '#8b5cf6']

        bars = ax2.bar(event_categories, counts, color=bar_colors)
        ax2.set_title("Distraction Events", color='#f8fafc', fontsize=11, fontweight='bold')
        ax2.tick_params(axis='x', colors='#cbd5e1', labelsize=8)
        ax2.tick_params(axis='y', colors='#cbd5e1', labelsize=8)
        ax2.spines['bottom'].set_color('#475569')
        ax2.spines['top'].set_color('#1e293b')
        ax2.spines['left'].set_color('#475569')
        ax2.spines['right'].set_color('#1e293b')

        # Annotate bar counts
        for bar in bars:
            height = bar.get_height()
            ax2.annotate(f'{height}',
                         xy=(bar.get_x() + bar.get_width() / 2, height),
                         xytext=(0, 2),
                         textcoords="offset points",
                         ha='center', va='bottom', color='#f8fafc', fontsize=9)

        fig.tight_layout()
        return fig
