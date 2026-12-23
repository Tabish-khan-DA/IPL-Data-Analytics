"""Streamlit application shell: theme, brand, and page navigation.

This module contains presentation code only. It does not access data or APIs.
"""
import streamlit as st


def configure_page() -> None:
    """Set the browser page metadata and apply the retained visual theme."""
    st.set_page_config(
        page_title="IPL Intelligence",
        page_icon="🏏",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(
        "<style>\n@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');\n:root{\n --canvas:#dce5ee;--surface:#e8eef4;--surface-hi:#f5f8fb;--ink:#172538;--muted:#65758a;\n --line:rgba(255,255,255,.72);--accent:#315fe8;--accent-soft:#dce6ff;--teal:#20a7a0;\n --raised:8px 8px 18px rgba(112,130,151,.22),-8px -8px 18px rgba(255,255,255,.88);\n --raised-sm:4px 4px 10px rgba(112,130,151,.18),-4px -4px 10px rgba(255,255,255,.82);\n --inset:inset 3px 3px 7px rgba(112,130,151,.16),inset -3px -3px 7px rgba(255,255,255,.82);\n}\nhtml,body,[class*=\"css\"]{font-family:'DM Sans',sans-serif}\n.stApp{background:radial-gradient(ellipse at 15% 0%,#eef3f8 0%,transparent 38%),var(--canvas);color:var(--ink)}\n.block-container{max-width:1560px;padding:1.55rem 2.1rem 3rem}\nh1,h2,h3{font-family:'Manrope',sans-serif!important;letter-spacing:-.035em;color:var(--ink)!important}\nh1{font-size:2.05rem!important;font-weight:800!important;line-height:1.12!important}\nh2{font-size:1.2rem!important;font-weight:750!important;margin-top:1.1rem!important}\nh3{font-size:1rem!important;font-weight:700!important}\np,label,[data-testid=\"stCaptionContainer\"]{color:var(--muted)}\nheader[data-testid=\"stHeader\"]{background:transparent!important}\n[data-testid=\"stDecoration\"]{display:none}\n[data-testid=\"stSidebar\"]{background:var(--surface)!important;border-right:1px solid rgba(255,255,255,.75)!important;box-shadow:7px 0 22px rgba(74,91,112,.10)}\n[data-testid=\"stSidebar\"]>div{background:var(--surface)!important}\n[data-testid=\"stSidebar\"] *{color:var(--ink)}\n[data-testid=\"stSidebar\"] [data-testid=\"stMarkdownContainer\"] p{color:var(--muted)}\n[data-testid=\"stMetric\"]{\n background:var(--surface);border:1px solid var(--line);border-radius:18px;\n padding:17px 18px;box-shadow:var(--raised);min-height:112px\n}\n[data-testid=\"stMetricLabel\"]{color:var(--muted)!important;font-size:.7rem!important;font-weight:700;letter-spacing:.09em}\n[data-testid=\"stMetricValue\"]{font-family:'Manrope',sans-serif;color:var(--ink);font-size:1.8rem!important;font-weight:800}\n[data-testid=\"stMetricDelta\"]{font-size:.76rem!important}\ndiv[data-testid=\"stVerticalBlockBorderWrapper\"],div[data-testid=\"stExpander\"]{\n background:var(--surface);border:1px solid var(--line);border-radius:18px;box-shadow:var(--raised);padding:3px\n}\n[data-baseweb=\"select\"]>div,[data-baseweb=\"input\"]>div,[data-baseweb=\"textarea\"]>div{\n background:var(--surface)!important;border:1px solid rgba(255,255,255,.8)!important;\n border-radius:13px!important;min-height:42px;box-shadow:var(--inset)!important\n}\n[data-baseweb=\"select\"]>div:focus-within,[data-baseweb=\"input\"]>div:focus-within{\n border-color:var(--accent)!important;box-shadow:0 0 0 3px rgba(49,95,232,.12),var(--inset)!important\n}\n[data-baseweb=\"select\"] input,[data-baseweb=\"input\"] input{color:var(--ink)!important}\n[data-baseweb=\"popover\"] [role=\"listbox\"]{background:var(--surface-hi)!important;border:1px solid var(--line)!important;border-radius:14px!important;box-shadow:0 18px 42px rgba(42,58,79,.2)!important}\n[data-baseweb=\"popover\"] [role=\"option\"]{color:var(--ink)!important}\n[data-baseweb=\"popover\"] [role=\"option\"]:hover{background:var(--accent-soft)!important}\n.stButton>button{\n min-height:40px;border-radius:13px;border:1px solid rgba(255,255,255,.8);\n background:var(--surface);color:var(--ink);font-weight:650;box-shadow:var(--raised-sm);transition:all .16s ease\n}\n.stButton>button:hover{border-color:rgba(49,95,232,.35);color:var(--accent);background:var(--surface-hi);transform:translateY(-1px)}\n.stRadio [role=\"radiogroup\"]{gap:.35rem}\n.stRadio [role=\"radio\"]{border:1px solid transparent;border-radius:12px;padding:.5rem .8rem;background:transparent}\n.stRadio [role=\"radio\"][aria-checked=\"true\"]{background:var(--surface);border-color:rgba(255,255,255,.8);box-shadow:var(--raised-sm)}\n.stRadio [role=\"radio\"] p{font-weight:650;color:var(--ink)}\n.eyebrow{color:var(--accent);text-transform:uppercase;letter-spacing:.15em;font-size:.66rem;font-weight:800;margin-bottom:.4rem}\n.deck{color:var(--muted);font-size:.94rem;max-width:900px;line-height:1.55;margin:.2rem 0 1.15rem}\n.section-note{color:var(--muted);font-size:.82rem;margin-top:-.45rem;margin-bottom:.7rem}\n.insight{background:var(--surface);border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:14px;padding:14px 17px;color:var(--ink);margin:.55rem 0 1.1rem;box-shadow:var(--raised-sm)}\n.insight b{color:var(--accent)}\nhr{border-color:rgba(255,255,255,.72)}\n[data-testid=\"stDataFrame\"]{border:1px solid var(--line);border-radius:14px;overflow:hidden;box-shadow:var(--raised-sm)}\n[data-testid=\"stPlotlyChart\"]{background:var(--surface);border:1px solid var(--line);border-radius:18px;padding:8px 9px 3px;box-shadow:var(--raised);overflow:visible;min-width:0}\n[data-testid=\"stAlert\"]{border-radius:14px}\n.top-brand{display:flex;align-items:center;gap:11px;margin-bottom:1.1rem;padding:10px 9px}\n.brand-mark{width:38px;height:38px;border-radius:13px;background:linear-gradient(145deg,#416ff0,#2549c5);color:#fff;display:flex;align-items:center;justify-content:center;font-size:18px;font-weight:800;box-shadow:4px 4px 9px rgba(49,95,232,.25),-3px -3px 8px rgba(255,255,255,.7)}\n.brand-name{font-family:'Manrope',sans-serif;font-size:1.02rem;font-weight:800;letter-spacing:-.03em;color:var(--ink)}\n.brand-sub{font-size:.66rem;color:var(--muted);letter-spacing:.09em;text-transform:uppercase}\n[data-testid=\"stSidebar\"] [data-testid=\"stRadio\"] [role=\"radiogroup\"]{display:flex;flex-direction:column;gap:7px}\n[data-testid=\"stSidebar\"] [data-testid=\"stRadio\"] label{width:100%;padding:10px 12px;border:1px solid transparent;border-radius:13px;transition:all .16s ease}\n[data-testid=\"stSidebar\"] [data-testid=\"stRadio\"] label:has(input:checked){background:var(--surface);border-color:rgba(255,255,255,.8);box-shadow:var(--raised-sm)}\n[data-testid=\"stSidebar\"] [data-testid=\"stRadio\"] label:hover{background:var(--surface-hi)}\n.workspace-strip{display:flex;align-items:center;gap:10px;margin:0 0 1.2rem;padding:10px 15px;border:1px solid var(--line);border-radius:15px;background:var(--surface);box-shadow:var(--raised-sm);font-size:.7rem;letter-spacing:.1em;font-weight:700}\n.workspace-label{color:var(--muted)}.workspace-separator{color:var(--muted);opacity:.55}.workspace-current{color:var(--accent)}\n@media(prefers-reduced-motion:reduce){*{transition:none!important}}\n</style>",
        unsafe_allow_html=True,
    )


def render_navigation() -> str:
    """Render the persistent workspace navigation and return the selected page."""
    with st.sidebar:
        st.markdown(
            """
            <div class="top-brand">
              <div class="brand-mark">🏏</div>
              <div><div class="brand-name">IPL Intelligence</div>
              <div class="brand-sub">Analytics workspace</div></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("<div class='eyebrow'>WORKSPACES</div>", unsafe_allow_html=True)
        selected_page = st.radio(
            "PRIMARY NAVIGATION",
            ["Overview", "Team Analysis", "Player Analysis"],
            label_visibility="collapsed",
        )
    st.markdown(
        f"""
        <div class="workspace-strip">
          <span class="workspace-label">IPL INTELLIGENCE</span>
          <span class="workspace-separator">/</span>
          <span class="workspace-current">{selected_page.upper()}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    return selected_page
