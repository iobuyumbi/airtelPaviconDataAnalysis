import re
import tkinter as tk
from tkinter import filedialog
import csv
from collections import defaultdict
import requests
import json

# Kenya regions and their areas (hardcoded reference)
KENYA_LOCATIONS = {
    'kisumu': [
        'kisumu', 'kisumu central', 'kisumu east', 'kisumu west', 'kisumu nyalenda', 'kisumu nyamassaria',
        'seme', 'muhoroni', 'nyando', 'nyakach', 'winam', 'rachuonyo', 'kabondo', 'karachuonyo', 'rongo',
        'kegogi', 'manyata skyway', 'kondele', 'airport', 'otonglo', 'lolwe', 'rabuor', 'kona mbuta',
        'ahero', 'garissa lodge', 'mowlem', 'kibos'
    ],
    'kakamega': [
        'kakamega', 'kakamega central', 'kakamega north', 'kakamega south', 'kakamega east',
        'kakamega west', 'shinyalu', 'lugari', 'mumias', 'navakholo', 'matungu', 'khwisero'
    ],
    'siaya': [
        'siaya', 'siaya central', 'siaya north', 'siaya south', 'siaya east', 'siaya west',
        'bondo', 'rarieda', 'ugunja', 'ugenya', 'gem', 'yala', 'alego'
    ]
}

def get_region_from_location(location_str):
    """Identify which region (Kisumu, Kakamega, Siaya) a location belongs to"""
    if not location_str or location_str.strip() == 'N/A':
        return 'Unknown'
    
    location_lower = location_str.lower().strip()
    
    # Use hardcoded reference for fast matching
    for region, areas in KENYA_LOCATIONS.items():
        if any(area in location_lower for area in areas):
            return region.capitalize()
    
    return 'Unknown'

def detect_missing_imei(data):
    """Detect entries marked as 'Done', 'Closed', or 'Active' that are missing IMEI numbers"""
    missing_imei = []
    
    for idx, record in enumerate(data):
        status = record.get('status', '').strip().lower()
        odu_imei = record.get('odu_imei', '').strip()
        
        # Check if status is completed (done, closed, active) but IMEI is missing
        completed_statuses = ['done', 'complete', 'done.', 'closed', 'active']
        if status in completed_statuses and not odu_imei:
            missing_imei.append({
                'index': idx,
                'name': record.get('name', ''),
                'status': record.get('status', ''),
                'location': record.get('location', '')
            })
    
    return missing_imei

def detect_double_entries(data):
    """Detect clients with multiple ODU IMEI numbers and flag them"""
    client_entries = defaultdict(list)
    
    # Group entries by client name
    for idx, record in enumerate(data):
        name = record.get('name', '').strip()
        if name:
            client_entries[name].append({
                'index': idx,
                'odu_imei': record.get('odu_imei', ''),
                'record': record
            })
    
    # Identify duplicates
    duplicates = {}
    for name, entries in client_entries.items():
        if len(entries) > 1:
            # Check if they have different ODU IMEI numbers
            odu_numbers = set(e['odu_imei'] for e in entries if e['odu_imei'])
            if len(odu_numbers) > 1:
                duplicates[name] = entries
    
    return duplicates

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
            'name': re.compile(r'(?:^|\n)(?:NAME|CLIENT)\s*:\s*([^\n]+)', re.IGNORECASE | re.MULTILINE),
            'location': re.compile(r'LOCATION\s*:\s*([^\n]+)', re.IGNORECASE),
            'status': re.compile(r'STATUS\s*:\s*([^\n]+)', re.IGNORECASE),
            'odu_imei': re.compile(r'(?:ODU\s*IMEI|IMEI)\s*(?:NUMBER)?\s*:\s*(\d+)', re.IGNORECASE),
            'tech_name': re.compile(r'(?:Tech\.|Technician)\s*:\s*([^\n]+)', re.IGNORECASE),
            'activated': re.compile(r'(?:ACTIVATED\s*LINE|MSISDN)\s*:\s*(\d+)', re.IGNORECASE)
        }

        # Find all matches with their positions, tracking the original field type
        matches = []
        for field, regex in patterns.items():
            for m in regex.finditer(content):
                # Track the actual matched text to distinguish CLIENT from NAME
                matched_text = content[m.start():m.start()+20].upper()
                is_client = 'CLIENT' in matched_text
                
                matches.append({
                    'field': field,
                    'value': m.group(1).strip(),
                    'position': m.start(),
                    'is_client': is_client if field == 'name' else None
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
            is_client = item.get('is_client', False)
            
            # If we encounter a 'name' field and already have one, save current record
            if field == 'name' and 'name' in current_record:
                extracted_data.append(current_record.copy())
                current_record = {}
            
            # Prioritize CLIENT over NAME (CLIENT is the actual customer)
            if field == 'name':
                # Only update name if: (1) we don't have one yet, or (2) this is CLIENT and we had NAME
                if 'name' not in current_record:
                    current_record[field] = value
                elif is_client and not current_record.get('_is_client', False):
                    # Replace NAME with CLIENT
                    current_record[field] = value
                    current_record['_is_client'] = True
                elif is_client:
                    current_record['_is_client'] = True
            else:
                current_record[field] = value

        # Don't forget the last record
        if current_record:
            # Remove the tracking flag before saving
            current_record.pop('_is_client', None)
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

    # Detect double entries and missing IMEI
    duplicates = detect_double_entries(data)
    missing_imei_list = detect_missing_imei(data)
    
    # Create a mapping of which records are duplicates
    duplicate_map = {}
    for name, entries in duplicates.items():
        # Sort by index to find the earliest
        sorted_entries = sorted(entries, key=lambda x: x['index'])
        earliest_idx = sorted_entries[0]['index']
        
        for entry in entries:
            idx = entry['index']
            duplicate_map[idx] = {
                'is_duplicate': True,
                'earliest_index': earliest_idx,
                'is_earliest': idx == earliest_idx
            }
    
    # Create a mapping for missing IMEI
    missing_imei_map = {item['index']: True for item in missing_imei_list}

    headers = ['Name', 'Location', 'Region', 'Status', 'ODU IMEI', 'Tech Name', 'Activated', 'Double Entry', 'Earliest Entry', 'Missing IMEI']
    fieldnames = [h.lower().replace(' ', '_') for h in headers]

    try:
        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()

            for idx, record in enumerate(data):
                location = record.get('location', '')
                region = get_region_from_location(location)
                dup_info = duplicate_map.get(idx, {})
                has_missing_imei = missing_imei_map.get(idx, False)
                
                writer.writerow({
                    'name': record.get('name', ''),
                    'location': location,
                    'region': region,
                    'status': record.get('status', ''),
                    'odu_imei': record.get('odu_imei', ''),
                    'tech_name': record.get('tech_name', ''),
                    'activated': record.get('activated', ''),
                    'double_entry': 'YES' if dup_info.get('is_duplicate') else 'NO',
                    'earliest_entry': 'YES' if dup_info.get('is_earliest') else 'NO',
                    'missing_imei': 'YES' if has_missing_imei else 'NO'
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

    # Detect and display issues
    duplicates = detect_double_entries(data)
    missing_imei_list = detect_missing_imei(data)
    
    if duplicates:
        print("\n⚠️  DOUBLE ENTRIES DETECTED:")
        print("=" * 40)
        for name, entries in duplicates.items():
            print(f"\nClient: {name}")
            for entry in entries:
                odu = entry['odu_imei']
                idx = entry['index']
                print(f"  - Record {idx + 1}: ODU IMEI {odu}")
    
    if missing_imei_list:
        print("\n⚠️  MISSING IMEI FOR COMPLETED ENTRIES:")
        print("=" * 40)
        for item in missing_imei_list:
            idx = item['index']
            name = item['name']
            location = item['location']
            print(f"  - Record {idx + 1}: {name} ({location})")
    
    for i, record in enumerate(data, 1):
        print(f"\nRecord {i}:")
        location = record.get('location', 'N/A')
        region = get_region_from_location(location)
        for key in ['name', 'location', 'status', 'odu_imei', 'tech_name', 'activated']:
            display_key = key.replace('_', ' ').title()
            print(f"  {display_key}: {record.get(key, 'N/A')}")
        print(f"  Region: {region}")

    output_file = input_file.replace('.txt', '_extracted.csv')
    save_to_csv(data, output_file)

    print("\nExtraction complete!")

if __name__ == "__main__":
    main()
