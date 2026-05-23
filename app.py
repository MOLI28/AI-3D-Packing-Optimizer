import os
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import time
from packing import Item, Placement, REQUIRED_COLUMNS, pack_items, center_of_gravity

# ==========================================
# 🌑 DARK THEME & LAYOUT CONFIG
# ==========================================
os.makedirs(".streamlit", exist_ok=True)
with open(".streamlit/config.toml", "w") as f:
    f.write("""
[theme]
base="dark"
primaryColor="#3b82f6"
backgroundColor="#0f172a"
secondaryBackgroundColor="#1e293b"
textColor="#f8fafc"
""")

st.set_page_config(page_title="AI Packing Optimizer Pro", layout="wide")

# --- CUSTOM CSS FOR "SORT-IT-NOW" LOOK ---
st.markdown("""
    <style>
    /* Main Background */
    .stApp { background-color: #0b101e; }
    
    /* Sleek Glassmorphism Metric Cards */
    div[data-testid="stMetric"] {
        background: linear-gradient(145deg, #162032 0%, #0b101e 100%);
        border: 1px solid #1e293b;
        border-left: 4px solid #00E5FF; /* Cyan accent line */
        border-radius: 12px;
        padding: 20px !important;
        box-shadow: 0 8px 32px 0 rgba(0, 229, 255, 0.05);
        transition: transform 0.2s ease;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-5px); /* Makes cards "pop" when hovered */
        border-left: 4px solid #FF107A; /* Changes to Pink on hover */
    }

    /* Primary Button Styling */
    div.stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #FF107A 0%, #FF5722 100%) !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 800 !important;
        letter-spacing: 1px;
        box-shadow: 0 4px 15px rgba(255, 16, 122, 0.4);
    }
</style>
""", unsafe_allow_html=True)

# --- HELPER FUNCTION ---
def normalize_items_df(df: pd.DataFrame) -> pd.DataFrame:
    normalized = df.copy()
    for col in REQUIRED_COLUMNS:
        if col not in normalized.columns:
            normalized[col] = False if col == "fragile" else ""
    return normalized[REQUIRED_COLUMNS]

# --- 3D VISUALIZATION ENGINE ---
def build_figure(placements, bin_w, bin_h, bin_d, heavy_threshold):
    fig = go.Figure()
    
    # ==========================================
    # 1. DRAW ALL THE BOXES AND BORDERS
    # ==========================================
    for p in placements:
        # Industrial Palette
        if p.item.fragile: color = "#ef4444" # Crimson
        elif p.item.weight >= heavy_threshold: color = "#10b981" # Emerald
        else: color = "#3b82f6" # Slate Blue
            
        # Box Geometry 
        x0, x1, y0, y1, z0, z1 = p.x, p.max_x, p.y, p.max_y, p.z, p.max_z
        x, y, z = zip(*[(x0,y0,z0), (x1,y0,z0), (x1,y1,z0), (x0,y1,z0), (x0,y0,z1), (x1,y0,z1), (x1,y1,z1), (x0,y1,z1)])
        
        i = [7, 0, 0, 0, 4, 4, 6, 6, 4, 0, 3, 2]
        j = [3, 4, 1, 2, 5, 6, 5, 2, 0, 1, 6, 3]
        k = [0, 7, 2, 3, 6, 7, 1, 1, 5, 5, 7, 6]
        
        label = f"<b>{p.item.name}</b><br>{p.w}x{p.h}x{p.d}<br>{p.item.weight}kg"
        
        # Draw solid Box
        fig.add_trace(go.Mesh3d(
            x=x, y=y, z=z, i=i, j=j, k=k, 
            color=color, opacity=1.0, # Make completely solid
            flatshading=True,
            lighting=dict(ambient=0.8, diffuse=0.9, roughness=0.1, specular=0.2, fresnel=0.5),
            lightposition=dict(x=100, y=200, z=150),
            name=p.item.name, hovertext=label, hoverinfo="text"
        ))
        
        xe = [x0, x1, x1, x0, x0, x0, x1, x1, x0, x0, None, x1, x1, None, x1, x1, None, x0, x0]
        ye = [y0, y0, y1, y1, y0, y0, y0, y1, y1, y0, None, y0, y0, None, y1, y1, None, y1, y1]
        ze = [z0, z0, z0, z0, z0, z1, z1, z1, z1, z1, None, z1, z0, None, z1, z0, None, z1, z0]
        
        # Draw white Box Outlines
        fig.add_trace(go.Scatter3d(
            x=xe, y=ye, z=ze,
            mode='lines',
            line=dict(color='#ffffff', width=3), # Bright white borders
            hoverinfo='none', showlegend=False
        ))

    # ==========================================
    # 2. APPLY DARK MODE LAYOUT & CAMERA
    # ==========================================
    fig.update_layout(
        uirevision="constant",
        template="plotly_dark", 
        height=700, 
        margin=dict(l=0, r=0, b=0, t=0),
        paper_bgcolor='rgba(0,0,0,0)', 
        plot_bgcolor='rgba(0,0,0,0)',
        
        # 🎥 V2.0 ADVANCED CAMERA CONTROLS (Zoomed out to 1.8)
        scene_camera=dict(
            eye=dict(x=1.8, y=1.8, z=1.8) 
        ),
        
        scene=dict(
            xaxis=dict(
                title="WIDTH (X)", range=[0, bin_w], visible=True, 
                showbackground=True, backgroundcolor="#111827", 
                gridcolor="#334155", zerolinecolor="#00E5FF", zerolinewidth=4
            ), 
            yaxis=dict(
                title="HEIGHT (Y)", range=[0, bin_h], visible=True, 
                showbackground=False, gridcolor="#334155", 
                zerolinecolor="#00E5FF", zerolinewidth=4
            ), 
            zaxis=dict(
                title="DEPTH (Z)", range=[0, bin_d], visible=True, 
                showbackground=False, gridcolor="#334155", 
                zerolinecolor="#00E5FF", zerolinewidth=4
            ), 
            aspectmode="data"
        ),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, 
            xanchor="right", x=1, bgcolor="rgba(0,0,0,0)"
        ),
        hoverlabel=dict(bgcolor="#1e293b", font_size=14, font_family="Inter, sans-serif")
    )
    
    # ==========================================
    # 3. DRAW THE DARK SLATE FLOOR
    # ==========================================
    fig.add_trace(go.Mesh3d(
        x=[0, bin_w, bin_w, 0],
        y=[0, 0, 0, 0], # Y=0 is the floor
        z=[0, 0, bin_d, bin_d],
        i=[0, 0], j=[1, 2], k=[2, 3],
        color="#1e293b", # Dark slate floor
        opacity=1.0,
        hoverinfo='none',
        name='Floor'
    ))
    # Highlighted Container Edges
    bx = [0, bin_w, bin_w, 0, 0, 0, bin_w, bin_w, 0, 0, 0, 0, bin_w, bin_w, bin_w, bin_w]
    by = [0, 0, bin_h, bin_h, 0, 0, 0, bin_h, bin_h, 0, bin_h, bin_h, bin_h, 0, 0, bin_h]
    bz = [0, 0, 0, 0, 0, bin_d, bin_d, bin_d, bin_d, bin_d, bin_d, 0, 0, 0, bin_d, bin_d]
    
    fig.add_trace(go.Scatter3d(
        x=bx, y=by, z=bz, mode='lines', 
        line=dict(color='#00E5FF', width=5), # Clean Blue wireframe
        name='Container Boundary', hoverinfo='none'
    ))
    fig.update_layout(
        uirevision="constant",
        template="plotly_dark", 
        height=700, 
        margin=dict(l=0, r=0, b=0, t=0),
        paper_bgcolor='rgba(0,0,0,0)', 
        plot_bgcolor='rgba(0,0,0,0)',
        scene=dict(
            # X-AXIS: WIDTH
            xaxis=dict(
                title="WIDTH (X)",
                range=[0, bin_w],
                visible=True, 
                showbackground=True, 
                backgroundcolor="#111827", # Subtle floor panel color
                gridcolor="#334155", 
                zerolinecolor="#00E5FF", # Glowing Cyan origin line
                zerolinewidth=4
            ), 
            # Y-AXIS: HEIGHT
            yaxis=dict(
                title="HEIGHT (Y)", 
                range=[0, bin_h],
                visible=True, 
                showbackground=False, 
                gridcolor="#334155", 
                zerolinecolor="#00E5FF",
                zerolinewidth=4
            ), 
            # Z-AXIS: DEPTH
            zaxis=dict(
                title="DEPTH (Z)", 
                range=[0, bin_d],
                visible=True, 
                showbackground=False, 
                gridcolor="#334155", 
                zerolinecolor="#00E5FF",
                zerolinewidth=4
            ), 
            aspectmode="data"
        ),
        # Legend moved to top for a cleaner look
        legend=dict(
            orientation="h", 
            yanchor="bottom", 
            y=1.02, 
            xanchor="right", 
            x=1,
            bgcolor="rgba(0,0,0,0)"
        ),
        hoverlabel=dict(
            bgcolor="#1e293b", 
            font_size=14, 
            font_family="Inter, sans-serif"
        )
    )
    
    fig.add_trace(go.Mesh3d(
        x=[0, bin_w, bin_w, 0],
        y=[0, 0, 0, 0], # Y=0 is the floor
        z=[0, 0, bin_d, bin_d],
        i=[0, 0], j=[1, 2], k=[2, 3],
        color="#1e293b", # Dark slate floor
        opacity=1.0,
        hoverinfo='none'
    
    ))
    return fig

# ==========================================
# 🛠️ SIDEBAR: GLOBAL SETTINGS
# ==========================================
with st.sidebar:
    st.title("🏗️ Warehouse Setup")
    with st.expander("Container Dimensions", expanded=True):
        bw = st.number_input("Width (X)", value=100.0)
        bh = st.number_input("Height (Y)", value=100.0)
        bd = st.number_input("Depth (Z)", value=100.0)
    
    with st.expander("Safety Parameters", expanded=True):
        ht = st.number_input("Weight Safety Limit (kg)", value=25.0)
    
    st.divider()
    st.info("💡 **Tip:** Define your container size and weight rules here before adding items.")

# ==========================================
# 📊 MAIN DASHBOARD
# ==========================================
st.title("📦 AI-Driven 3D Packing Optimizer")

if "item_df" not in st.session_state:
    st.session_state.item_df = pd.DataFrame(columns=REQUIRED_COLUMNS)
if "results" not in st.session_state:
    st.session_state.results = None

tab1, tab2, tab3 = st.tabs(["🛒 Items Manifest", "🌐 3D Digital Twin", "📈 Analytics & Manifest"])

# --- TAB 1: DATA ENTRY ---
with tab1:
    st.subheader("Manage Loading Manifest")
    input_mode = st.radio("Add Method:", ("Bulk CSV Upload", "Manual Add"), horizontal=True)

    if input_mode == "Bulk CSV Upload":
        uploaded = st.file_uploader("Drop CSV here", type=["csv"])
        if uploaded:
            st.session_state.item_df = normalize_items_df(pd.read_csv(uploaded))
    else:
        with st.form("add_item", clear_on_submit=True):
            cols = st.columns(6)
            i_id = cols[0].text_input("ID", "B1")
            i_name = cols[1].text_input("Name", "Package")
            i_w = cols[2].number_input("W", value=20.0)
            i_h = cols[3].number_input("H", value=20.0)
            i_d = cols[4].number_input("D", value=20.0)
            i_wt = cols[5].number_input("Kg", value=5.0)
            i_fr = st.checkbox("Fragile Item")
            if st.form_submit_button("Add to List"):
                new = {"id":i_id,"name":i_name,"width":i_w,"height":i_h,"depth":i_d,"weight":i_wt,"fragile":i_fr}
                st.session_state.item_df = pd.concat([st.session_state.item_df, pd.DataFrame([new])], ignore_index=True)
    # 1. Force the numeric columns to be floats (decimals)
# 1. Force the numeric columns to be floats (FIX: Used lowercase to match your packing.py!)
    if 'width' in st.session_state.item_df.columns:
        st.session_state.item_df['width'] = st.session_state.item_df['width'].astype(float)
        st.session_state.item_df['height'] = st.session_state.item_df['height'].astype(float)
        st.session_state.item_df['depth'] = st.session_state.item_df['depth'].astype(float)
        st.session_state.item_df['weight'] = st.session_state.item_df['weight'].astype(float)
    
    # 2. UN-INDENTED: These will now ALWAYS show up on screen!
    st.session_state.item_df = st.data_editor(st.session_state.item_df, num_rows="dynamic", width="stretch")
    
    if st.button("🗑️ Reset All Items"):
        st.session_state.item_df = pd.DataFrame(columns=REQUIRED_COLUMNS)
        st.rerun()
    
    def safe_float(value, default=0.0):
        try:
            if pd.isna(value) or str(value).strip() == "":
                return default
            return float(value)
        except ValueError:
            return default
            
    st.markdown("<br>", unsafe_allow_html=True)
    
    # 3. Only show the run button if the table has rows
    # Check if there is data in the dataframe
    if len(st.session_state.item_df) > 0:
        if st.button("🚀 RUN AI OPTIMIZATION", type="primary", use_container_width=True):
            if not st.session_state.item_df.empty:
                items = []
                
                with st.spinner("🧠 AI is calculating optimal 3D spatial layout & fleet logistics..."):    
                    for _, r in st.session_state.item_df.iterrows():
                        name_val = str(r.get('Name', r.get('name', ''))).strip()
                        width_val = safe_float(r.get('Width', r.get('width', 0)))
                        
                        if name_val == "" or width_val == 0: continue
                            
                        items.append(Item(
                            str(r.get('ID', r.get('id', ''))), name_val, width_val, 
                            safe_float(r.get('Height', r.get('height', 0))), 
                            safe_float(r.get('Depth', r.get('depth', 0))), 
                            safe_float(r.get('Weight', r.get('weight', 0))), 
                            bool(r.get('Fragile', r.get('fragile', False)))
                        ))
                
                if len(items) > 0:
                    # 1. Pack the primary container
                    p, u, w = pack_items(items, bw, bh, bd, ht)
                    
                    # ==========================================
                    # 🚀 V2.0 MULTI-BIN LOGISTICS ENGINE
                    # ==========================================
                    total_bins = 1
                    unfittable_count = 0
                    leftovers = [x["item"] for x in u]
                    
                    while len(leftovers) > 0:
                        # Safety check: Is the item physically too big to ever fit?
                        valid_leftovers = []
                        for item in leftovers:
                            if any(r_w <= bw and r_h <= bh and r_d <= bd for r_w, r_h, r_d in item.get_rotations()):
                                valid_leftovers.append(item)
                            else:
                                unfittable_count += 1
                        
                        if not valid_leftovers: break 
                        
                        # Pack the next ghost container
                        p2, u2, w2 = pack_items(valid_leftovers, bw, bh, bd, ht)
                        if len(p2) == 0: break # Failsafe to prevent infinite loops
                        
                        total_bins += 1
                        leftovers = [x["item"] for x in u2]
                    # ==========================================

                    st.session_state.results = {
                        "placements": p, 
                        "unpacked": u, 
                        "warnings": w, 
                        "total_count": len(items), 
                        "bin_dims": (bw, bh, bd, ht),
                        "total_bins": total_bins,             # NEW: Save multi-bin count
                        "unfittable_count": unfittable_count  # NEW: Save physically impossible items
                    }
                    st.success("✅ Analysis Complete. View results in Tab 2.")
                else:
                    st.error("⚠️ All items were skipped. Please check your dimensions.")
            else:
                st.error("⚠️ Add items to the manifest first.")


# TAB 2: DETAILED ANALYSIS & 3D MAP
# ==========================================
with tab2:
    if st.session_state.results is None:
        st.info("👈 Please enter your data and click **RUN AI OPTIMIZATION** in Step 1.")
    else:
        res = st.session_state.results
        placements = res["placements"]
        unpacked = res["unpacked"]
        
        # 1. FIX: Unpack using 'ht' instead of 'thresh' to prevent the NameError
        bw, bh, bd, ht = res["bin_dims"] 
        
        # 2. FIX: Calculate volume manually and use 'box' to avoid variable confusion
        packed_vol = sum((box.item.width * box.item.height * box.item.depth) for box in placements)
        bin_vol = bw * bh * bd
        free_vol = bin_vol - packed_vol
        utilization = packed_vol / bin_vol if bin_vol > 0 else 0
        st.markdown(f"### 🚀 Container Capacity: **{utilization:.1%}**")
        # Change color based on how full it is
        if utilization > 0.9: st.progress(utilization, text="Critical Capacity")
        elif utilization > 0.7: st.progress(utilization, text="Optimal Load")
        else: st.progress(utilization, text="Space Available")
        
        st.markdown("<br>", unsafe_allow_html=True)
        # --- TOP LEVEL METRICS (Now 5 Columns to include Free Space) ---
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Utilization", f"{utilization:.1%}")
        m2.metric("Free Space", f"{free_vol:,.0f} u³")
        m3.metric("Total Weight", f"{sum(box.item.weight for box in placements)} kg")
        m4.metric("Fragile Items", len([box for box in placements if box.item.fragile]))
        m5.metric("Heavy Items", len([box for box in placements if box.item.weight >= ht]))

        st.divider()

        # --- TWO-COLUMN LAYOUT: MAP + DETAILS ---
        col_map, col_details = st.columns([2.5, 1]) # Made the map slightly wider (2.5)

        with col_map:
            st.markdown("### 🌐 3D Digital Twin")
            
            if len(placements) > 0:
                # 1. Create permanent placeholders for our UI elements
                controls_container = st.empty()
                status_message = st.empty()
                plot_placeholder = st.empty()

                # Keep track of where we are manually
                if "current_step" not in st.session_state:
                    st.session_state.current_step = len(placements)

                # 2. Draw the Controls (Inside the container so we can hide them later)
                with controls_container.container():
                    anim_col, slider_col = st.columns([1, 3])
                    play_btn = anim_col.button("▶️ Auto-Play", use_container_width=True)
                    
                    # The manual slider
                    step = slider_col.slider(
                        "Scrub manually:",
                        min_value=1,
                        max_value=len(placements),
                        value=st.session_state.current_step,
                        label_visibility="collapsed"
                    )
                    # Save the manual position to memory
                    st.session_state.current_step = step

                # 3. The Stable Animation Loop
                if play_btn:
                    # Clear the controls off the screen so they don't freeze!
                    controls_container.empty()
                    prog_bar = st.progress(0)
                    
                    # Smart Start: If at the end, restart from 1. Otherwise, start from the slider's position!
                    start_idx = 1 if st.session_state.current_step == len(placements) else st.session_state.current_step
                    
                    for i in range(start_idx, len(placements) + 1):
                        current_item = placements[i-1].item.name
                        
                        # Update progress bar and text
                        status_message.info(f"🔄 **Playing:** Step {i} of {len(placements)} (Adding {current_item})")
                        prog_bar.progress(i / len(placements))
                        
                        # Draw the frame
                        fig = build_figure(placements[:i], bw, bh, bd, ht)
                        plot_placeholder.plotly_chart(fig,use_container_width=True)
                        
                        time.sleep(0.8) # 🚨 Increased to 0.8 to completely prevent WebGL crashes!
                        
                    # Animation is done! Reset to the end and bring the controls back.
                    st.session_state.current_step = len(placements)
                    st.rerun() 
                    
                # 4. The Manual View (If NOT playing)
                else:
                    # 1. Check if the list has any items first
                    if len(placements) > 0:
                        # 2. Prevent the slider from going out of bounds
                        safe_index = step - 1
                        if safe_index < len(placements):
                            current_item = placements[safe_index].item.name
                            
                            # Update the status messages
                            if step == len(placements):
                                status_message.success(f"✅ **Final State:** All {len(placements)} items loaded.")
                            else:
                                status_message.warning(f"⏸️ **Manual View:** Step {step} of {len(placements)} (Added {current_item})")
                            
                            # Draw the 3D frame based on the slider
                            fig = build_figure(placements[:step], bw, bh, bd, ht)
                            plot_placeholder.plotly_chart(fig, use_container_width=True)
                    
                    else:
                        # 3. If no items fit, show an empty box and a warning instead of crashing
                        status_message.error("⚠️ No items could fit in the container. Please check item dimensions.")
                        fig = build_figure([], bw, bh, bd, ht)
                        plot_placeholder.plotly_chart(fig, use_container_width=True)

            else:
                st.info("Waiting for items to pack...")
            

        with col_details:
            st.markdown("### 📋 Load Detailing")
            
            # --- NEW: Volumetric Space Distribution ---
            st.markdown("#### **Space Distribution**")
            fragile_vol = sum((box.item.width * box.item.height * box.item.depth) for box in placements if box.item.fragile)
            heavy_vol = sum((box.item.width * box.item.height * box.item.depth) for box in placements if box.item.weight >= ht)
            std_vol = packed_vol - fragile_vol - heavy_vol

            st.write(f"🔴 **Fragile:** {fragile_vol:,.0f} u³")
            st.progress(max(0.0, min(fragile_vol / bin_vol, 1.0)))
            
            st.write(f"🟢 **Heavy:** {heavy_vol:,.0f} u³")
            st.progress(max(0.0, min(heavy_vol / bin_vol, 1.0)))
            
            st.write(f"🔵 **Standard:** {std_vol:,.0f} u³")
            st.progress(max(0.0, min(std_vol / bin_vol, 1.0)))

            st.divider()
            
            # 1. Stability Audit
            st.markdown("#### **Stability & Safety**")
            cog = center_of_gravity(placements) 
            st.write(f"**Center of Gravity:** X:{cog[0]:.1f}, Y:{cog[1]:.1f}, Z:{cog[2]:.1f}")
            
            if cog[1] > (bh / 2):
                st.warning("⚠️ High Center of Gravity! Container might be top-heavy.")
            else:
                st.success("✅ Load is bottom-stable.")

            st.divider()

            # 2. Detailed Item Breakdown (Now shows Volume instead of Weight)
            st.markdown("#### **Item List in Bin**")
            item_summary = []
            for box in placements:
                type_label = "🔴 Fragile" if box.item.fragile else ("🟢 Heavy" if box.item.weight >= ht else "🔵 Standard")
                item_summary.append({
                    "Item": box.item.name,
                    "Type": type_label,
                    "Volume": f"{(box.item.width * box.item.height * box.item.depth):.0f} u³"
                })
            
            # Displaying as a compact table
            st.dataframe(pd.DataFrame(item_summary), height=250,use_container_width=True, hide_index=True)

            # 3. Quick Action Stats
            if res["unpacked"]:
                st.error(f"Capacity Alert: {len(res['unpacked'])} items left behind.")
            else:
                st.info("Full Capacity: All items fit the current configuration.")
# --- TAB 3: ANALYTICS ---
with tab3:
    if st.session_state.results:
        res = st.session_state.results
        placements = res["placements"]
        bw, bh, bd, ht = res["bin_dims"] 
        total_items_manifest = res["total_count"]
        unpacked = res["unpacked"]
        st.header("📊 Packing Analytics & AI Insights")
        if placements:
            max_x = max([p.x + p.w for p in placements])
            max_y = max([p.y + p.h for p in placements])
            max_z = max([p.z + p.d for p in placements])
        
        # 3. FIX: Change 'p' to 'placements' and calculate volume manually to be safe
            vol_used = sum((i.item.width * i.item.height * i.item.depth) for i in placements)
            total_vol = bw * bh * bd
            efficiency = (vol_used / total_vol) * 100 if total_vol > 0 else 0
            total_weight = sum(i.item.weight for i in placements)
            col_gauge, col_suggest = st.columns([1, 1])
            optimized_vol = max_x * max_y * max_z
            space_saved = total_vol  - optimized_vol
            savings_percentage = (space_saved / total_vol ) * 100 if total_vol  > 0 else 0
            with col_gauge:
                import plotly.graph_objects as go
                fig_gauge = go.Figure(go.Indicator(
                    mode = "gauge+number",
                    value = efficiency,
                    domain = {'x': [0, 1], 'y': [0, 1]}, 
                    number = {'font': {'color': "white"}, 'valueformat': '.1f', 'suffix': "%"},
                    title = {'text': "Space Utilization", 'font': {'size': 18, 'color': "#94a3b8"}},
                    gauge = {
                        'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': "#475569"},
                        'bar': {'color': "#00E5FF"}, 
                        'bgcolor': "#0f172a", 
                        'borderwidth': 0,
                        'steps': [
                            {'range': [0, 70], 'color': "#451a1a"},   
                            {'range': [70, 90], 'color': "#45321a"}, 
                            {'range': [90, 100], 'color': "#1a452c"} 
                        ],
                    }
                ))
                
                fig_gauge.update_layout(
                    height=280, 
                    margin=dict(l=40, r=40, t=50, b=40),
                    paper_bgcolor="rgba(0,0,0,0)", 
                    plot_bgcolor="rgba(0,0,0,0)",
                    font={'family': "Inter, sans-serif"}
                )
                st.plotly_chart(fig_gauge, use_container_width=True, theme=None,key="utilization_gauge_chart")
                

            with col_suggest:
                st.markdown("### 💡 AI Optimization Suggestion")
                if placements:
                    # --- INSIGHT 1: THE PERFECT BOX SIZE (DOWNSIZE) ---
                    if int(max_x) < int(bw) or int(max_y) < int(bh) or int(max_z) < int(bd):
                        st.success(f"📦 **Downsize Recommendation:** To fit these exact {len(placements)} items with zero wasted air, you only need a bin of size: **{int(max_x)} (W) x {int(max_y)} (H) x {int(max_z)} (D)**.")
                    else:
                        st.info("📦 **Dimensional Limits Reached:** Your current items touch the outer walls/ceiling of this container. You cannot shrink the container further without crushing items, even though there is empty volume inside.")
                    # Calculate average item volume and remaining container volume
                    avg_item_vol = vol_used / len(placements)
                    remaining_vol = total_vol - vol_used
                    usable_remaining_vol = remaining_vol * 0.80 
                    estimated_more_items = int(usable_remaining_vol / avg_item_vol)
                    avg_w = sum([p.w for p in placements]) / len(placements)
                    avg_h = sum([p.h for p in placements]) / len(placements)
                    avg_d = sum([p.d for p in placements]) / len(placements)
                    if estimated_more_items > 0 and len(unpacked) == 0:
                        st.info(f"➕ **Upsize Potential:** You have enough usable space to fit approximately **{estimated_more_items} more items**.\n\n*(Based on your average item profile of: **{avg_w:.1f}W x {avg_h:.1f}H x {avg_d:.1f}D**)*")   
                    elif len(unpacked) > 0:
                        st.warning(f"⚠️ **Capacity Alert:** Your container is full. Increase bin dimensions to accommodate the {len(unpacked)} missing items.")
                    else:
                        st.success("✅ **Perfect Fit:** This container is optimally sized for your current manifest.")
                        
            st.divider()
        st.markdown("### ⚖️ Fleet Safety & Logistics")
        
        col_safe, col_fleet = st.columns(2)
        
        # --- FEATURE 1: CENTER OF GRAVITY (SAFETY) ---
        with col_safe:
            # Calculate the actual CoG using your packing.py function
            cog_x, cog_y, cog_z = center_of_gravity(placements)
            
            # Find the absolute center of the container
            ideal_x, ideal_z = bw / 2, bd / 2
            
            # Calculate how far off-center the weight is (as a percentage of container size)
            dev_x = (abs(cog_x - ideal_x) / bw) * 100
            dev_z = (abs(cog_z - ideal_z) / bd) * 100
            
            if dev_x > 15 or dev_z > 15:
                st.error(f"🚨 **DANGER - UNBALANCED LOAD:** The center of gravity is dangerously off-center (Dev: {max(dev_x, dev_z):.1f}%). This makes the truck prone to tipping during turns. Recommend repacking.")
            elif dev_x > 8 or dev_z > 8:
                st.warning(f"⚠️ **Slight Imbalance:** The load is pulling to one side (Dev: {max(dev_x, dev_z):.1f}%). Safe to drive, but recommend slower speeds.")
            else:
                st.success(f"✅ **Perfectly Balanced:** The center of gravity is safely clustered near the physical center of the container. Safe for high-speed transit.")

        # --- FEATURE 2: MULTI-BIN PREDICTION ---
        with col_fleet:
            total_bins_needed = res.get("total_bins", 1)
            unfittable = res.get("unfittable_count", 0)
            
            if total_bins_needed > 1:
                st.info(f"🚚 **Multi-Bin Fleet Required:** Your {total_items_manifest} items exceed this container's capacity. You will need a minimum of **{total_bins_needed} containers** of this exact size to ship everything.")
            elif len(unpacked) == 0:
                st.success("📦 **Single Shipment:** All items fit perfectly into a single container!")
                
            if unfittable > 0:
                st.error(f"🛑 **Sizing Error:** {unfittable} item(s) are physically larger than the container itself and cannot be shipped in this fleet.")
        
        st.divider()
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Space Efficiency", f"{efficiency:.1f}%")
        m2.metric("Total Load Weight", f"{total_weight:.1f} kg")
        m3.metric("Space Optimized", f"{savings_percentage:.1f}%")
        m4.metric("Items Processed", f"{len(placements)} / {total_items_manifest}")
        st.success(f"**Optimization Complete:** By utilizing intelligent 6-axis rotation and dense packing, the AI optimized **{space_saved:,.0f} cubic units** of space. You only need a box of **{int(max_x)}x{int(max_y)}x{int(max_z)}** for this manifest.")
        st.markdown("### 📋 Detailed Step-by-Step Manifest")
        # 4. FIX: Use 'placements' in the manifest loop
        manifest = [
            {
                "Step": i+1, 
                "Item": x.item.name, 
                "Position (XYZ)": f"({x.x}, {x.y}, {x.z})",
                "Orientation (WxHxD)": f"{x.w}x{x.h}x{x.d}",
                "Safety": "Floor" if x.y == 0 else "Stacked"
            } for i, x in enumerate(placements)
        ]
        st.dataframe(pd.DataFrame(manifest), use_container_width="True", hide_index=True)
        st.markdown("#### 📥 Export Packing Data")
        
        # Create a detailed report for the CSV
        # We include summary stats at the top of the CSV for the manager
        report_summary = pd.DataFrame([
            {"Category": "SUMMARY", "Key": "Utilization", "Value": f"{efficiency:.2f}%"},
            {"Category": "SUMMARY", "Key": "Total Weight", "Value": f"{total_weight} kg"},
            {"Category": "SUMMARY", "Key": "Items Packed", "Value": len(placements)}
        ])
        
        report_details = pd.DataFrame([{
            "Category": "PLACEMENT",
            "Key": p.item.name,
            "Value": f"Pos:({p.x},{p.y},{p.z}) | Size:({p.w}x{p.h}x{p.d})"
        } for p in placements])

        # Combine into one file
        final_csv_df = pd.concat([report_summary, report_details], ignore_index=True)
        csv_bytes = final_csv_df.to_csv(index=False).encode('utf-8')

        st.download_button(
            label="🚀 Download Comprehensive Packing Report (.CSV)",
            data=csv_bytes,
            file_name="packing_optimization_report.csv",
            mime="text/csv",
            use_container_width=True
        )

        # Check if there are items that didn't fit
        if res["unpacked"]:
            st.error(f"⚠️ {len(res['unpacked'])} items could not be placed due to size or weight constraints.")
            
            # Create a clean DataFrame for the "Left Behind" list
            unpacked_df = pd.DataFrame([
                {
                    "Item Name": i["item"].name, 
                    "Reason": i["reason"]
                } for i in res["unpacked"]
            ])
            
            st.table(unpacked_df)
        else:
            st.success("🎉 All items were successfully packed into the container!")

        st.info("💡 Pro-Tip: If items didn't fit, try increasing the container depth or the weight limit in the sidebar.")
