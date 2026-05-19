# 🔭 Spectral Explorer

**月表矿物反射光谱数据库检索与可视化系统**

Lunar Mineral Reflectance Spectral Database — Search & Visualization

## 📖 项目简介

基于多角度反射光谱实测数据，构建的交互式光谱数据库检索与可视化 Web 系统。支持按矿物种类、粒径范围、观测几何角度进行多维筛选，并提供光谱曲线展示、粒径效应对比、光谱特征参数自动提取等功能。

### 数据概览

| 参数 | 规格 |
|------|------|
| 矿物种类 | 橄榄石 (OLV)、斜长石 (PLG)、辉石 (PYX)、钛铁矿 (ILM) |
| 粒径范围 | 6 种（<10μm, 10-15μm, 15-26μm, 26-38μm, 38-43μm, 43-74μm） |
| 入射角 | 20°, 30°, 45°, 55° |
| 出射角 | 43 种组合（含正/负出射角） |
| 波长范围 | 350 – 2500 nm（1nm 分辨率） |
| 光谱总数 | 1032 组 |
| 数据类型 | 绝对反射率（经定标板校准） |

> 系统自动从文件名解析所有参数，添加新矿物或新粒径格式无需修改代码。

## 🚀 快速开始

```bash
git clone https://github.com/ruiverse/spectral-explorer.git
cd spectral-explorer
pip install -r requirements.txt
streamlit run app.py
```

浏览器打开 `http://localhost:8501`。

## 🔧 功能模块

### 📈 光谱检索与可视化
按矿物 / 粒径 / 入射角 / 出射角多维筛选，Plotly 交互式光谱曲线，支持按矿物、粒径、角度着色。

### 🔥 角度热力图
固定矿物和粒径，在指定波长下可视化入射角 × 出射角反射率分布。

### 🧪 粒径效应对比
固定矿物和观测角度，一键对比不同粒径下的光谱变化——粒径增大通常降低反射率并加深吸收带。

### 🧬 光谱特征参数提取
自动计算：
- **1μm / 2μm 吸收带中心**（Band center）
- **吸收带深度**（Band depth）
- **VIS / NIR 光谱斜率**（Spectral slope）
- **关键波长反射率**（550, 750, 950, 1050, 1500, 2000 nm）

结果可导出为 CSV，适用于矿物分类与光谱分析研究。

### 📋 数据浏览器
文件级索引浏览与关键词搜索，支持单条光谱快速预览。

### 📥 批量导出
将筛选结果合并导出为 CSV 宽表格式。

## 📁 项目结构

```
spectral-explorer/
├── app.py                  # Streamlit 主应用
├── requirements.txt        # Python 依赖
├── .streamlit/
│   └── config.toml         # 主题配置（深色）
├── utils/
│   ├── data_loader.py      # 数据加载、解析、特征提取
│   └── plotting.py         # Plotly 可视化
└── data/
    └── sample_spectra/     # 光谱数据文件（.txt）
```

## 📊 数据格式

光谱文件为制表符分隔的文本文件，命名规则：

```
{矿物}_{粒径}_{角度}_DN00000_reflectance.txt
```

支持的粒径格式：
- `10_15` → 10-15μm（范围）
- `M10` → <10μm
- `P74` → >74μm

支持的角度格式：
- `i20e0` → 入射角 20°，出射角 0°
- `i20eM15` → 入射角 20°，出射角 -15°

文件内容（Tab 分隔，首行表头）：
```
Wavelength(nm)	Reflectance
350.0	0.565729
351.0	0.564190
...
2500.0	0.956192
```

## 🛠️ 技术栈

- **Python 3.9+**
- **Streamlit** — Web 应用框架
- **Plotly** — 交互式可视化
- **Pandas / NumPy** — 数据处理

## 📄 License

MIT

## 👤 Author

[@ruiverse](https://github.com/ruiverse)
