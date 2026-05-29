import streamlit as st
import os
import tempfile
from modules.input_handler import get_dois_from_input
from modules.metadata_fetcher import fetch_metadata
from modules.translator import translate_abstract
from modules.obsidian_writer import write_paper_note
from modules.exporter import get_papers, nat, bib, doi_list
from config.settings import validate_config, EXPORT_DIR

def main():
    st.set_page_config(page_title="Paper Manager", page_icon="📄")
    st.title("📄 Paper Manager")

    # Check Configuration
    with st.sidebar:
        st.header("Status")
        if validate_config():
            st.success("Configuration Valid")
        else:
            st.error("Missing Environment Variables")
            st.warning("Please check .env file")

    tab1, tab2 = st.tabs(["Import Paper", "Export Citations"])

    # --- TAB 1: IMPORT ---
    with tab1:
        st.header("Import Paper to Obsidian")
        
        # Input Method 1: Text Input
        doi_input = st.text_area("Enter DOIs or text containing DOIs", placeholder="10.1038/s41586-023-06291-2\n10.1126/science.1234567")
        
        # Input Method 2: File Upload
        uploaded_files = st.file_uploader("Or drop PDF files", type=["pdf"], accept_multiple_files=True)
        
        # Translation Toggle
        enable_translation = st.checkbox("Translate Abstract with Gemini", value=True)
        
        if st.button("Fetch & Save"):
            dois = []
            
            if uploaded_files:
                for uploaded_file in uploaded_files:
                    # Save temp file
                    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                        tmp.write(uploaded_file.getvalue())
                        temp_path = tmp.name
                    
                    with st.spinner(f"Extracting DOIs from {uploaded_file.name}..."):
                        file_dois = get_dois_from_input(temp_path)
                        dois.extend(file_dois)
                    
                    # Cleanup temp file
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
            
            if doi_input:
                with st.spinner("Extracting DOIs from text..."):
                    text_dois = get_dois_from_input(doi_input.strip())
                    dois.extend(text_dois)
            
            # Remove duplicates while preserving order
            seen = set()
            dois = [x for x in dois if not (x in seen or seen.add(x))]

            if not dois:
                st.warning("No valid DOIs found in the provided inputs.")
            else:
                st.success(f"Found {len(dois)} DOI(s) to process.")
                
                success_count = 0
                failure_count = 0
                
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                for i, doi in enumerate(dois, 1):
                    status_text.text(f"Processing {i}/{len(dois)}: {doi}")
                    
                    with st.expander(f"Processing: {doi}", expanded=False):
                        metadata = fetch_metadata(doi)
                        
                        if metadata:
                            st.write(f"**Title**: {metadata.get('title')}")
                            st.write(f"**Authors**: {metadata.get('display_authors')}")
                            
                            abstract = metadata.get('abstract', '')
                            translation = ""
                            if abstract:
                                if enable_translation:
                                    translation = translate_abstract(abstract)
                                    st.write("✅ Abstract translated.")
                                else:
                                    st.info("Translation skipped.")
                            
                            note_path = write_paper_note(metadata, translation)

                            if note_path:
                                st.success(f"Successfully saved to Obsidian: `{note_path}`")
                                success_count += 1
                            else:
                                st.error("Failed to save to Obsidian (file may already exist).")
                                failure_count += 1
                        else:
                            st.error("Failed to fetch metadata.")
                            failure_count += 1
                    
                    progress_bar.progress(i / len(dois))
                
                status_text.text("Processing complete!")
                
                st.write("### Summary")
                st.write(f"- Total processed: {len(dois)}")
                st.write(f"- ✅ Successful: {success_count}")
                st.write(f"- ❌ Failed: {failure_count}")

    # --- TAB 2: EXPORT ---
    with tab2:
        st.header("Export Citations")
        
        cite_key = st.text_input("Cite Key (Notion)", placeholder="e.g., maita2023. Leave empty to export ALL papers.")
        export_format = st.radio("Format", ["Nature (nat)", "BibTeX (bib)", "DOI List (doi)"])
        
        if st.button("Search & Export"):
            cite_key_str = cite_key.strip() if cite_key else None
            
            with st.spinner("Querying Notion..."):
                papers = get_papers(cite_key_str)
            
            target_name = f"key: {cite_key_str}" if cite_key_str else "ALL papers"
            
            if not papers:
                st.warning(f"No papers found for {target_name}")
            else:
                st.success(f"Found {len(papers)} papers.")
                
                if "Nature" in export_format:
                    output_text = nat(papers)
                    file_ext = ".txt"
                elif "BibTeX" in export_format:
                    output_text = bib(papers)
                    file_ext = ".bib"
                else:
                    output_text = doi_list(papers)
                    file_ext = ".csv"
                
                st.text_area("Citation Preview", output_text, height=200)
                
                # Download Button
                st.download_button(
                    label="Download File",
                    data=output_text,
                    file_name=f"{cite_key_str or 'all_papers'}{file_ext}",
                    mime="text/plain"
                )
                
                # Also save to default path (replicating main.py behavior)
                if EXPORT_DIR:
                     # Ensure directory exists
                    if not os.path.exists(EXPORT_DIR):
                        try:
                            os.makedirs(EXPORT_DIR)
                        except Exception as e:
                            st.error(f"Error creating directory {EXPORT_DIR}: {e}")

                    if os.path.exists(EXPORT_DIR):
                        save_path = os.path.join(EXPORT_DIR, f"{cite_key_str or 'all_papers'}{file_ext}")
                        try:
                            with open(save_path, "w", encoding="utf-8") as f:
                                f.write(output_text)
                            st.info(f"Auto-saved to: `{save_path}`")
                        except Exception as e:
                            st.error(f"Error auto-saving: {e}")

if __name__ == "__main__":
    main()
