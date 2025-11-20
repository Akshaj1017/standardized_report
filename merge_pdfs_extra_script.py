import os
from PyPDF2 import PdfMerger


def merge_pdfs(front_page_path, body_path, output_path):
    merger = PdfMerger()
    merger.append(front_page_path)
    merger.append(body_path)
    merger.write(output_path)
    merger.close()



merge_pdfs(
    "festival_cover.pdf",
    "toc.pdf",
    "front.pdf",
)

merge_pdfs(
    "front.pdf",
    "tmp/general_company_timeline.pdf",
    "tmp/interim_report.pdf",
)

merge_pdfs(
    "tmp/interim_report.pdf",
    "tmp/general_company_info.pdf",
    "interim_report_2.pdf",
)


merge_pdfs(
    "tmp/interim_report_2.pdf",
    "tmp/body_report.pdf",
    "tmp/final_automated_report.pdf",
)