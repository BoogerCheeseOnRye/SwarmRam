import streamlit as st
import plotly.graph_objects as go
import numpy as np
import pandas as pd
from datetime import datetime

st.set_page_config(page_title="SwarmRAM • Mission Control", layout="wide", page_icon="🛰️")

# SpaceX-inspired styling
st.markdown("""
<style>
    .stApp { background-color: #0a0a0a; color: #00ff9d; }
    h1, h2, h3 { font-family: 'Courier New', monospace; letter-spacing: 1.5px; }
</style>
""", unsafe_allow_html=True)

st.title("🛰️ SWARMRAM MISSION CONTROL")
st.markdown("**Solar System Scale Self-Replicating Swarm Intelligence**")

# ================== SIDEBAR ==================
with st.sidebar:
    st.header("MISSION PARAMETERS")
    st.markdown("---")
    
    focused = st.multiselect("Swarm Active On", 
                            ["Earth", "Mars", "Moon", "Venus"], 
                            default=["Earth", "Mars"])
    
    days = st.slider("MISSION ELAPSED TIME (days)", 0, 3650, 420, step=10)
    
    col1, col2 = st.columns(2)
    with col1:
        M0 = st.number_input("Node Base Memory (GB)", value=32.0, step=4.0)
        r = st.number_input("Replication Rate", value=0.18, step=0.01)
    with col2:
        N0 = st.number_input("Initial Nodes", value=10000, step=1000)
        gamma = st.number_input("Energy Harvest γ", value=0.00065, format="%.5f")

# ================== SIMULATION ==================
def run_simulation(planet):
    K = 8e12 if planet == "Earth" else 4.5e11 if planet == "Mars" else 2e11
    ef = 1.0 if planet == "Earth" else 0.42 if planet == "Mars" else 0.65
    t = np.arange(0, days + 1, 10)
    N = np.zeros(len(t)); N[0] = N0
    for i in range(1, len(t)):
        Eh = gamma * N[i-1] * ef * 1200
        dN = r * N[i-1] * (1 - N[i-1]/K) + gamma * Eh * N[i-1]
        N[i] = max(N[i-1] + dN * 10, N[i-1])
    M = M0 * N * (0.82 + 0.18 * np.sqrt(N/K)) * (1 + 1.1 * np.log1p(0.45 * N * gamma))
    return pd.DataFrame({"Day": t, "Nodes": N.astype(int), "Memory_EB": M/1e9, "Planet": planet})

dfs = {p: run_simulation(p) for p in focused}

# ================== 3D VISUALIZATION ==================
fig = go.Figure()

# Sun
fig.add_trace(go.Scatter3d(x=[0], y=[0], z=[0], mode='markers',
                          marker=dict(size=22, color='#ffdd00'), name='Sol'))

bodies = {
    "Earth": {"r":1.0, "dist":5.0, "speed":0.85, "color":"Blues"},
    "Mars":  {"r":0.53,"dist":7.8, "speed":0.52, "color":"Reds"},
    "Moon":  {"r":0.27,"dist":1.4, "speed":4.2, "color":"gray"},
    "Venus": {"r":0.95,"dist":3.2, "speed":1.12, "color":"YlOrRd"}
}

angle = days * 0.008

for name, p in bodies.items():
    is_focus = name in focused
    base_angle = angle * p["speed"]
    x0 = p["dist"] * np.cos(base_angle)
    y0 = p["dist"] * np.sin(base_angle)
    z0 = 0.0 if name != "Moon" else 0.8 * np.sin(base_angle * 3)
    
    # Planet
    res = 42 if is_focus else 24
    u = np.linspace(0, 2*np.pi, res)
    v = np.linspace(0, np.pi, res)
    u, v = np.meshgrid(u, v)
    x = p["r"] * np.cos(u) * np.sin(v) + x0
    y = p["r"] * np.sin(u) * np.sin(v) + y0
    z = p["r"] * np.cos(v) + z0
    
    fig.add_trace(go.Surface(x=x, y=y, z=z,
        surfacecolor=np.sin(v) if name=="Earth" else np.ones_like(v),
        colorscale=p["color"], opacity=0.95 if is_focus else 0.78, name=name))
    
    # Swarm nodes - SAFEGUARDED
    if is_focus:
        df = dfs[name]
        idx = min(int(days/10), len(df)-1)
        nodes = int(df["Nodes"].iloc[idx])
        
        # Robust node count calculation
        n_pts = max(80, min(int(nodes / 3e10 * 1600) + 120, 2800))
        
        np.random.seed(42)
        theta = np.random.uniform(0, 2*np.pi, n_pts)
        phi = np.random.uniform(0, np.pi, n_pts)
        rad = p["r"] * (1.04 + np.random.uniform(0, 0.08, n_pts))
        
        xs = rad * np.sin(phi) * np.cos(theta) + x0
        ys = rad * np.sin(phi) * np.sin(theta) + y0
        zs = rad * np.cos(phi) + z0
        
        fig.add_trace(go.Scatter3d(x=xs, y=ys, z=zs, mode='markers',
            marker=dict(size=2.1, color='#00ff9d', opacity=0.92), name=f"{name} Swarm"))

# Asteroid Field
np.random.seed(123)
ast_count = 720
ast_angle = np.random.uniform(0, 2*np.pi, ast_count)
ast_dist = np.random.normal(6.2, 0.55, ast_count)
fig.add_trace(go.Scatter3d(
    x=ast_dist * np.cos(ast_angle),
    y=ast_dist * np.sin(ast_angle),
    z=np.random.uniform(-0.9, 0.9, ast_count),
    mode='markers',
    marker=dict(size=1.1, color='#777777', opacity=0.65),
    name='Asteroid Field'
))

fig.update_layout(
    title="SWARMRAM SOLAR SYSTEM DEPLOYMENT",
    scene=dict(
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        zaxis=dict(visible=False),
        bgcolor="#05070f",
        camera=dict(eye=dict(x=3.2, y=4.1, z=3.8))
    ),
    height=820,
    margin=dict(l=0, r=0, b=10, t=60),
    paper_bgcolor="#0a0a0a",
    font=dict(family="Courier New", color="#00ff9d"),
    legend=dict(x=0.01, y=0.98, bgcolor="rgba(10,10,10,0.85)")
)

st.plotly_chart(fig, use_container_width=True)

# Telemetry
col1, col2, col3 = st.columns([2, 3, 2])
with col1:
    st.subheader("ACTIVE SWARMS")
    for p in focused:
        df = dfs[p]
        st.metric(p.upper(), f"{int(df['Nodes'].iloc[-1]):,} nodes", 
                 f"{df['Memory_EB'].iloc[-1]:.1f} EB")

with col2:
    st.subheader("GROWTH")
    full_df = pd.concat(dfs.values())
    st.plotly_chart(px.line(full_df, x="Day", y="Nodes", color="Planet", log_y=True), 
                   use_container_width=True)

with col3:
    st.subheader("STATUS")
    st.success("● All Swarms Positive Energy")
    st.info("● Replication Stable")
    st.caption(f"Day {days} | {datetime.now().strftime('%Y-%m-%d')}")

st.caption("SwarmRAM Mission Control v0.5.1 • Fixed • Ready for GitHub")
