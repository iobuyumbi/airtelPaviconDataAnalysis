import csv
from difflib import SequenceMatcher

def normalize_name(name):
    """Normalize name for comparison (lowercase, strip whitespace)"""
    return name.strip().lower()

def fuzzy_match(name1, name2, threshold=0.8):
    """Check if two names are similar using fuzzy matching"""
    ratio = SequenceMatcher(None, normalize_name(name1), normalize_name(name2)).ratio()
    return ratio >= threshold

def compare_lists():
    """Compare schedule list with extracted list"""
    
    # Read schedule names
    schedule_names = set()
    schedule_dict = {}
    
    try:
        with open('names on schedule.csv', 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                name = row.get('Customer Name', '').strip()
                if name:
                    normalized = normalize_name(name)
                    schedule_names.add(normalized)
                    schedule_dict[normalized] = name
    except Exception as e:
        print(f"Error reading schedule file: {e}")
        return
    
    print(f"Loaded {len(schedule_names)} names from schedule")
    
    # Read extracted list and find done entries
    done_on_schedule = []
    done_not_on_schedule = []
    
    try:
        with open('WhatsApp Chat with Kisumu team 17-11-2025_extracted.csv', 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            for row in reader:
                name = row.get('name', '').strip()
                status = row.get('status', '').strip().lower()
                location = row.get('location', '').strip()
                region = row.get('region', '').strip()
                odu_imei = row.get('odu_imei', '').strip()
                
                # Check if status is completed
                completed_statuses = ['done', 'complete', 'done.', 'closed', 'active']
                
                if status in completed_statuses and name:
                    normalized_name = normalize_name(name)
                    
                    # Check for exact or fuzzy match in schedule
                    found = False
                    for scheduled_normalized, scheduled_original in schedule_dict.items():
                        if normalized_name == scheduled_normalized or fuzzy_match(name, scheduled_original):
                            done_on_schedule.append({
                                'name': name,
                                'scheduled_name': scheduled_original,
                                'location': location,
                                'region': region,
                                'odu_imei': odu_imei,
                                'status': status
                            })
                            found = True
                            break
                    
                    if not found:
                        done_not_on_schedule.append({
                            'name': name,
                            'location': location,
                            'region': region,
                            'odu_imei': odu_imei,
                            'status': status
                        })
    
    except Exception as e:
        print(f"Error reading extracted file: {e}")
        return
    
    # Display results
    print("\n" + "=" * 80)
    print("COMPARISON RESULTS")
    print("=" * 80)
    print(f"\n✓ Done entries found on schedule: {len(done_on_schedule)}")
    print(f"✗ Done entries NOT on schedule: {len(done_not_on_schedule)}")
    print(f"📊 Total done entries: {len(done_on_schedule) + len(done_not_on_schedule)}")
    print("\n" + "=" * 80)
    
    # Save done on schedule to CSV
    output_file = 'done_on_schedule.csv'
    try:
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            fieldnames = ['name', 'scheduled_name', 'location', 'region', 'odu_imei', 'status']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for customer in sorted(done_on_schedule, key=lambda x: x['name']):
                writer.writerow({
                    'name': customer['name'],
                    'scheduled_name': customer['scheduled_name'],
                    'location': customer['location'],
                    'region': customer['region'],
                    'odu_imei': customer['odu_imei'],
                    'status': customer['status']
                })
        
        print(f"\n✓ Saved {len(done_on_schedule)} done customers to: {output_file}")
    
    except Exception as e:
        print(f"Error saving done_on_schedule.csv: {e}")
    
    # Save done not on schedule to CSV
    output_file2 = 'done_not_on_schedule.csv'
    try:
        with open(output_file2, 'w', newline='', encoding='utf-8') as f:
            fieldnames = ['name', 'location', 'region', 'odu_imei', 'status']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for customer in sorted(done_not_on_schedule, key=lambda x: x['name']):
                writer.writerow({
                    'name': customer['name'],
                    'location': customer['location'],
                    'region': customer['region'],
                    'odu_imei': customer['odu_imei'],
                    'status': customer['status']
                })
        
        print(f"✓ Saved {len(done_not_on_schedule)} done customers NOT on schedule to: {output_file2}")
    
    except Exception as e:
        print(f"Error saving done_not_on_schedule.csv: {e}")
    
    # Display done on schedule list
    if done_on_schedule:
        print("\n" + "=" * 80)
        print("DONE CUSTOMERS ON SCHEDULE (Ready for Update):")
        print("=" * 80)
        for i, customer in enumerate(sorted(done_on_schedule, key=lambda x: x['name']), 1):
            print(f"{i}. {customer['name']} ({customer['location']}) - {customer['region']}")
    
    # Display done not on schedule
    if done_not_on_schedule:
        print("\n" + "=" * 80)
        print("DONE CUSTOMERS NOT ON SCHEDULE (New Completions):")
        print("=" * 80)
        for i, customer in enumerate(sorted(done_not_on_schedule, key=lambda x: x['name']), 1):
            print(f"{i}. {customer['name']} ({customer['location']}) - {customer['region']}")

if __name__ == "__main__":
    print("Schedule Comparison Tool")
    print("=" * 80)
    compare_lists()
    print("\n" + "=" * 80)
    print("Comparison complete!")
