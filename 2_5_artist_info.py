import os
import pandas as pd
import matplotlib.pyplot as plt

print("making graphs artist information")

# ============================================================
# HELPERS
# ============================================================

def normalize_age_group(val: str) -> str:
    """Ensure all age groups follow a standard format."""
    if val is None:
        return None
    s = str(val).strip()
    s = s.replace("–", "-").replace("_", "-")  # unify dashes
    if s.startswith("+"):                      # "+36" → "36+"
        s = s[1:] + "+"
    return s


def safe_mkdir(path):
    os.makedirs(path, exist_ok=True)


# ============================================================
# LOAD ALL RAW DATA
# ============================================================

artist_likes = pd.read_json("raw_data/raw_most_well_liked_artist.json")
df_review = pd.read_json("raw_data/raw_review.json")
df_review_age = pd.read_json("raw_data/raw_query_review_scores_grouped_by_age_bins.json")
df_favourite_artist_country = pd.read_json("raw_data/raw_most_liked_artists_by_country_data.json")
most_liked_artist_by_age = pd.read_json("raw_data/raw_most_liked_artist_by_age_demographic.json")

safe_mkdir("plots/check_in_plots")
safe_mkdir("plots/check_in_plots/review_by_age")
safe_mkdir("plots/artists_liked_country_level")
safe_mkdir("plots/artists_liked_by_age")

# ============================================================
# 1. TOP 10 MOST LIKED ARTISTS
# ============================================================

if not artist_likes.empty:
    top_artists = artist_likes.sort_values(by="like_count", ascending=False).head(10)

    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=100)
    bars = ax.bar(
        top_artists["artist_name"],
        top_artists["like_count"],
        edgecolor="white",
        linewidth=1.5,
        color='none'
    )

    ax.set_xlabel("Artist", fontsize=10, color='white')
    ax.yaxis.set_visible(False)
    ax.bar_label(bars, fmt="%.1f", color="white", padding=3)
    ax.tick_params(axis='x', rotation=45, labelsize=9, colors='white')

    for name, spine in ax.spines.items():
        if name == "bottom":
            spine.set_color("white")
        else:
            spine.set_visible(False)

    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")

    plt.tight_layout()
    plt.savefig("plots/check_in_plots/top_10_artist_likes_bar.png",
                transparent=True, bbox_inches="tight")
    plt.close()
else:
    print("⚠ No data in raw_most_well_liked_artist.json → skipping top 10 plot.")


# ============================================================
# 2. BOTTOM 10 LEAST LIKED ARTISTS
# ============================================================

if not artist_likes.empty:
    bottom_artists = artist_likes.sort_values(by="like_count", ascending=True).head(10)

    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=100)
    bars = ax.bar(
        bottom_artists["artist_name"],
        bottom_artists["like_count"],
        edgecolor="white",
        linewidth=1.5,
        color='none'
    )

    ax.set_xlabel("Artist", fontsize=10, color='white')
    ax.bar_label(bars, fmt="%.1f", color="white", padding=3)
    ax.yaxis.set_visible(False)
    ax.tick_params(axis='x', rotation=45, labelsize=9, colors='white')

    for name, spine in ax.spines.items():
        if name == "bottom":
            spine.set_color("white")
        else:
            spine.set_visible(False)

    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")

    plt.tight_layout()
    plt.savefig(
        "plots/check_in_plots/bottom_10_artist_likes_bar.png",
        transparent=True, bbox_inches="tight")
    plt.close()
else:
    print("⚠ No artist likes → skipping bottom 10 plot.")


# ============================================================
# 3. OVERALL REVIEW METRICS
# ============================================================

if not df_review.empty:
    df_review = df_review.sort_values(by="value", ascending=False)
    df_review["scaled"] = df_review["value"] * 2.0  # final rating /10

    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=100)
    bars = ax.bar(
        df_review["metric"],
        df_review["scaled"],
        edgecolor="white",
        linewidth=1.5,
        color='none'
    )

    ax.tick_params(axis='x', rotation=45, labelsize=9, colors='white')
    ax.yaxis.set_visible(False)
    ax.bar_label(bars, fmt="%.1f", color="white", padding=3)

    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.spines["bottom"].set_visible(True)
    ax.spines["bottom"].set_color("white")

    fig.patch.set_alpha(0.0)
    ax.set_facecolor("none")

    plt.tight_layout()
    plt.savefig(
        "plots/check_in_plots/review_ratings_bar.png",
        transparent=True, bbox_inches="tight")
    plt.close()
else:
    print("⚠ No df_review data → skipping review ratings plot.")


# ============================================================
# 4. AGE-GROUP REVIEW SCORES (Review-by-Age)
# ============================================================

def plot_review_by_age(df_review, df_age):
    if df_age.empty:
        print("⚠ df_review_age empty → skipping review-by-age plots.")
        return

    required = {"Age Group", "metric", "avg_rating"}
    if not required.issubset(df_age.columns):
        print(f"⚠ review-age missing columns {required - set(df_age.columns)} → skipping.")
        return

    df_age = df_age.copy()
    df_age["Age Group"] = df_age["Age Group"].apply(normalize_age_group)
    df_age["score"] = df_age["avg_rating"] * 2.0  # scale 0–10

    if "scaled" not in df_review.columns:
        df_review["scaled"] = df_review["value"] * 2.0

    baseline = dict(zip(df_review["metric"], df_review["scaled"]))

    groups = df_age["Age Group"].dropna().unique()
    print("Review-by-age detected:", groups)

    for age in groups:
        sub = df_age[df_age["Age Group"] == age].sort_values("score", ascending=False)

        fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
        bars = ax.bar(sub["metric"], sub["score"], edgecolor="black", linewidth=1.5, color="none")

        # Plot baseline dashes
        for idx, metric in enumerate(sub["metric"]):
            if metric in baseline:
                ax.axhline(
                    baseline[metric],
                    xmin=idx/len(sub),
                    xmax=(idx+1)/len(sub),
                    linestyle="dashed",
                    color="black",
                    linewidth=1
                )

        ax.bar_label(bars, fmt="%.1f", color="black", padding=3)
        ax.tick_params(axis='x', rotation=45, labelsize=9, colors='black')
        ax.yaxis.set_visible(False)

        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.spines["bottom"].set_visible(True)

        fig.patch.set_alpha(0.0)
        ax.set_facecolor("none")

        safe = age.replace("-", "_").replace("+", "plus")
        out = f"plots/check_in_plots/review_by_age/review_age_{safe}.png"

        plt.tight_layout()
        plt.savefig(out, transparent=True, bbox_inches="tight")
        plt.close()
        print("Saved:", out)


plot_review_by_age(df_review, df_review_age)


# ============================================================
# 5. ARTISTS BY COUNTRY
# ============================================================

def plot_artists_by_country(df):
    if df.empty:
        print("⚠ No country artist data → skipping.")
        return

    df = df.dropna(subset=["country", "like_count"])
    totals = df.groupby("country")["like_count"].sum()
    valid = totals[totals >= 5].index

    for country in valid:
        sub = df[df["country"] == country].sort_values("artist_rank")

        fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
        bars = ax.barh(sub["artist_name"], sub["like_count"], color="#57537a")

        ax.bar_label(bars, color="white", padding=-50, label_type="edge")
        ax.invert_yaxis()
        ax.xaxis.set_visible(False)
        ax.tick_params(axis='y', labelsize=9, colors='black')

        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.spines["left"].set_visible(True)

        plt.tight_layout()
        safe_country = country.lower().replace(" ", "_")
        out = f"plots/artists_liked_country_level/top_artists_{safe_country}.png"
        plt.savefig(out, transparent=True, bbox_inches="tight")
        plt.close()
        print("Saved:", out)


plot_artists_by_country(df_favourite_artist_country)


# ============================================================
# 6. ARTISTS BY AGE
# ============================================================

def plot_artists_by_age(df):
    if df.empty:
        print("⚠ No artist-by-age data → skipping.")
        return

    df = df.dropna(subset=["age_group"]).copy()
    df["age_group"] = df["age_group"].apply(normalize_age_group)

    groups = df["age_group"].unique()
    print("Artist-age groups:", groups)

    for group in groups:
        sub = df[df["age_group"] == group].sort_values("artist_rank")

        fig, ax = plt.subplots(figsize=(3.9, 1.6), dpi=100)
        bars = ax.barh(sub["artist_name"], sub["like_count"], color="#57537a")

        ax.bar_label(bars, color="white", padding=-50, label_type="edge")
        ax.invert_yaxis()
        ax.xaxis.set_visible(False)
        ax.tick_params(axis='y', labelsize=9, colors='black')

        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.spines["left"].set_visible(True)

        plt.tight_layout()

        safe_group = group.replace("-", "_").replace("+", "plus")
        out = f"plots/artists_liked_by_age/top_artists_age_{safe_group}.png"
        plt.savefig(out, transparent=True, bbox_inches="tight")
        plt.close()
        print("Saved:", out)


plot_artists_by_age(most_liked_artist_by_age)


print("✔ All artist review plots generated successfully!")
