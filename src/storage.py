import csv
import json
import os
from collections import Counter
from extractor import JobApplication

# Our two database files
CSV_FILE = "applications.csv"
RAW_DB_FILE = "raw_descriptions.jsonl"

FIELDNAMES = ["company", "job_title", "location", "pay", "status", "date_applied", "skills"]

def save_application(job: JobApplication, raw_text: str, csv_filename: str = CSV_FILE, raw_filename: str = RAW_DB_FILE):
    """Saves parsed data to CSV and the raw description to a JSONL database."""
    
    # --- 1. SAVE TO CSV ---
    file_exists = os.path.isfile(csv_filename)
    with open(csv_filename, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        if not file_exists:
            writer.writeheader()
            
        row = job.model_dump(exclude={"is_valid_job"})
        row['skills'] = ", ".join(row['skills']) 
        writer.writerow(row)
        print(f"Saved metadata for {job.company} to {csv_filename}")

    # --- 2. SAVE TO RAW DATABASE (JSONL) ---
    # Create a dictionary tying the raw text to its basic identifiers
    raw_record = {
        "company": job.company,
        "job_title": job.job_title,
        "date_applied": job.date_applied,
        "raw_text": raw_text
    }
    
    # Append it as a single, serialized string ending with a newline
    with open(raw_filename, mode='a', encoding='utf-8') as f:
        f.write(json.dumps(raw_record) + "\n")
    print(f"Saved raw description to {raw_filename}")

def update_status(company_name: str, job_title: str, new_status: str, filename: str = CSV_FILE) -> bool:
    """Finds an application by company and title, then updates its status in the CSV."""
    if not os.path.isfile(filename):
        print(" No applications file found.")
        return False

    updated = False
    rows = []
    
    with open(filename, mode='r', newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Check that BOTH the company and the job title match (case-insensitive)
            if (row['company'].lower() == company_name.lower() and 
                row['job_title'].lower() == job_title.lower()):
                
                row['status'] = new_status
                updated = True
            rows.append(row)
            
    if updated:
        with open(filename, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            writer.writeheader()
            writer.writerows(rows)
        print(f"Updated status for '{job_title}' at {company_name} to '{new_status}'")
        return True
    else:
        print(f"Could not find a '{job_title}' application for {company_name}.")
        return False

def list_applications(filename: str = CSV_FILE) -> list[dict]:
    """Returns all saved applications as a list of dicts, skills split into a list."""
    if not os.path.isfile(filename):
        return []

    applications = []
    with open(filename, mode='r', newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            row['skills'] = [skill.strip() for skill in row['skills'].split(",")] if row['skills'] else []
            applications.append(row)
    return applications

def get_dashboard_stats(filename: str = CSV_FILE, top_n: int = 5) -> dict:
    """Computes total applications, status breakdown, and top demanded skills."""
    applications = list_applications(filename)

    total_applications = len(applications)
    status_counts = Counter(app['status'] for app in applications)

    all_skills = []
    for app in applications:
        all_skills.extend(app['skills'])
    top_skills = Counter(all_skills).most_common(top_n)

    return {
        "total_applications": total_applications,
        "status_counts": dict(status_counts),
        "top_skills": [{"skill": skill, "count": count} for skill, count in top_skills],
    }

def view_dashboard(filename: str = CSV_FILE):
    """Reads all saved jobs and prints a summary dashboard of statuses and skills."""
    if not os.path.isfile(filename):
        print("No applications file found.")
        return

    stats = get_dashboard_stats(filename, top_n=5)
    total_applications = stats["total_applications"]

    # --- Print the Dashboard ---
    print("\n" + "="*35)
    print(" JOB APPLICATION DASHBOARD ")
    print("="*35)
    print(f"Total Applications Tracked: {total_applications}")

    print("\n--- Pipeline Status ---")
    for status, count in stats["status_counts"].items():
        # Calculate the percentage for each status
        percentage = (count / total_applications) * 100
        print(f"{status}: {count} ({percentage:.1f}%)")

    if stats["top_skills"]:
        print("\n--- Top 5 Demanded Skills ---")
        for entry in stats["top_skills"]:
            print(f"{entry['skill']}: {entry['count']} occurrences")
    print("="*35 + "\n")