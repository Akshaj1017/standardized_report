import pandas as pd
import matplotlib.pyplot as plt
from shapely.geometry import Point
import geopandas as gpd
from matplotlib.colors import LinearSegmentedColormap
import matplotlib.patches as mpatches

print("making belgium map")

# ----------------------------------
# SETTINGS & COLOR MAP
# ----------------------------------
custom_colors = ["#ffffff", "#70e2b1", "#003d20"]  # light mint → vivid green → very dark green
green_gradient = LinearSegmentedColormap.from_list("GreenGradient", custom_colors)
number_of_bins = 7

# ----------------------------------
# LOAD & CLEAN CHECK-IN DATA
# ----------------------------------
clean_checkin_df = pd.read_csv("clean_data/clean_checkin_data.csv")

# Ensure numeric coordinates
clean_checkin_df["longitude"] = pd.to_numeric(clean_checkin_df["longitude"], errors="coerce")
clean_checkin_df["latitude"] = pd.to_numeric(clean_checkin_df["latitude"], errors="coerce")
clean_checkin_df = clean_checkin_df.dropna(subset=["longitude", "latitude"])

# Create geometry and GeoDataFrame
clean_checkin_df["geometry"] = clean_checkin_df.apply(
    lambda row: Point(row["longitude"], row["latitude"]), axis=1
)
gdf_users = gpd.GeoDataFrame(clean_checkin_df, geometry="geometry", crs="EPSG:4326")

# ----------------------------------
# LOAD BELGIUM MUNICIPALITIES
# ----------------------------------
regions = gpd.read_file("shapefile/BELGIUM_-_Municipalities.geojson")
regions = regions.to_crs("EPSG:4326")  # match CRS

# ----------------------------------
# SPATIAL JOIN: USERS → MUNICIPALITY
# ----------------------------------
# If there are no Belgian visitors, this join may be empty — we handle that gracefully.
joined = gpd.sjoin(gdf_users, regions, predicate="within", how="inner")

# ----------------------------------
# COUNT USERS PER MUNICIPALITY
# ----------------------------------
if not joined.empty:
    user_counts = (
        joined.groupby("ADMUNADU")
        .size()
        .reset_index(name="user_count")
    )
    total = user_counts["user_count"].sum()
    if total > 0:
        user_counts["percentage"] = (user_counts["user_count"] / total * 100).round(2)
    else:
        user_counts["percentage"] = 0.0
else:
    # No users in Belgium at all
    user_counts = pd.DataFrame(columns=["ADMUNADU", "user_count", "percentage"])

# Merge counts into regions; missing = 0
regions = regions.merge(user_counts, on="ADMUNADU", how="left")
regions[["user_count", "percentage"]] = regions[["user_count", "percentage"]].fillna(0)

# ----------------------------------
# BINNING LOGIC WITH SAFE HANDLING
# ----------------------------------
non_zero = regions["user_count"] > 0

if non_zero.any():
    # There are some municipalities with users
    max_count = regions.loc[non_zero, "user_count"].max()

    # Create bin edges: 0 is separate, 1..max_count spread across number_of_bins bins
    # pd.cut is used just to compute nice bin edges
    # range(1, int(max_count)+1) is safe because max_count >= 1 here
    _, bin_edges_numeric = pd.cut(
        range(1, int(max_count) + 1),
        bins=number_of_bins,
        retbins=True
    )
    # bin_edges_numeric includes the full [min, ..., max]; we prepend 0–1 boundary
    bin_edges = [0, 1] + list(bin_edges_numeric[1:])

else:
    # No non-zero municipalities → only a "0 users" bin
    max_count = 0
    bin_edges = [0, 1]

def assign_bin(value: float) -> int:
    """Assign a municipality to a bin index based on user_count."""
    if value == 0:
        return 0
    # For non-zero bins, find where it falls in bin_edges
    for i in range(1, len(bin_edges)):
        if bin_edges[i - 1] < value <= bin_edges[i]:
            return i
    # Fallback: highest bin
    return len(bin_edges) - 2

regions["bin"] = regions["user_count"].apply(assign_bin)

# ----------------------------------
# COLOR MAPPING
# ----------------------------------
# First color for "0 users", then a gradient for non-zero bins
color_bins = ["#cccccc"] + [
    green_gradient(i / number_of_bins) for i in range(1, number_of_bins + 1)
]

regions["color"] = regions["bin"].clip(upper=number_of_bins).apply(
    lambda i: color_bins[int(i)]
)

# ----------------------------------
# PLOT MAP
# ----------------------------------
fig, ax = plt.subplots(figsize=(8.27, 4.72))  # ~A4 width in inches
regions.plot(color=regions["color"], edgecolor="gray", linewidth=0.4, ax=ax)

# ----------------------------------
# CUSTOM LEGEND
# ----------------------------------
legend_patches = [mpatches.Patch(color=color_bins[0], label="0 users")]

# If there are non-zero bins, add their ranges
if len(bin_edges) > 2:
    for i in range(1, len(bin_edges) - 1):
        label = f"{int(bin_edges[i]) + 1} – {int(bin_edges[i + 1])}"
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
    "plots/check_in_plots/be_user_density_map_municipal.png",
    dpi=300,
    bbox_inches="tight"
)
plt.close(fig)
