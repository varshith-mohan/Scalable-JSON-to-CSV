# streamlit_app.py
import streamlit as st
from app.converter import json_to_csv_inmemory
import logging
import traceback
import io
import time

# Configure logging
LOG_FILE = "app.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()  # also to console
    ]
)
logger = logging.getLogger("json_to_csv_app")

st.set_page_config(page_title="JSON → CSV Converter", layout="centered")

st.title("Production-Grade JSON → CSV Converter")
st.write("Upload JSON files (single or multiple). This app converts each to CSV and returns a combined CSV.")

# Allow multiple files
uploaded_files = st.file_uploader(
    "Choose JSON file(s) (single or multiple)", type=["json"], accept_multiple_files=True
)

# Option: use streaming parser (note only as a hint; not automatically used)
with st.expander("Large-file handling & streaming (info)"):
    st.markdown(
        """
        For extremely large JSON files (GBs), parsing into memory may not be viable.
        Consider using **ijson** to stream-parse top-level arrays:
        ```python
        import ijson
        with open('large.json', 'rb') as f:
            for item in ijson.items(f, 'item'):
                # process each item as a JSON object
        ```
        This app currently uses in-memory parsing for simplicity and performance for typical file sizes.
        """
    )

if uploaded_files:
    total_files = len(uploaded_files)
    st.info(f"{total_files} file(s) uploaded. Starting conversion...")
    processed_count = 0
    combined_dfs = []
    final_total_rows = 0

    # Progress UI
    progress_bar = st.progress(0)
    status_text = st.empty()

    try:
        with st.spinner("Converting files..."):
            for idx, uploaded in enumerate(uploaded_files, start=1):
                status_text.text(f"Processing file {idx}/{total_files}: {uploaded.name}")
                logger.info("Received uploaded file: %s (%d bytes)", uploaded.name, uploaded.size or 0)
                try:
                    csv_buffer, rows = json_to_csv_inmemory(uploaded)
                    processed_count += 1
                    final_total_rows += rows

                    # Append the per-file CSV bytes as buffer for combining:
                    # We'll read back into pandas to concatenate (safe for different columns)
                    import pandas as pd
                    csv_buffer.seek(0)
                    df = pd.read_csv(csv_buffer)
                    combined_dfs.append(df)

                    logger.info("Successfully converted file %s with %d rows", uploaded.name, rows)
                except Exception as e:
                    # Specific JSON decode error: friendly message
                    if isinstance(e, ValueError) and "Expecting value" in str(e):
                        # json.JSONDecodeError is a subclass of ValueError sometimes; be defensive
                        st.error(f"Could not parse '{uploaded.name}': malformed JSON.")
                        logger.exception("JSONDecodeError while processing file %s", uploaded.name)
                    else:
                        # Generic friendly message + logging of full traceback
                        st.error(f"Error processing '{uploaded.name}': {str(e)}")
                        logger.exception("Unhandled exception processing file %s: %s", uploaded.name, traceback.format_exc())

                # update progress
                progress_value = int((idx / total_files) * 100)
                progress_bar.progress(progress_value)
                # mimic small wait for demonstrative progress (remove in production)
                time.sleep(0.05)

        # Combine DataFrames (if any)
        if combined_dfs:
            import pandas as pd
            combined = pd.concat(combined_dfs, ignore_index=True, sort=False)
            # Present post-conversion summary
            st.success("Conversion completed.")
            st.write(f"Files processed successfully: **{processed_count}** / **{total_files}**")
            st.write(f"Final number of rows in combined CSV: **{len(combined)}**")

            # Offer download - use in-memory buffer
            csv_buffer_out = io.StringIO()
            combined.to_csv(csv_buffer_out, index=False)
            csv_buffer_out.seek(0)
            st.download_button(
                label="Download combined CSV",
                data=csv_buffer_out.getvalue(),
                file_name="combined.csv",
                mime="text/csv",
            )

            logger.info('Provided combined CSV with %d rows to user.', len(combined))
        else:
            st.warning("No valid CSV produced from uploaded files.")
            logger.info("No DataFrames to combine after processing.")

    except Exception as e:
        st.error('An unexpected error occurred during conversion. Details have been logged.')
        logger.exception('Unexpected high-level error: %s', traceback.format_exc())
    finally:
        # final progress state
        progress_bar.empty()
        status_text.empty()
