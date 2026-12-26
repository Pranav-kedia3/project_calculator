import streamlit as st


@st.dialog("⚠️ Confirm Deletion")
def confirm_delete_dialog(
    item_label: str,
    required_phrase: str,
    on_confirm,
    warning_text: str = "This action cannot be undone.",
    key_prefix: str = "del_confirm",
):
    """Modal confirmation dialog requiring the user to type a confirmation phrase."""
    st.warning(f"You are about to permanently delete **{item_label}**.\n\n{warning_text}")
    typed = st.text_input(
        f'Type "{required_phrase}" to confirm:',
        key=f"{key_prefix}_input",
        placeholder=required_phrase,
    )
    matches = typed.strip().lower() == required_phrase.strip().lower()

    col1, col2 = st.columns(2)
    with col1:
        if st.button(
            "🗑️ Confirm Delete",
            key=f"{key_prefix}_confirm",
            type="primary",
            use_container_width=True,
            disabled=not matches,
        ):
            on_confirm()
            st.rerun()
    with col2:
        if st.button("Cancel", key=f"{key_prefix}_cancel", use_container_width=True):
            st.rerun()
