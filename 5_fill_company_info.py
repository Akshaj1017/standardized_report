import pandas as pd
from jinja2 import Environment, FileSystemLoader
import asyncio
from playwright.async_api import async_playwright
import os



reviews = pd.read_json("raw_data/company_level_information.json")
reviews["start"] = pd.to_datetime(reviews["start"], errors="coerce")
reviews['Recommend'] = reviews['Recommend'].round(1)
print(reviews.columns)


totaL_checkins = round(reviews["n_check"].sum())
total_views = reviews["stats_views"].sum()
unique_views = reviews["stats_unique_views"].sum()
total_reviews = reviews["review_count"].sum()
total_km_travelled = reviews["total_km_travelled"].sum()
timetable_total = round(reviews["added_to_timestable"].sum())

average_rating = round(reviews.loc[reviews["Recommend"] != 0, "Recommend"].mean(), 1)

earth = round(total_km_travelled / 40075)
ziggo_dome = round(totaL_checkins / 17000, 2)
print(ziggo_dome)

metrics = [
    "Recommend",
    "Sound Quality",
    "Logistics",
    "Ticket Price",
    "Location",
    "Facilities",
    "Atmosphere",
    "Decoration",
    "Line-up" ]

# Filter only past events
now = pd.Timestamp("now")
reviews = reviews[reviews["start"] <= now]
# Ensure `start` is datetime
reviews = reviews.sort_values(by='start', ascending=False)

min_event = reviews["name"].iloc[-1]
min_date = reviews["start"].min()
current_event = reviews["name"].iloc[0]


days_difference = (now - min_date).days
years_on_appic = days_difference // 365  # Approximation, ignoring leap years

min_date =  min_date.strftime("%d %B %Y")


# Extract day & month
reviews["day"] = reviews["start"].dt.day.astype(str).str.zfill(2)
reviews["month"] = reviews["start"].dt.strftime("%b").str.upper()
reviews["year"] = reviews["start"].dt.year

# Rename to match template
reviews = reviews.rename(columns={
    "stats_views": "views",
    "Recommend": "rating",
    "name": "company_event",
    "n_check": "visitors"
})

reviews = reviews.head(8)


# Select only the needed fields
events = reviews[["day", "month", "year", "company_event", "start", "views", "rating", "visitors"]].to_dict(orient="records")






output_html_path = "mother_is_done.html"
# --------------------
env = Environment(loader=FileSystemLoader("templates"))

# Include metrics and their image paths
metrics_context = [
    {"name": "Recommend", "img_path": "plots/progress_bars/Recommend.png"},
    {"name": "Sound Quality", "img_path": "plots/progress_bars/Sound Quality.png"},
    {"name": "Logistics", "img_path": "plots/progress_bars/Logistics.png"},
    {"name": "Ticket Price", "img_path": "plots/progress_bars/Ticket Price.png"},
    {"name": "Location", "img_path": "plots/progress_bars/Location.png"},
    {"name": "Facilities", "img_path": "plots/progress_bars/Facilities.png"},
    {"name": "Atmosphere", "img_path": "plots/progress_bars/Atmosphere.png"},
    {"name": "Decoration", "img_path": "plots/progress_bars/Decoration.png"},
    {"name": "Line-up", "img_path": "plots/progress_bars/Line-up.png"}
]



context = {
    "events": events,
    "metrics": metrics_context,
    "total_checkins": totaL_checkins,
    "ziggo_dome": ziggo_dome,
    "total_views": total_views,
    "unique_views": unique_views,
    "years_on_appic": years_on_appic,
    "min_event": min_event,
    "min_date": min_date,
    "total_reviews": total_reviews,
    "average_rating": average_rating,
    "timetables_total": timetable_total,
    "total_distance": earth,
    "current_event": current_event,

}

# Save them separately
html_path1 = "general_company_info.html"
html_path2 = "general_company_timeline.html"


# Now just use filenames (without "templates/")
template1 = env.get_template("general company info.html")
template2 = env.get_template("timeline.html")



# Render each
html1 = template1.render(context)
html2 = template2.render(context)

# Point directly to "templates" folder
template_dir = os.path.join(os.getcwd(), "templates")
env = Environment(loader=FileSystemLoader(template_dir))


with open(html_path1, "w", encoding="utf-8") as f:
    f.write(html1)

with open(html_path2, "w", encoding="utf-8") as f:
    f.write(html2)




if not os.path.exists("tmp"):
    os.makedirs("tmp")

# --------------------
# Step 3: Generate PDF with Playwright
# --------------------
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

# Generate both PDFs
asyncio.run(generate_pdf_from_html(html_path1, "tmp/general_company_info.pdf"))
asyncio.run(generate_pdf_from_html(html_path2, "tmp/general_company_timeline.pdf"))
