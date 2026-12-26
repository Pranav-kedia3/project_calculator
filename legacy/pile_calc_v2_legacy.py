import streamlit as st
from math import pi
import pandas as pd

# Set page config
st.set_page_config(
    page_title="Piling BOQ Calculator",
    page_icon="🏗️",
    layout="wide"
)

# Title and description
st.title("🏗️ PILING BOQ CALCULATOR")
st.markdown("---")
st.markdown("Calculate TMT steel reinforcement and RMC requirements for pile construction")

# Weight of TMT per kg/meter dictionary
tmt_weight = {
    6: 0.22,
    8: 0.395,
    10: 0.617,
    12: 0.888,
    16: 1.58,
    20: 2.47,
    25: 3.85
}

# Create columns for better layout

col1, col2 = st.columns(2)

with col1:
    st.subheader("📊 Pile Information")
    pile = st.number_input("Number of piles (qty)", min_value=1, value=1, step=1)
    pile_depth = st.number_input("Depth of pile (mm)", min_value=100.0, value=5000.0, step=100.0)
    pile_dia = st.number_input("Diameter of pile (mm)", min_value=100.0, value=600.0, step=50.0)
    pile_buffer = st.number_input("Space between bore and rebar cage (one side, mm)", 
                                   min_value=0.0, value=75.0, step=5.0)

with col2:
    st.subheader("🔧 Vertical TMT Information")
    vertical = st.number_input("Number of vertical TMT", min_value=1, value=8, step=1)
    vertical_thk = st.selectbox("Vertical TMT thickness (mm)", 
                                options=list(tmt_weight.keys()), index=3)
    overlap = st.number_input("Vertical TMT overlap (number only)", 
                              min_value=0, value=40, step=1)

st.markdown("---")


col3, col4 = st.columns(2)

with col3:
    st.subheader("⭕ Stiffener Information")
    stiffener_cc = st.number_input("Stiffener C/C distance (mm)", 
                                   min_value=50.0, value=150.0, step=10.0)
    stiffener_thk = st.selectbox("Stiffener TMT thickness (mm)", 
                                 options=list(tmt_weight.keys()), index=1)

with col4:
    st.subheader("💍 Ring 1 Information")

    in_ring_1_hgt = st.number_input("Ring 1 height (mm)", 
                                    min_value=100.0, value=2000.0, step=100.0)
    in_ring_1_cc = st.number_input("Ring 1 C/C distance (mm)", 
                                   min_value=50.0, value=100.0, step=10.0)
    in_ring_1_thk = st.selectbox("Ring 1 TMT thickness (mm)", 
                                 options=list(tmt_weight.keys()), index=1,
                                 key="ring1_thk")


# Check if Ring 2 is needed
if pile_depth > in_ring_1_hgt:
    st.subheader("💍 Ring 2 Information")
    col5, col6 = st.columns(2)
    with col5:
        in_ring_2_cc = st.number_input("Ring 2 C/C distance (mm)", 
                                       min_value=50.0, value=150.0, step=10.0)
    with col6:
        in_ring_2_thk = st.selectbox("Ring 2 TMT thickness (mm)", 
                                     options=list(tmt_weight.keys()), index=1,
                                     key="ring2_thk")
else:
    in_ring_2_cc = 0
    in_ring_2_thk = 0  # default value

st.markdown("---")



    # Validation for required fields (except ring 2)
def is_blank(val):
    return val is None or (isinstance(val, str) and val == "Select thickness")

required_fields = [pile, pile_depth, pile_dia, pile_buffer, vertical, overlap, stiffener_cc, in_ring_1_hgt, in_ring_1_cc]
select_fields = [vertical_thk, stiffener_thk, in_ring_1_thk]
select_valid = all(isinstance(x, int) for x in select_fields)
all_filled = all(not is_blank(x) for x in required_fields) and select_valid

# Calculate button
if st.button("🔄 Calculate BOQ", type="primary"):
    if not all_filled:
        if in_ring_1_hgt == 0:
            st.error("❗ 'Ring 1 height' must be greater than 0.")
        else:
            st.error("❗ Please fill all required fields before calculating. All fields except 'Ring 2' are mandatory.")
    else:
        # Calculations
        pile_radius = pile_dia / 2 / 1000
        rebar_area = pile_dia - (pile_buffer * 2)
        pile_rmc = round(pi * pile_radius * pile_radius * pile_depth / 1000, 2)

        # Vertical TMT calculations (restored)
        vertical_end = rebar_area / 2
        overlap_cal = overlap * vertical_thk
        len_of_tmt = (pile_depth + vertical_end + overlap_cal) / 1000
        running_m_total = round(len_of_tmt * vertical * pile, 2)
        vertical_tmt_wt = tmt_weight.get(vertical_thk)
        vertical_tmt_kg = round(vertical_tmt_wt * running_m_total, 2)

        # ...existing code...
    
    # Stiffener calculations
    stiffener_qty = round((pile_depth / stiffener_cc) + 1, 2)
    stiffener_radius = (rebar_area - (vertical_thk * 2)) / 2
    stiffener_len = round((((2 * pi * stiffener_radius) + (2 * 9 * stiffener_thk)) / 1000), 3)
    stiffener_rm_pile = stiffener_len * stiffener_qty
    stiffener_rm_total = round(stiffener_rm_pile * pile, 2)
    stiffener_tmt_wt = tmt_weight.get(stiffener_thk)
    stiffener_tmt_kg = round(stiffener_tmt_wt * stiffener_rm_total, 2)
    
    # Ring 1 calculations
    in_ring_1_qty = round(in_ring_1_hgt / in_ring_1_cc) + 1
    in_ring_1_radius = ((rebar_area) + (in_ring_1_thk * 2)) / 2
    in_ring_1_len = round((((2 * pi * in_ring_1_radius) + (2 * 9 * in_ring_1_thk)) / 1000), 2)
    in_ring_1_tmt_wt = tmt_weight.get(in_ring_1_thk)
    in_ring_1_rm_total = in_ring_1_len * in_ring_1_qty * pile
    in_ring_1_tmt_kg = round(in_ring_1_tmt_wt * in_ring_1_rm_total, 2)
    
    # Ring 2 calculations (if needed)
    if pile_depth > in_ring_1_hgt:
        in_ring_2_hgt = pile_depth - in_ring_1_hgt
        in_ring_2_qty = round(in_ring_2_hgt / in_ring_2_cc)
        in_ring_2_tmt_wt = tmt_weight.get(in_ring_2_thk)
        in_ring_2_radius = ((rebar_area) + (in_ring_2_thk * 2)) / 2
        in_ring_2_len = round((((2 * pi * in_ring_2_radius) + (2 * 9 * in_ring_2_thk)) / 1000), 2)
        in_ring_2_rm_total = round(in_ring_2_len * in_ring_2_qty * pile, 2)
        in_ring_2_tmt_kg = round(in_ring_2_tmt_wt * in_ring_2_rm_total, 2)
    else:
        in_ring_2_qty = 0
        in_ring_2_tmt_kg = 0
        in_ring_2_rm_total = 0
    
    # Total calculations
    in_ring_qty_total = in_ring_1_qty + in_ring_2_qty
    total_inner_ring_tmt = in_ring_1_tmt_kg + in_ring_2_tmt_kg
    total_rmc = round(pile_rmc * pile,0)
    total_pile_rebar = round(vertical_tmt_kg + stiffener_tmt_kg + total_inner_ring_tmt, 2)
    margin_of_error = round(total_pile_rebar * 1.02, 2)
    
    # Display Results - Sequential, visually enhanced
    st.success("✅ Calculation Complete!")

    # --- Summary Section ---
    with st.container():
        st.markdown("<h3 style='color:#4ECDC4;'>📊 Summary</h3>", unsafe_allow_html=True)
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Rebar Required", f"{total_pile_rebar} kg")
            st.metric("With 2% Margin", f"{margin_of_error} kg")
        with col2:
            st.metric("RMC per Pile", f"{pile_rmc} M.T.")
            st.metric("Total RMC Required", f"{total_rmc} M.T.")
        with col3:
            st.metric("Number of Piles", f"{int(pile)}")
            st.metric("Total Rings", f"{int(in_ring_qty_total)}")
        st.markdown("---")

    # --- Detailed Calculations Section ---
    with st.container():
        st.markdown("<h4 style='color:#FF6B6B;'>📐 Detailed Calculations</h4>", unsafe_allow_html=True)
        st.markdown("<b>Vertical TMT Details</b>", unsafe_allow_html=True)
        st.write(f"• Overlapping: {overlap_cal} mm")
        st.write(f"• Per TMT length running meter: {len_of_tmt} m")
        st.write(f"• Total running meter: {running_m_total} m")
        st.write(f"• Total vertical rebar requirement: **{vertical_tmt_kg} kg** ({vertical_thk}mm)")
        st.markdown("")
        st.markdown("<b>Stiffener Details</b>", unsafe_allow_html=True)
        st.write(f"• Stiffener radius: {stiffener_radius:.2f} mm")
        st.write(f"• Stiffener length: {stiffener_len} m")
        st.write(f"• Number of stiffener rings: {stiffener_qty} nos.")
        st.write(f"• Total running meter: {stiffener_rm_total} m")
        st.write(f"• Total stiffener rebar requirement: **{stiffener_tmt_kg} kg** ({stiffener_thk}mm)")
        st.markdown("")
        st.markdown("<b>Ring Details</b>", unsafe_allow_html=True)
        st.write(f"• Ring 1 length: {in_ring_1_len} m")
        st.write(f"• Ring 1 rebar requirement: **{in_ring_1_tmt_kg} kg** ({in_ring_1_thk}mm)")
        if pile_depth > in_ring_1_hgt:
            st.write(f"• Ring 2 running meter: {in_ring_2_rm_total} m")
            st.write(f"• Ring 2 rebar requirement: **{in_ring_2_tmt_kg} kg** ({in_ring_2_thk}mm)")
        st.markdown("---")

    # --- Material Breakdown Section ---
    with st.container():
        st.markdown("<h4 style='color:#45B7D1;'>📋 Material Breakdown</h4>", unsafe_allow_html=True)
        breakdown_data = {
            "Component": ["Vertical TMT", "Stiffener", "Ring 1", "Ring 2", "**TOTAL**", "**With 2% Margin**"],
            "TMT Size (mm)": [vertical_thk, stiffener_thk, in_ring_1_thk, 
                             in_ring_2_thk if pile_depth > in_ring_1_hgt else "-", "-", "-"],
            "Quantity (kg)": [vertical_tmt_kg, stiffener_tmt_kg, in_ring_1_tmt_kg, 
                             in_ring_2_tmt_kg if pile_depth > in_ring_1_hgt else 0, 
                             total_pile_rebar, margin_of_error]
        }
        df = pd.DataFrame(breakdown_data)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.markdown("")
        st.markdown("<b>Ready Mix Concrete (RMC)</b>", unsafe_allow_html=True)
        rmc_data = {
            "Description": ["RMC per pile", "Total RMC required"],
            "Quantity (CUM)": [pile_rmc, total_rmc]
        }
        df_rmc = pd.DataFrame(rmc_data)
        st.dataframe(df_rmc, use_container_width=True, hide_index=True)
        st.markdown("---")

    # --- Visual Summary Section ---
    with st.container():
        st.markdown("<h4 style='color:#96CEB4;'>📈 Visual Summary</h4>", unsafe_allow_html=True)
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
        # TMT Distribution Pie Chart
        labels = ['Vertical TMT', 'Stiffener', 'Rings']
        sizes = [vertical_tmt_kg, stiffener_tmt_kg, total_inner_ring_tmt]
        colors = ['#FF6B6B', '#4ECDC4', '#45B7D1']
        explode = (0.05, 0.05, 0.05)
        ax1.pie(sizes, explode=explode, labels=labels, colors=colors, autopct='%1.1f%%',
                shadow=True, startangle=90)
        ax1.set_title('TMT Distribution by Component')
        # Bar chart for TMT sizes
        components = ['Vertical', 'Stiffener', 'Ring 1']
        quantities = [vertical_tmt_kg, stiffener_tmt_kg, in_ring_1_tmt_kg]
        if pile_depth > in_ring_1_hgt:
            components.append('Ring 2')
            quantities.append(in_ring_2_tmt_kg)
        bars = ax2.bar(components, quantities, color=['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4'])
        ax2.set_ylabel('Quantity (kg)')
        ax2.set_title('TMT Requirements by Component')
        ax2.set_xlabel('Component')
        for bar in bars:
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.1f} kg', ha='center', va='bottom')
        plt.tight_layout()
        st.pyplot(fig)
    