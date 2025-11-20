import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager as fm

font_path = "fonts/BricolageGrotesque.ttf"

fm.fontManager.addfont(font_path)
plt.rcParams['font.family'] = fm.FontProperties(fname=font_path).get_name()
thin_font = fm.FontProperties(fname=font_path, weight='light')


print("printing general attendents gen info")

# Load data
clean_checkin_df = pd.read_csv("clean_data/clean_checkin_data.csv")

# Remove extreme outliers
age_clean = clean_checkin_df[clean_checkin_df["age"] <= 110].copy()

labels = ["18–24", "25–30", "31–36", ">36"]
bins   = [17, 24, 30, 36, np.inf]  # (17,24], (24,30], (30,36], (36, inf]

# Bin the ages
age_clean["age_group"] = pd.cut(age_clean["age"], bins=bins, labels=labels, right=False)

# Count frequencies
age_counts = age_clean["age_group"].value_counts(normalize=True).reindex(labels, fill_value=0) * 100

# Plot
fig, ax = plt.subplots(figsize=(7.5, 3.2), dpi=100)

# Transparent-style white-outlined bars
bars = ax.bar(
    age_counts.index,
    age_counts.values,
    color='none',
    edgecolor='white',
    linewidth=1.5
)

ax.bar_label(bars, fmt="%.1f%%", color="white", padding=3)

# Axis labels and ticks
ax.set_xlabel("Age Group", fontsize=10, color='white')
ax.tick_params(axis='x', colors='white', labelsize=9)
ax.tick_params(axis='y', colors='white', labelsize=9)

# Keep only bottom and left spines
for spine_name, spine in ax.spines.items():
    if spine_name in ['bottom']:
        spine.set_color('white')
    else:
        spine.set_visible(False)

ax.yaxis.set_visible(False)

# Transparent background
ax.set_facecolor('none')
fig.patch.set_alpha(0.0)


plt.tight_layout()
output_path_age = "plots/check_in_plots/age_distribution_bar.png"
plt.savefig(output_path_age, transparent=True, bbox_inches='tight', pad_inches=0)
plt.close()


# Filter to only Male and Female
age_clean_gen = age_clean[age_clean["gender"].str.lower().isin(["male", "female"])].copy()

# Reorder age_group as categorical
age_clean_gen["age_group"] = pd.Categorical(age_clean_gen["age_group"], categories=labels, ordered=True)

# Group by age_group and gender
group_counts = (
    age_clean_gen.groupby(["age_group", "gender"])
    .size()
    .unstack(fill_value=0)
    .reindex(labels)
)


group_counts["female_share"] = (group_counts["female"] * 100) / (group_counts["female"] + group_counts["male"])
group_counts["male_share"] = (group_counts["male"] * 100) / (group_counts["female"] + group_counts["male"])

group_counts.to_csv("clean_data/gender_age_processed.csv")


# Plot setup
fig, ax = plt.subplots(figsize=(6.5, 6.5), dpi=100)  # adjusted for vertical layout

bar_height = 0.4
y = range(len(labels))
bar_color = "#bab6dd"

# Horizontal bars: male left, female right
female_bars = ax.barh(
    [i - bar_height / 2 for i in y],
    group_counts["male_share"],
    height=bar_height,
    label="Male",
    color=bar_color
)

male_bars = ax.barh(
    [i + bar_height / 2 for i in y],
    group_counts["female_share"],
    height=bar_height,
    label="Female",
    color='#57537a',
    alpha=1
)


# Axis formatting
ax.set_yticks(y)
ax.set_xticks([])

ax.set_yticklabels(labels)
ax.tick_params(axis='both', labelsize=9)
ax.bar_label(female_bars, fmt="%.1f%%", color="#57537a")
ax.bar_label(male_bars, fmt="%.1f%%", color="#57537a")



# Remove box spines
for spine in ax.spines.values():
    spine.set_visible(False)

# Save

plt.tight_layout()

output_path = "plots/check_in_plots/age_gender_grouped_bar_horizontal.png"
plt.savefig(output_path, bbox_inches="tight", pad_inches=0)
plt.close()

# Count gender distribution (filter only Male/Female)
gender_counts = clean_checkin_df["gender"].str.lower().value_counts()
gender_counts = gender_counts.loc[["female", "male"]]  # Ensure consistent order
print(gender_counts)
# Prepare labels with percentage
total = gender_counts.sum()

# Plot settings
colors = ["#57537a", "#bab6dd"]  # Slightly different shades for contrast

fig, ax = plt.subplots(figsize=(4, 4), dpi=100)

csfont = {'fontname':'Comic Sans MS'}

wedges, texts, autotexts = ax.pie(
    gender_counts.values,
    colors=colors,
    startangle=90,
    autopct='%1.1f%%',
    textprops={'color':"w"},
    wedgeprops=dict(width=0.7)
)





# No border or ticks
ax.set(aspect="equal")
plt.tight_layout()


# Save
output_path = "plots/check_in_plots/gender_distribution_pie.png"
os.makedirs(os.path.dirname(output_path), exist_ok=True)
plt.tight_layout()
plt.savefig(output_path, bbox_inches='tight', pad_inches=0)
plt.close()

import pandas as pd
import os

# Load data

# Clean and calculate median age
median_age = clean_checkin_df.loc[clean_checkin_df["age"] <= 110, "age"].median()

# Save to file (e.g., for templating)
with open("plots/check_in_plots/median_age.txt", "w") as f:
    f.write(f"Median Age: {int(median_age)}")
