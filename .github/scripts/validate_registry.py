#!/usr/bin/env python3
"""
Validates the DEC registry table in registry.md.

Checks:
- Table header is intact and has the correct columns
- Every data row (excluding the placeholder row) has all 7 fields populated
- No field contains placeholder text
- Company website field looks like a URL
- No duplicate company names
"""

import re
import sys

REQUIRED_COLUMNS = 7
PLACEHOLDER_PATTERNS = [
    r"^\*\(your company here\)\*$",
    r"^$",
    r"^\s*$",
    r"^your company$",
    r"^tbd$",
    r"^n/a$",
    r"^placeholder$",
]
PLACEHOLDER_RE = re.compile("|".join(PLACEHOLDER_PATTERNS), re.IGNORECASE)

EXPECTED_HEADER = ["Company", "Website", "Location", "Enrolled By", "Title", "GitHub", "Date Enrolled"]

URL_RE = re.compile(r"^https?://[^\s]+\.[^\s]+$", re.IGNORECASE)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
GITHUB_RE = re.compile(r"^@[A-Za-z0-9\-]+$")


def parse_table_rows(lines):
    """
    Extract table rows from the ## Registry section only.
    Returns list of (line_num, cells).
    """
    rows = []
    in_registry_section = False

    for i, line in enumerate(lines, 1):
        stripped = line.strip()

        # Enter the registry section
        if re.match(r"^##\s+Registry", stripped):
            in_registry_section = True
            continue

        # Exit on the next ## heading
        if in_registry_section and re.match(r"^##", stripped):
            break

        if in_registry_section and stripped.startswith("|") and stripped.endswith("|"):
            cells = [c.strip() for c in stripped[1:-1].split("|")]
            rows.append((i, cells))

    return rows


def is_separator_row(cells):
    return all(re.match(r"^-+$", c.strip()) for c in cells if c.strip())


def is_placeholder_row(cells):
    return PLACEHOLDER_RE.match(cells[0].strip()) is not None


def validate(filepath):
    errors = []
    warnings = []

    with open(filepath, "r", encoding="utf-8") as f:
        lines = f.readlines()

    rows = parse_table_rows(lines)

    if not rows:
        errors.append("No table found in registry.md. Did you accidentally delete the table?")
        return errors, warnings

    # Validate header
    header_line_num, header_cells = rows[0]
    if len(header_cells) != REQUIRED_COLUMNS:
        errors.append(
            f"Line {header_line_num}: Header has {len(header_cells)} columns, expected {REQUIRED_COLUMNS}. "
            f"Do not modify the table header."
        )
    else:
        for i, (expected, actual) in enumerate(zip(EXPECTED_HEADER, header_cells)):
            if expected.lower() != actual.lower():
                errors.append(
                    f"Line {header_line_num}: Column {i+1} header is '{actual}', expected '{expected}'. "
                    f"Do not rename table columns."
                )

    # Skip header and separator rows, collect data rows
    data_rows = [
        (ln, cells) for (ln, cells) in rows[1:]
        if not is_separator_row(cells)
    ]

    if not data_rows:
        warnings.append("Registry table has no data rows yet. That's fine for a new repo.")
        return errors, warnings

    company_names = []

    for line_num, cells in data_rows:
        # Skip the placeholder row
        if is_placeholder_row(cells):
            continue

        if len(cells) != REQUIRED_COLUMNS:
            errors.append(
                f"Line {line_num}: Row has {len(cells)} columns, expected {REQUIRED_COLUMNS}. "
                f"Check your pipe characters."
            )
            continue

        company, website, location, enrolled_by, title, github, date = cells

        # Check for empty or placeholder fields
        for field_name, value in [
            ("Company", company),
            ("Website", website),
            ("Location", location),
            ("Enrolled By", enrolled_by),
            ("Title", title),
            ("GitHub", github),
            ("Date Enrolled", date),
        ]:
            if not value or PLACEHOLDER_RE.match(value):
                errors.append(f"Line {line_num}: '{field_name}' is empty or contains placeholder text.")

        # Validate website format
        if website and not URL_RE.match(website):
            errors.append(
                f"Line {line_num}: Website '{website}' does not look like a valid URL. "
                f"Must start with https:// or http://"
            )

        # Validate date format
        if date and not DATE_RE.match(date):
            errors.append(
                f"Line {line_num}: Date '{date}' must be in YYYY-MM-DD format."
            )

        # Validate GitHub handle
        if github and github != "—" and not GITHUB_RE.match(github):
            errors.append(
                f"Line {line_num}: GitHub handle '{github}' must start with @ (e.g. @yourusername)."
            )

        # Track for duplicates
        if company and not PLACEHOLDER_RE.match(company):
            normalized = company.lower().strip()
            if normalized in company_names:
                errors.append(f"Line {line_num}: Company '{company}' appears more than once in the registry.")
            else:
                company_names.append(normalized)

    return errors, warnings


def main():
    if len(sys.argv) < 2:
        print("Usage: validate_registry.py <path-to-registry.md>")
        sys.exit(1)

    filepath = sys.argv[1]
    errors, warnings = validate(filepath)

    if warnings:
        print("Warnings:")
        for w in warnings:
            print(f"  ⚠️  {w}")

    if errors:
        print(f"\nFound {len(errors)} error(s):\n")
        for e in errors:
            print(f"  ✗ {e}")
        sys.exit(1)
    else:
        enrolled = 0
        with open(filepath) as f:
            for line in f:
                stripped = line.strip()
                if (stripped.startswith("|") and stripped.endswith("|")
                        and "---" not in stripped
                        and "Company" not in stripped
                        and "your company here" not in stripped.lower()):
                    enrolled += 1

        print(f"✓ Registry is valid. {enrolled} company/companies enrolled.")
        sys.exit(0)


if __name__ == "__main__":
    main()
