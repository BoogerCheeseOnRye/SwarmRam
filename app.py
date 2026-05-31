import streamlit as st
import plotly.graph_objects as go
import numpy as np
import pandas as pd
from datetime import datetime

st.set_page_config(page_title="SwarmRAM • Mission Control", layout="wide", page_icon="🛰️")

# Custom CSS for SpaceX-like dark HUD feel
st.markdown("""
<style>
    .stApp { background-color: #0a0a0a; color: #00ff9d; }
    .css-1d391kg { background-color: #111111; }
    h1, h2, h3 { font-family: 'Courier New', monospace; letter-spacing: 2px; }
    .metric-label { color: #aaaaaa; font-size: 0.9rem; }
</style>
""", unsafe_allow_html=True)

st.title("🛰️ SWARMRAM MISSION CONTROL")
st.markdown("**Distributed Swarm Intelligence • Solar System Scale**")

# Sidebar - Telemetry style
with st.sidebar:
    st.header("MISSION PARAMETERS")
    st.markdown("---")
    
    view_mode = st.radio("Focus", ["Single Planet", "Multi Planet"])
    planets_list = ["Earth", "Mars", "Moon", "Venus"]
    focused = st.multiselect("Swarm Active On", planets_list, default=["Earth", "Mars"])
    
    st.markdown("---")
    days = st.slider("MISSION ELAPSED TIME (days)", 0, 3650, 420, step=10)
    st.metric("UTC", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    col1, col2 = st.columns(2)
    with col1:
        M0 = st.number_input("Node Base Memory (GB)", value=32.0, step=4.0)
        r = st.number_input("Replication Rate", value=0.18, step=0.01)
    with col2:
        N0 = st.number_input("Initial Nodes", value=10000, step=1000)
        gamma = st.number_input("Energy Harvest γ", value=0.00065, format="%.5f")

# Simulation (same as before)
def run_simulation(planet):
    K = 8e12 if planet == "Earth" else 4.5e11 if planet == "Mars" else 2e11
    ef = 1.0 if planet == "Earth" else 0.42 if planet == "Mars" else 0.65
    t = np.arange(0, days + 1, 10)
    N = np.zeros(len(t)); N[0] = N0
    for i in range(1, len(t)):
        Eh = gamma * N[i-1] * ef * 1200
        dN = r * N[i-1] * (1 - N[i-1]/K) + gamma * Eh * N[i-1]
        N[i] = N[i-1] + dN * 10
    M = M0 * N * (0.82 + 0.18 * np.sqrt(N/K)) * (1 + 1.1 * np.log1p(0.45 * N * gamma))
    return pd.DataFrame({"Day": t, "Nodes": N.astype(int), "Memory_EB": M/1e9, "Planet": planet})

dfs = {p: run_simulation(p) for p in focused}

# Main 3D View with HUD feel
fig = go.Figure()

# Sun
fig.add_trace(go.Scatter3d(x=[0], y=[0], z=[0], mode='markers', marker=dict(size=22, color='#ffdd00', opacity=1), name='Sol'))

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
    res = 40 if is_focus else 22
    u = np.linspace(0, 2*np.pi, res)
    v = np.linspace(0, np.pi, res)
    u, v = np.meshgrid(u, v)
    x = p["r"] * np.cos(u) * np.sin(v) + x0
    y = p["r"] * np.sin(u) * np.sin(v) + y0
    z = p["r"] * np.cos(v) + z0
    
    fig.add_trace(go.Surface(x=x, y=y, z=z, surfacecolor=np.sin(v) if name=="Earth" else np.ones_like(v),
                           colorscale=p["color"], opacity=0.95 if is_focus else 0.75, name=name))
    
    if is_focus:
        df = dfs[name]
        idx = min(int(days/10), len(df)-1)
        nodes = int(df["Nodes"].iloc[idx])
        n_pts = min(int(nodes / 3e10 * 1600) + 180, 2500)
        np.random.seed(42)
        theta = np.random.uniform(0, 2*np.pi, n_pts)
        phi = np.random.uniform(0, np.pi, n_pts)
        rad = p["r"] * (1.04 + np.random.uniform(0, 0.08, n_pts))
        xs = rad * np.sin(phi) * np.cos(theta) + x0
        ys = rad * np.sin(phi) * np.sin(theta) + y0
        zs = rad * np.cos(phi) + z0
        fig.add_trace(go.Scatter3d(x=xs, y=ys, z=zs, mode='markers',
            marker=dict(size=2.1, color='#00ff9d', opacity=0.92), name=f"{name} Swarm"))

# Asteroids
ast_x = 6.2 * np.cos(np.random.uniform(0, 2*np.pi, 650)) + np.random.normal(0, 0.4, 650)
ast_y = 6.2 * np.sin(np.random.uniform(0, 2*np.pi, 650)) + np.random.normal(0, 0.4, 650)
fig.add_trace(go.Scatter3d(x=ast_x, y=ast_y, z=np.random.uniform(-0.8,0.8,650), mode='markers',
    marker=dict(size=1.1, color='#888888', opacity=0.65), name='Asteroid Field'))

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
    margin=dict(l=0,r=0,b=10,t=60),
    paper_bgcolor="#0a0a0a",
    font=dict(family="Courier New", color="#00ff9d"),
    legend=dict(x=0.01, y=0.98, bgcolor="rgba(10,10,10,0.8)")
)

st.plotly_chart(fig, use_container_width=True)

# Telemetry Panels (SpaceX style)
col1, col2, col3 = st.columns([2, 3, 2])

with col1:
    st.subheader("ACTIVE SWARMS")
    for p in focused:
        df = dfs[p]
        nodes = int(df["Nodes"].iloc[-1])
        mem = df["Memory_EB"].iloc[-1]
        st.metric(label=p.upper(), value=f"{nodes:,} nodes", delta=f"{mem:.1f} EB")

with col2:
    st.subheader("SYSTEM GROWTH")
    full_df = pd.concat(dfs.values())
    st.plotly_chart(px.line(full_df, x="Day", y="Nodes", color="Planet", log_y=True, 
                           title="Node Count (Log Scale)"), use_container_width=True)

with col3:
    st.subheader("MISSION STATUS")
    st.success("All swarms in positive energy state")
    st.info("Net replication stable")
    st.warning("Asteroid field navigation nominal")

st.caption("SwarmRAM Mission Control v0.5 • Inspired by SpaceX flight interfaces • Pure procedural • Fork & launch")
