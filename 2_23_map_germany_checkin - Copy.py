import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from shapely.geometry import Point
from matplotlib.colors import LinearSegmentedColormap
import matplotlib.patches as mpatches
import numpy as np
import json
from shapely.geometry import shape

print("making germany map")

# ----------------------------------
# SETTINGS
# ----------------------------------
custom_colors = ["#ffffff", "#70e2b1", "#003d20"]   # white → mint → dark green
green_gradient = LinearSegmentedColormap.from_list("GreenGradient", custom_colors)
MAX_BINS = 7   # cap bins so legend doesn't explode

# ----------------------------------
# LOAD CHECK-IN DATA
# ----------------------------------
df = pd.read_csv("clean_data/clean_checkin_data.csv")

df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
df["latitude"]  = pd.to_numeric(df["latitude"], errors="coerce")
df = df.dropna(subset=["longitude", "latitude"])

# GeoDataFrame of users
df["geometry"] = df.apply(lambda r: Point(r["longitude"], r["latitude"]), axis=1)
gdf_users = gpd.GeoDataFrame(df, geometry="geometry", crs="EPSG:4326")

# ----------------------------------
# LOAD GERMAN MUNICIPALITIES (Gemeinde)
# ----------------------------------
with open("shapefile/georef-germany-gemeinde@public.geojson", "r", encoding="utf-8") as f:
    data = json.load(f)

records = []
for feat in data["features"]:
    props = feat["properties"].copy()
    geom = shape(feat["geometry"])

    # Flatten list fields like ["Gemeinde Bonn"] → "Gemeinde Bonn"
    for k, v in props.items():
        if isinstance(v, list) and len(v) > 0:
            props[k] = v[0]

    props["geometry"] = geom
    records.append(props)

regions = gpd.GeoDataFrame(records, crs="EPSG:4326")

# ----------------------------------
# SPATIAL JOIN USERS → MUNICIPALITIES
# ----------------------------------
joined = gpd.sjoin(gdf_users, regions, predicate="within", how="inner")

# ----------------------------------
# COUNT VISITORS PER REGION
# ----------------------------------
if not joined.empty:
    user_counts = (
        joined.groupby("krs_name")
              .size()
              .reset_index(name="user_count")
    )
else:
    # No check-ins in Germany at all
    user_counts = pd.DataFrame(columns=["krs_name", "user_count"])

regions = regions.merge(user_counts, on="krs_name", how="left").fillna(0)

# ----------------------------------
# SAFE BINNING
# ----------------------------------
non_zero = regions["user_count"] > 0

if non_zero.any():
    max_count = regions.loc[non_zero, "user_count"].max()

    # Dynamic bins: at least 3, at most MAX_BINS
    number_of_bins = min(MAX_BINS, max(3, int(np.ceil(max_count / 10))))

    # Build bin edges safely
    _, bins_numeric = pd.cut(
        range(1, int(max_count) + 1),
        bins=number_of_bins,
        retbins=True
    )

    bin_edges = [0, 1] + list(bins_numeric[1:])     # prepend the 0–1 edge

else:
    # All 0 → only one bin needed
    number_of_bins = 1
    bin_edges = [0, 1]

def assign_bin(v):
    if v == 0:
        return 0
    for i in range(1, len(bin_edges)):
        if bin_edges[i-1] < v <= bin_edges[i]:
            return i
    return len(bin_edges) - 2

regions["bin"] = regions["user_count"].apply(assign_bin)

# ----------------------------------
# COLORS
# ----------------------------------
color_bins = ["#cccccc"] + [
    green_gradient(i / max(1, number_of_bins))
    for i in range(1, number_of_bins + 1)
]

regions["color"] = regions["bin"].clip(upper=number_of_bins).apply(
    lambda i: color_bins[int(i)]
)

# ----------------------------------
# PLOT MAP
# ----------------------------------
fig, ax = plt.subplots(figsize=(8.27, 4.72))
regions.plot(color=regions["color"], edgecolor="none", ax=ax)

# Outline boundaries by district (krs_name)
try:
    borders = regions.dissolve(by="krs_name")
    borders.boundary.plot(ax=ax, color="gray", linewidth=0.4)
except:
    # fallback: skip dissolve if geometry invalid
    pass

# ----------------------------------
# LEGEND
# ----------------------------------
legend_patches = [mpatches.Patch(color=color_bins[0], label="0 users")]

if len(bin_edges) > 2:   # only add ranges if real bins exist
    for i in range(1, len(bin_edges) - 1):
        label = f"{int(bin_edges[i]) + 1} – {int(bin_edges[i+1])}"
        legend_patches.append(mpatches.Patch(color=color_bins[i], label=label))

ax.legend(
    handles=legend_patches,
    title="N attendants",
    loc="upper right",
    bbox_to_anchor=(1.25, 1)
)

ax.axis("off")
plt.tight_layout()

plt.savefig(
    "plots/check_in_plots/germany_user_density_map_municipal.png",
    dpi=300,
    bbox_inches="tight"
)
plt.close(fig)

print("Germany map generated ✔")
