# -*- coding: utf-8 -*-
"""
Bangladesh river network map in the style of the "Free Flowing Rivers" map
(Grill et al., 2019) - full stream network, line width and colour by river
size (average discharge), cream land, soft glowing coastline.

River data: HydroRIVERS v1.0 (Lehner & Grill 2013, www.hydrosheds.org)
  - Asia shapefile, 91 MB, downloaded ONCE on the first run.
  - Bangladesh is then cut out and saved as a small GeoPackage, so every
    later run starts from that file and takes only seconds.

Size classes (long-term average discharge, DIS_AV_CMS):
    Small        < 10 m3/s
    Medium       10 - 100 m3/s
    Large        100 - 1,000 m3/s
    Very Large   >= 1,000 m3/s

Requirements (Anaconda Prompt):
    conda install -c conda-forge "geopandas>=1.0" matplotlib

Run in Spyder with F5.
"""

import os
import time
import zipfile
import urllib.request
import geopandas as gpd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.legend_handler import HandlerBase
from matplotlib.lines import Line2D

# ---------------------------------------------------------------------------
# 1. SETTINGS - edit these
# ---------------------------------------------------------------------------
BASE_DIR     = os.path.dirname(os.path.abspath(__file__))   # this folder
DATA_DIR     = os.path.join(BASE_DIR, "data")     # inputs + download cache
OUT_DIR      = os.path.join(BASE_DIR, "outputs")  # finished maps
BOUNDARY_SHP = os.path.join(DATA_DIR, "gadm41_BGD_0.shp")
OUT_NAME     = "Bangladesh_river_network"

HYDRORIVERS_URL = ("https://data.hydrosheds.org/file/HydroRIVERS/"
                   "HydroRIVERS_v10_as_shp.zip")

PROJ_CRS = "EPSG:32646"            # WGS 84 / UTM zone 46N
BGD_BBOX = (87.8, 20.5, 92.9, 26.8)  # lon/lat box used to read only Bangladesh

# (label, min discharge m3/s, colour, line width) - drawn small -> very large
CLASSES = [
    ("Small",      0,    "#a8d8ee", 0.25),
    ("Medium",     10,   "#4aa8dc", 0.6),
    ("Large",      100,  "#2a5fc0", 1.2),
    ("Very Large", 1000, "#141f78", 2.2),
]

# Drop the tiniest streams for a cleaner map (0 = keep everything).
MIN_DISCHARGE = 0.5               # m3/s

LAND_COLOR = "#f6f1e6"
GLOW_COLOR = "#9fd6e6"
DPI        = 600

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)
if not os.path.exists(BOUNDARY_SHP):
    raise SystemExit(f"Boundary shapefile not found:\n   {BOUNDARY_SHP}\n"
                     "Download the Bangladesh shapefile from https://gadm.org "
                     "and put the gadm41_BGD_0.* files in the data folder.")
t0 = time.time()

# ---------------------------------------------------------------------------
# 2. BOUNDARY
# ---------------------------------------------------------------------------
print("Reading boundary ...")
b = gpd.read_file(BOUNDARY_SHP)
if b.crs is None:
    b = b.set_crs("EPSG:4326")
bgd_geom = b.to_crs(PROJ_CRS).union_all().simplify(50)
bgd = gpd.GeoDataFrame(geometry=[bgd_geom], crs=PROJ_CRS)

# ---------------------------------------------------------------------------
# 3. RIVERS - download once, cut out Bangladesh once, then reuse
# ---------------------------------------------------------------------------
BGD_RIVERS = os.path.join(DATA_DIR, "HydroRIVERS_Bangladesh.gpkg")

if not os.path.exists(BGD_RIVERS):
    zip_path = os.path.join(DATA_DIR, "HydroRIVERS_v10_as_shp.zip")

    if not os.path.exists(zip_path):
        print("Downloading HydroRIVERS Asia (91 MB, one time only) ...")

        # The server rejects Python's default user agent (HTTP 403),
        # so identify as a normal web browser.
        headers = {
            "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                           "AppleWebKit/537.36 (KHTML, like Gecko) "
                           "Chrome/124.0 Safari/537.36"),
            "Accept": "*/*",
            "Referer": "https://www.hydrosheds.org/products/hydrorivers",
        }
        try:
            req = urllib.request.Request(HYDRORIVERS_URL, headers=headers)
            with urllib.request.urlopen(req, timeout=60) as r, \
                    open(zip_path + ".part", "wb") as f:
                total = int(r.headers.get("Content-Length", 0))
                done, next_report = 0, 0
                while True:
                    chunk = r.read(1024 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
                    done += len(chunk)
                    if done >= next_report:
                        print(f"   {done / 1e6:6.1f} / {total / 1e6:.1f} MB")
                        next_report += 10e6
            os.replace(zip_path + ".part", zip_path)
        except Exception as e:
            raise SystemExit(
                f"\nDownload failed ({e}).\nDownload this file in your browser:"
                f"\n   {HYDRORIVERS_URL}\nand save it (do not unzip) as:"
                f"\n   {zip_path}\nthen run the script again.")

    print("Extracting ...")
    with zipfile.ZipFile(zip_path) as z:
        members = [m for m in z.namelist()
                   if m.lower().endswith((".shp", ".shx", ".dbf", ".prj"))]
        z.extractall(DATA_DIR, members)
    asia_shp = os.path.join(DATA_DIR, [m for m in members
                                       if m.lower().endswith(".shp")][0])

    print("Reading Bangladesh part of the Asia river network ...")
    cols = ["HYRIV_ID", "DIS_AV_CMS", "ORD_FLOW", "UPLAND_SKM", "LENGTH_KM"]
    try:
        riv = gpd.read_file(asia_shp, bbox=BGD_BBOX, columns=cols)
    except TypeError:                          # older geopandas / fiona
        riv = gpd.read_file(asia_shp, bbox=BGD_BBOX)
    if riv.crs is None:
        riv = riv.set_crs("EPSG:4326")

    # Clip to Bangladesh (with a small buffer so rivers reach the coast)
    riv = riv.to_crs(PROJ_CRS)
    clip_poly = bgd_geom.buffer(2000).simplify(200)
    riv = riv[riv.intersects(clip_poly)]
    riv = gpd.clip(riv, clip_poly)
    riv = riv[~riv.geometry.is_empty]
    riv.to_file(BGD_RIVERS, driver="GPKG")
    print(f"  saved Bangladesh rivers -> {BGD_RIVERS}")
    print("  (you can now delete the Asia zip and shapefile in the data "
          "folder to free ~300 MB)")

print("Loading Bangladesh rivers ...")
riv = gpd.read_file(BGD_RIVERS).to_crs(PROJ_CRS)
riv = riv[riv["DIS_AV_CMS"] >= MIN_DISCHARGE]
print(f"  {len(riv):,} river reaches")

# Assign size class
edges = [c[1] for c in CLASSES] + [np.inf]
riv["size_class"] = None
for (label, lo, _, _), hi in zip(CLASSES, edges[1:]):
    riv.loc[(riv["DIS_AV_CMS"] >= lo) & (riv["DIS_AV_CMS"] < hi),
            "size_class"] = label
print(riv["size_class"].value_counts().reindex([c[0] for c in CLASSES]))

# ---------------------------------------------------------------------------
# 4. PLOT
# ---------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(9, 11), facecolor="white")
ax.set_facecolor("white")

xmin, ymin, xmax, ymax = bgd.total_bounds
pad = 0.06 * max(xmax - xmin, ymax - ymin)
ax.set_xlim(xmin - pad, xmax + pad)
ax.set_ylim(ymin - pad, ymax + pad)

# Land with soft glow
for w, a in [(24, 0.05), (15, 0.08), (9, 0.12), (4.5, 0.18), (1.8, 0.35)]:
    bgd.boundary.plot(ax=ax, color=GLOW_COLOR, linewidth=w, alpha=a,
                      zorder=2, capstyle="round", joinstyle="round")
bgd.plot(ax=ax, color=LAND_COLOR, edgecolor="none", zorder=3)

# Rivers: soft halo under the bigger rivers, then each class small -> large
for label, _, color, lw in CLASSES:
    sub = riv[riv["size_class"] == label]
    if sub.empty:
        continue
    if lw >= 1.0:
        sub.plot(ax=ax, color="#cfe9f5", linewidth=lw + 1.4, alpha=0.6,
                 zorder=4, capstyle="round", joinstyle="round")
    sub.plot(ax=ax, color=color, linewidth=lw, zorder=5,
             capstyle="round", joinstyle="round")


# ---- Legend with wavy river symbols ----
class WavyHandler(HandlerBase):
    def create_artists(self, legend, orig, xd, yd, width, height,
                       fontsize, trans):
        x = np.linspace(0, width, 60)
        y = height / 2 + height * 0.32 * np.sin(x / width * 3 * np.pi)
        return [Line2D(x - xd, y - yd, color=orig.get_color(),
                       linewidth=orig.get_linewidth(),
                       solid_capstyle="round", transform=trans)]


handles = [Line2D([], [], color=c, linewidth=1.2 + 1.1 * i)
           for i, (_, _, c, _) in enumerate(CLASSES)]
labels = ["Small  (<10 m³/s)", "Medium  (10–100 m³/s)",
          "Large  (100–1,000 m³/s)", "Very Large  (≥1,000 m³/s)"]
leg = ax.legend(handles, labels, handler_map={Line2D: WavyHandler()},
                title="Rivers (by size)", loc="lower left",
                bbox_to_anchor=(0.0, 0.02), frameon=False, fontsize=10,
                title_fontsize=11, handlelength=2.6, handleheight=1.4,
                labelspacing=0.9, alignment="left")
leg.get_title().set_fontweight("bold")

# ---- Title and source ----
ax.text(0.98, 0.98, "Rivers of Bangladesh", transform=ax.transAxes,
        ha="right", va="top", fontsize=18, fontweight="bold", color="#1b1b1b")
ax.text(0.98, 0.945, "River network by long-term average discharge",
        transform=ax.transAxes, ha="right", va="top", fontsize=10.5,
        color="#555555")

# ---- Scale bar (100 km) ----
x0 = ax.get_xlim()[1] - pad - 100_000
y0 = ax.get_ylim()[0] + pad * 1.3
for i in range(4):
    ax.add_patch(plt.Rectangle((x0 + i * 25_000, y0), 25_000, 3_000,
                               facecolor="#333333" if i % 2 == 0 else "white",
                               edgecolor="#333333", linewidth=0.6, zorder=6))
for d in (0, 50, 100):
    ax.text(x0 + d * 1000, y0 + 6_000, f"{d}", ha="center", va="bottom",
            fontsize=8, color="#333333", zorder=6)
ax.text(x0 + 106_000, y0 + 1_500, "km", ha="left", va="center",
        fontsize=8, color="#333333", zorder=6)

# ---- North arrow ----
nx, ny = ax.get_xlim()[1] - pad * 0.7, y0 + 45_000
ax.annotate("", xy=(nx, ny + 28_000), xytext=(nx, ny),
            arrowprops=dict(arrowstyle="-|>", color="#333333", lw=1.2),
            zorder=6)
ax.text(nx, ny + 32_000, "N", ha="center", va="bottom", fontsize=11,
        fontweight="bold", color="#333333", zorder=6)

ax.text(0.98, 0.005,
        "Data: HydroRIVERS v1.0 (Lehner & Grill, 2013); boundary: GADM 4.1\n"
        "Projection: WGS 84 / UTM zone 46N",
        transform=ax.transAxes, ha="right", va="bottom", fontsize=7,
        color="#888888", linespacing=1.4)

ax.set_axis_off()
plt.tight_layout()

png = os.path.join(OUT_DIR, OUT_NAME + ".png")
pdf = os.path.join(OUT_DIR, OUT_NAME + ".pdf")
fig.savefig(png, dpi=DPI, bbox_inches="tight", facecolor="white")
fig.savefig(pdf, bbox_inches="tight", facecolor="white")
plt.show()

print(f"\nDone in {time.time() - t0:.0f} s. Saved:\n   {png}\n   {pdf}")