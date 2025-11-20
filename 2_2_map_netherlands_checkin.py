import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from shapely.geometry import Point
from matplotlib.colors import LinearSegmentedColormap
import matplotlib.patches as mpatches
import numpy as np

print("Making Netherlands Map")

# ----------------------------------
# SETTINGS & COLOR GRADIENT
# ----------------------------------
custom_colors = ["#ffffff", "#70e2b1", "#003d20"]
green_gradient = LinearSegmentedColormap.from_list("GreenGradient", custom_colors)
MAX_BINS = 7   # clamp dynamic bins so they never explode

# ----------------------------------
# LOAD + CLEAN CHECK-IN DATA
# ----------------------------------
df = pd.read_csv("clean_data/clean_checkin_data.csv")
df = df.dropna(subset=["latitude", "longitude"])

# Exclude Amsterdam Centraal check-ins
city_is_ams = df["city"].astype("string").str.contains(r"\bamsterdam\b", case=False, na=False)
street_is_ams_central = (
    df["street"]
      .astype("string")
      .str.contains(r"\bamsterdam\s*[- ]?\s*centr(?:aal|al)\b", case=False, na=False)
)

exclude = city_is_ams & street_is_ams_central
df = df[~exclude]

# numeric coords
df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
df["latitude"]  = pd.to_numeric(df["latitude"], errors="coerce")
df = df.dropna(subset=["longitude", "latitude"])

# geometry
df["geometry"] = df.apply(lambda row: Point(row["longitude"], row["latitude"]), axis=1)
gdf_users = gpd.GeoDataFrame(df, geometry="geometry", crs="EPSG:4326")

# ----------------------------------
# LOAD MUNICIPALITIES (gemeente)
# ----------------------------------
regions = gpd.read_file("shapefile/WijkBuurtkaart_2025_v0.gpkg", layer="gemeenten_v0")
regions = regions.to_crs("EPSG:4326")

# ----------------------------------
# SPATIAL JOIN: USERS → MUNICIPALITY
# ----------------------------------
joined = gpd.sjoin(gdf_users, regions, predicate="within", how="inner")

# ----------------------------------
# COUNT USERS PER MUNICIPALITY
# ----------------------------------
if not joined.empty:
    user_counts = (
        joined.groupby("gm_code")
              .size()
              .reset_index(name="user_count")
    )
    total = user_counts["user_count"].sum()
    user_counts["percentage"] = (
        (user_counts["user_count"] / total * 100).round(2) if total > 0 else 0
    )
else:
    # No Dutch check-ins at all
    user_counts = pd.DataFrame(columns=["gm_code", "user_count", "percentage"])

regions = regions.merge(user_counts, on="gm_code", how="left")
regions[["user_count", "percentage"]] = regions[["user_count", "percentage"]].fillna(0)

# ----------------------------------
# BINNING LOGIC (SAFE)
# ----------------------------------
non_zero = regions["user_count"] > 0

if non_zero.any():
    max_count = regions.loc[non_zero, "user_count"].max()

    # Dynamic number of bins:
    #   min = at least 3 bins,
    #   max = MAX_BINS,
    #   scale based on user-count magnitude.
    number_of_bins = min(MAX_BINS, max(3, int(np.ceil(max_count / 10))))

    # Compute bin edges safely using pd.cut
    _, bin_edges_numeric = pd.cut(
        range(1, int(max_count) + 1),
        bins=number_of_bins,
        retbins=True
    )

    bin_edges = [0, 1] + list(bin_edges_numeric[1:])

else:
    # No municipality has users
    max_count = 0
    number_of_bins = 1
    bin_edges = [0, 1]

# ----------------------------------
# ASSIGNING BINS
# ----------------------------------
def assign_bin(value: float) -> int:
    if value == 0:
        return 0
    for i in range(1, len(bin_edges)):
        if bin_edges[i - 1] < value <= bin_edges[i]:
            return i
    return len(bin_edges) - 2

regions["bin"] = regions["user_count"].apply(assign_bin)

# ----------------------------------
# COLOR MAPPING
# ----------------------------------
color_bins = ["#cccccc"] + [
    green_gradient(i / max(1, number_of_bins)) for i in range(1, number_of_bins + 1)
]

regions["color"] = regions["bin"].clip(upper=number_of_bins).apply(
    lambda i: color_bins[int(i)]
)

# ----------------------------------
# PLOT MAP
# ----------------------------------
fig, ax = plt.subplots(figsize=(8.27, 4.72))
regions.plot(color=regions["color"], edgecolor="gray", linewidth=0.4, ax=ax)

# ----------------------------------
# LEGEND
# ----------------------------------
legend_patches = [mpatches.Patch(color=color_bins[0], label="0 users")]

if len(bin_edges) > 2:  # i.e., non-zero data exists
    for i in range(1, len(bin_edges) - 1):
        label = f"{int(bin_edges[i]) + 1} – {int(bin_edges[i + 1])}"
        legend_patches.append(mpatches.Patch(color=color_bins[i], label=label))

ax.legend(
    handles=legend_patches,
    title="N attendants",
    loc="upper left",
    bbox_to_anchor=(1.05, 1.0),
    borderaxespad=0.
)

ax.axis("off")
plt.tight_layout()

plt.savefig(
    "plots/check_in_plots/nl_user_density_map_gemeente_2.png",
    dpi=300,
    bbox_inches="tight"
)
plt.close(fig)

print("Netherlands map generated ✔")
