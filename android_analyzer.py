
import os
import json
import sqlite3
import requests
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path

APP_NAME = "ANDROID DATA ANALYZER"
BASE_DIR = Path.home() / "android_analyzer"
DATA_DIR = BASE_DIR / "data"
REPORT_DIR = BASE_DIR / "reports"
DB_FILE = BASE_DIR / "analyzer.db"

for folder in (BASE_DIR, DATA_DIR, REPORT_DIR):
    folder.mkdir(parents=True, exist_ok=True)


def connect_db():
    db = sqlite3.connect(DB_FILE)
    db.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT,
            created_at TEXT,
            report_path TEXT
        )
    """)
    return db


def read_file(path):
    path = Path(path)

    if not path.is_file():
        raise FileNotFoundError("File not found")

    suffix = path.suffix.lower()

    if suffix == ".csv":
        try:
            return pd.read_csv(path)
        except UnicodeDecodeError:
            return pd.read_csv(path, encoding="latin-1")

    elif suffix == ".json":
        return pd.read_json(path)

    elif suffix == ".txt":
        return pd.read_csv(path, sep=None, engine="python")

    else:
        raise ValueError("Unsupported file format")


def analyze_data(data, filename):
    print("\n========== DATA ANALYSIS ==========")
    print("File:", filename)
    print("Total records:", len(data))
    print("Total columns:", len(data.columns))
    print("Column names:", list(data.columns))

    print("\nMissing values:")
    print(data.isnull().sum())

    print("\nDuplicate records:", data.duplicated().sum())

    print("\nData types:")
    print(data.dtypes)

    print("\nStatistical summary:")
    print(data.describe(include="all").to_string())

    report = f"""
ANDROID DATA ANALYSIS REPORT
============================

File: {filename}
Date: {datetime.now()}

Total Records: {len(data)}
Total Columns: {len(data.columns)}

Column Names:
{list(data.columns)}

Missing Values:
{data.isnull().sum().to_string()}

Duplicate Records:
{data.duplicated().sum()}

Data Types:
{data.dtypes.to_string()}

Statistical Summary:
{data.describe(include="all").to_string()}
"""

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = REPORT_DIR / f"analysis_report_{timestamp}.txt"

    report_file.write_text(report, encoding="utf-8")

    db = connect_db()
    db.execute(
        "INSERT INTO reports (filename, created_at, report_path) VALUES (?, ?, ?)",
        (filename, str(datetime.now()), str(report_file))
    )
    db.commit()
    db.close()

    print("\nReport saved:", report_file)
    print("Analysis completed successfully.")


def analyze_file():
    path = input("Enter file path: ").strip()
    try:
        data = read_file(path)
        analyze_data(data, Path(path).name)
    except Exception as error:
        print("Error:", error)


def analyze_folder():
    path = Path(input("Enter folder path: ").strip()).expanduser()

    if not path.is_dir():
        print("Folder not found.")
        return

    extensions = {".csv", ".json", ".txt"}

    for file in path.iterdir():
        if file.is_file() and file.suffix.lower() in extensions:
            try:
                data = read_file(file)
                analyze_data(data, file.name)
            except Exception as error:
                print(f"Error in {file.name}: {error}")


def public_api():
    url = input("Enter public API URL: ").strip()

    if not url.startswith(("https://", "http://")):
        print("Invalid URL.")
        return

    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()

        result = response.json()
        output = DATA_DIR / (
            "api_data_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".json"
        )

        output.write_text(
            json.dumps(result, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

        print("API data saved:", output)

        if isinstance(result, list):
            data = pd.DataFrame(result)
            analyze_data(data, output.name)
        elif isinstance(result, dict):
            data = pd.json_normalize(result)
            analyze_data(data, output.name)

    except Exception as error:
        print("API Error:", error)


def show_reports():
    db = connect_db()
    rows = db.execute(
        "SELECT id, filename, created_at, report_path FROM reports ORDER BY id DESC"
    ).fetchall()
    db.close()

    if not rows:
        print("No reports found.")
        return

    for row in rows:
        print("\nID:", row[0])
        print("File:", row[1])
        print("Date:", row[2])
        print("Report:", row[3])


def delete_report():
    show_reports()

    try:
        report_id = int(input("\nEnter report ID to delete: "))
        db = connect_db()

        row = db.execute(
            "SELECT report_path FROM reports WHERE id=?",
            (report_id,)
        ).fetchone()

        if row:
            path = Path(row[0])
            if path.is_file() and path.parent == REPORT_DIR:
                path.unlink()

            db.execute("DELETE FROM reports WHERE id=?", (report_id,))
            db.commit()
            print("Report deleted.")
        else:
            print("Report not found.")

        db.close()

    except ValueError:
        print("Enter a valid ID.")


def background_job():
    print("Background-ready analysis mode.")
    print("This script can be scheduled using Termux:Boot or Termux:JobScheduler.")
    analyze_folder()


def main():
    while True:
        print("\n" + "=" * 40)
        print(APP_NAME)
        print("=" * 40)

        print("1. Analyze one file")
        print("2. Analyze all supported files in folder")
        print("3. Fetch public API data")
        print("4. View saved reports")
        print("5. Delete a report")
        print("6. Run folder analysis")
        print("7. Exit")

        choice = input("\nSelect option: ").strip()

        if choice == "1":
            analyze_file()
        elif choice == "2":
            analyze_folder()
        elif choice == "3":
            public_api()
        elif choice == "4":
            show_reports()
        elif choice == "5":
            delete_report()
        elif choice == "6":
            background_job()
        elif choice == "7":
            print("Program closed.")
            break
        else:
            print("Invalid option.")


if __name__ == "__main__":
    main()
