"""
Spectral Explorer
Lunar Mineral Reflectance Spectral Database
Compatible with Streamlit 1.12+ / Python 3.9+
"""

import streamlit as st
import numpy as np
import pandas as pd
import os
import io

from utils.data_loader import (
    SpectralDatabase, MINERAL_NAMES, load_spectrum, extract_spectral_features
)
from utils.plotting import (
    create_spectrum_plot, create_heatmap, create_grain_comparison_plot
)

st.set_page_config(page_title="Spectral Explorer", page_icon="\U0001f52d", layout="wide")

# ---- CSS ----
st.markdown("""
<style>
    .stApp { background-color: #1a1f2e; color: #e2e8f0; }
    header[data-testid="stHeader"] { background-color: #1a1f2e !important; }
    .stApp > header { background-color: #1a1f2e !important; }
    div[data-testid="stDecoration"] { display: none !important; }
    .stDeployButton { display: none !important; }
    section[data-testid="stSidebar"] { background-color: #1e2538; border-right: 1px solid #2d3548; }
    section[data-testid="stSidebar"] .block-container { padding-bottom: 100px; }
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] li { color: #e2e8f0 !important; }
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] h4 { color: #f1f5f9 !important; }
    section[data-testid="stSidebar"] strong { color: #60a5fa !important; }
    span[data-baseweb="tag"] { background-color: #334155 !important; color: #e2e8f0 !important; }
    .stat-card { background: linear-gradient(135deg, #1e2538 0%, #252d42 100%); border: 1px solid #2d3548; border-radius: 10px; padding: 18px 14px; text-align: center; }
    .stat-card .number { font-size: 28px; font-weight: 700; color: #60a5fa; line-height: 1.2; }
    .stat-card .label { font-size: 11px; color: #94a3b8; margin-top: 4px; }
    .hero-title { font-size: 30px; font-weight: 700; background: linear-gradient(90deg, #60a5fa, #a78bfa); -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin-bottom: 2px; }
    .hero-sub { color: #94a3b8; font-size: 13px; margin-bottom: 20px; }
    .muted { color: #94a3b8; font-size: 13px; }
    hr { border-color: #2d3548; }
    .stAlert > div { background-color: #1e2538; border-color: #2d3548; color: #e2e8f0; }
    .footer { text-align: center; color: #64748b; font-size: 11px; padding: 20px 0; }
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ---- Data ----
DATA_DIR = os.path.join(os.path.dirname(__file__), 'data', 'sample_spectra')

@st.cache(allow_output_mutation=True)
def load_database():
    return SpectralDatabase(DATA_DIR)

db = load_database()
info = db.summary

# ---- Session state ----
for k, v in [('module', 'chart'), ('searched', False),
             ('q_min', None), ('q_gs', None), ('q_inc', None), ('q_emi', None)]:
    if k not in st.session_state:
        st.session_state[k] = v

# ===========================================================
# SIDEBAR
# ===========================================================
with st.sidebar:
    st.markdown("### \U0001f52d Spectral Explorer")
    st.markdown("---")
    st.markdown("#### \U0001f50d \u7b5b\u9009\u6761\u4ef6")

    sel_minerals = st.multiselect(
        "\u77ff\u7269 Mineral", options=db.minerals, default=db.minerals[:1],
        format_func=lambda x: "{} ({})".format(x, MINERAL_NAMES.get(x, x)))
    sel_grains = st.multiselect(
        "\u7c92\u5f84 Grain Size", options=db.grain_sizes,
        default=db.grain_sizes[:1] if db.grain_sizes else [])
    sel_inc = st.multiselect(
        "\u5165\u5c04\u89d2 Incidence (\u00b0)", options=db.incidence_angles,
        default=db.incidence_angles[:1])
    sel_emi = st.multiselect(
        "\u51fa\u5c04\u89d2 Emission (\u00b0)", options=db.emission_angles,
        default=db.emission_angles[:1])

    # Search button - right aligned with spacing
    st.markdown("")
    st.markdown("")
    _, btn_col = st.columns([1, 1])
    with btn_col:
        if st.button("\U0001f4c8 \u5149\u8c31\u68c0\u7d22", key='search_btn'):
            st.session_state['searched'] = True
            st.session_state['module'] = 'chart'
            st.session_state['q_min'] = sel_minerals
            st.session_state['q_gs'] = sel_grains
            st.session_state['q_inc'] = sel_inc
            st.session_state['q_emi'] = sel_emi

    st.markdown("---")
    st.markdown("#### \u2699\ufe0f \u663e\u793a\u9009\u9879")
    wl_range = st.slider("\u6ce2\u957f\u8303\u56f4 (nm)", 350, 2500, (350, 2500), step=50)
    color_by = st.radio("\u7740\u8272\u65b9\u5f0f", ['mineral', 'grain_size', 'angle'],
        format_func=lambda x: {'mineral':'\u6309\u77ff\u7269','grain_size':'\u6309\u7c92\u5f84','angle':'\u6309\u89d2\u5ea6'}[x])
    st.markdown('<div style="height:60px"></div>', unsafe_allow_html=True)

# ===========================================================
# MAIN AREA - Header
# ===========================================================
st.markdown('<div class="hero-title">\U0001f52d \u6708\u8868\u77ff\u7269\u53cd\u5c04\u5149\u8c31\u6570\u636e\u5e93</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-sub">Lunar Mineral Reflectance Spectral Database \u00b7 \u591a\u7ef4\u68c0\u7d22\u4e0e\u4ea4\u4e92\u5f0f\u53ef\u89c6\u5316</div>', unsafe_allow_html=True)

c1, c2, c3, c4 = st.columns(4)
for col, val, lbl in [
    (c1, info['total'], '\u5149\u8c31\u603b\u6570 Total Spectra'),
    (c2, info['minerals'], '\u77ff\u7269\u79cd\u7c7b Minerals'),
    (c3, info['grain_sizes'], '\u7c92\u5f84\u89c4\u683c Grain Sizes'),
    (c4, info['angles'], '\u89d2\u5ea6\u7ec4\u5408 Angle Combos'),
]:
    with col:
        st.markdown('<div class="stat-card"><div class="number">{}</div><div class="label">{}</div></div>'.format(val, lbl), unsafe_allow_html=True)

st.markdown("---")

# ===========================================================
# Always visible: 5 module buttons + live match count
# ===========================================================
MODS = [
    ("heatmap", "\U0001f525", "\u89d2\u5ea6\u70ed\u529b\u56fe"),
    ("grain",   "\U0001f9ea", "\u7c92\u5f84\u5bf9\u6bd4"),
    ("features","\U0001f9ec", "\u7279\u5f81\u53c2\u6570"),
    ("browser", "\U0001f4cb", "\u6570\u636e\u6d4f\u89c8"),
    ("export",  "\U0001f4e5", "\u6279\u91cf\u5bfc\u51fa"),
]
nav_cols = st.columns(len(MODS))
for i, (key, icon, label) in enumerate(MODS):
    with nav_cols[i]:
        if st.button("{} {}".format(icon, label), key='mod_' + key):
            st.session_state['module'] = 'chart' if st.session_state['module'] == key else key

live_result = db.query(
    minerals=sel_minerals or None, grain_sizes=sel_grains or None,
    incidence=sel_inc or None, emission=sel_emi or None)
live_n = len(live_result)

if live_n == 0:
    st.warning("\u26a0\ufe0f \u5f53\u524d\u7b5b\u9009\u6761\u4ef6\u65e0\u5339\u914d\u6570\u636e\uff0c\u8bf7\u8c03\u6574\u540e\u70b9\u51fb\u5149\u8c31\u68c0\u7d22\u3002")
else:
    st.info("\U0001f50d \u5f53\u524d\u7b5b\u9009\u6761\u4ef6\u5339\u914d **{}** \u6761\u5149\u8c31".format(live_n))

module = st.session_state['module']
st.markdown("---")

# ===========================================================
# Content
# ===========================================================

# Helper: get saved query result
def get_search_result():
    return db.query(
        minerals=st.session_state['q_min'] or None,
        grain_sizes=st.session_state['q_gs'] or None,
        incidence=st.session_state['q_inc'] or None,
        emission=st.session_state['q_emi'] or None)

# Helper: safe default index
def safe_idx(lst, val):
    try:
        return lst.index(val)
    except (ValueError, IndexError, TypeError):
        return 0

# ---------- Chart (default) ----------
if module == "chart":
    if not st.session_state['searched']:
        st.markdown(
            '<p class="muted" style="text-align:center; padding:40px 0;">'
            '\u2190 \u8bf7\u8bbe\u7f6e\u7b5b\u9009\u6761\u4ef6\uff0c\u70b9\u51fb\u300c\U0001f4c8 \u5149\u8c31\u68c0\u7d22\u300d\u67e5\u770b\u5149\u8c31'
            '</p>', unsafe_allow_html=True)
    else:
        result = get_search_result()
        n = len(result)
        if n == 0:
            st.warning("\u68c0\u7d22\u65e0\u7ed3\u679c\uff0c\u8bf7\u8c03\u6574\u7b5b\u9009\u6761\u4ef6\u540e\u91cd\u65b0\u68c0\u7d22\u3002")
        else:
            display = result.head(50) if n > 50 else result
            spectra = db.load_spectra(display)
            m_str = ', '.join(st.session_state['q_min']) if st.session_state['q_min'] else '\u5168\u90e8'
            fig = create_spectrum_plot(spectra, title="\u53cd\u5c04\u5149\u8c31 \u00b7 {}".format(m_str),
                                       wavelength_range=wl_range, color_by=color_by, height=520)
            st.plotly_chart(fig, use_container_width=True)

            with st.expander("\U0001f4ca \u7edf\u8ba1\u4fe1\u606f"):
                rows = []
                for s in spectra:
                    mask = (s['wavelength'] >= wl_range[0]) & (s['wavelength'] <= wl_range[1])
                    r = s['reflectance'][mask]
                    rows.append({'\u6807\u7b7e': s['label'],
                        'Min': '{:.4f}'.format(r.min()), 'Max': '{:.4f}'.format(r.max()),
                        'Mean': '{:.4f}'.format(r.mean()), 'Std': '{:.4f}'.format(r.std())})
                st.dataframe(pd.DataFrame(rows))

# ---------- Heatmap ----------
elif module == "heatmap":
    st.markdown("##### \U0001f525 \u89d2\u5ea6-\u53cd\u5c04\u7387\u70ed\u529b\u56fe")
    st.markdown('<p class="muted">\u56fa\u5b9a\u77ff\u7269\u548c\u7c92\u5f84\uff0c\u67e5\u770b\u4e0d\u540c\u89d2\u5ea6\u7ec4\u5408\u7684\u53cd\u5c04\u7387\u5206\u5e03\u3002</p>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        hm_m = st.selectbox("\u77ff\u7269", db.minerals,
            index=safe_idx(db.minerals, (st.session_state['q_min'] or [None])[0]), key='hm_m')
    with c2:
        hm_g = st.selectbox("\u7c92\u5f84", db.grain_sizes,
            index=safe_idx(db.grain_sizes, (st.session_state['q_gs'] or [None])[0]), key='hm_g')
    with c3:
        hm_w = st.number_input("\u6ce2\u957f (nm)", 350, 2500, 750, 50, key='hm_w')
    if hm_m and hm_g:
        st.plotly_chart(create_heatmap(db, hm_m, hm_g, hm_w), use_container_width=True)

# ---------- Grain comparison ----------
elif module == "grain":
    st.markdown("##### \U0001f9ea \u7c92\u5f84\u6548\u5e94\u5bf9\u6bd4")
    st.markdown('<p class="muted">\u56fa\u5b9a\u77ff\u7269\u548c\u89d2\u5ea6\uff0c\u5bf9\u6bd4\u4e0d\u540c\u7c92\u5f84\u4e0b\u7684\u5149\u8c31\u3002</p>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        gc_m = st.selectbox("\u77ff\u7269", db.minerals,
            index=safe_idx(db.minerals, (st.session_state['q_min'] or [None])[0]), key='gc_m')
    with c2:
        gc_i = st.selectbox("\u5165\u5c04\u89d2", db.incidence_angles,
            index=safe_idx(db.incidence_angles, (st.session_state['q_inc'] or [None])[0]), key='gc_i')
    with c3:
        gc_e = st.selectbox("\u51fa\u5c04\u89d2", db.emission_angles,
            index=safe_idx(db.emission_angles, (st.session_state['q_emi'] or [None])[0]), key='gc_e')
    if gc_m:
        gr = db.query(minerals=[gc_m], incidence=[gc_i], emission=[gc_e])
        if gr.empty:
            st.warning("\u8be5\u77ff\u7269\u5728\u6b64\u89d2\u5ea6\u4e0b\u65e0\u6570\u636e\u3002")
        else:
            sbg = {}
            for _, row in gr.iterrows():
                wl, ref = load_spectrum(row['filepath'])
                sbg[row['grain_size']] = {'wavelength': wl, 'reflectance': ref}
            al = 'i={}\u00b0 e={}\u00b0'.format(gc_i, gc_e)
            st.plotly_chart(create_grain_comparison_plot(sbg, gc_m, al, wavelength_range=wl_range, height=520), use_container_width=True)
            st.markdown('<p class="muted">\u5171 {} \u79cd\u7c92\u5f84: {}</p>'.format(len(sbg), ', '.join(sbg.keys())), unsafe_allow_html=True)

# ---------- Features ----------
elif module == "features":
    st.markdown("##### \U0001f9ec \u5149\u8c31\u7279\u5f81\u53c2\u6570\u63d0\u53d6")
    st.markdown('<p class="muted">\u81ea\u52a8\u63d0\u53d6\u5438\u6536\u5e26\u4e2d\u5fc3\u3001\u5e26\u6df1\u5ea6\u3001\u5149\u8c31\u659c\u7387\u7b49\u53c2\u6570\u3002</p>', unsafe_allow_html=True)
    if live_n == 0:
        st.warning("\u5f53\u524d\u7b5b\u9009\u65e0\u5339\u914d\u6570\u636e\u3002")
    else:
        fr = live_result.head(100)
        if live_n > 100:
            st.warning("\u5339\u914d {} \u6761\uff0c\u53ea\u5206\u6790\u524d 100 \u6761\u3002".format(live_n))
        with st.spinner("\u5206\u6790\u4e2d..."):
            rows = []
            for _, row in fr.iterrows():
                wl, ref = load_spectrum(row['filepath'])
                f = extract_spectral_features(wl, ref)
                f['\u77ff\u7269'] = row['mineral']; f['\u7c92\u5f84'] = row['grain_size']; f['\u89d2\u5ea6'] = row['angle_label']
                rows.append(f)
            fd = pd.DataFrame(rows)
            mc = ['\u77ff\u7269', '\u7c92\u5f84', '\u89d2\u5ea6']
            fd = fd[mc + [c for c in fd.columns if c not in mc]]
            fd = fd.rename(columns={
                'band1_center':'1\u03bcm\u5e26\u4e2d\u5fc3(nm)','band1_depth':'1\u03bcm\u5e26\u6df1\u5ea6',
                'band2_center':'2\u03bcm\u5e26\u4e2d\u5fc3(nm)','band2_depth':'2\u03bcm\u5e26\u6df1\u5ea6',
                'vis_slope':'VIS\u659c\u7387','nir_slope':'NIR\u659c\u7387',
                'ref_mean':'\u5e73\u5747R','ref_max':'\u6700\u5927R','ref_min':'\u6700\u5c0fR',
                'ref_550nm':'R550','ref_750nm':'R750','ref_950nm':'R950',
                'ref_1050nm':'R1050','ref_1500nm':'R1500','ref_2000nm':'R2000'})
            for c in fd.columns:
                if fd[c].dtype in ['float64','float32']:
                    fd[c] = fd[c].round(4)
            st.dataframe(fd, height=400)
            buf = io.StringIO(); fd.to_csv(buf, index=False)
            st.download_button("\U0001f4e5 \u4e0b\u8f7d\u7279\u5f81\u53c2\u6570 CSV", buf.getvalue(), "spectral_features.csv", "text/csv")
            st.markdown('<p class="muted">\u5df2\u63d0\u53d6 {} \u6761\u5149\u8c31\u7684\u7279\u5f81\u53c2\u6570</p>'.format(len(fd)), unsafe_allow_html=True)

# ---------- Browser ----------
elif module == "browser":
    st.markdown("##### \U0001f4cb \u6570\u636e\u5e93\u7d22\u5f15\u6d4f\u89c8")
    df = db.index[['mineral','mineral_name','grain_size','angle_label','filename']].copy()
    df.columns = ['\u77ff\u7269\u4ee3\u7801','\u77ff\u7269\u540d\u79f0','\u7c92\u5f84','\u89c2\u6d4b\u89d2\u5ea6','\u6587\u4ef6\u540d']
    q = st.text_input("\U0001f50d \u641c\u7d22\u6587\u4ef6\u540d", placeholder="\u4f8b\u5982: OLV_10_15")
    if q:
        df = df[df['\u6587\u4ef6\u540d'].str.contains(q, case=False)]
    st.dataframe(df, height=400, width=None)
    # Force full width via CSS
    st.markdown('<style>.stDataFrame { width: 100% !important; } .stDataFrame > div { width: 100% !important; } .stDataFrame iframe { width: 100% !important; }</style>', unsafe_allow_html=True)
    st.caption("\u5171 {} \u6761\u8bb0\u5f55".format(len(df)))
    st.markdown("---")
    st.markdown("##### \U0001f50e \u5355\u6761\u5149\u8c31\u9884\u89c8")
    pf = st.selectbox("\u9009\u62e9\u6587\u4ef6", options=db.index['filename'].tolist(), key='pf')
    if pf:
        pr = db.index[db.index['filename'] == pf].iloc[0]
        wl, ref = load_spectrum(pr['filepath'])
        sp = [{'wavelength':wl,'reflectance':ref,
               'label':'{} {} {}'.format(pr['mineral'],pr['grain_size'],pr['angle_label']),
               'mineral':pr['mineral'],'grain_size':pr['grain_size'],
               'angle_label':pr['angle_label'],'color':'#60a5fa'}]
        st.plotly_chart(create_spectrum_plot(sp, height=380), use_container_width=True)

# ---------- Export ----------
elif module == "export":
    st.markdown("##### \U0001f4e5 \u6279\u91cf\u5bfc\u51fa\u5149\u8c31\u6570\u636e")
    st.markdown('<p class="muted">\u5c06\u5f53\u524d\u7b5b\u9009\u7ed3\u679c\u5408\u5e76\u5bfc\u51fa\u4e3aCSV\u3002</p>', unsafe_allow_html=True)
    st.info("\u5f53\u524d\u7b5b\u9009\u5339\u914d **{}** \u6761\u5149\u8c31".format(live_n))
    if live_n > 0 and st.button("\U0001f680 \u751f\u6210\u5bfc\u51fa\u6587\u4ef6", key='exp_btn'):
        with st.spinner("\u5408\u5e76\u4e2d..."):
            data = {}
            for _, row in live_result.iterrows():
                arr = np.loadtxt(row['filepath'], skiprows=1, delimiter='\t')
                col = "{}_{}_{}".format(row['mineral'], row['grain_size'], row['angle_str'])
                if 'Wavelength(nm)' not in data:
                    data['Wavelength(nm)'] = arr[:, 0]
                data[col] = arr[:, 1]
            edf = pd.DataFrame(data)
            buf = io.StringIO(); edf.to_csv(buf, index=False)
            st.download_button("\U0001f4e5 \u4e0b\u8f7dCSV", buf.getvalue(), "spectral_export.csv", "text/csv")
            st.success("\u2705 {} \u6761\u5149\u8c31\uff08{} \u00d7 {}\uff09".format(len(live_result), len(edf), len(edf.columns)))

# ---- Footer ----
st.markdown("---")
st.markdown('<div class="footer">\U0001f52d Spectral Explorer v1.0 \u00b7 \u6708\u8868\u77ff\u7269\u53cd\u5c04\u5149\u8c31\u6570\u636e\u5e93<br>Built with Streamlit + Plotly \u00b7 Data: \u7edd\u5bf9\u53cd\u5c04\u7387\uff08\u5b9a\u6807\u6821\u51c6\u540e\uff09</div>', unsafe_allow_html=True)
