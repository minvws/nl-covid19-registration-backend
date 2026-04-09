"""
This module provides functionality to deduplicate CSV file entries based on the 'bsn' value and 'date_of_vaccination'.
Entries with the same 'bsn' and a 'date_of_vaccination' within a week of each other are considered duplicates.
The entry with the most data fields filled among the duplicates is retained.

Usage:
    python -m tools.zkvi_deduplication input.csv

Arguments:
- input.csv: The input CSV file to process. The script creates 'input.dedup.csv' with deduplicated records.
"""

from typing import List, Dict, Tuple
import csv
import sys
from datetime import datetime, timedelta
from collections import defaultdict

DAYS = timedelta(days=7)


def parse_date(date_str: str) -> datetime:
    """Parses a date string to a datetime object."""
    return datetime.strptime(date_str, '%Y-%m-%d')


def filled_fields_count(row: Dict[str, str]) -> int:
    """Counts the number of non-empty fields in a CSV row."""
    return sum(bool(field.strip()) for field in row.values())


def read_csv(filename: str) -> Tuple[List[Dict[str, str]], List[str]]:
    """Reads a CSV file into a list of dictionaries."""
    with open(filename, 'r', newline='') as file:
        reader = csv.DictReader(file, delimiter=';')
        return list(reader), reader.fieldnames


def deduplicate(data: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """Deduplicates CSV entries."""
    grouped_data = defaultdict(list)
    for row in data:
        grouped_data[row['bsn']].append(row)

    deduplicated_data = []
    for entries in grouped_data.values():
        entries.sort(key=lambda x: (parse_date(x['date_of_vaccination']), -filled_fields_count(x)))
        deduplicated_group = []
        for entry in entries:
            if (
                not deduplicated_group
                or (
                    parse_date(entry['date_of_vaccination']) - parse_date(deduplicated_group[-1]['date_of_vaccination'])
                )
                > DAYS
            ):
                deduplicated_group.append(entry)
            elif filled_fields_count(entry) > filled_fields_count(deduplicated_group[-1]):
                deduplicated_group[-1] = entry
        deduplicated_data.extend(deduplicated_group)
    return deduplicated_data


def write_csv(filename: str, fieldnames: List[str], data: List[Dict[str, str]]):
    """Writes data to a CSV file."""
    with open(filename, 'w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, delimiter=';')
        writer.writeheader()
        for row in data:
            writer.writerow(row)


def main(input_file: str):
    """The main function that orchestrates the deduplication process."""
    data, fieldnames = read_csv(input_file)
    deduplicated_data = deduplicate(data)
    output_file = input_file.replace('.csv', '.dedup.csv')
    write_csv(output_file, fieldnames, deduplicated_data)
    print(f"Deduplication complete. Output file: {output_file}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Incorrect usage. Please provide the input CSV file as an argument.")
        print("Usage: python deduplicate.py input.csv")
        print("Outputs: input.dedup.csv")
        sys.exit(1)

    main(sys.argv[1])
