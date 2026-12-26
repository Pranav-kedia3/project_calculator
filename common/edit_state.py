import streamlit as st

def hydrate_widget_state(mapping: dict):
    """
    mapping = {
        "widget_key": saved_value,
        ...
    }
    Copies saved values into st.session_state safely.
    """
    for key, value in mapping.items():
        st.session_state[key] = value

def enter_edit_mode(module_name: str, item_index: int, widget_mapping: dict):
    """
    Sets module edit state and hydrates all widget keys.
    """
    st.session_state[f"{module_name}_editing"] = True
    st.session_state[f"{module_name}_editing_index"] = item_index
    hydrate_widget_state(widget_mapping)

def clear_widget_state(prefix: str):
    """
    Clears all keys from session state that start with the given prefix.
    Use this when canceling edit or completing save/update to reset forms to defaults.
    """
    keys_to_delete = [k for k in st.session_state.keys() if k.startswith(prefix)]
    for k in keys_to_delete:
        del st.session_state[k]
