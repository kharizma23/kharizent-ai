"""
Professional PDF Career Intelligence Report builder powered by PyMuPDF (fitz).
Generates an explainable, vector-charted, multi-section executive PDF from live user Twin data,
with repeated table headers, page numbers, and honest zero-score / unverified claim labeling.
"""

import io
import math
from datetime import datetime, timezone
from html import escape
from typing import Any, Dict, List, Optional

import fitz


def _svg_radar_chart(axes: List[Dict[str, Any]]) -> str:
    """Render an inline vector SVG Potential DNA Radar chart (Target vs Claimed vs Verified)."""
    if len(axes) < 3:
        return '<p style="color:#64748b;font-size:8.5pt;">Radar chart requires at least 3 role benchmark dimensions.</p>'

    w, h = 500, 186
    cx, cy, r_max = 178, 95, 58
    n = len(axes)
    angles = [-math.pi / 2 + (2 * math.pi * i) / n for i in range(n)]

    def _poly_points(vals: List[float]) -> str:
        pts = []
        for ang, val in zip(angles, vals):
            r = r_max * max(0.0, min(100.0, float(val))) / 100.0
            pts.append(f"{cx + r * math.cos(ang):.1f},{cy + r * math.sin(ang):.1f}")
        return " ".join(pts)

    grid_rings = ""
    for pct in (25, 50, 75, 100):
        grid_rings += (
            f'<polygon points="{_poly_points([pct] * n)}" fill="none" '
            f'stroke="#cbd5e1" stroke-width="0.7" />'
        )

    spokes_and_labels = ""
    for ang, ax in zip(angles, axes):
        x_end = cx + r_max * math.cos(ang)
        y_end = cy + r_max * math.sin(ang)
        lx = cx + (r_max + 12) * math.cos(ang)
        ly = cy + (r_max + 12) * math.sin(ang) + 3
        anchor = "middle"
        if math.cos(ang) > 0.25:
            anchor = "start"
        elif math.cos(ang) < -0.25:
            anchor = "end"
        raw_lbl = str(ax.get("dimension", ""))
        short_lbl = (
            raw_lbl.replace(" & Relational Databases", "")
            .replace("Object-Oriented Programming", "OOP")
            .replace("Data Structures & Algorithms", "DSA")
            .replace("Automated Software Testing", "Auto Testing")
            .replace("Git & Version Control", "Git & VCS")
            .replace("REST API Design", "REST APIs")
        )
        label = escape(short_lbl[:18])
        spokes_and_labels += (
            f'<line x1="{cx}" y1="{cy}" x2="{x_end:.1f}" y2="{y_end:.1f}" '
            f'stroke="#cbd5e1" stroke-width="0.7" />'
            f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="7.5" fill="#334155" '
            f'text-anchor="{anchor}" font-family="sans-serif">{label}</text>'
        )

    target_pts = _poly_points([ax.get("target_role_benchmark", 70) for ax in axes])
    claimed_pts = _poly_points([ax.get("claimed_score", 0) for ax in axes])
    verified_pts = _poly_points([ax.get("verified_score", 0) for ax in axes])

    legend = (
        '<rect x="348" y="42" width="10" height="10" fill="#4f46e5" fill-opacity="0.35" stroke="#4f46e5" stroke-width="1.2"/>'
        '<text x="364" y="50" font-size="8" fill="#0f172a" font-family="sans-serif">Verified Proficiency</text>'
        '<rect x="348" y="62" width="10" height="10" fill="#d97706" fill-opacity="0.2" stroke="#d97706" stroke-width="1.2"/>'
        '<text x="364" y="70" font-size="8" fill="#0f172a" font-family="sans-serif">Claimed Level (Unverified)</text>'
        '<rect x="348" y="82" width="10" height="10" fill="none" stroke="#64748b" stroke-width="1.2" stroke-dasharray="3,2"/>'
        '<text x="364" y="90" font-size="8" fill="#0f172a" font-family="sans-serif">Target Role Benchmark</text>'
    )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
        f"{grid_rings}{spokes_and_labels}"
        f'<polygon points="{target_pts}" fill="none" stroke="#64748b" stroke-width="1.2" stroke-dasharray="4,2" />'
        f'<polygon points="{claimed_pts}" fill="#d97706" fill-opacity="0.18" stroke="#d97706" stroke-width="1.3" />'
        f'<polygon points="{verified_pts}" fill="#4f46e5" fill-opacity="0.32" stroke="#4f46e5" stroke-width="1.6" />'
        f"{legend}</svg>"
    )


def _svg_hbar_chart(
    rows: List[tuple[str, Optional[float], str]],
    *,
    bar_color: str = "#4f46e5",
    missing_label: str = "Missing (No Data)",
) -> str:
    """Render a crisp horizontal SVG bar chart separating measured zero from missing data."""
    if not rows:
        return '<p style="color:#64748b;font-size:8.5pt;">No data available for chart.</p>'

    w = 480
    row_h = 18
    h = len(rows) * row_h + 12
    label_x = 4
    bar_x = 168
    bar_max_w = 240
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">']

    for i, (label, val, suffix) in enumerate(rows):
        y = 10 + i * row_h
        clean_label = escape(label[:28])
        parts.append(
            f'<text x="{label_x}" y="{y + 11}" font-size="8" fill="#1e293b" font-family="sans-serif">{clean_label}</text>'
        )
        parts.append(
            f'<rect x="{bar_x}" y="{y + 2}" width="{bar_max_w}" height="11" rx="2" fill="#f1f5f9" stroke="#e2e8f0" stroke-width="0.6" />'
        )
        if val is None:
            parts.append(
                f'<text x="{bar_x + bar_max_w + 8}" y="{y + 11}" font-size="7.5" fill="#94a3b8" font-family="sans-serif">{escape(missing_label)}</text>'
            )
        else:
            clamped = max(0.0, min(100.0, float(val)))
            bw = round((clamped / 100.0) * bar_max_w, 1)
            fill = "#cbd5e1" if clamped == 0 else bar_color
            parts.append(
                f'<rect x="{bar_x}" y="{y + 2}" width="{bw}" height="11" rx="2" fill="{fill}" />'
            )
            parts.append(
                f'<text x="{bar_x + bar_max_w + 8}" y="{y + 11}" font-size="8" font-weight="bold" fill="#0f172a" font-family="sans-serif">{clamped:.1f}{escape(suffix)}</text>'
            )

    parts.append("</svg>")
    return "".join(parts)


def _svg_evolution_chart(history: List[Dict[str, Any]]) -> str:
    """Render an inline vector SVG line chart for Twin Evolution Replay."""
    if len(history) < 1:
        return '<p style="color:#64748b;font-size:8.5pt;">No competency snapshots recorded yet.</p>'

    w, h = 480, 145
    pad_l, pad_r, pad_t, pad_b = 36, 18, 14, 28
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    n = len(history)

    lines_svg = ""
    for pct in (0, 25, 50, 75, 100):
        y = pad_t + plot_h * (1.0 - pct / 100.0)
        lines_svg += (
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="0.7" />'
            f'<text x="{pad_l - 6}" y="{y + 3:.1f}" font-size="7" text-anchor="end" fill="#64748b" font-family="sans-serif">{pct}%</text>'
        )

    pts = []
    dots_svg = ""
    for idx, snap in enumerate(history):
        score = max(0.0, min(100.0, float(snap.get("compatibility_score") or 0.0)))
        x = pad_l + (plot_w / 2.0 if n == 1 else (plot_w * idx) / (n - 1))
        y = pad_t + plot_h * (1.0 - score / 100.0)
        pts.append(f"{x:.1f},{y:.1f}")
        dots_svg += (
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="#4f46e5" stroke="#ffffff" stroke-width="1" />'
            f'<text x="{x:.1f}" y="{h - 10}" font-size="7" text-anchor="middle" fill="#475569" font-family="sans-serif">#{idx + 1}</text>'
            f'<text x="{x:.1f}" y="{max(10.0, y - 6):.1f}" font-size="7" text-anchor="middle" fill="#1e293b" font-family="sans-serif">{score:.1f}%</text>'
        )

    poly = f'<polyline points="{" ".join(pts)}" fill="none" stroke="#4f46e5" stroke-width="1.8" />' if len(pts) > 1 else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{lines_svg}{poly}{dots_svg}</svg>'


def _stamp_headers_footers(raw_pdf: bytes, candidate: str, generated_at: str) -> bytes:
    """Apply clean running headers, page numbers (Page X of N), and page borders via PyMuPDF."""
    doc = fitz.open("pdf", raw_pdf)
    total = len(doc)
    for idx, page in enumerate(doc, start=1):
        rect = page.rect
        if idx > 1:
            page.insert_text(
                (36, 24),
                f"KHARIZENT AI — Career Intelligence Report ({candidate})",
                fontsize=7.5,
                fontname="helv",
                color=(0.39, 0.45, 0.55),
            )
            page.draw_line((36, 28), (rect.width - 36, 28), color=(0.88, 0.90, 0.94), width=0.6)
        page.draw_line(
            (36, rect.height - 28),
            (rect.width - 36, rect.height - 28),
            color=(0.88, 0.90, 0.94),
            width=0.6,
        )
        page.insert_text(
            (36, rect.height - 17),
            f"Generated {generated_at} • Internal Preparation Record (Not External Accreditation)",
            fontsize=7.2,
            fontname="helv",
            color=(0.39, 0.45, 0.55),
        )
        page.insert_text(
            (rect.width - 82, rect.height - 17),
            f"Page {idx} of {total}",
            fontsize=7.5,
            fontname="helv",
            color=(0.20, 0.25, 0.33),
        )
    out = doc.tobytes(deflate=True)
    doc.close()
    return out


def _portfolio_status_label(ev: Dict[str, Any]) -> str:
    """Distinguish demonstrated verified proof, authenticated 0% attempts, AptiCore, invalidated, and unverified claims."""
    if ev.get("audit_status") == "invalidated_by_interview_guard":
        return "Invalidated Historical Interview (Excluded)"
    if not ev.get("is_verified_source"):
        return "Unverified Claim"
    if ev.get("applies_to_technical_competency") is False:
        return "Aptitude Assessment Record"
    if int(ev.get("proficiency_score") or 0) <= 0 or ev.get("calibrated_proficiency") == 0:
        return "Authenticated 0% Attempt — Needs Practice"
    return "Verified Proficiency"


def build_twin_pdf_report(
    full_name: str,
    email: str,
    growthpulse: Dict[str, Any],
    attempts: List[Dict[str, Any]],
    evidence_docs: List[Dict[str, Any]] | None = None,
    *,
    interviews: List[Dict[str, Any]] | None = None,
    history: List[Dict[str, Any]] | None = None,
    roadmap: Dict[str, Any] | None = None,
) -> bytes:
    """Render a publication-grade multi-section PDF report with charts, portfolio, and pagination."""
    twin = growthpulse["twin_snapshot"]
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    readiness = (
        f"{growthpulse['overall_readiness_index']}%"
        if growthpulse["overall_readiness_index"] is not None
        else "Withheld (Insufficient Evidence)"
    )

    role_recs = twin.get("role_recommendations") or []
    target_rec = next(
        (r for r in role_recs if r.get("role_slug") == twin.get("target_role_slug")),
        role_recs[0] if role_recs else None,
    )
    target_compat = f"{target_rec['compatibility_score']}%" if target_rec else "N/A"
    skill_cov = growthpulse.get("skill_verification_coverage_pct", 0.0)
    pillar_cov = growthpulse.get("evidence_coverage_pct", 0.0)

    evs = evidence_docs or []
    verified_count = sum(
        1
        for e in evs
        if e.get("is_verified_source")
        and e.get("applies_to_technical_competency", True)
        and int(e.get("proficiency_score") or 0) > 0
    )
    zero_assessed_count = sum(
        1
        for e in evs
        if e.get("is_verified_source")
        and e.get("applies_to_technical_competency", True)
        and int(e.get("proficiency_score") or 0) == 0
    )
    unverified_count = sum(1 for e in evs if not e.get("is_verified_source"))

    # Visual charts
    benchmarks = twin.get("role_benchmarks") or twin.get("gap_matrix") or []
    comp_by_id = {c["skill_id"]: c for c in (twin.get("competencies") or [])}
    radar_axes = [
        {
            "dimension": b["skill_name"],
            "claimed_score": b.get("current_claimed", 0),
            "verified_score": b.get("current_verified", 0),
            "target_role_benchmark": b.get("required_level", 70),
        }
        for b in benchmarks
    ] or [
        {
            "dimension": c["skill_name"],
            "claimed_score": c["claimed_level"],
            "verified_score": c["verified_level"],
            "target_role_benchmark": 75,
        }
        for c in (twin.get("competencies") or [])[:6]
    ]
    radar_svg = _svg_radar_chart(radar_axes)

    compat_svg = _svg_hbar_chart(
        [(r["role_title"], float(r["compatibility_score"]), "%") for r in role_recs[:6]],
        bar_color="#4f46e5",
    )
    readiness_svg = _svg_hbar_chart(
        [
            (
                f"{str(c['label']).replace('Problem Solving & Coding', 'Coding & DSA')} ({c['weight_pct']}%)",
                float(c["score"]) if c["score"] is not None else None,
                "%",
            )
            for c in (growthpulse.get("components") or [])
        ],
        bar_color="#0284c7",
        missing_label="Missing Pillar (Excluded)",
    )
    gaps = twin.get("gap_matrix") or []
    gap_svg = _svg_hbar_chart(
        [(g["skill_name"], float(g["gap_magnitude"]), " pts gap") for g in gaps[:6]],
        bar_color="#d97706",
    )
    hist_list = history or []
    evolution_svg = _svg_evolution_chart(hist_list[-10:])

    comp_rows = "".join(
        f"""
        <tr>
          <td>{escape(str(c['skill_name']))}</td>
          <td>{escape(str(c['category']))}</td>
          <td style="text-align:right;">{c['claimed_level']}%</td>
          <td style="text-align:right;"><b>{c['verified_level']}%</b></td>
          <td>{escape(str(c['confidence_label']))}</td>
          <td>{escape(str(c['verification_status']))}</td>
        </tr>
        """
        for c in (twin.get("competencies") or [])[:18]
    ) or '<tr><td colspan="6">No skills recorded yet.</td></tr>'

    readiness_rows = "".join(
        f"""
        <tr>
          <td>{escape(str(c['label']))}</td>
          <td style="text-align:right;">{c['weight_pct']}%</td>
          <td style="text-align:right;"><b>{f"{c['score']}%" if c['score'] is not None else "Missing"}</b></td>
          <td>{'Measured' if c['score'] is not None else 'Not Assessed Yet (Excluded from Normalization)'}</td>
        </tr>
        """
        for c in (growthpulse.get("components") or [])
    )

    role_rows = "".join(
        f"""
        <tr>
          <td>{escape(str(r['role_title']))}</td>
          <td style="text-align:right;"><b>{r['compatibility_score']}%</b></td>
          <td style="text-align:right;">{r['verified_coverage_pct']}%</td>
          <td style="text-align:right;">{r['claimed_alignment_pct']}%</td>
          <td>{escape(', '.join(g['skill_name'] for g in r['missing_skills'][:3]) or 'None')}</td>
        </tr>
        """
        for r in role_recs[:8]
    )

    gap_rows = "".join(
        f"""
        <tr>
          <td>{escape(str(g['skill_name']))}</td>
          <td style="text-align:right;">{g['current_verified']}%</td>
          <td style="text-align:right;">{g['required_level']}%</td>
          <td style="text-align:right;"><b>{g['gap_magnitude']} pts</b></td>
          <td>{'Ready' if g.get('prerequisites_met', True) else 'Prerequisites Unmet'}</td>
        </tr>
        """
        for g in gaps[:10]
    ) or '<tr><td colspan="5">No open skill gaps below target benchmark.</td></tr>'

    milestones = (roadmap or {}).get("milestones") or []
    if milestones:
        roadmap_rows = "".join(
            f"""
            <tr>
              <td>{m['order']}</td>
              <td><b>{escape(str(m['skill_name']))}</b></td>
              <td>{escape(str(m['target_weeks']))}</td>
              <td style="text-align:right;">~{m['estimated_effort_hours']}h</td>
              <td>{escape(str(m['status']))}</td>
              <td>{escape(str(m['practice_task'])[:90])}</td>
            </tr>
            """
            for m in milestones[:8]
        )
    else:
        roadmap_rows = "".join(
            f"""
            <tr>
              <td>{idx}</td>
              <td><b>{escape(str(m['skill_name']))}</b></td>
              <td>NextMove #{idx}</td>
              <td style="text-align:right;">~{m['estimated_effort_hours']}h</td>
              <td>{'Ready' if m.get('prerequisites_met', True) else 'Blocked'}</td>
              <td>{escape(str(m['rationale'])[:90])}</td>
            </tr>
            """
            for idx, m in enumerate(twin.get("next_moves") or [], start=1)
        ) or '<tr><td colspan="6">No learning milestones pending.</td></tr>'

    attempt_rows = "".join(
        f"""
        <tr>
          <td>{escape(str(a['track']).title())}</td>
          <td style="text-align:right;">{a['correct_count']}/{a['total_questions']}</td>
          <td style="text-align:right;"><b>{a['accuracy_pct']}%</b></td>
          <td>{escape(', '.join(a.get('weak_topics') or []) or 'None')}</td>
          <td>{escape(str(a['created_at'])[:10])}</td>
        </tr>
        """
        for a in attempts[:10]
    ) or '<tr><td colspan="5">No completed assessments yet.</td></tr>'

    iv_list = interviews or []
    iv_rows = "".join(
        f"""
        <tr>
          <td>{escape(str(i.get('target_role_title', '')))}</td>
          <td>{escape(str(i.get('interview_type', '')).title())}</td>
          <td style="text-align:right;"><b>{f"{i['overall_score']}%" if i.get('overall_score') is not None else "Pending"}</b></td>
          <td>{len(i.get('responses') or [])}/{len(i.get('questions') or [])}</td>
          <td>{escape(str(i.get('created_at', ''))[:10])}</td>
        </tr>
        """
        for i in iv_list[:8]
    ) or '<tr><td colspan="5">No InterviewLab sessions recorded yet.</td></tr>'

    history_rows = "".join(
        f"""
        <tr>
          <td>#{idx}</td>
          <td>{escape(str(s.get('event_summary') or s.get('trigger_event'))[:64])}</td>
          <td>{escape(str(s.get('target_role_title', '')))}</td>
          <td style="text-align:right;">{f"{s['previous_compatibility_score']}%" if isinstance(s.get('previous_compatibility_score'), (int, float)) else "—"} → <b>{s.get('compatibility_score')}%</b></td>
          <td style="text-align:right;">{s.get('verified_skills_count', 0)}</td>
          <td>{'Role Switched (Withheld)' if s.get('role_changed_from_previous') else (f"{'+' if (s.get('compatibility_delta') or 0) > 0 else ''}{s['compatibility_delta']}%" if isinstance(s.get('compatibility_delta'), (int, float)) else 'Baseline')}</td>
        </tr>
        """
        for idx, s in enumerate(hist_list[-8:], start=max(1, len(hist_list) - 7))
    ) or '<tr><td colspan="6">No Twin evolution snapshots recorded yet.</td></tr>'

    portfolio_rows = "".join(
        f"""
        <tr>
          <td>{escape(str(ev.get('skill_name', '')))}</td>
          <td>{escape(str(ev.get('evidence_source', '')))}</td>
          <td>{escape(str(ev.get('artifact_title', ''))[:55])}</td>
          <td style="text-align:right;">{ev.get('proficiency_score', 0)}%</td>
          <td><b>{escape(_portfolio_status_label(ev))}</b></td>
        </tr>
        """
        for ev in evs[:16]
    ) or '<tr><td colspan="5">No ProofVault portfolio artifacts recorded yet.</td></tr>'

    # Suppress unused variable lint if comp_by_id isn't referenced later
    _ = comp_by_id

    shared_css = """
        body { font-family: sans-serif; color: #0f172a; font-size: 7.9pt; line-height: 1.28; }
        .banner { background-color: #0B1528; color: #ffffff; padding: 10px 14px; border-radius: 4px; margin-bottom: 6px; }
        .brand { font-size: 13pt; font-weight: bold; letter-spacing: 0.4px; margin: 0; }
        .sub { font-size: 7.4pt; color: #cbd5e1; margin-top: 2px; }
        .kpi-strip { width: 100%; border-collapse: collapse; margin-bottom: 6px; }
        .kpi-cell { width: 25%; background-color: #f8fafc; border: 1px solid #cbd5e1; padding: 5px 7px; vertical-align: top; }
        .kpi-lbl { font-size: 6.5pt; color: #475569; text-transform: uppercase; letter-spacing: 0.3px; }
        .kpi-val { font-size: 11pt; font-weight: bold; color: #0f172a; margin-top: 1px; }
        .kpi-sub { font-size: 6.4pt; color: #64748b; margin-top: 1px; }
        h2 { font-size: 9.6pt; color: #14243C; border-bottom: 1.1px solid #cbd5e1; padding-bottom: 2px; margin-top: 8px; margin-bottom: 4px; }
        .chart-box { border: 1px solid #e2e8f0; background-color: #ffffff; padding: 4px 6px; margin-bottom: 5px; }
        table { width: 100%; border-collapse: collapse; margin-top: 2px; margin-bottom: 6px; font-size: 7.2pt; }
        th { background-color: #f1f5f9; text-align: left; padding: 2.8px 4.5px; border-bottom: 1px solid #cbd5e1; color: #1e293b; font-weight: bold; }
        td { padding: 2.4px 4.5px; border-bottom: 1px solid #e2e8f0; vertical-align: top; }
        .note { background-color: #f8fafc; border-left: 3px solid #4F46E5; padding: 5px 9px; font-size: 7.1pt; color: #334155; margin-top: 7px; }
    """

    sections_html = [
        # Page 1: Executive Summary + Potential DNA
        f"""
        <html><head><style>{shared_css}</style></head><body>
          <div class="banner">
            <div class="brand">KHARIZENT AI — Personal Career Digital Twin Intelligence Report</div>
            <div class="sub">An Explainable Human Potential Intelligence &amp; Adaptive Career Evolution System • Your potential. Decoded.</div>
          </div>
          <h2>1. Executive Summary</h2>
          <p style="margin-top:2px;margin-bottom:5px;">
            <b>Candidate:</b> {escape(full_name)} ({escape(email)}) &nbsp;|&nbsp;
            <b>Target Role:</b> {escape(str(twin['target_role_title']))} &nbsp;|&nbsp;
            <b>Engine:</b> {escape(str(twin['algorithm_version']))}
          </p>
          <table class="kpi-strip">
            <tr>
              <td class="kpi-cell">
                <div class="kpi-lbl">Career Readiness Index</div>
                <div class="kpi-val">{escape(readiness)}</div>
                <div class="kpi-sub">Pillar Coverage: {pillar_cov}%</div>
              </td>
              <td class="kpi-cell">
                <div class="kpi-lbl">Role Compatibility</div>
                <div class="kpi-val">{escape(target_compat)}</div>
                <div class="kpi-sub">Target: {escape(str(twin['target_role_title']))}</div>
              </td>
              <td class="kpi-cell">
                <div class="kpi-lbl">Skill Verification Cov.</div>
                <div class="kpi-val">{skill_cov}%</div>
                <div class="kpi-sub">Demonstrated: {verified_count} • 0% Attempts: {zero_assessed_count}</div>
              </td>
              <td class="kpi-cell">
                <div class="kpi-lbl">Evidence Balance</div>
                <div class="kpi-val">{verified_count} / {unverified_count}</div>
                <div class="kpi-sub">Verified Proof vs. Unverified Claims</div>
              </td>
            </tr>
          </table>
          <h2>2. Potential DNA — Radar &amp; Claimed vs. Verified Matrix</h2>
          <div class="chart-box">{radar_svg}</div>
          <table>
            <thead>
              <tr><th>Skill</th><th>Category</th><th style="text-align:right;">Claimed</th><th style="text-align:right;">Verified</th><th>Confidence</th><th>Status</th></tr>
            </thead>
            <tbody>{comp_rows}</tbody>
          </table>
        </body></html>
        """,
        # Page 2: GrowthPulse + Opportunity Radar
        f"""
        <html><head><style>{shared_css}</style></head><body>
          <h2>3. GrowthPulse — Career Readiness Breakdown</h2>
          <div class="chart-box">{readiness_svg}</div>
          <table>
            <thead>
              <tr><th>Readiness Pillar</th><th style="text-align:right;">Weight</th><th style="text-align:right;">Score</th><th>Evaluation Coverage Status</th></tr>
            </thead>
            <tbody>{readiness_rows}</tbody>
          </table>
          <h2>4. Opportunity Radar — Career Compatibility Comparison</h2>
          <div class="chart-box">{compat_svg}</div>
          <table>
            <thead>
              <tr><th>Curated Career Role</th><th style="text-align:right;">Compatibility</th><th style="text-align:right;">Verified Fit</th><th style="text-align:right;">Claimed Align.</th><th>Top Missing Benchmarks</th></tr>
            </thead>
            <tbody>{role_rows}</tbody>
          </table>
        </body></html>
        """,
        # Page 3: GapMatrix + PathForge
        f"""
        <html><head><style>{shared_css}</style></head><body>
          <h2>5. GapMatrix — Skill Gap Analysis ({escape(str(twin['target_role_title']))})</h2>
          <div class="chart-box">{gap_svg}</div>
          <table>
            <thead>
              <tr><th>Skill Benchmark</th><th style="text-align:right;">Verified</th><th style="text-align:right;">Required</th><th style="text-align:right;">Gap</th><th>Prerequisites</th></tr>
            </thead>
            <tbody>{gap_rows}</tbody>
          </table>
          <h2>6. PathForge &amp; NextMove — Prioritized Learning Roadmap</h2>
          <table>
            <thead>
              <tr><th>#</th><th>Competency</th><th>Timeline</th><th style="text-align:right;">Effort</th><th>Status</th><th>Action / Practice Milestone</th></tr>
            </thead>
            <tbody>{roadmap_rows}</tbody>
          </table>
        </body></html>
        """,
        # Page 4: Assessments + InterviewLab + Twin Evolution Replay
        f"""
        <html><head><style>{shared_css}</style></head><body>
          <h2>7. Assessment Performance Summary</h2>
          <table>
            <thead>
              <tr><th>Track</th><th style="text-align:right;">Raw Score</th><th style="text-align:right;">Accuracy</th><th>Weak Topics</th><th>Date</th></tr>
            </thead>
            <tbody>{attempt_rows}</tbody>
          </table>
          <h2>8. InterviewLab Performance Summary</h2>
          <table style="width:100%;">
            <thead>
              <tr><th style="width:32%;">Target Role</th><th style="width:18%;">Type</th><th style="width:16%;text-align:right;">Rubric Score</th><th style="width:16%;">Responses</th><th style="width:18%;">Date</th></tr>
            </thead>
            <tbody>{iv_rows}</tbody>
          </table>
          <h2>9. Twin Evolution Replay</h2>
          <div class="chart-box">{evolution_svg}</div>
          <table>
            <thead>
              <tr><th>#</th><th>Historical Event</th><th>Target Role</th><th style="text-align:right;">Prev → Current</th><th style="text-align:right;">Verified</th><th>Role-Safe Delta</th></tr>
            </thead>
            <tbody>{history_rows}</tbody>
          </table>
        </body></html>
        """,
        # Page 5: Career Proof Portfolio + Notice
        f"""
        <html><head><style>{shared_css}</style></head><body>
          <h2>10. Career Proof Portfolio (Internal Verification Summary)</h2>
          <table>
            <thead>
              <tr><th>Skill</th><th>Source</th><th>Supporting Artifact</th><th style="text-align:right;">Score</th><th>Verification Classification</th></tr>
            </thead>
            <tbody>{portfolio_rows}</tbody>
          </table>
          <div class="note">
            <b>Methodology &amp; Transparency Notice:</b> {escape(str(growthpulse['weights_assumption_note']))}
            Authenticated 0% assessment records remain classified as <i>Assessed — Needs Practice</i> rather than demonstrated proficiency.
            Invalidated historical interview records are retained for auditability and excluded from competency scoring.
            Manual projects, certifications, resume keywords, and self-reports remain <i>Unverified Claims</i> and do not represent external employer accreditation.
          </div>
        </body></html>
        """,
    ]

    mediabox = fitz.paper_rect("a4")
    where = mediabox + (34, 38, -34, -38)

    buffer = io.BytesIO()
    writer = fitz.DocumentWriter(buffer)
    for sec_html in sections_html:
        story = fitz.Story(html=sec_html)
        more = True
        guard = 0
        while more and guard < 6:
            guard += 1
            device = writer.begin_page(mediabox)
            more, _ = story.place(where)
            story.draw(device, None)
            writer.end_page()
    writer.close()

    return _stamp_headers_footers(buffer.getvalue(), full_name, generated_at)
