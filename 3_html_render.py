import os
import json
import asyncio
from datetime import datetime

import pandas as pd
from jinja2 import Environment, FileSystemLoader
from playwright.async_api import async_playwright
from PyPDF2 import PdfMerger

print("html render")

# ============================================================
# 1. REGION CONTEXT BUILDER
# ============================================================

def generate_region_context(df, country_code, region_name, map_path):
    """
    Build context for a specific country/region.
    Handles:
      - No rows at all for that country
      - All rows filtered out by Amsterdam Centraal logic
      - Missing/empty city, age, distance_km
    """
    # Slice for this country & not deleted
    df_region = df[(df["country"] == country_code) & (df["deleted_at"].isna())].copy()

    # If region has 0 check-ins → fall back to safe placeholders
    if df_region.empty:
        print(f"WARNING: No check-ins found for {region_name}. Using placeholder values.")
        return {
            "big_title": "Check-In Overview",
            "small_title": f"Key Metrics from {region_name} Only",
            "attendee_count": 0,
            "female_pct": 0,
            "male_pct": 0,
            "avg_age": "Unknown",
            "city_name": "Unknown",
            "map_title": f"Map of Attendee Concentration – {region_name}",
            "map_path": map_path,
            "avg_distance": "Unknown",
        }

    # Filter out Amsterdam Centraal–like entries (same logic as maps)
    city_is_ams = df_region["city"].astype("string").str.contains(
        r"\bamsterdam\b", case=False, na=False
    )
    street_has_central = df_region["street"].astype("string").str.contains(
        r"\bcentr(?:aal|al)\b", case=False, na=False
    )
    exclude = city_is_ams & street_has_central

    df_region_filtered = df_region.loc[~exclude].copy()

    # If everything got filtered out, fall back to unfiltered region
    if df_region_filtered.empty:
        print(
            f"WARNING: All {region_name} rows removed by Amsterdam filtering. "
            "Falling back to unfiltered region data."
        )
        df_region_filtered = df_region.copy()

    # Most popular city (safe)
    if df_region_filtered["city"].dropna().empty:
        most_popular_city = "Unknown"
    else:
        mode_city = df_region_filtered["city"].mode()
        most_popular_city = mode_city.iloc[0] if not mode_city.empty else "Unknown"

    # Gender distribution (safe)
    gender_counts = (
        df_region["gender"]
        .value_counts(normalize=True)
        .round(2)
        .to_dict()
    )
    female_pct = int(gender_counts.get("female", 0) * 100)
    male_pct = int(gender_counts.get("male", 0) * 100)

    # Average age (safe)
    avg_age = (
        round(df_region["age"].mean(), 1)
        if df_region["age"].dropna().size > 0
        else "Unknown"
    )

    # Average distance (safe)
    avg_distance = (
        round(df_region["distance_km"].mean(), 2)
        if df_region["distance_km"].dropna().size > 0
        else "Unknown"
    )

    attendee_count = len(df_region)

    return {
        "big_title": "Check-In Overview",
        "small_title": f"Key Metrics from {region_name} Only",
        "attendee_count": attendee_count,
        "female_pct": female_pct,
        "male_pct": male_pct,
        "avg_age": avg_age,
        "city_name": most_popular_city,
        "map_title": f"Map of Attendee Concentration – {region_name}",
        "map_path": map_path,
        "avg_distance": avg_distance,
    }


# ============================================================
# 2. LOAD DATA & BUILD CONTEXT
# ============================================================

# Main check-in data
df = pd.read_csv("clean_data/clean_checkin_data.csv")

median_age = df["age"].median()
print("Median age:", median_age)

# Age–gender processed data (for lowest/highest female:male ratio)
age_gender_df = pd.read_csv("clean_data/gender_age_processed.csv")

# Avoid division by zero when computing female:male ratio
age_gender_df["female_male_ratio"] = age_gender_df.apply(
    lambda row: row["female"] / row["male"] if row["male"] not in (0, 0.0) else float("inf"),
    axis=1,
)

if age_gender_df["female_male_ratio"].replace([float("inf")], pd.NA).dropna().empty:
    lowest_age_group = "Unknown"
    highest_age_group = "Unknown"
else:
    tmp = age_gender_df["female_male_ratio"].replace(float("inf"), pd.NA)
    lowest_age = age_gender_df.loc[tmp.idxmin()]
    highest_age = age_gender_df.loc[tmp.idxmax()]

    lowest_age_group = lowest_age["age_group"]
    highest_age_group = highest_age["age_group"]

# -------- Regions (Belgium, Netherlands, Germany) --------
regions_context = [
    generate_region_context(
        df,
        country_code="BE",
        region_name="Belgium",
        map_path=os.path.abspath("plots/check_in_plots/be_user_density_map_municipal.png"),
    ),
    generate_region_context(
        df,
        country_code="NL",
        region_name="Netherlands",
        map_path=os.path.abspath("plots/check_in_plots/nl_user_density_map_gemeente_2.png"),
    ),
    generate_region_context(
        df,
        country_code="DE",
        region_name="Germany",
        map_path=os.path.abspath("plots/check_in_plots/germany_user_density_map_municipal.png"),
    ),
]


# -------- Artist plots: by country --------
def get_artist_plot_dict_by_country(directory="plots/artists_liked_country_level"):
    files = sorted(
        os.path.join(directory, f).replace("\\", "/")
        for f in os.listdir(directory)
        if f.endswith(".png")
    )

    plot_dict = {}
    for path in files:
        filename = os.path.basename(path)
        # expected format: top_artists_{country}.png
        parts = filename.split("_")
        if len(parts) >= 3:
            country_code = parts[-1].replace(".png", "").lower()
            plot_dict[country_code] = path

    return plot_dict


# -------- Artist plots: by age --------
def get_artist_plot_dict_by_age(directory="plots/artists_liked_by_age"):
    """
    Map filenames like:
        top_artists_age_18_24.png   -> "18-24"
        top_artists_age_25_30.png   -> "25-30"
        top_artists_age_31_36.png   -> "31-36"
        top_artists_age_36plus.png  -> "36+"
    so they match the labels used in the HTML template.
    """
    files = sorted([
        os.path.join(directory, f).replace("\\", "/")
        for f in os.listdir(directory)
        if f.endswith(".png")
    ])

    plot_dict = {}

    for path in files:
        filename = os.path.basename(path)
        core = filename.replace("top_artists_age_", "").replace(".png", "")

        # Decode age label from filename
        if core.endswith("plus"):
            # 36plus -> 36+
            label = core.replace("plus", "+")
        else:
            # 18_24 -> 18-24
            label = core.replace("_", "-")

        plot_dict[label] = path

    return plot_dict


artist_plot_age_dict = get_artist_plot_dict_by_age()
artist_plot_dict = get_artist_plot_dict_by_country()

# -------- Event info (cover page) --------
event_df = pd.read_json("raw_data/raw_event_info.json")
print("event_df columns:", event_df.columns)
event_dict = event_df.to_dict(orient="records")
cover_event = event_dict[0]  # pick first event

raw_date = cover_event.get("start_date", "")
formatted_date = ""

if raw_date:
    try:
        # ISO like "2025-08-30T13:00:00"
        parsed = datetime.fromisoformat(raw_date)
        formatted_date = parsed.strftime("%d %B %Y")
    except ValueError:
        # fallback formats
        for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
            try:
                parsed = datetime.strptime(raw_date, fmt)
                formatted_date = parsed.strftime("%d %B %Y")
                break
            except ValueError:
                continue
        if not formatted_date:
            formatted_date = raw_date

cover_context = {
    "company_name": cover_event.get("company_name", "Unknown Company"),
    "event_name": cover_event.get("event_name", "unknown-report"),
    "city": cover_event.get("city", "Unknown City"),
    "start": formatted_date,
}

# -------- Timetable: most-added performances --------
with open("raw_data/raw_query_performance_most_added_to_time_table.json", "r", encoding="utf-8") as f:
    timetable_data = json.load(f)

timetable_df = pd.DataFrame(timetable_data).fillna("Unknown")

top_10_added = (
    timetable_df.sort_values(by="user_added_event_to_calendar", ascending=False)
    .head(8)[["name", "area_name", "start", "user_added_event_to_calendar", "end"]]
    .to_dict(orient="records")
)

bottom_10_added = (
    timetable_df.sort_values(by="user_added_event_to_calendar", ascending=True)
    .head(8)[["name", "area_name", "start", "user_added_event_to_calendar", "end"]]
    .to_dict(orient="records")
)

print("Bottom-added performances (preview):", bottom_10_added[:2])

# -------- Distance quartiles --------
distance = pd.read_csv("clean_data/quartiles_distance.csv")
distance_q1 = float(distance["distance_q1"].iloc[0])
distance_q3 = float(distance["distance_q3"].iloc[0])

# -------- Final Jinja context --------
context = {
    "regions": regions_context,
    "event": cover_context,
    "artist_plot_dict": artist_plot_dict,
    "artist_plot_age_dict": artist_plot_age_dict,
    "top_added_performances": top_10_added,
    "bottom_added_performances": bottom_10_added,
    "median_age": median_age,
    "lowest": lowest_age_group,
    "highest": highest_age_group,
    "distance_q1": distance_q1,
    "distance_q3": distance_q3,
}

print("Context keys:", list(context.keys()))

# ============================================================
# 3. RENDER HTML WITH JINJA2
# ============================================================

template_dir = os.getcwd()
env = Environment(loader=FileSystemLoader(template_dir))
template = env.get_template("templates/mother_v2.html")

rendered_html = template.render(context)

output_html_path = "mother_is_done.html"
os.makedirs("output", exist_ok=True)

with open(output_html_path, "w", encoding="utf-8") as f:
    f.write(rendered_html)

# ============================================================
# 4. PDF HELPERS
# ============================================================

async def generate_pdf_from_html(html_path, output_pdf_path):
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto(f"file://{os.path.abspath(html_path)}", wait_until="load")
        await page.emulate_media(media="print")
        await page.pdf(
            path=output_pdf_path,
            format="A4",
            print_background=True,
            margin={"top": "0mm", "bottom": "0mm", "left": "0mm", "right": "0mm"},
        )
        await browser.close()


def generate_filled_pdf(template_path, output_path, context):
    from io import BytesIO
    import textwrap
    from PyPDF2 import PdfReader, PdfWriter
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.colors import white

    event_data = context["event"]

    # Register custom font
    font_path = "fonts/BricolageGrotesque.ttf"
    font_name = "BricolageGrotesque"
    pdfmetrics.registerFont(TTFont(font_name, font_path))

    # Create overlay
    packet = BytesIO()
    can = canvas.Canvas(packet, pagesize=A4)
    page_width, page_height = A4

    x_left = 80
    start_y = page_height / 2  # mid-page

    boxes = {
        "event_name": (x_left, start_y, 450, 120),
        "company_name": (x_left, start_y - 130, 400, 35),
        "city": (x_left, start_y - 170, 400, 35),
        "start": (x_left, start_y - 205, 400, 35),
    }

    def draw_fitted_text(can, text, box, font_name, color=white,
                         max_size=50, min_size=6, line_wrap=False):
        x, y, w, h = box
        can.setFillColor(color)
        text = text or ""

        if line_wrap:
            # Shrink font until it fits in height
            for size in range(max_size, min_size, -1):
                wrapped = textwrap.wrap(text, width=int(w / (size * 0.5)))
                total_height = len(wrapped) * (size * 1.2)
                if total_height <= h:
                    can.setFont(font_name, size)
                    current_y = y + h - size
                    for line in wrapped:
                        can.drawString(x, current_y, line)
                        current_y -= size * 1.2
                    break
        else:
            # Single-line auto-shrink
            for size in range(max_size, min_size, -1):
                text_width = pdfmetrics.stringWidth(text, font_name, size)
                if text_width <= w:
                    can.setFont(font_name, size)
                    text_y = y + (h - size) / 2
                    can.drawString(x, text_y, text)
                    break

    draw_fitted_text(
        can,
        event_data.get("event_name", ""),
        boxes["event_name"],
        font_name,
        max_size=80,
        line_wrap=True,
    )
    draw_fitted_text(
        can,
        event_data.get("company_name", ""),
        boxes["company_name"],
        font_name,
        max_size=26,
    )
    draw_fitted_text(
        can,
        event_data.get("city", ""),
        boxes["city"],
        font_name,
        max_size=26,
    )
    draw_fitted_text(
        can,
        event_data.get("start", ""),
        boxes["start"],
        font_name,
        max_size=22,
    )

    can.save()

    # Merge overlay with template
    packet.seek(0)
    overlay_pdf = PdfReader(packet)
    template_pdf = PdfReader(open(template_path, "rb"))
    output = PdfWriter()

    base_page = template_pdf.pages[0]
    base_page.merge_page(overlay_pdf.pages[0])
    output.add_page(base_page)

    with open(output_path, "wb") as out_file:
        output.write(out_file)

# ============================================================
# 5. GENERATE PDFs AND MERGE
# ============================================================

asyncio.run(generate_pdf_from_html("mother_is_done.html", "body_report.pdf"))
generate_filled_pdf("templates/festival_cover_template.pdf", "front_page.pdf", context)


def merge_pdfs(front_page_path, body_path, output_path):
    merger = PdfMerger()
    merger.append(front_page_path)
    merger.append(body_path)
    merger.write(output_path)
    merger.close()


if not os.path.exists("tmp"):
    os.makedirs("tmp", exist_ok=True)

merge_pdfs(
    "front_page.pdf",
    "templates/toc.pdf",
    "front.pdf",
)

merge_pdfs(
    "front.pdf",
    "tmp/general_company_timeline.pdf",
    "interim_report.pdf",
)

merge_pdfs(
    "interim_report.pdf",
    "tmp/general_company_info.pdf",
    "interim_report_2.pdf",
)

merge_pdfs(
    "interim_report_2.pdf",
    "body_report.pdf",
    "final_report_for_now.pdf",
)

print("HTML render + PDF merge completed successfully ✔")
