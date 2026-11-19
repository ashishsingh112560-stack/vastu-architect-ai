"""
drawing_exporter.py
Architectural rendering and export engine.
Produces:
1. Dimensioned 2D Floor Plan PNG (Matplotlib)
2. AutoCAD DXF CAD drawing with layered geometry (ezdxf)
3. Client-ready Architectural Compliance & Cost PDF Report (ReportLab)
"""

from __future__ import annotations
import os
import io
from typing import Optional
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for headless server execution
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import ezdxf
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from models.house_schema import FloorPlan, RoomType, CompassDirection


# Room color palette for architectural 2D visualization (5-token palette aligned)
ROOM_COLORS = {
    RoomType.LIVING_ROOM: "#161B22",      # Deep architectural slate
    RoomType.MASTER_BEDROOM: "#1F1A14",   # Earth tone slate (Nairutya)
    RoomType.BEDROOM: "#181B20",          # Dark slate
    RoomType.KITCHEN: "#241812",          # Warm ember charcoal (Agni)
    RoomType.PUJA_ROOM: "#221E14",         # Sacred brass dark (Ishanya)
    RoomType.DINING_ROOM: "#1A1B22",       # Slate
    RoomType.BATHROOM_WC: "#14171A",       # Dark utility
    RoomType.STAIRCASE: "#201712",         # Terracotta charcoal
    RoomType.BALCONY: "#131920",           # Slate
    RoomType.PARKING: "#111418",           # Deep obsidian parking
    RoomType.UTILITY: "#131518",           # Slate
}


def render_floorplan_2d(floorplan: FloorPlan, floor: int = 1, output_path: Optional[str] = None) -> str:
    """
    Renders a dimensioned 2D architectural floor plan for a specific floor level (default: Floor 1),
    with room tags, compass rose, setback lines, and door openings.
    Supports flexible positional arguments: render_floorplan_2d(plan, output_path) or render_floorplan_2d(plan, floor, output_path).
    """
    from building_rules import get_buildable_envelope

    # Flexible argument parsing if caller passes path as 2nd arg
    if isinstance(floor, str):
        output_path = floor
        floor = 1

    plot = floorplan.plot
    w = plot.width_m
    l = plot.length_m

    # Filter rooms, doors, windows for requested floor
    floor_rooms = floorplan.get_rooms_for_floor(floor) if hasattr(floorplan, "get_rooms_for_floor") else [r for r in floorplan.rooms if getattr(r, "floor", 1) == floor]
    if not floor_rooms:
        floor_rooms = floorplan.rooms  # Fallback to all rooms if no floor match

    floor_doors = floorplan.get_doors_for_floor(floor) if hasattr(floorplan, "get_doors_for_floor") else [d for d in floorplan.doors if getattr(d, "floor", 1) == floor]
    floor_windows = floorplan.get_windows_for_floor(floor) if hasattr(floorplan, "get_windows_for_floor") else [win for win in floorplan.windows if getattr(win, "floor", 1) == floor]

    fig, ax = plt.subplots(figsize=(10, 10 * (l / max(w, 1.0))))
    fig.patch.set_facecolor("#090B0E")
    ax.set_facecolor("#090B0E")
    ax.set_aspect("equal")

    # 1. Plot boundary (crisp warm architectural vellum dashed line)
    plot_rect = patches.Rectangle((0, 0), w, l, linewidth=2.0, edgecolor="#F4F2ED", facecolor="#0E1218", linestyle="--", label="Plot Boundary", alpha=0.9)
    ax.add_patch(plot_rect)

    # 1b. NBC Setback / Building Line (Sacred Brass / Gold)
    env_min_x, env_min_y, env_max_x, env_max_y = get_buildable_envelope(plot)
    env_rect = patches.Rectangle(
        (env_min_x, env_min_y), env_max_x - env_min_x, env_max_y - env_min_y,
        linewidth=1.4, edgecolor="#E5A93C", facecolor="none", linestyle="-.", label="NBC Building Envelope"
    )
    ax.add_patch(env_rect)

    # 2. Draw Rooms
    for r in floor_rooms:
        c = ROOM_COLORS.get(r.room_type, "#161B22")
        rect = patches.Rectangle((r.x, r.y), r.width, r.length, linewidth=1.8, edgecolor="#F4F2ED", facecolor=c, alpha=0.95, zorder=2)
        ax.add_patch(rect)

        # Dynamic room text scaling & formatting
        cx, cy = r.center
        min_dim = min(r.width, r.length)
        f_size = max(6.5, min(9.0, min_dim * 2.2))

        if min_dim < 1.6:
            label_text = f"{r.name}\n{r.width:.1f}x{r.length:.1f}m\n[{r.zone.value}]"
        else:
            label_text = f"{r.name}\n{r.width:.1f}m x {r.length:.1f}m\n({r.area_sqft:.0f} sq.ft)\n[{r.zone.value}]"

        ax.text(cx, cy, label_text, ha="center", va="center", fontsize=f_size, weight="bold", color="#F4F2ED", zorder=3,
                bbox=dict(boxstyle="round,pad=0.25", facecolor="#090B0E", alpha=0.85, edgecolor="#8E95A2", linewidth=0.7))

    # 3. Draw Doors with swing arcs & door leaves (Terracotta Copper #D96B27)
    for d in floor_doors:
        ax.plot(d.x, d.y, marker="o", markersize=4, color="#D96B27", zorder=4)
        ax.plot([d.x, d.x + d.width * 0.7], [d.y, d.y + d.width * 0.7], color="#D96B27", linewidth=2.0, zorder=4)
        door_arc = patches.Arc((d.x, d.y), d.width * 2, d.width * 2, angle=0, theta1=0, theta2=90, color="#D96B27", linestyle=":", linewidth=1.4, zorder=4)
        ax.add_patch(door_arc)

    # 4. Draw Windows (Translucent cyan/slate)
    for win in floor_windows:
        ax.plot([win.x - 0.45, win.x + 0.45], [win.y, win.y], color="#F4F2ED", linewidth=4.0, solid_capstyle="butt", zorder=4)

    # 5. North Compass Rose (Top Right)
    compass_x = w * 0.90
    compass_y = l * 0.90
    ax.annotate("N", xy=(compass_x, compass_y + (l * 0.05)), xytext=(compass_x, compass_y),
                arrowprops=dict(facecolor="#D96B27", edgecolor="#E5A93C", width=3, headwidth=9),
                ha="center", va="center", fontsize=12, weight="bold", color="#E5A93C", zorder=5)

    # Axis and Dimension annotations
    floor_carpet = sum(r.area_sqm for r in floor_rooms)
    floor_builtup = round(floor_carpet * 1.18, 1)
    floor_name = "Ground Floor (Level 1)" if floor == 1 else ("First Floor (Level 2)" if floor == 2 else f"Floor {floor} (Level {floor})")

    ax.set_xlim(-w * 0.10, w * 1.10)
    ax.set_ylim(-l * 0.10, l * 1.10)
    title_str = (
        f"{floorplan.title} — {floor_name}\n"
        f"Built-up: {floor_builtup:.1f} m² ({floor_builtup*10.7639:.0f} sq.ft) | "
        f"Vastu Harmony: {floorplan.vastu_compliance_score:.1f}/100"
    )
    ax.set_title(title_str, fontsize=10.5, weight="bold", pad=15, color="#F4F2ED")
    ax.set_xlabel(f"Width ({plot.width_m:.1f}m / {plot.plot_width:.1f} {plot.unit.value})", fontsize=9, color="#8E95A2")
    ax.set_ylabel(f"Length/Depth ({plot.length_m:.1f}m / {plot.plot_length:.1f} {plot.unit.value})", fontsize=9, color="#8E95A2")
    ax.tick_params(colors="#8E95A2")
    for spine in ax.spines.values():
        spine.set_color("#8E95A2")
        spine.set_alpha(0.3)
    ax.grid(True, linestyle=":", alpha=0.15, color="#8E95A2")
    leg = ax.legend(loc="lower right", fontsize=8, facecolor="#090B0E", edgecolor="#8E95A2")
    for text in leg.get_texts():
        text.set_color("#F4F2ED")

    plt.tight_layout()

    if not output_path:
        output_path = os.path.join(os.getcwd(), f"{floorplan.id}_floor{floor}_plan.png")
    plt.savefig(output_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return output_path


def export_floorplan_dxf(floorplan: FloorPlan, output_path: Optional[str] = None) -> str:
    """
    Exports floorplan to DXF CAD format including ALL floors laid out side by side on the CAD sheet.
    Layers: PLOT_BOUNDARY, WALLS, DOORS, WINDOWS, TEXT_ANNOTATION
    """
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()

    # Define CAD Layers with distinct standard colors
    doc.layers.add(name="PLOT_BOUNDARY", color=7)     # White/Black
    doc.layers.add(name="WALLS", color=1)             # Red
    doc.layers.add(name="DOORS", color=2)             # Yellow
    doc.layers.add(name="WINDOWS", color=4)           # Cyan
    doc.layers.add(name="TEXT_ANNOTATION", color=3)   # Green

    plot = floorplan.plot
    w = plot.width_m
    l = plot.length_m

    num_floors = getattr(floorplan, "num_floors", 1)

    for f in range(1, num_floors + 1):
        offset_x = (f - 1) * (w * 1.35)
        floor_label = "GROUND FLOOR" if f == 1 else ("FIRST FLOOR" if f == 2 else f"FLOOR {f}")

        # Floor Sheet Title
        msp.add_mtext(f"LEVEL {f}: {floor_label}", dxfattribs={"layer": "TEXT_ANNOTATION", "char_height": 0.45}).set_location((offset_x + w / 2, l + 1.2))

        # Plot Boundary Polyline for this floor
        msp.add_lwpolyline(
            [(offset_x, 0), (offset_x + w, 0), (offset_x + w, l), (offset_x, l), (offset_x, 0)],
            dxfattribs={"layer": "PLOT_BOUNDARY"}
        )

        f_rooms = floorplan.get_rooms_for_floor(f) if hasattr(floorplan, "get_rooms_for_floor") else [r for r in floorplan.rooms if getattr(r, "floor", 1) == f]
        if not f_rooms and f == 1:
            f_rooms = floorplan.rooms

        # Room Polylines & Labels
        for r in f_rooms:
            coords = [
                (r.x + offset_x, r.y),
                (r.x + r.width + offset_x, r.y),
                (r.x + r.width + offset_x, r.y + r.length),
                (r.x + offset_x, r.y + r.length),
                (r.x + offset_x, r.y)
            ]
            msp.add_lwpolyline(coords, dxfattribs={"layer": "WALLS"})

            cx, cy = r.center
            label = f"{r.name}\\P{r.width:.1f}x{r.length:.1f}m\\P{r.zone.value}"
            msp.add_mtext(label, dxfattribs={"layer": "TEXT_ANNOTATION", "char_height": 0.25}).set_location((cx + offset_x, cy))

        # Door positions
        f_doors = floorplan.get_doors_for_floor(f) if hasattr(floorplan, "get_doors_for_floor") else [d for d in floorplan.doors if getattr(d, "floor", 1) == f]
        for d in f_doors:
            msp.add_circle((d.x + offset_x, d.y), radius=d.width, dxfattribs={"layer": "DOORS"})

        # Window positions
        f_windows = floorplan.get_windows_for_floor(f) if hasattr(floorplan, "get_windows_for_floor") else [win for win in floorplan.windows if getattr(win, "floor", 1) == f]
        for win in f_windows:
            msp.add_line((win.x - 0.4 + offset_x, win.y), (win.x + 0.4 + offset_x, win.y), dxfattribs={"layer": "WINDOWS"})

    if not output_path:
        output_path = os.path.join(os.getcwd(), f"{floorplan.id}_cad.dxf")

    doc.saveas(output_path)
    return output_path


def export_architectural_pdf(floorplan: FloorPlan, output_path: Optional[str] = None, interior_plan: Optional[Any] = None) -> str:
    """
    Generates client-ready architectural compliance & cost estimation PDF dossier
    incorporating drawings, audits for ALL floors, and interior design specifications.
    """
    if not output_path:
        output_path = os.path.join(os.getcwd(), f"{floorplan.id}_dossier.pdf")

    num_floors = getattr(floorplan, "num_floors", 1)
    temp_imgs = []

    # Render PNG for each floor to embed in PDF
    for f in range(1, num_floors + 1):
        f_img_path = os.path.join(os.getcwd(), f"temp_{floorplan.id}_floor_{f}.png")
        render_floorplan_2d(floorplan, floor=f, output_path=f_img_path)
        temp_imgs.append(f_img_path)

    doc = SimpleDocTemplate(output_path, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle("TitleStyle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=colors.HexColor("#1A5276"))
    h2_style = ParagraphStyle("H2Style", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=colors.HexColor("#2C3E50"), spaceBefore=10, spaceAfter=6)
    body_style = ParagraphStyle("BodyStyle", parent=styles["Normal"], fontName="Helvetica", fontSize=9, leading=12)

    story = []

    # Title & Header
    story.append(Paragraph("VASTU ARCHITECT AI", title_style))
    story.append(Paragraph(f"<b>Comprehensive Project Dossier</b> — {floorplan.title}", h2_style))
    floor_str = f"{num_floors} Storey" if num_floors > 1 else "Single Storey"
    story.append(Paragraph(
        f"Plot Size: {floorplan.plot.plot_width:.1f} x {floorplan.plot.plot_length:.1f} {floorplan.plot.unit.value} | "
        f"Facing: {floorplan.plot.facing.value} | Floors: {floor_str} | "
        f"Total Built-up: {floorplan.total_builtup_area:.1f} m² ({floorplan.total_builtup_area*10.7639:.0f} sq.ft)",
        body_style
    ))
    story.append(Spacer(1, 10))

    # Embedded 2D Plans for Each Floor
    for f, img_path in enumerate(temp_imgs, start=1):
        f_name = "Ground Floor" if f == 1 else ("First Floor" if f == 2 else f"Floor {f}")
        story.append(Paragraph(f"<b>Architectural Layout — {f_name} (Level {f})</b>", h2_style))
        if os.path.exists(img_path):
            story.append(Image(img_path, width=420, height=270))
            story.append(Spacer(1, 8))

    # Section 1: Vastu Audit Table (all floors)
    story.append(Paragraph(f"<b>1. Vastu Shastra Compliance (Overall Score: {floorplan.vastu_compliance_score:.1f}/100)</b>", h2_style))
    vastu_table_data = [["Level", "Room", "Zone", "Status", "Score", "Vastu Evaluation / Remedy"]]
    for item in floorplan.vastu_audit:
        rem = item.remedy if item.remedy else "Optimal natural alignment."
        rem_short = rem[:60] + "..." if len(rem) > 60 else rem
        level_label = f"L{getattr(item, 'floor', 1)}"
        vastu_table_data.append([level_label, item.room_name, item.assigned_zone.value, item.status, f"{item.score:.0f}", rem_short])

    v_table = Table(vastu_table_data, colWidths=[35, 100, 75, 55, 40, 215])
    v_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2980B9")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#BDC3C7")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8F9F9")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(v_table)
    story.append(Spacer(1, 12))

    # Section 2: NBC Compliance Table
    story.append(Paragraph("<b>2. Indian National Building Code (NBC 2016) Bylaws Audit</b>", h2_style))
    nbc_data = [["Bylaw Rule", "Required Standard", "Actual Plan", "Compliance"]]
    for item in floorplan.nbc_audit:
        status_txt = "COMPLIANT" if item.compliant else "NON-COMPLIANT"
        nbc_data.append([item.rule_name, item.required_value, item.actual_value, status_txt])

    n_table = Table(nbc_data, colWidths=[150, 150, 140, 80])
    n_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#27AE60")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#BDC3C7")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8F9F9")]),
    ]))
    story.append(n_table)
    story.append(Spacer(1, 12))

    # Section 3: Cost & Material BOQ (Across all floors)
    if floorplan.cost_breakdown:
        cb = floorplan.cost_breakdown
        story.append(Paragraph(f"<b>3. Construction Cost & Material BOQ ({cb.formatted_total_inr}) — {num_floors} Storey</b>", h2_style))
        cost_data = [
            ["Civil Structure Cost", f"₹ {cb.civil_cost_inr:,.0f}", "Cement Bags (50kg)", f"{cb.cement_bags:,} bags"],
            ["Finishing & Architectural", f"₹ {cb.finishing_cost_inr:,.0f}", "TMT Reinforcement Steel", f"{cb.steel_kg:,.0f} kg ({cb.steel_kg/1000:.1f} MT)"],
            ["MEP (Electrical & Plumbing)", f"₹ {cb.mep_cost_inr:,.0f}", "River / M-Sand", f"{cb.sand_cft:,.0f} cu.ft"],
            ["Labor Component", f"₹ {cb.labor_cost_inr:,.0f}", "Clay / Concrete Bricks", f"{cb.bricks_count:,} units"]
        ]
        c_table = Table(cost_data, colWidths=[140, 120, 140, 120])
        c_table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#BDC3C7")),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EAEDED")),
            ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#EAEDED")),
        ]))
        story.append(c_table)
        story.append(Spacer(1, 12))

    # Section 4: Curated Interior Design & Furnishing Schedule
    try:
        from interior_designer import generate_interior_plan
        if interior_plan is None:
            style_name = getattr(floorplan.plot, "interior_style", "Neo-Vedic Teak & Brass")
            interior_plan = generate_interior_plan(floorplan, style_name=style_name)

        if interior_plan:
            story.append(Paragraph(f"<b>4. Interior Design & Furnishing Schedule — {interior_plan.style_name}</b>", h2_style))
            story.append(Paragraph(
                f"<i>Theme: {interior_plan.tagline}</i> | "
                f"<b>Total Interior Budget: {interior_plan.formatted_total_inr}</b> (Est. @ ₹{interior_plan.rate_per_sqft_inr:,.0f}/sq.ft base)",
                body_style
            ))
            story.append(Spacer(1, 6))

            interior_table_data = [["Room", "Zone & Element", "Flooring & Wall Finish", "Key Furniture Spec", "Est. ₹"]]
            for r in interior_plan.rooms:
                furn_summary = ", ".join(f["item"] for f in r.furniture_checklist[:2])
                finish_summary = f"{r.flooring_material[:28]}... / {r.wall_finish[:25]}..."
                interior_table_data.append([
                    r.room_name,
                    f"{r.vastu_zone}\n({r.element})",
                    finish_summary,
                    furn_summary,
                    f"₹ {r.estimated_interior_cost_inr:,.0f}"
                ])

            i_table = Table(interior_table_data, colWidths=[90, 75, 175, 120, 60])
            i_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D96B27")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#BDC3C7")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FAF7F2")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]))
            story.append(i_table)
    except Exception as e:
        pass

    doc.build(story)

    # Cleanup temp images
    for img_path in temp_imgs:
        if os.path.exists(img_path):
            try:
                os.remove(img_path)
            except Exception:
                pass

    return output_path
