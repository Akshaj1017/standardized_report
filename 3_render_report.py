import os
import pandas as pd
from jinja2 import Environment, FileSystemLoader
import webbrowser
import json


# ------------------------------------------
# 1. Define the context-building function
# ------------------------------------------
def generate_region_context(df, country_code, region_name, map_path):
    df_region = df[(df["country"] == country_code) & (df["deleted_at"].isna())]

    if not df_region["city"].dropna().empty:
        most_popular_city = df_region["city"].mode().iloc[0]
    else:
        most_popular_city = "Unknown"

    gender_counts = df_region["gender"].value_counts(normalize=True).round(2).to_dict()
    gender_distribution = ", ".join([f"{g}: {p * 100:.0f}%" for g, p in gender_counts.items()]) if gender_counts else "Unknown"
    female_pct = int(gender_counts.get("female", 0) * 100)
    male_pct = int(gender_counts.get("male", 0) * 100)

    average_age = round(df_region["age"].mean(), 1) if not df_region["age"].dropna().empty else "Unknown"
    attendee_count = len(df_region)
    avg_distance = round(df_region["distance_km"].mean(), 2)

    return {
        "big_title": "Check-In Overview",
        "small_title": f"Key Metrics from {region_name} Only",
        "attendee_count": attendee_count,
        "female_pct": female_pct,
        "male_pct": male_pct,
        "avg_age": average_age,
        "city_name": most_popular_city,
        "map_title": f"Map of Attendee Concentration – {region_name}",
        "map_path": map_path,
        "avg_distance": avg_distance,
    }

# ------------------------------------------
# 2. Load data and prepare context
# ------------------------------------------
df = pd.read_csv("data/clean_checkin_data.csv")

median_age = df["age"].median()
print(median_age)

# Belgium context (you can switch to "NL" if needed)
regions_context = [
    generate_region_context(
        df,
        country_code="BE",
        region_name="Belgium",
        map_path=os.path.abspath("plots/check_in_plots/be_user_density_map_municipal.png")
    ),
    generate_region_context(
        df,
        country_code="NL",
        region_name="Netherlands",
        map_path=os.path.abspath("plots/check_in_plots/nl_user_density_map_gemeente_2.png")
    ),
generate_region_context(
        df,
        country_code="DE",
        region_name="Germany",
        map_path=os.path.abspath("plots/check_in_plots/germany_user_density_map_municipal.png")
    )
]


def get_artist_plot_dict_by_country(directory="plots/artists_liked_country_level"):
    files = sorted([
        os.path.join(directory, f).replace("\\", "/")
        for f in os.listdir(directory)
        if f.endswith(".png")
    ])

    plot_dict = {}
    for path in files:
        filename = os.path.basename(path)
        # expected format: top_artists_{country}.png
        parts = filename.split("_")
        if len(parts) >= 3:
            country_code = parts[-1].replace(".png", "").lower()
            plot_dict[country_code] = path

    return plot_dict

def get_artist_plot_dict_by_age(directory="plots/artists_liked_by_age"):
    files = sorted([
        os.path.join(directory, f).replace("\\", "/")
        for f in os.listdir(directory)
        if f.endswith(".png")
    ])

    plot_dict = {}
    for path in files:
        filename = os.path.basename(path)
        # Expected format: top_artists_age_18–24.png
        name_part = filename.replace("top_artists_age_", "").replace(".png", "")
        clean_label = name_part.replace("â€“", "–").strip()  # replace bad en-dash
        plot_dict[clean_label] = path

    return plot_dict



artist_plot_age_dict = get_artist_plot_dict_by_age()


artist_plot_dict = get_artist_plot_dict_by_country()

event_df = pd.read_json("data/event_information.json")
print(event_df.columns)
event_dict = event_df.to_dict(orient='records')

cover_event = event_dict[0]  # or filter based on some logic

cover_context = {
    "company_name": cover_event.get("company_name", "Unknown Company"),
    "event_name": cover_event.get("event_name", "unknown-report"),
    "city": cover_event.get("city", "Unknown City"),
    "start": cover_event.get("start", "")
}

# Load most-added performances from JSON
with open("data/timetable_most_added.json", "r", encoding="utf-8") as f:
    timetable_data = json.load(f)

timetable_df = pd.DataFrame(timetable_data)
timetable_df = timetable_df.fillna("Unknown")


# Take top 10 performances by user-added count
top_10_added = (
    timetable_df.sort_values(by="user_added_event_to_calendar", ascending=False)
    .head(8)
    [["name", "area_name", "start", "user_added_event_to_calendar", "end"]]
    .to_dict(orient="records")
)

bottom_10_added = (
    timetable_df.sort_values(by="user_added_event_to_calendar", ascending=True)
    .head(8)
    [["name", "area_name", "start", "user_added_event_to_calendar", "end"]]
    .to_dict(orient="records")
)

print(bottom_10_added)

context = {
    "regions": regions_context,
    "event": cover_context,
    "artist_plot_dict": artist_plot_dict,
    "artist_plot_age_dict": artist_plot_age_dict,
    "top_added_performances": top_10_added,       # ✅ Already there
    "bottom_added_performances": bottom_10_added,   # ✅ NEW
    "median_age": median_age

}

print(context)


# ------------------------------------------
# 3. Render HTML using Jinja2
# ------------------------------------------
template_dir = os.getcwd()
env = Environment(loader=FileSystemLoader(template_dir))
template = env.get_template("templates/mother_backup2.html")

rendered_html = template.render(context)

output_html_path = "mother_is_done.html"
os.makedirs("output", exist_ok=True)

with open(output_html_path, "w", encoding="utf-8") as f:
    f.write(rendered_html)

# Optional: Open in browser
webbrowser.open('file://' + os.path.realpath(output_html_path))
