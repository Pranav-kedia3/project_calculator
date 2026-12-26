import json
import streamlit as st
from pathlib import Path
from datetime import date
from config import PROJECTS_DIR, DEFAULT_WASTAGE_PERCENT
from common.formatting import safe_filename
from common.delete_confirm import confirm_delete_dialog

def get_empty_project_data():
    return {
        "schema_version": "1.0",
        "project_name": "",
        "client": "",
        "prepared_by": "",
        "date": date.today().isoformat(),
        "project_settings": {
            "wastage_percent": DEFAULT_WASTAGE_PERCENT,
        },
        "items": {
            "pile": [],
            "pilecap": [],
            "slab": [],
            "column": [],
            "lift_wall": [],
            "beam": [],
        }
    }

def list_projects() -> list[Path]:
    """Return a list of project JSON file paths."""
    return sorted(PROJECTS_DIR.glob("*.json"))

def load_project(project_path: Path) -> dict:
    """Load project data from JSON file."""
    with open(project_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # Migrate old schema if needed
    if "items" not in data:
        pilecaps = data.get("pilecaps", [])
        data["items"] = {
            "pile": [],
            "pilecap": pilecaps
        }
    if "pile" not in data["items"]:
        data["items"]["pile"] = []
    if "pilecap" not in data["items"]:
        data["items"]["pilecap"] = []
    if "slab" not in data["items"]:
        data["items"]["slab"] = []
    if "column" not in data["items"]:
        data["items"]["column"] = []
    if "lift_wall" not in data["items"]:
        data["items"]["lift_wall"] = []
    if "beam" not in data["items"]:
        data["items"]["beam"] = []

    return data

def save_project(project_data: dict, project_path: Path):
    """Save project data to JSON file."""
    with open(project_path, "w", encoding="utf-8") as f:
        json.dump(project_data, f, indent=4)

def delete_project(project_path: Path):
    """Delete a project file."""
    if project_path.exists():
        project_path.unlink()

EXPORTABLE_MODULES = {
    "pile": {"label": "Pile", "session_key": "piles"},
    "pilecap": {"label": "Pile Cap", "session_key": "pilecaps"},
    "slab": {"label": "Slab", "session_key": "slabs"},
    "beam": {"label": "Beam", "session_key": "beams_list"},
    "column": {"label": "Column", "session_key": "columns_list"},
    "lift_wall": {"label": "Lift", "session_key": "lift_walls_list"},
}

def project_has_exportable_data(project_data: dict) -> bool:
    """
    Returns True if any module has saved items with BBS, steel, RMC, or summary data.
    """
    items = project_data.get("items", {})
    if isinstance(items, dict):
        for module_name, module_items in items.items():
            if isinstance(module_items, list) and len(module_items) > 0:
                return True

    modules = project_data.get("modules", {})
    if isinstance(modules, dict):
        for module_name, module_data in modules.items():
            module_items = module_data.get("items", [])
            if isinstance(module_items, list) and len(module_items) > 0:
                return True

    return False

def build_project_data_from_session() -> dict:
    """Build project dict from session state."""
    data = get_empty_project_data()
    info = st.session_state.get("project_info", {})
    
    data["project_name"] = info.get("project_name", "")
    data["client"] = info.get("client", "")
    data["prepared_by"] = info.get("prepared_by", "")
    
    d = info.get("date", date.today())
    if isinstance(d, date):
        data["date"] = d.isoformat()
    else:
        data["date"] = str(d)
        
    data["project_settings"]["wastage_percent"] = info.get("wastage_pct", DEFAULT_WASTAGE_PERCENT)
    
    for module_name, mod_info in EXPORTABLE_MODULES.items():
        session_key = mod_info["session_key"]
        data["items"][module_name] = st.session_state.get(session_key, [])

    return data

def auto_save_if_active():
    """Auto-save the active project if path exists in session."""
    if st.session_state.get("current_project_path"):
        try:
            proj_data = build_project_data_from_session()
            save_project(proj_data, st.session_state.current_project_path)
        except Exception as e:
            st.warning(f"⚠️ Auto-save failed: {e}")
    else:
        st.warning("⚠️ Project is not saved yet. Use **💾 Save** in the sidebar to persist your data.")

def render_project_sidebar():
    """Renders the project manager in the sidebar."""
    st.sidebar.subheader("📁 Projects")

    project_files = list_projects()
    project_names_on_disk = [f.stem for f in project_files]

    st.sidebar.markdown(
        "<div style='color:#8899bb;font-size:0.78rem;margin-bottom:4px;'>Current Project</div>",
        unsafe_allow_html=True,
    )
    new_proj_name_input = st.sidebar.text_input(
        "Project Name",
        value=st.session_state.get("current_project_name", ""),
        key="sidebar_proj_name",
        label_visibility="collapsed",
        placeholder="e.g. Site_A_Project",
    )
    if new_proj_name_input != st.session_state.get("current_project_name", ""):
        st.session_state.current_project_name = new_proj_name_input

    st.sidebar.markdown(
        "<div style='color:#8899bb;font-size:0.78rem;margin-top:10px;margin-bottom:4px;'>Saved Projects</div>",
        unsafe_allow_html=True,
    )
    if project_names_on_disk:
        selected_proj_file = st.sidebar.selectbox(
            "Saved Projects",
            project_names_on_disk,
            key="sidebar_proj_select",
            label_visibility="collapsed",
        )
    else:
        st.sidebar.markdown("<div style='color:#556677;font-size:0.8rem;font-style:italic;'>No saved projects yet.</div>", unsafe_allow_html=True)
        selected_proj_file = None

    btn_col1, btn_col2 = st.sidebar.columns(2)
    with btn_col1:
        open_btn = st.button("📂 Open", key="sb_open", use_container_width=True, disabled=(selected_proj_file is None))
        save_btn = st.button("💾 Save", key="sb_save", use_container_width=True)
    with btn_col2:
        save_as_btn = st.button("📋 Save As", key="sb_save_as", use_container_width=True)
        new_btn = st.button("🆕 New", key="sb_new", use_container_width=True)

    delete_btn = st.sidebar.button("🗑️ Delete Project", key="sb_delete", use_container_width=True, disabled=(selected_proj_file is None))

    st.sidebar.markdown("---")

    if open_btn and selected_proj_file:
        open_path = PROJECTS_DIR / f"{selected_proj_file}.json"
        try:
            proj_data = load_project(open_path)
            st.session_state.project_info.update({
                "project_name": proj_data.get("project_name", ""),
                "client": proj_data.get("client", ""),
                "prepared_by": proj_data.get("prepared_by", ""),
                "date": date.today(),
                "wastage_pct": proj_data.get("project_settings", {}).get("wastage_percent", DEFAULT_WASTAGE_PERCENT),
            })

            # Recalculate everything on load to ensure compatibility
            from modules.pilecap.pilecap_calculations import recalculate_pilecap_from_inputs
            st.session_state.pilecaps = [recalculate_pilecap_from_inputs(pc) for pc in proj_data.get("items", {}).get("pilecap", [])]

            from modules.pile.calculator import calculate_pile_item
            st.session_state.piles = [calculate_pile_item(p) for p in proj_data.get("items", {}).get("pile", [])]

            from modules.slab.calculator import calculate_slab_item
            st.session_state.slabs = [calculate_slab_item(s) for s in proj_data.get("items", {}).get("slab", [])]

            from modules.column.calculator import calculate_column_item, calculate_lift_item
            st.session_state.columns_list = [calculate_column_item(c) for c in proj_data.get("items", {}).get("column", [])]
            st.session_state.lift_walls_list = [calculate_lift_item(lw) for lw in proj_data.get("items", {}).get("lift_wall", [])]

            from modules.beam.calculator import calculate_beam_item
            st.session_state.beams_list = [calculate_beam_item(b) for b in proj_data.get("items", {}).get("beam", [])]

            st.session_state.current_project_name = proj_data.get("project_name", selected_proj_file)
            st.session_state.current_project_path = open_path

            # Reset editing states
            st.session_state.editing_pilecap_index = None
            st.session_state.editing_pile_index = None
            st.session_state.editing_slab_index = None
            st.session_state.editing_column_index = None
            st.session_state.editing_lift_index = None
            st.session_state.editing_regular_beam_index = None
            st.session_state.editing_plinth_beam_index = None
            st.session_state.editing_tie_beam_index = None

            st.sidebar.success(f"✅ Opened: {selected_proj_file}")
            st.rerun()
        except Exception as e:
            st.sidebar.error(f"❌ Could not open project: {e}")

    if save_btn:
        _proj_name = st.session_state.get("current_project_name", "").strip()
        if not _proj_name:
            st.sidebar.warning("⚠️ Enter a project name first.")
        else:
            _safe = safe_filename(_proj_name)
            _save_path = PROJECTS_DIR / f"{_safe}.json"
            try:
                proj_data = build_project_data_from_session()
                save_project(proj_data, _save_path)
                st.session_state.current_project_path = _save_path
                st.sidebar.success(f"✅ Saved: {_safe}.json")
            except Exception as e:
                st.sidebar.error(f"❌ Could not save project: {e}")

    if save_as_btn:
        st.session_state.save_as_confirm = True

    if st.session_state.get("save_as_confirm"):
        sa_name = st.sidebar.text_input("New project name:", key="sb_save_as_name")
        sa_col1, sa_col2 = st.sidebar.columns(2)
        with sa_col1:
            if st.button("Confirm Save As", key="sb_sa_confirm"):
                if sa_name.strip():
                    _safe_sa = safe_filename(sa_name.strip())
                    _sa_path = PROJECTS_DIR / f"{_safe_sa}.json"
                    try:
                        st.session_state.current_project_name = sa_name.strip()
                        proj_data = build_project_data_from_session()
                        save_project(proj_data, _sa_path)
                        st.session_state.current_project_path = _sa_path
                        st.session_state.save_as_confirm = False
                        st.rerun()
                    except Exception as e:
                        st.sidebar.error(f"❌ Could not save: {e}")
                else:
                    st.sidebar.warning("Enter a name.")
        with sa_col2:
            if st.button("Cancel", key="sb_sa_cancel"):
                st.session_state.save_as_confirm = False
                st.rerun()

    if new_btn:
        st.session_state.pilecaps = []
        st.session_state.piles = []
        st.session_state.slabs = []
        st.session_state.columns_list = []
        st.session_state.lift_walls_list = []
        st.session_state.beams_list = []
        st.session_state.editing_pilecap_index = None
        st.session_state.editing_pile_index = None
        st.session_state.editing_slab_index = None
        st.session_state.editing_column_index = None
        st.session_state.editing_lift_index = None
        st.session_state.editing_regular_beam_index = None
        st.session_state.editing_plinth_beam_index = None
        st.session_state.editing_tie_beam_index = None
        st.session_state.current_project_name = ""
        st.session_state.current_project_path = None
        st.session_state.project_info = {
            "project_name": "",
            "client": "",
            "prepared_by": "",
            "date": date.today(),
            "wastage_pct": DEFAULT_WASTAGE_PERCENT,
        }
        st.sidebar.success("🆕 New project started.")
        st.rerun()

    if delete_btn and selected_proj_file:
        del_path = PROJECTS_DIR / f"{selected_proj_file}.json"

        def _do_delete_project():
            try:
                delete_project(del_path)
                st.sidebar.success(f"🗑️ Deleted: {selected_proj_file}.json")
                if st.session_state.get("current_project_path") == del_path:
                    st.session_state.current_project_path = None
            except Exception as e:
                st.sidebar.error(f"❌ Could not delete: {e}")

        confirm_delete_dialog(
            item_label=f"Project '{selected_proj_file}.json'",
            required_phrase="Project",
            on_confirm=_do_delete_project,
            warning_text="This will permanently delete the saved project file from disk.",
            key_prefix="del_proj",
        )

    if st.session_state.get("current_project_path"):
        st.sidebar.markdown(
            f"<div style='color:#00c853;font-size:0.75rem;margin-top:6px;'>● Active: {st.session_state.current_project_path.stem}</div>",
            unsafe_allow_html=True,
        )
    else:
        st.sidebar.markdown(
            "<div style='color:#ffaa00;font-size:0.75rem;margin-top:6px;'>⚠ No project file active. Use Save to persist.</div>",
            unsafe_allow_html=True,
        )
