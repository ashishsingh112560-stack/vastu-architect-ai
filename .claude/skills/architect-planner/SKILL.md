---
name: architect-planner
description: Residential architectural planning skill for Vastu-compliant spatial zoning, adjacency matrices, circulation efficiency (<15% dead corridor), Indian NBC 2016 clearances, multi-floor structural grid alignment, and natural cross-ventilation. Use when generating, auditing, or optimizing residential floor plans.
license: MIT
---

# Residential Architect Planner

Operational rules and engineering standards for synthesizing buildable, code-compliant, and Vastu-harmonized residential floor plans.

## When to Activate

- Generating new single-floor or multi-storey residential floor plans
- Auditing or optimizing room placement against Vastu Purusha Mandala principles
- Validating setbacks, room dimensions, and FSI/ground coverage against Indian NBC 2016 bylaws
- Reviewing circulation paths, door/window placements, and structural column grids across floors
- Integrating luxury residential amenities (car parking, swimming pool, home theater, pooja sanctuary)

## Core Architectural Rules

### 1. Spatial Adjacency & Zoning Matrix
Organize the floor plan into three distinct privacy gradients with zero cross-traffic intrusion:
- **Public Zone (Entry / Front):** Foyer/Verandah, Living Room, Guest Powder Room, Car Parking/Porch. Direct access from main approach road.
- **Semi-Private Zone (Social Core):** Dining Area, Kitchen & Utility, Puja Room, Family Lounge, Staircase Core. Acts as the buffer between public and private wings.
- **Private Zone (Sanctuary):** Master Suite, Bedrooms, Attached Bathrooms, Walk-in Wardrobes, Study/Home Theater. Shielded from direct sightlines of the main entrance.

| Room / Space | Must Be Adjacent To | Must Avoid Direct Opening Into |
|---|---|---|
| Main Entrance | Foyer / Living Room | Kitchen, Master Bedroom, WC/Bath |
| Living Room | Dining Area, Verandah/Balcony | Bathrooms/WC, Utility |
| Kitchen | Dining Area, Utility/Wash | Bedrooms, Bathrooms/WC, Puja (facing directly) |
| Master Bedroom | Attached Bath, Dressing/Wardrobe | Main Entrance, Kitchen |
| Staircase Core | Central Lobby / Foyer | Inside Kitchen or Bathrooms |

### 2. Circulation Efficiency (< 15% Dead Corridor Rule)
- **Target Circulation Ratio:** Total dedicated hallway/corridor area MUST remain **< 15%** of total carpet area.
- **Open-Plan Integration:** Merge Living and Dining circulation zones wherever possible rather than boxing rooms behind long double-loaded corridors.
- **Minimum Passage Widths:** Primary internal passages >= `1.05 m` (`3.5 ft`); secondary bedroom vestibules >= `0.90 m` (`3.0 ft`).
- **Brahmasthan Preservation:** Keep the central 9th grid square (*Brahmasthan*) open, light, and free of heavy structural walls, toilets, or staircases.

### 3. Indian NBC 2016 Statutory Clearances
Enforce National Building Code of India (2016) minimum habitable standards:
- **Setbacks & Ground Coverage:** Front setback >= `1.5 m`–`3.0 m` (scaled by plot depth/road width), rear/side setbacks >= `1.0 m`–`1.5 m`; Ground Coverage <= `65%` for residential plots.
- **Habitable Room Minimums:**
  - Living / Drawing Room: min area `9.5 m²`, min width `2.4 m`
  - Master / Primary Bedroom: min area `9.5 m²`, min width `2.4 m` (target `3.0 m × 3.6 m`+)
  - Secondary Bedroom: min area `7.5 m²`, min width `2.1 m`
  - Kitchen: min area `5.0 m²` (with dining: `7.5 m²`), min width `1.8 m`
  - Bathroom + WC combined: min area `2.8 m²`, min width `1.2 m`
  - Separate WC: min area `1.1 m²`, min width `0.9 m`
- **Ceiling Heights:** Clear floor-to-ceiling height >= `2.75 m` (`9.0 ft`) for habitable rooms; >= `2.20 m` for bathrooms/passages.
- **Staircase Geometry:** Min clear width `0.90 m`–`1.05 m`, max riser `190 mm`, min tread `250 mm`.

### 4. Multi-Floor Structural Grid Alignment
- **Column & Load-Bearing Continuity:** Exterior perimeter walls and primary internal structural grid lines MUST align vertically across Floor 1, Floor 2, and Floor 3.
- **Vertical Shaft Stacking:**
  - Stack Staircase Core at identical `(x, y)` coordinates across all storeys.
  - Stack wet cores (Bathrooms/Kitchen plumbing risers) vertically or within shared wet-wall zones to minimize horizontal drainage runs.
- **Overhangs & Cantilevers:** Balconies and upper-floor terraces limited to `1.2 m`–`1.5 m` cantilever beyond ground-floor structural beams unless supported by columns.

### 5. Natural Cross-Ventilation & Daylighting
- **Dual-Aspect Openings:** Corner rooms (Master Suite, Kitchen, Living) MUST have windows on two perpendicular exterior walls when possible to induce cross-breezes.
- **Window-to-Floor Ratio (WFR):** Glazed opening area >= `10%` of room floor area (`15%` in hot-humid zones).
- **Solar Orientation:**
  - Maximize glazing on **North** and **East** facades for glare-free morning daylight.
  - Minimize or shade **South** and **West** glazing using deep overhangs (`0.6 m`+), pergolas, or louvres.

### 6. Vastu Purusha Mandala Zoning (8-Zone Matrix)
Map room functions to their elemental quadrants relative to true North:
- **North-East (*Ishanya* — Water/Spirit):** Puja Room, Swimming Pool & Deck, Entrance Portal, Borewell/Underground Sump. Keep light and open.
- **East (*Purva* — Sun/Light):** Main Entrance, Living Room, Study, Verandah.
- **South-East (*Agneya* — Fire):** Kitchen (cook facing East), Electrical DB, Utility.
- **South (*Dakshina* — Earth/Yama):** Heavy Staircase, Guest/Secondary Bedroom.
- **South-West (*Nairutya* — Earth/Stability):** Master Bedroom (bed head South/West), Heavy Wardrobes, Overhead Water Tank.
- **West (*Paschima* — Varuna):** Dining Area, Home Movie Theater (acoustic enclosure), Children's Bedroom.
- **North-West (*Vayavya* — Air/Movement):** Bathrooms/WC, Car Parking/Porch, Guest Bedroom, Septic Tank.
- **North (*Uttara* — Kubera/Wealth):** Living Room, Verandah, Open Terrace, Treasury/Safe.

## Verification Checklist
Before finalizing any floor plan output:
1. **Zero Geometric Overlap:** Verify with Shapely/bounding-box checks that all rooms sit strictly inside the buildable setback envelope with zero overlap.
2. **Circulation Audit:** Confirm dead corridor area is `< 15%` of total carpet area.
3. **Vastu Score Check:** Confirm overall weighted Vastu compliance >= `85/100`, with zero prohibited placements (e.g., WC or Kitchen in North-East).
4. **Structural Stack Check:** On 2+ storey plans, verify staircase `(x, y, width, length)` is identical across all floors.
