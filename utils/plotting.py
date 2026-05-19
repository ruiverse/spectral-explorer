"""
Spectral plotting module.
Plotly-based interactive charts with dark theme.
"""

import plotly.graph_objects as go
import numpy as np
from typing import List, Dict, Optional

from utils.data_loader import get_mineral_color, MINERAL_NAMES

# Dark theme constants
BG_COLOR = '#1a1f2e'
GRID_COLOR = '#2d3548'
TEXT_COLOR = '#94a3b8'
LABEL_COLOR = '#e2e8f0'

GRAIN_COLORS = ['#58a6ff', '#3fb950', '#f0883e', '#bc8cff',
                '#f778ba', '#79c0ff', '#56d364', '#e3b341']
ANGLE_COLORS = ['#58a6ff', '#3fb950', '#f0883e', '#bc8cff',
                '#f778ba', '#79c0ff', '#56d364', '#e3b341',
                '#ff7b72', '#ffa657', '#d2a8ff', '#a5d6ff']


def _dark_layout(fig, height=560):
    """Apply consistent dark theme to a plotly figure."""
    fig.update_layout(
        plot_bgcolor=BG_COLOR,
        paper_bgcolor=BG_COLOR,
        font_color=TEXT_COLOR,
        height=height,
        margin=dict(l=60, r=20, t=40, b=50),
        xaxis=dict(
            gridcolor=GRID_COLOR,
            zerolinecolor=GRID_COLOR,
            title_font_color=TEXT_COLOR,
            tickfont_color=TEXT_COLOR,
        ),
        yaxis=dict(
            gridcolor=GRID_COLOR,
            zerolinecolor=GRID_COLOR,
            title_font_color=TEXT_COLOR,
            tickfont_color=TEXT_COLOR,
        ),
        legend=dict(
            bgcolor='rgba(30,37,56,0.95)',
            font_color=LABEL_COLOR,
            bordercolor=GRID_COLOR,
            borderwidth=1,
            font_size=11,
        ),
        hovermode='x unified',
    )
    return fig


def create_spectrum_plot(
    spectra,
    title="",
    wavelength_range=None,
    show_legend=True,
    height=560,
    color_by='mineral',
):
    fig = go.Figure()

    unique_grains = list(dict.fromkeys(s['grain_size'] for s in spectra))
    unique_angles = list(dict.fromkeys(s['angle_label'] for s in spectra))

    for idx, spec in enumerate(spectra):
        wl = spec['wavelength']
        ref = spec['reflectance']

        if wavelength_range:
            mask = (wl >= wavelength_range[0]) & (wl <= wavelength_range[1])
            wl = wl[mask]
            ref = ref[mask]

        if color_by == 'mineral':
            color = spec['color']
        elif color_by == 'grain_size':
            gi = unique_grains.index(spec['grain_size']) if spec['grain_size'] in unique_grains else 0
            color = GRAIN_COLORS[gi % len(GRAIN_COLORS)]
        else:
            ai = unique_angles.index(spec['angle_label']) if spec['angle_label'] in unique_angles else 0
            color = ANGLE_COLORS[ai % len(ANGLE_COLORS)]

        fig.add_trace(go.Scatter(
            x=wl, y=ref,
            mode='lines',
            name=spec['label'],
            line=dict(color=color, width=1.5),
            hovertemplate=(
                '<b>%{fullData.name}</b><br>'
                '\u03bb: %{x:.0f} nm<br>'
                'R: %{y:.4f}'
                '<extra></extra>'
            ),
        ))

    fig.update_layout(
        xaxis_title='Wavelength (nm)',
        yaxis_title='Reflectance',
        showlegend=show_legend,
        xaxis_dtick=200,
    )

    if title:
        fig.update_layout(title=dict(text=title, font=dict(size=15, color=LABEL_COLOR)))

    return _dark_layout(fig, height)


def create_grain_comparison_plot(
    spectra_by_grain,
    mineral,
    angle_label,
    wavelength_range=None,
    height=560,
):
    """
    Create a grain-size effect comparison plot.
    spectra_by_grain: dict {grain_size_str: {'wavelength': arr, 'reflectance': arr}}
    """
    fig = go.Figure()

    for gi, (grain, data) in enumerate(spectra_by_grain.items()):
        wl = data['wavelength']
        ref = data['reflectance']

        if wavelength_range:
            mask = (wl >= wavelength_range[0]) & (wl <= wavelength_range[1])
            wl = wl[mask]
            ref = ref[mask]

        color = GRAIN_COLORS[gi % len(GRAIN_COLORS)]

        fig.add_trace(go.Scatter(
            x=wl, y=ref,
            mode='lines',
            name=grain,
            line=dict(color=color, width=2),
            hovertemplate=(
                '<b>{}</b><br>'.format(grain) +
                '\u03bb: %{x:.0f} nm<br>'
                'R: %{y:.4f}'
                '<extra></extra>'
            ),
        ))

    fig.update_layout(
        title=dict(
            text='{} \u00b7 {} \u00b7 Grain Size Effect'.format(
                MINERAL_NAMES.get(mineral, mineral), angle_label),
            font=dict(size=15, color=LABEL_COLOR),
        ),
        xaxis_title='Wavelength (nm)',
        yaxis_title='Reflectance',
        showlegend=True,
        xaxis_dtick=200,
    )

    return _dark_layout(fig, height)


def create_heatmap(db, mineral, grain_size, wavelength=750.0):
    result = db.query(minerals=[mineral], grain_sizes=[grain_size])

    if result.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="No data for this combination",
            xref="paper", yref="paper", x=0.5, y=0.5,
            showarrow=False, font=dict(size=16, color=TEXT_COLOR),
        )
        return _dark_layout(fig, 400)

    inc_angles = sorted(result['incidence'].unique())
    emi_angles = sorted(result['emission'].unique())

    matrix = np.full((len(inc_angles), len(emi_angles)), np.nan)

    for _, row in result.iterrows():
        spec_data = np.loadtxt(row['filepath'], skiprows=1, delimiter='\t')
        wl_idx = np.argmin(np.abs(spec_data[:, 0] - wavelength))
        ref_val = spec_data[wl_idx, 1]

        i_idx = inc_angles.index(row['incidence'])
        e_idx = emi_angles.index(row['emission'])
        matrix[i_idx, e_idx] = ref_val

    fig = go.Figure(data=go.Heatmap(
        z=matrix,
        x=['{}\u00b0'.format(a) for a in emi_angles],
        y=['{}\u00b0'.format(a) for a in inc_angles],
        colorscale='Viridis',
        colorbar=dict(
            title='Reflectance',
            titlefont=dict(color=TEXT_COLOR),
            tickfont=dict(color=TEXT_COLOR),
        ),
        hovertemplate=(
            'Incidence: %{y}<br>'
            'Emission: %{x}<br>'
            'Reflectance: %{z:.4f}'
            '<extra></extra>'
        ),
    ))

    mineral_name = MINERAL_NAMES.get(mineral, mineral)
    fig.update_layout(
        title=dict(
            text='{} \u00b7 {} \u00b7 \u03bb={} nm'.format(
                mineral_name, grain_size, int(wavelength)),
            font=dict(size=15, color=LABEL_COLOR),
        ),
        xaxis_title='Emission angle (\u00b0)',
        yaxis_title='Incidence angle (\u00b0)',
    )

    return _dark_layout(fig, 450)
