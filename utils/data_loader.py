"""
Spectral data loader and parser.

Filename formats supported:
  {MINERAL}_{min}_{max}_{angle}_DN00000_reflectance.txt   e.g. OLV_10_15_i20e0
  {MINERAL}_M{n}_{angle}_DN00000_reflectance.txt          e.g. ILM_M10_i20e0    (<10um)
  {MINERAL}_P{n}_{angle}_DN00000_reflectance.txt          e.g. ILM_P74_i30e45   (>74um)

Angle formats:
  i{inc}e{emi}    e.g. i20e0    -> incidence=20, emission=0
  i{inc}eM{emi}   e.g. i20eM15 -> incidence=20, emission=-15

All mineral codes, grain sizes, and angles are auto-detected from filenames.
No values are hard-coded.
"""

import os
import re
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Optional, List, Tuple, Dict

# Known mineral names (extensible — unknown codes display as-is)
MINERAL_NAMES = {
    'OLV': 'Olivine',
    'PLG': 'Plagioclase',
    'PYX': 'Pyroxene',
    'ILM': 'Ilmenite',
}

# Color palette (auto-cycles for unknown minerals)
_PALETTE = ['#58a6ff', '#3fb950', '#f0883e', '#bc8cff',
            '#f778ba', '#79c0ff', '#56d364', '#e3b341']


def get_mineral_color(mineral, all_minerals):
    """Get a consistent color for a mineral code."""
    try:
        idx = sorted(all_minerals).index(mineral)
    except ValueError:
        idx = 0
    return _PALETTE[idx % len(_PALETTE)]


def parse_filename(filename):
    """Parse a spectral filename into metadata dict, or return None."""
    # Pattern 1: range grain size
    m = re.match(
        r'^([A-Z]+)_(\d+)_(\d+)_(i\d+eM?\d+)_DN\d+_reflectance\.txt$',
        filename,
    )
    if m:
        mineral = m.group(1)
        g_min, g_max = int(m.group(2)), int(m.group(3))
        angle_str = m.group(4)
        grain_size = '{}-{}\u03bcm'.format(g_min, g_max)
        grain_sort = g_min
    else:
        # Pattern 2: M prefix (<N um)
        m = re.match(
            r'^([A-Z]+)_M(\d+)_(i\d+eM?\d+)_DN\d+_reflectance\.txt$',
            filename,
        )
        if m:
            mineral = m.group(1)
            g_val = int(m.group(2))
            angle_str = m.group(3)
            grain_size = '<{}\u03bcm'.format(g_val)
            g_min, g_max = 0, g_val
            grain_sort = -1
        else:
            # Pattern 3: P prefix (>N um)
            m = re.match(
                r'^([A-Z]+)_P(\d+)_(i\d+eM?\d+)_DN\d+_reflectance\.txt$',
                filename,
            )
            if m:
                mineral = m.group(1)
                g_val = int(m.group(2))
                angle_str = m.group(3)
                grain_size = '>{}\u03bcm'.format(g_val)
                g_min, g_max = g_val, 99999
                grain_sort = g_val + 10000
            else:
                return None

    # Parse angle
    am = re.match(r'i(\d+)e(M?)(\d+)', angle_str)
    if not am:
        return None
    incidence = int(am.group(1))
    emission = int(am.group(3))
    if am.group(2) == 'M':
        emission = -emission

    return {
        'mineral': mineral,
        'mineral_name': MINERAL_NAMES.get(mineral, mineral),
        'grain_size': grain_size,
        'grain_min': g_min,
        'grain_max': g_max,
        'grain_sort': grain_sort,
        'incidence': incidence,
        'emission': emission,
        'angle_str': angle_str,
        'angle_label': 'i={}\u00b0 e={}\u00b0'.format(incidence, emission),
        'filename': filename,
    }


def load_spectrum(filepath):
    """Load a single spectrum file. Returns (wavelengths, reflectance)."""
    data = np.loadtxt(filepath, skiprows=1, delimiter='\t')
    return data[:, 0], data[:, 1]


def extract_spectral_features(wavelength, reflectance):
    """
    Extract key spectral features from a reflectance spectrum.
    Returns dict with band centers, band depths, spectral slopes, etc.
    """
    features = {}

    # --- Spectral slopes ---
    # Visible slope (450-750nm)
    mask_vis = (wavelength >= 450) & (wavelength <= 750)
    if mask_vis.sum() > 10:
        wl_v, ref_v = wavelength[mask_vis], reflectance[mask_vis]
        slope_vis = (ref_v[-1] - ref_v[0]) / (wl_v[-1] - wl_v[0])
        features['vis_slope'] = slope_vis * 1000  # per 1000nm

    # NIR slope (1000-1500nm)
    mask_nir = (wavelength >= 1000) & (wavelength <= 1500)
    if mask_nir.sum() > 10:
        wl_n, ref_n = wavelength[mask_nir], reflectance[mask_nir]
        slope_nir = (ref_n[-1] - ref_n[0]) / (wl_n[-1] - wl_n[0])
        features['nir_slope'] = slope_nir * 1000

    # --- 1um absorption band (~850-1100nm) ---
    mask_1um = (wavelength >= 850) & (wavelength <= 1100)
    if mask_1um.sum() > 10:
        wl_1, ref_1 = wavelength[mask_1um], reflectance[mask_1um]
        min_idx = np.argmin(ref_1)
        band_center_1 = wl_1[min_idx]
        band_min_1 = ref_1[min_idx]

        # Continuum: line from edges
        cont_start = ref_1[0]
        cont_end = ref_1[-1]
        continuum = cont_start + (cont_end - cont_start) * (wl_1 - wl_1[0]) / (wl_1[-1] - wl_1[0])
        cont_at_min = continuum[min_idx]

        band_depth_1 = 1.0 - (band_min_1 / cont_at_min) if cont_at_min > 0 else 0.0

        features['band1_center'] = band_center_1
        features['band1_depth'] = band_depth_1

    # --- 2um absorption band (~1700-2300nm) ---
    mask_2um = (wavelength >= 1700) & (wavelength <= 2300)
    if mask_2um.sum() > 10:
        wl_2, ref_2 = wavelength[mask_2um], reflectance[mask_2um]
        min_idx = np.argmin(ref_2)
        band_center_2 = wl_2[min_idx]
        band_min_2 = ref_2[min_idx]

        cont_start = ref_2[0]
        cont_end = ref_2[-1]
        continuum = cont_start + (cont_end - cont_start) * (wl_2 - wl_2[0]) / (wl_2[-1] - wl_2[0])
        cont_at_min = continuum[min_idx]

        band_depth_2 = 1.0 - (band_min_2 / cont_at_min) if cont_at_min > 0 else 0.0

        features['band2_center'] = band_center_2
        features['band2_depth'] = band_depth_2

    # --- Overall reflectance stats ---
    features['ref_mean'] = float(np.mean(reflectance))
    features['ref_max'] = float(np.max(reflectance))
    features['ref_min'] = float(np.min(reflectance))

    # Reflectance at key wavelengths
    for key_wl in [550, 750, 950, 1050, 1500, 2000]:
        idx = np.argmin(np.abs(wavelength - key_wl))
        features['ref_{}nm'.format(key_wl)] = float(reflectance[idx])

    return features


class SpectralDatabase:
    """Manages a directory of spectral text files."""

    def __init__(self, data_dir):
        self.data_dir = Path(data_dir)
        self.index = self._build_index()

    def _build_index(self):
        records = []
        for f in sorted(self.data_dir.glob('*.txt')):
            info = parse_filename(f.name)
            if info:
                info['filepath'] = str(f)
                records.append(info)
        if not records:
            return pd.DataFrame()
        df = pd.DataFrame(records)
        df = df.sort_values(
            ['mineral', 'grain_sort', 'incidence', 'emission']
        ).reset_index(drop=True)
        return df

    @property
    def minerals(self):
        if self.index.empty:
            return []
        return sorted(self.index['mineral'].unique().tolist())

    @property
    def grain_sizes(self):
        if self.index.empty:
            return []
        return (self.index.drop_duplicates('grain_size')
                .sort_values('grain_sort')['grain_size'].tolist())

    @property
    def incidence_angles(self):
        if self.index.empty:
            return []
        return sorted(self.index['incidence'].unique().tolist())

    @property
    def emission_angles(self):
        if self.index.empty:
            return []
        return sorted(self.index['emission'].unique().tolist())

    def query(self, minerals=None, grain_sizes=None,
              incidence=None, emission=None):
        mask = pd.Series([True] * len(self.index))
        if minerals:
            mask &= self.index['mineral'].isin(minerals)
        if grain_sizes:
            mask &= self.index['grain_size'].isin(grain_sizes)
        if incidence is not None:
            if isinstance(incidence, list):
                mask &= self.index['incidence'].isin(incidence)
            else:
                mask &= self.index['incidence'] == incidence
        if emission is not None:
            if isinstance(emission, list):
                mask &= self.index['emission'].isin(emission)
            else:
                mask &= self.index['emission'] == emission
        return self.index[mask].reset_index(drop=True)

    def load_spectra(self, query_result):
        spectra = []
        all_minerals = self.minerals
        for _, row in query_result.iterrows():
            wl, ref = load_spectrum(row['filepath'])
            spectra.append({
                'wavelength': wl,
                'reflectance': ref,
                'label': '{} {} {}'.format(
                    row['mineral'], row['grain_size'], row['angle_label']),
                'mineral': row['mineral'],
                'grain_size': row['grain_size'],
                'angle_label': row['angle_label'],
                'color': get_mineral_color(row['mineral'], all_minerals),
            })
        return spectra

    @property
    def summary(self):
        if self.index.empty:
            return {'total': 0, 'minerals': 0, 'grain_sizes': 0, 'angles': 0}
        return {
            'total': len(self.index),
            'minerals': len(self.minerals),
            'grain_sizes': len(self.grain_sizes),
            'angles': len(
                self.index[['incidence', 'emission']].drop_duplicates()),
        }
