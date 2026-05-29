import argparse
import sys
from modules.input_handler import get_dois_from_input
from modules.metadata_fetcher import fetch_metadata
from modules.translator import translate_abstract
from modules.obsidian_writer import write_paper_note
from modules.exporter import get_papers, nat, bib, doi_list
from config.settings import validate_config, EXPORT_DIR
import os

def main():
    parser = argparse.ArgumentParser(description="Paper Manager: Fetch metadata and save to Obsidian.")
    # Make input optional because we might just be verifying config or exporting
    parser.add_argument("input", nargs='?', help="DOI string, URL, or path to PDF file.")
    
    # Export arguments
    parser.add_argument("--export", help="Export papers with this 'cite key' from Notion.")
    parser.add_argument("--export-all", action="store_true", help="Export all papers from Notion regardless of tags.")
    parser.add_argument("--format", choices=['nat', 'bib', 'doi'], default='nat', help="Export format: 'nat' (Nature-style), 'bib' (BibTeX), or 'doi' (comma-separated DOIs). Default: nat.")
    parser.add_argument("--output", help="Path to save the exported file (e.g., output.rtf or output.bib). If not provided, prints to stdout.")
    
    # Translation options
    parser.add_argument("--no-translate", action="store_true", help="Skip automatic translation of the abstract.")

    args = parser.parse_args()

    # 0. Validate Config
    if not validate_config():
        sys.exit(1)

    # --- EXPORT MODE ---
    if args.export or args.export_all:
        cite_key_str = args.export if args.export else None
        target_name = f"cite key: '{cite_key_str}'" if cite_key_str else "ALL papers"
        print(f"Exporting {target_name} in format: {args.format}...")
        papers = get_papers(cite_key_str)
        
        if not papers:
            print(f"No papers found for {target_name}.")
            return

        print(f"Found {len(papers)} papers.")
        if args.format == 'nat':
            output = nat(papers)
        elif args.format == 'bib':
            output = bib(papers)
        else:
            output = doi_list(papers)
        
        if args.output:
            output_path = args.output
        else:
            # Default save location
            if args.format == 'nat':
                ext = ".txt"
            elif args.format == 'bib':
                ext = ".bib"
            else:
                ext = ".csv"
            
            filename = f"{args.export or 'all_papers'}{ext}"
            
            # Ensure directory exists
            if not os.path.exists(EXPORT_DIR):
                try:
                    os.makedirs(EXPORT_DIR)
                    print(f"Created export directory: {EXPORT_DIR}")
                except Exception as e:
                    print(f"Error creating directory {EXPORT_DIR}: {e}")
                    return
            
            output_path = os.path.join(EXPORT_DIR, filename)

        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(output)
            print(f"Successfully saved export to: {output_path}")
        except Exception as e:
            print(f"Error saving to file: {e}")
        return
    
    # --- IMPORT MODE ---
    if not args.input:
        parser.print_help()
        print("\nError: Please provide an input (DOI/PDF) OR use --export / --export-all.")
        sys.exit(1)

    print(f"Processing input: {args.input}...")

    # 1. Extract DOIs
    dois = get_dois_from_input(args.input)
    if not dois:
        print("Error: Could not extract any valid DOIs from the input.")
        if args.input.endswith('.pdf'):
            print("Tip: Ensure the PDF is text-readable and contains a DOI string.")
        sys.exit(1)
    
    print(f"Found {len(dois)} DOI(s): {', '.join(dois)}")

    success_count = 0
    failure_count = 0

    for i, doi in enumerate(dois, 1):
        print(f"\n--- Processing {i}/{len(dois)}: {doi} ---")
        
        # 2. Fetch Metadata
        print("Fetching metadata...")
        metadata = fetch_metadata(doi)
        if not metadata:
            print(f"Error: Failed to fetch metadata for {doi}. Skipping...")
            failure_count += 1
            continue
        
        print(f"Title: {metadata.get('title')}")
        print(f"Authors: {metadata.get('display_authors')}")

        # 3. Translate Abstract
        abstract = metadata.get('abstract', '')
        translation = ""
        if abstract:
            if args.no_translate:
                print("Skipping translation as requested.")
            else:
                print("Translating abstract (this may take a moment)...")
                translation = translate_abstract(abstract)
                print("Translation completed.")
        else:
            print("No abstract found to translate.")

        # 4. Save to Obsidian
        print("Saving to Obsidian...")
        note_path = write_paper_note(metadata, translation)

        if note_path:
            print(f"Success! Note created: {note_path}")
            success_count += 1
        else:
            print(f"Error: Failed to create Obsidian note for {doi}.")
            failure_count += 1

    print("\n=== Summary ===")
    print(f"Total processed: {len(dois)}")
    print(f"Successful: {success_count}")
    print(f"Failed: {failure_count}")

if __name__ == "__main__":
    main()
