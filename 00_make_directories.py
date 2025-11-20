import os

print("SCRIPT 00: Making Directories")

for directory in ['plots/check_in_plots', 'raw_data', 'clean_data']:
    if os.path.exists(directory):
        print(f'Directory {directory} already exists')
    else:
        os.makedirs(directory)
        print(f'Making directory: {directory}')
