# Unified Structural BOQ/BBS Calculator Suite

---

## 1. Project Purpose

This repository provides a **single Streamlit application** that consolidates all structural Bill‑of‑Quantities (BOQ) and Bar‑Bending‑Schedule (BBS) calculations.  It replaces multiple standalone calculators with one unified workspace, enabling consistent data handling, shared UI theming, and a single project export.

---

## 2. Current Modules

| Module | Description |
|--------|-------------|
| **Pile** | Calculates rebar quantities, stiffeners, rings, and concrete volume for driven piles. |
| **Pile Cap** | Generates reinforcement layout (bottom/top bars, binders, chairs), polygon geometry, and concrete volume for pile caps. |

---

## 3. Future Modules (planned)

- Slab
- Beam
- Column
- Tie Beam
- Plinth Beam
- Lift
- Staircase

These will follow the same architectural pattern as the existing modules.

---

## 4. Folder Architecture & Purpose

```
Project_calculator/
├── app.py                       # Entry‑point, Streamlit config, global UI
├── config.py                    # Global constants, paths, defaults
├── common/                      # Shared utilities
│   ├── __init__.py
│   ├── formatting.py            # Sanitizers, rounding helpers
│   └── tmt.py                  # TMT weight lookup (single source of truth)
├── core/                        # Core services used by all modules
│   ├── __init__.py
│   ├── export_excel.py          # Unified Excel export for all modules
│   ├── project_manager.py       # JSON load/save, project‑level logic
│   ├── router.py                # Sidebar navigation between modules
│   └── session_manager.py       # Streamlit session‑state initialization
├── geometry/                    # Geometry helpers used by Pile Cap
│   ├── __init__.py
│   ├── polygon.py               # Area, perimeter, inner offset (Shapely)
│   ├── line_intersections.py    # X/Y line clipping utilities
│   └── plotting.py              # Matplotlib visualisation of polygons & rebars
├── formulas/                    # Global formulas (currently only helpers)
│   └── __init__.py
├── modules/                     # Individual calculation modules
│   ├── __init__.py
│   ├── pile/                    # Pile module
│   │   ├── __init__.py
│   │   ├── calculator.py        # Orchestration of pile calculations
│   │   ├── forms.py? (future)    # UI form definitions (currently ui.py)
│   │   ├── ui.py                # Streamlit UI for piles
│   │   ├── models.py            # Default data schema for a pile
│   │   └── formulas.py          # Pile‑specific formulas
│   └── pilecap/                 # Pile‑Cap module (similar layout)
│       ├── __init__.py
│       ├── calculator.py
│       ├── ui.py
│       ├── models.py            # Default schema for a pile‑cap
│       ├── formulas.py
│       ├── inputs.py            # Streamlit input rendering
│       ├── tables.py            # Pandas table helpers
│       └── analysis.py          # Detailed per‑cap analysis UI
├── legacy/                      # Original monolithic scripts (reference only)
│   ├── pile_calc_v2_legacy.py
│   └── pile_cap_bbs_calculator_legacy.py
└── README.md                    # **This file** – project overview & guidelines
```

---

## 5. Rule: Single Project JSON

All data for **every** module is stored in one JSON file (`projects/*.json`). The file contains a top‑level `items` dictionary:

```json
{
  "project_name": "…",
  "items": {
    "pile": [ ... ],
    "pilecap": [ ... ]
    // future modules will be added here
  }
}
```

This ensures a unified save/load experience and a single Excel export.

---

## 6. Rule: Formulas Stay Inside `formulas.py`

Each module must keep its calculation logic in its own `formulas.py`.  UI code must never be mixed with pure functions.

---

## 7. Rule: UI Stays Inside `ui.py`

All Streamlit widgets (inputs, layout, visualisation) belong in the module’s `ui.py` (or `inputs.py` for complex forms).

---

## 8. Rule: Orchestration Inside `calculator.py`

The `calculator.py` file receives the raw input dictionary from the UI, calls the module’s formulas, and builds the final record (including BBS rows, summaries, etc.).

---

## 9. Rule: Shared Logic in `common/`

Utilities that are reused across modules – e.g., TMT weight lookup, filename sanitisation, rounding helpers – live in `common/`.  This prevents duplication.

---

## 10. Rule: One Streamlit App

The entire suite runs from **one** `app.py`.  Do **not** create a separate `streamlit run` command per module.

---

## 11. Rule: No Duplicate TMT Dictionaries

All TMT weight data is defined **once** in `common/tmt.py`.  Every module imports `get_tmt_weight` from there.

---

## 12. Standard Process for Adding a New Module

1. **Create folder** `modules/<module_name>/`
2. Add the following files inside the folder:
   - `ui.py` – Streamlit UI for the module
   - `formulas.py` – Pure calculation functions
   - `calculator.py` – Orchestrates UI data → formulas → final record
   - `models.py` – Default schema / helper to generate a blank record
3. **Register the module** in `core/router.py` (add a new entry to the sidebar radio list).
4. **Persist data** under the unified JSON:
   ```python
   st.session_state["<module_name>s"]  # e.g., st.session_state.piles
   # when saving:
   project_data["items"]["<module_name>"] = st.session_state.<module_name>s
   ```
5. **Extend the project summary** in `core/export_excel.py` to include a new sheet for the module.
6. **Add Excel export handling** if the module produces tabular data (use existing pandas helper pattern).
7. **Run tests** – verify that existing Pile and Pile‑Cap functionality remains unchanged.

---

## 13. Coding Rules for Future AI / “Vibe‑Coding” Models

- Follow the existing architecture exactly – keep the same folder/file naming convention.
- Never modify unrelated modules (e.g., editing `ui.py` of Pile when fixing a Pile‑Cap bug).
- Keep **formulas** pure and inside `formulas.py`; **UI** must stay inside `ui.py` (or `inputs.py`).
- Preserve the **single project JSON** load/save workflow; do not introduce module‑specific project files.
- Do not duplicate the TMT weight dictionary; always import from `common/tmt.py`.
- Before and after any change, run the existing suite (`streamlit run app.py`) and verify that both Pile and Pile‑Cap calculations produce the same results as before.
- Write clear docstrings and comment only where necessary – the codebase is already well‑documented.

---

*End of README*
