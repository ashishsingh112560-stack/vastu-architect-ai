# Vastu Architect AI — Permanent Engineering & Architectural Invariants

All future agents and subagents operating in `C:\Users\ashis\Downloads\vastu_house_ai` MUST strictly obey these non-negotiable invariants.

## A. Residential Architecture & Multi-Floor Circulation Invariants (HARD FAIL IF VIOLATED)

1. **100% BFS Walkability (Zero Trapped or Pass-Through Rooms):**
   - **Ground Floor (1F):** Every room and the `Staircase Core` MUST be reachable from an explicit road-facing **Main Exterior Entrance Door (`>= 3.5 ft`)** via valid `Door` or `Open Archway` (`>= 6.0 ft`) openings without crossing solid walls or walking through any `Bedroom` or `Bathroom`.
   - **Upper Floors (2F/3F):** The `Staircase Core` landing MUST open directly into a central **Family Lounge + Walking Corridor Spine (`>= 3.5 ft` wide)**—never into a solid wall or bathroom. Every upper-floor room (`Master Suite`, `Children's Bedrooms`, `Common Bath`, `Balcony`, `Home Theater`, `Study`) MUST connect directly off that spine without bedroom pass-through (only an attached Master Bath or private balcony may enter through Master Suite).
   - **No Boxed Dining Trap:** `Foyer`, `Living Room`, `Dining Area`, and `Walking Corridor` MUST connect via open archways (`>= 6.0 ft`), never sealed behind solid partition walls that force residents to squeeze around dining chairs.

2. **Human-Livable Dimensions & Room Hierarchy:**
   - **Zero Sliver Rooms:** Master Bedroom `>= 11.0 ft` wide (`>= 10.0 ft` on `<= 22 ft` plots) and strictly the **largest bedroom** (`>= 140 sq.ft` on `30x50`+ plots); Children's/Guest Bedroom `>= 9.5 ft` wide & `>= 100 sq.ft`; Living Room `>= 12.0 ft` wide (`>= 11.0 ft` compact) & `>= 160 sq.ft`; Kitchen `>= 8.0 ft` (`>= 7.0 ft` compact) & `>= 70 sq.ft`; Bathrooms `>= 5.0' x 7.0'` (`>= 4.5' x 6.5'` compact); habitable aspect ratios `<= 1.75` (excluding corridors/stairs/balconies/parking/pool).
   - **Capped Staircase Core:** Strictly `75–115 sq.ft` (`7.5'–8.5' x 11'–12'`), vertically aligned at identical `(x, y)` coordinates across all floors—NEVER oversized (`> 120 sq.ft`).
   - **Real Car Parking:** Strictly `>= 9.0' x 15.0'` (`>= 135 sq.ft`). If less space exists, convert/relabel to `Entry Verandah / Bike Porch`—NEVER label `< 135 sq.ft` as Car Parking.
   - **Hard Land + Budget Eligibility:** Never allow ineligible amenities (`Car Parking`, `Swimming Pool`, `Home Cinema`, `Pooja Room`) to remain checked or clickable (`disabled=True` enforced by `evaluate_amenity_eligibility`), even when requested via free-text input—always block impossible wishes with a clear explanation.

3. **3D Geometry & Rendering Invariants:**
   - Every `Door` and `Open Archway` MUST physically split/cut wall geometry in `viewer_3d.py` AND `web_app/src/components/studio/Building3DCanvas.tsx` so openings are visibly walkable (never sealed solid walls).
   - Ground plane must sit transparently over Warm Vellum (`alpha: true` + `THREE.ShadowMaterial`), never painting an opaque blank screen over HTML content.
   - Floating Room Inspector cards MUST use bounded CSS (`max-width: 280px; max-height: 240px; overflow-y: auto; word-break: break-word; box-sizing: border-box;`) so text NEVER overflows onto the 3D canvas.

## B. Streamlit, Cloud & UI Anti-Regression Invariants

1. **Zero Indented-HTML Black Code Boxes:** EVERY `st.markdown(..., unsafe_allow_html=True)` call in `app.py` and `ui_theme.py` MUST pass through a shared `clean_html()` helper that strips leading indentation from every line (`"\n".join(l.strip() for l in html.splitlines() if l.strip())`) so Markdown NEVER renders HTML as a dark `<pre><code>` block.
2. **Zero Sandboxed Iframe Navigation Hacks:** NEVER use `window.top.location`, `window.parent.scrollY`, or `window.frameElement` inside `st.components.v1.html`. Use **Streamlit Components v2** (`st.components.v2.component` + `setTriggerValue`) for interactive full-page components, and load external JS libraries dynamically inside the component JS (never raw `<script src=...>` tags inside `html=`).
3. **Zero Raw Enums & Icon Collisions:** Never display raw Python enum strings (e.g., `roomtype.*`) in UI text. Always exclude `[data-testid="stIconMaterial"]` and `.material-symbols-rounded` from custom `font-family` rules. Style `[data-testid="stAlert"]` with high-contrast Vellum/Dusk tokens.
4. **Always-Visible Custom House Wishes Input:** Keep the natural-language **"What do you want in your house?"** input box directly above the **"Generate My House"** button in BOTH Beginner Mode and Pro CAD Mode (and in the Next.js `/studio` workspace).
5. **Runtime AI & Secret Hygiene:** Default Gemini API model to `"gemini-4-hydrogen"` with `"gemini-3.5-flash-lite"` fallback (never deprecated `gemini-2.5-flash`) with an 8s HTTP timeout. `.env` and `.streamlit/secrets.toml` MUST stay in `.gitignore` and NEVER be committed.

## C. Anti-Hallucination & Deployment Verification Protocol

1. Never claim a file was edited, a test passed, or `git push` succeeded without running the actual tool call and verifying exit code `0`.
2. Before ANY `git push origin main`, run `.\venv\Scripts\python.exe verify_before_push.py` (unit tests, invariant tests, Next.js `npm run build`, secret check, and Playwright browser checks).
3. After pushing UI/landing changes to Streamlit Cloud, verify the ACTUAL live URL (`https://vastu-architect-ai-hjrubopwuabi5nvkclhthq.streamlit.app/`) in Playwright—never rely solely on `localhost`.
