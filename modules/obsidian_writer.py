import os
import re
from config.settings import OBSIDIAN_PAPER_DIR

# macOSや一般的なファイルシステムで使えない文字
FORBIDDEN_CHARS = r'[\\/:\*\?"<>\|]'


def _sanitize_filename(name: str) -> str:
    cleaned = re.sub(FORBIDDEN_CHARS, " ", name)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _format_iso_date(date_parts) -> str:
    if not date_parts or not date_parts[0]:
        return ""
    y = date_parts[0]
    m = date_parts[1] if len(date_parts) > 1 else 1
    d = date_parts[2] if len(date_parts) > 2 else 1
    return f"{y:04d}-{m:02d}-{d:02d}"


def _yaml_str(value) -> str:
    if value is None:
        return '""'
    s = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{s}"'


def write_paper_note(metadata: dict, translation: str) -> str | None:
    """
    Obsidian vault に論文ノート(.md) を作成する。
    成功時はファイルパス、失敗・スキップ時は None を返す。
    同名ファイルが既に存在する場合は上書きせずスキップする。
    """
    if not OBSIDIAN_PAPER_DIR:
        print("Error: OBSIDIAN_PAPER_DIR not set.")
        return None

    try:
        os.makedirs(OBSIDIAN_PAPER_DIR, exist_ok=True)
    except Exception as e:
        print(f"Error creating Obsidian paper directory {OBSIDIAN_PAPER_DIR}: {e}")
        return None

    title = metadata.get("title") or "Untitled"
    safe_title = _sanitize_filename(title) or "Untitled"

    file_path = os.path.join(OBSIDIAN_PAPER_DIR, f"{safe_title}.md")
    if os.path.exists(file_path):
        print(f"Skipped (file already exists): {file_path}")
        return None

    first_author_family = metadata.get("first_author_family", "Unknown")
    year = metadata.get("year", "Unknown")
    alias = f"{first_author_family}{year}"

    authors_list = metadata.get("authors_list", [])
    authors_str = ", ".join(authors_list)

    pub_date = _format_iso_date(metadata.get("issued_date", []))

    frontmatter = [
        "---",
        f"title: {_yaml_str(title)}",
        "tags:",
        '  - "paper"',
        "aliases:",
        f"  - {_yaml_str(alias)}",
        "published: false",
        f"Authors: {_yaml_str(authors_str)}",
        f"DOI: {_yaml_str(metadata.get('doi', ''))}",
        f"First Author: {_yaml_str(metadata.get('first_author', ''))}",
        f"Journal: {_yaml_str(metadata.get('journal', ''))}",
        f"PMID: {_yaml_str(metadata.get('pmid') or '')}",
        f"Pages: {_yaml_str(metadata.get('page', ''))}",
        f"Publication Date: {_yaml_str(pub_date)}",
        f"Publisher: {_yaml_str(metadata.get('publisher', ''))}",
        f"URL: {_yaml_str(metadata.get('url', ''))}",
        f"Volume: {_yaml_str(metadata.get('volume', ''))}",
        'read: "No"',
        "---",
    ]

    abstract = metadata.get("abstract") or "No abstract available."
    translation_text = translation or "(翻訳なし)"

    body = [
        "",
        "",
        f"# {alias}",
        "",
        "## abstract",
        "",
        abstract,
        "",
        "## abstract(和訳)",
        "",
        translation_text,
        "",
        "## introduction(main)",
        "",
        "## results",
        "",
        "## discussion",
        "",
        "## メモ(疑問点など)",
        "",
    ]

    content = "\n".join(frontmatter + body)

    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        return file_path
    except Exception as e:
        print(f"Error writing Obsidian note: {e}")
        return None
