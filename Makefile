.PHONY: all clean clean_data_dirs


# Final target
all: 3_html_render


# Step 1: Render HTML/PDFs
3_html_render: 3_html_render.py
	python 3_html_render.py

# HTML rendering depends on cleaned data
3_html_render.py: clean_data/clean_checkin_data.csv
	python 2_1_map_belgium_checkin.py
	python 2_2_map_netherlands_checkin.py
	python 2_23_map_germany_checkin.py
	python 2_3_other_geographic_info.py
	python 2_4_plot_attendents_gen_info.py
	python 2_5_artist_info.py
	python 5_fill_company_info.py

# Clean data depends on raw data being extracted
clean_data/clean_checkin_data.csv: extract_data_done
	python 1_clean_raw_data.py

# RAW_DATA list (used only for reference)
RAW_DATA = \
	raw_data/raw_review.json \
	raw_data/raw_checkin_data.json \
	raw_data/raw_event_info.json \
	raw_data/raw_most_liked_artist_by_age_demographic.json \
	raw_data/raw_most_liked_artists_by_country_data.json \
	raw_data/raw_most_well_liked_artist.json \
	raw_data/raw_query_performance_most_added_to_time_table.json \
	raw_data/raw_query_review_scores_grouped_by_age_bins.json

# Extraction step (outputs a stamp file)
extract_data_done: 01_extract_data.py 00_make_directories.py
	python 00_make_directories.py
	python 01_extract_data.py $(event_id)
	@echo "done" > extract_data_done

# Optional: clean command to remove everything
clean:
	if exist raw_data rmdir /s /q raw_data
	if exist clean_data rmdir /s /q clean_data
	if exist plots rmdir /s /q plots
	if exist extract_data_done del extract_data_done
