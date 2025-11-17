import re
import tkinter as tk
from tkinter import filedialog
import csv

def select_file():
    """Open file dialog to select the WhatsApp chat .txt file"""
    root = tk.Tk()
    root.withdraw()  # Hide the main window
    return filedialog.askopenfilename(
        title="Select WhatsApp Chat Export File",
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
    )

def extract_data(file_path):
    """Extract Name, Location, Status, ODU IMEI, Tech Name and Activated Line from chat file"""
    extracted_data = []

    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()

        print(f"\nFile loaded: {len(content)} characters")

        # Define regex patterns for key-value pairs
        patterns = {
            'name': re.compile(r'NAME\s*:\s*([^\n]+)', re.IGNORECASE),
            'location': re.compile(r'LOCATION\s*:\s*([^\n]+)', re.IGNORECASE),
            'status': re.compile(r'STATUS\s*:\s*([^\n]+)', re.IGNORECASE),
            'odu_imei': re.compile(r'(?:ODU\s*IMEI|IMEI)\s*(?:NUMBER)?\s*:\s*(\d+)', re.IGNORECASE),
            'tech_name': re.compile(r'(?:Tech\.|Technician)\s*([^\n]+)', re.IGNORECASE),
            'activated': re.compile(r'ACTIVATED\s*LINE\s*:\s*(\d+)', re.IGNORECASE)
        }

        # Find all matches with their positions
        matches = []
        for field, regex in patterns.items():
            for m in regex.finditer(content):
                matches.append({
                    'field': field,
                    'value': m.group(1).strip(),
                    'position': m.start()
                })

        if not matches:
            print("No matching patterns found.")
            return []

        # Sort by position
        matches.sort(key=lambda x: x['position'])

        # Group matches into records
        # A new record starts when we see a 'name' field after already having one
        current_record = {}
        for item in matches:
            field, value = item['field'], item['value']
            
            # If we encounter a 'name' field and already have one, save current record
            if field == 'name' and 'name' in current_record:
                extracted_data.append(current_record.copy())
                current_record = {}
            
            current_record[field] = value

        # Don't forget the last record
        if current_record:
            extracted_data.append(current_record)

        print(f"\nExtracted {len(extracted_data)} record(s)")
        return extracted_data

    except FileNotFoundError:
        print(f"Error: File not found at {file_path}")
        return []
    except Exception as e:
        print(f"Error reading file: {e}")
        return []

def save_to_csv(data, output_path):
    """Save extracted data to CSV file"""
    if not data:
        print("No data to save.")
        return

    headers = ['Name', 'Location', 'Status', 'ODU IMEI', 'Tech Name', 'Activated']
    fieldnames = [h.lower().replace(' ', '_') for h in headers]

    try:
        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()

            for record in data:
                writer.writerow({
                    'name': record.get('name', ''),
                    'location': record.get('location', ''),
                    'status': record.get('status', ''),
                    'odu_imei': record.get('odu_imei', ''),
                    'tech_name': record.get('tech_name', ''),
                    'activated': record.get('activated', '')
                })

        print(f"\nData successfully saved to {output_path}")

    except Exception as e:
        print(f"Error saving to CSV: {e}")

def main():
    print("WhatsApp Chat Data Extractor")
    print("=" * 40)

    input_file = select_file()
    if not input_file:
        print("No file selected. Exiting...")
        return

    print(f"\nSelected file: {input_file}")
    data = extract_data(input_file)

    if not data:
        print("\nNo data found. Ensure file contains fields like:")
        print("  - Name: John Doe")
        print("  - Location: Nairobi")
        print("  - Status: Complete")
        print("  - ODU IMEI: 123456789012345")
        print("  - Tech Name: Mike")
        print("  - Activated: 1234567890")
        return

    for i, record in enumerate(data, 1):
        print(f"\nRecord {i}:")
        for key in ['name', 'location', 'status', 'odu_imei', 'tech_name', 'activated']:
            display_key = key.replace('_', ' ').title()
            print(f"  {display_key}: {record.get(key, 'N/A')}")

    output_file = input_file.replace('.txt', '_extracted.csv')
    save_to_csv(data, output_file)

    print("\nExtraction complete!")

if __name__ == "__main__":
    main()
