import streamlit as st
import tempfile
import zipfile
import io
from pathlib import Path
from browser_capture import capture_pdf_screenshots, get_pdf_info


st.set_page_config(
    page_title="PDF Browser Comparison",
    layout="wide"
)

st.title("PDF Browser Comparison Tool")
st.write("Upload a PDF to see how it renders across different browsers.")

uploaded_file = st.file_uploader("Choose a PDF file", type="pdf")

if uploaded_file is not None:
    # Save uploaded file to temp directory
    with tempfile.TemporaryDirectory() as temp_dir:
        pdf_path = Path(temp_dir) / uploaded_file.name
        with open(pdf_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        # Get PDF info
        pdf_info = get_pdf_info(str(pdf_path))
        page_count = pdf_info["page_count"]

        if page_count > 5:
            st.error("PDF has more than 5 pages. Please upload a PDF with 5 or fewer pages.")
        else:
            # Capture screenshots
            with st.spinner("Capturing screenshots... This may take a moment."):
                results = capture_pdf_screenshots(str(pdf_path))

            browsers = results["browsers"]
            st.success(f"Screenshots captured from {len(browsers)} browsers!")

            # Display screenshots in grid
            st.subheader("Comparison Results")

            # Create header row with browser names
            cols = st.columns(len(browsers))
            for idx, browser in enumerate(browsers):
                cols[idx].markdown(f"**{browser.capitalize()}**")

            # Display each page
            for page_data in results["pages"]:
                page_num = page_data["page_num"]
                st.markdown(f"---\n**Page {page_num}**")

                cols = st.columns(len(browsers))
                for idx, browser in enumerate(browsers):
                    screenshot = page_data["screenshots"][browser]
                    cols[idx].image(screenshot, use_container_width=True)

            # Create ZIP download
            st.subheader("Download Screenshots")

            zip_buffer = io.BytesIO()
            with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                for page_data in results["pages"]:
                    page_num = page_data["page_num"]
                    for browser, screenshot in page_data["screenshots"].items():
                        filename = f"page{page_num}_{browser}.png"
                        zf.writestr(filename, screenshot)

            zip_buffer.seek(0)

            st.download_button(
                label="Download All Screenshots (ZIP)",
                data=zip_buffer,
                file_name="pdf_comparison_screenshots.zip",
                mime="application/zip"
            )
