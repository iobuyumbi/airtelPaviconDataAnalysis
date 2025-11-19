import csv
import tkinter as tk
from tkinter import filedialog
from collections import defaultdict

def select_csv_file():
    """Open file dialog to select the extracted CSV file"""
    root = tk.Tk()
    root.withdraw()
    return filedialog.askopenfilename(
        title="Select Extracted CSV File",
        filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
    )

def compare_customer_lists(csv_file):
    """Compare customer names and categorize by status"""
    completed = []
    pending = []
    missing_imei = []
    double_entries = []
    
    try:
        with open(csv_file, 'r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            
            for row in reader:
                name = row.get('name', '').strip()
                status = row.get('status', '').strip().lower()
                double_entry = row.get('double_entry', 'NO').strip().upper()
                missing_imei_flag = row.get('missing_imei', 'NO').strip().upper()
                location = row.get('location', '').strip()
                region = row.get('region', '').strip()
                odu_imei = row.get('odu_imei', '').strip()
                
                if not name:
                    continue
                
                # Categorize by status
                completed_statuses = ['done', 'complete', 'done.', 'closed', 'active']
                
                if double_entry == 'YES':
                    double_entries.append({
                        'name': name,
                        'status': status,
                        'location': location,
                        'region': region,
                        'odu_imei': odu_imei
                    })
                elif missing_imei_flag == 'YES':
                    missing_imei.append({
                        'name': name,
                        'status': status,
                        'location': location,
                        'region': region
                    })
                elif status in completed_statuses:
                    completed.append({
                        'name': name,
                        'status': status,
                        'location': location,
                        'region': region,
                        'odu_imei': odu_imei
                    })
                else:
                    pending.append({
                        'name': name,
                        'status': status,
                        'location': location,
                        'region': region,
                        'odu_imei': odu_imei
                    })
        
        return {
            'completed': completed,
            'pending': pending,
            'missing_imei': missing_imei,
            'double_entries': double_entries
        }
    
    except Exception as e:
        print(f"Error reading CSV: {e}")
        return None

def save_comparison_report(data, output_file):
    """Save comparison report to a text file"""
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("CUSTOMER STATUS COMPARISON REPORT\n")
            f.write("=" * 80 + "\n\n")
            
            # Completed customers
            f.write(f"COMPLETED CUSTOMERS ({len(data['completed'])} total)\n")
            f.write("-" * 80 + "\n")
            for customer in sorted(data['completed'], key=lambda x: x['name']):
                f.write(f"Name: {customer['name']}\n")
                f.write(f"  Status: {customer['status']}\n")
                f.write(f"  Location: {customer['location']}\n")
                f.write(f"  Region: {customer['region']}\n")
                f.write(f"  ODU IMEI: {customer['odu_imei']}\n")
                f.write("\n")
            
            # Pending customers
            f.write(f"\n\nPENDING CUSTOMERS ({len(data['pending'])} total)\n")
            f.write("-" * 80 + "\n")
            for customer in sorted(data['pending'], key=lambda x: x['name']):
                f.write(f"Name: {customer['name']}\n")
                f.write(f"  Status: {customer['status']}\n")
                f.write(f"  Location: {customer['location']}\n")
                f.write(f"  Region: {customer['region']}\n")
                f.write(f"  ODU IMEI: {customer['odu_imei']}\n")
                f.write("\n")
            
            # Missing IMEI
            if data['missing_imei']:
                f.write(f"\n\nMISSING IMEI (Completed but no IMEI) ({len(data['missing_imei'])} total)\n")
                f.write("-" * 80 + "\n")
                for customer in sorted(data['missing_imei'], key=lambda x: x['name']):
                    f.write(f"Name: {customer['name']}\n")
                    f.write(f"  Status: {customer['status']}\n")
                    f.write(f"  Location: {customer['location']}\n")
                    f.write(f"  Region: {customer['region']}\n")
                    f.write("\n")
            
            # Double entries
            if data['double_entries']:
                f.write(f"\n\nDOUBLE ENTRIES ({len(data['double_entries'])} total)\n")
                f.write("-" * 80 + "\n")
                for customer in sorted(data['double_entries'], key=lambda x: x['name']):
                    f.write(f"Name: {customer['name']}\n")
                    f.write(f"  Status: {customer['status']}\n")
                    f.write(f"  Location: {customer['location']}\n")
                    f.write(f"  Region: {customer['region']}\n")
                    f.write(f"  ODU IMEI: {customer['odu_imei']}\n")
                    f.write("\n")
            
            f.write("\n" + "=" * 80 + "\n")
            f.write("END OF REPORT\n")
            f.write("=" * 80 + "\n")
        
        print(f"\nReport saved to: {output_file}")
    
    except Exception as e:
        print(f"Error saving report: {e}")

def display_summary(data):
    """Display summary statistics"""
    print("\n" + "=" * 80)
    print("CUSTOMER STATUS SUMMARY")
    print("=" * 80)
    print(f"✓ Completed: {len(data['completed'])}")
    print(f"⏳ Pending: {len(data['pending'])}")
    print(f"⚠️  Missing IMEI: {len(data['missing_imei'])}")
    print(f"⚠️  Double Entries: {len(data['double_entries'])}")
    print(f"📊 Total: {len(data['completed']) + len(data['pending']) + len(data['missing_imei']) + len(data['double_entries'])}")
    print("=" * 80 + "\n")
    
    # Display completed customers for easy reference
    if data['completed']:
        print("COMPLETED CUSTOMERS (Ready for Schedule Update):")
        print("-" * 80)
        for i, customer in enumerate(sorted(data['completed'], key=lambda x: x['name']), 1):
            print(f"{i}. {customer['name']} - {customer['location']} ({customer['region']})")
        print()

def main():
    print("Customer Status Comparison Tool")
    print("=" * 80)
    
    csv_file = select_csv_file()
    if not csv_file:
        print("No file selected. Exiting...")
        return
    
    print(f"\nSelected file: {csv_file}")
    print("Processing...")
    
    data = compare_customer_lists(csv_file)
    if not data:
        print("Failed to process file.")
        return
    
    # Display summary
    display_summary(data)
    
    # Save detailed report
    output_file = csv_file.replace('.csv', '_comparison_report.txt')
    save_comparison_report(data, output_file)
    
    print("Comparison complete!")

if __name__ == "__main__":
    main()
