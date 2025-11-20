import matplotlib.pyplot as plt
import pandas as pd
from geopy.geocoders import Nominatim
import time
from matplotlib import font_manager as fm
import os
import geopandas as gpd
import contextily as ctx
from shapely.geometry import Point
from PIL import Image

font_path = "fonts/BricolageGrotesque.ttf"

fm.fontManager.addfont(font_path)
plt.rcParams['font.family'] = fm.FontProperties(fname=font_path).get_name()
thin_font = fm.FontProperties(fname=font_path, weight='light')

print("printing script other geographic information")

clean_checkin_df = pd.read_csv("clean_data/clean_checkin_data.csv")

# --------------------------------------------------------------------
# FIX 1 — Normalize Antwerp variations robustly
# --------------------------------------------------------------------
clean_checkin_df["city"] = (
    clean_checkin_df["city"]
    .astype("string")
    .str.replace(r"\bantwerp\b", "Antwerpen", case=False, regex=True)
)

# --------------------------------------------------------------------
# FIX 2 — Exclude only Amsterdam Central Station check-ins
#        (matches NL map logic)
# --------------------------------------------------------------------
city = clean_checkin_df["city"].astype("string")
street = clean_checkin_df["street"].astype("string")

city_is_ams = city.str.contains(r"\bamsterdam\b", case=False, na=False)

street_is_ams_central = street.str.contains(
    r"\bamsterdam\s*[- ]?\s*centr(?:aal|al)\b",
    case=False,
    na=False
)

exclude = city_is_ams & street_is_ams_central

clean_checkin_df = clean_checkin_df[~exclude]

# --------------------------------------------------------------------
# FIX 3 — Remove blank / null city values for plotting
# --------------------------------------------------------------------
city = clean_checkin_df["city"].astype("string").replace("", pd.NA).dropna()

# --------------------------------------------------------------------
# TOP 10 CITY DISTRIBUTION
# --------------------------------------------------------------------
city_counts = (
    city.value_counts(normalize=True)
         .sort_values(ascending=False)
         .head(10) * 100
)

bar_color = "#bab6dd"

plt.figure(figsize=(7.5, 3))
bars = plt.barh(city_counts.index[::-1], city_counts.values[::-1], color=bar_color)

for spine in plt.gca().spines.values():
    spine.set_visible(False)

plt.tight_layout()

for bar in bars:
    width = bar.get_width()
    plt.text(
        width - 0.05,
        bar.get_y() + bar.get_height() / 2,
        f"{width:.1f}%",
        va='center',
        ha='right',
        color='black',
        fontsize=9,
        fontproperties=thin_font
    )

plt.xticks([])
plt.savefig("plots/check_in_plots/city_bar_chart.png", dpi=300, bbox_inches="tight", transparent=True)
plt.close()

# --------------------------------------------------------------------
# RADIUS MAP (TRAVEL DISTANCE)
# --------------------------------------------------------------------
event_df = pd.read_json("raw_data/raw_event_info.json")
event_lat = event_df.loc[0, "latitude"]
event_lon = event_df.loc[0, "longitude"]

avg_distance_km = round(clean_checkin_df["distance_km"].median(), 2)

event_gdf = gpd.GeoDataFrame(
    {"name": ["Event"]},
    geometry=[Point(event_lon, event_lat)],
    crs="EPSG:4326"
).to_crs(epsg=3857)

circle_gdf = event_gdf.buffer(avg_distance_km * 1000)

bounds = circle_gdf.total_bounds
x_center = (bounds[0] + bounds[2]) / 2
y_center = (bounds[1] + bounds[3]) / 2
buffer_factor = 2
x_range = (bounds[2] - bounds[0]) * buffer_factor
y_range = (bounds[3] - bounds[1]) * buffer_factor

xlim = (x_center - x_range / 2, x_center + x_range / 2)
ylim = (y_center - y_range / 2, y_center + y_range / 2)

fig, ax = plt.subplots(figsize=(10, 5))
circle_gdf.plot(ax=ax, alpha=0.3, color="#bab6dd")
event_gdf.plot(ax=ax, color="#4b0082", markersize=150)

ax.set_xlim(xlim)
ax.set_ylim(ylim)
ax.set_aspect("equal")

ctx.add_basemap(ax, source=ctx.providers.CartoDB.Positron)

ax.set_axis_off()
plt.subplots_adjust(left=0, right=1, top=1, bottom=0)

output_path = "plots/check_in_plots/avg_distance_map.png"
os.makedirs(os.path.dirname(output_path), exist_ok=True)
plt.savefig(output_path, dpi=300, bbox_inches="tight", pad_inches=0)
plt.close()

def crop_map_png(input_path, output_path, crop_width_px, crop_height_px, buffer_px=50):
    img = Image.open(input_path)
    w, h = img.size
    cx, cy = w // 2, h // 2

    left = max(cx - crop_width_px // 2 - buffer_px, 0)
    upper = max(cy - crop_height_px // 2 - buffer_px, 0)
    right = min(cx + crop_width_px // 2 + buffer_px, w)
    lower = min(cy + crop_height_px // 2 + buffer_px, h)

    img.crop((left, upper, right, lower)).save(output_path)

crop_map_png(
    "plots/check_in_plots/avg_distance_map.png",
    "plots/check_in_plots/avg_distance_map.png",
    crop_width_px=1200,
    crop_height_px=700,
    buffer_px=50
)

# --------------------------------------------------------------------
# COUNTRY DISTRIBUTION BAR
# --------------------------------------------------------------------
bar_color = "#bab6dd"
output_path = "plots/check_in_plots/country_attendance_bar.png"
os.makedirs(os.path.dirname(output_path), exist_ok=True)

country_counts = clean_checkin_df["country"].value_counts()
filtered_country_counts = country_counts[country_counts.index != "NL"]

top_4 = filtered_country_counts.head(4)
other = filtered_country_counts.iloc[4:].sum()

if other > 0:
    final_counts = pd.concat([top_4, pd.Series({"Other": other})])
else:
    final_counts = top_4

final_pct = final_counts / filtered_country_counts.sum() * 100

plt.figure(figsize=(3.5, 4))
plt.bar(final_pct.index, final_pct.values, color=bar_color)

plt.ylabel("% of Attendees", fontsize=12)
plt.xticks(rotation=45, ha="right", fontsize=11)
plt.yticks(fontsize=11)

for spine in plt.gca().spines.values():
    spine.set_visible(False)

plt.tight_layout()
plt.savefig(output_path, dpi=300)
plt.close()

# --------------------------------------------------------------------
# DISTANCE BOXPLOT
# --------------------------------------------------------------------
distance_data = clean_checkin_df["distance_km"].dropna()

mean = distance_data.mean()
std = distance_data.std()
upper_limit = mean + 3 * std

filtered_data = distance_data[(distance_data >= 0) & (distance_data <= upper_limit)]

fig, ax = plt.subplots(figsize=(7.2, 1.5), dpi=100)

ax.boxplot(
    filtered_data,
    vert=False,
    patch_artist=True,
    widths=0.5,
    boxprops=dict(facecolor='none', edgecolor='white'),
    whiskerprops=dict(color='white'),
    capprops=dict(color='white'),
    flierprops=dict(markerfacecolor='none', markeredgecolor='white', markersize=4),
    medianprops=dict(color='white')
)

ax.set_xlabel("Distance Travlled (km)", fontsize=9, color="white")
ax.tick_params(axis='x', colors='white', labelsize=8)
ax.set_yticks([])
ax.tick_params(axis='y', length=0)

for spine_name, spine in ax.spines.items():
    if spine_name == 'bottom':
        spine.set_color('white')
    else:
        spine.set_visible(False)

ax.set_facecolor('none')
fig.patch.set_alpha(0)

output_path = "plots/check_in_plots/distance_boxplot.png"
plt.tight_layout()
plt.savefig(output_path, transparent=True, bbox_inches='tight', pad_inches=0)
plt.close()

q1 = filtered_data.quantile(0.25)
q3 = filtered_data.quantile(0.75)

pd.DataFrame({
    "distance_q1": [q1],
    "distance_q3": [q3]
}).to_csv("clean_data/quartiles_distance.csv", index=False)
