#!/usr/bin/env python3
"""
Log File Analyzer - Main Entry Point
Analyzes server log files for errors, warnings, and patterns.
"""

import sys
import os
from pathlib import Path
from analyzer import LogAnalyzer


def main():
    """Main function to run the log analyzer."""
    
    print("\n" + "=" * 70)
    print("         LOG FILE ANALYZER - Server Log Analysis Tool")
    print("=" * 70)
    
    # Get log file path from command line or prompt user
    if len(sys.argv) > 1:
        log_file = sys.argv[1]
    else:
        log_file = input("\nEnter the path to your log file: ").strip()
    
    # Validate file exists
    if not os.path.exists(log_file):
        print(f"\n✗ Error: File '{log_file}' does not exist.")
        print("Please provide a valid log file path.")
        return
    
    # Initialize analyzer
    analyzer = LogAnalyzer(log_file)
    
    # Run analysis
    print("\n" + "-" * 70)
    print("ANALYZING LOG FILE...")
    print("-" * 70)
    analyzer.analyze()
    
    if not analyzer.logs:
        print("No logs to analyze.")
        return
    
    # Display summary report
    print("\n" + analyzer.generate_summary_report())
    
    # Ask user for additional options
    while True:
        print("\n" + "-" * 70)
        print("OPTIONS:")
        print("-" * 70)
        print("1. View detailed errors")
        print("2. View detailed warnings")
        print("3. View error patterns")
        print("4. Export report to JSON")
        print("5. Count by log level")
        print("6. Exit")
        
        choice = input("\nSelect an option (1-6): ").strip()
        
        if choice == '1':
            show_detailed_errors(analyzer)
        elif choice == '2':
            show_detailed_warnings(analyzer)
        elif choice == '3':
            show_error_patterns(analyzer)
        elif choice == '4':
            export_report(analyzer, log_file)
        elif choice == '5':
            show_counts(analyzer)
        elif choice == '6':
            print("\n✓ Exiting Log File Analyzer. Goodbye!")
            break
        else:
            print("✗ Invalid option. Please select 1-6.")


def show_detailed_errors(analyzer):
    """Display detailed error information."""
    print("\n" + "=" * 70)
    print("DETAILED ERROR REPORT")
    print("=" * 70)
    
    if not analyzer.errors:
        print("No errors found in log file.")
        return
    
    print(f"\nTotal Errors: {len(analyzer.errors)}\n")
    
    # Show top errors with count
    top_errors = analyzer.get_most_frequent_error(10)
    print("Top 10 Most Frequent Errors:")
    print("-" * 70)
    for idx, (error, count) in enumerate(top_errors, 1):
        print(f"{idx}. [{count:3d} occurrences] {error}")
    
    # Show all unique errors
    print("\n" + "-" * 70)
    show_all = input("Show all error details? (y/n): ").lower().strip()
    
    if show_all == 'y':
        print("-" * 70)
        for idx, error in enumerate(analyzer.errors[:20], 1):  # Limit to first 20
            print(f"\n{idx}. [{error['timestamp']}] {error['message']}")
        if len(analyzer.errors) > 20:
            print(f"\n... and {len(analyzer.errors) - 20} more errors")


def show_detailed_warnings(analyzer):
    """Display detailed warning information."""
    print("\n" + "=" * 70)
    print("DETAILED WARNING REPORT")
    print("=" * 70)
    
    if not analyzer.warnings:
        print("No warnings found in log file.")
        return
    
    print(f"\nTotal Warnings: {len(analyzer.warnings)}\n")
    
    # Show top warnings with count
    top_warnings = analyzer.get_most_frequent_warning(10)
    print("Top 10 Most Frequent Warnings:")
    print("-" * 70)
    for idx, (warning, count) in enumerate(top_warnings, 1):
        print(f"{idx}. [{count:3d} occurrences] {warning}")
    
    # Show all unique warnings
    print("\n" + "-" * 70)
    show_all = input("Show all warning details? (y/n): ").lower().strip()
    
    if show_all == 'y':
        print("-" * 70)
        for idx, warning in enumerate(analyzer.warnings[:20], 1):  # Limit to first 20
            print(f"\n{idx}. [{warning['timestamp']}] {warning['message']}")
        if len(analyzer.warnings) > 20:
            print(f"\n... and {len(analyzer.warnings) - 20} more warnings")


def show_error_patterns(analyzer):
    """Display detected error patterns."""
    print("\n" + "=" * 70)
    print("ERROR PATTERNS ANALYSIS")
    print("=" * 70)
    
    patterns = analyzer.get_error_patterns()
    
    if not patterns:
        print("No error patterns detected.")
        return
    
    print("\nDetected Patterns:")
    print("-" * 70)
    for pattern, count in sorted(patterns.items(), key=lambda x: x[1], reverse=True):
        if count > 0:
            percentage = (count / len(analyzer.errors) * 100) if analyzer.errors else 0
            print(f"• {pattern:25s} {count:3d} ({percentage:5.1f}%)")


def show_counts(analyzer):
    """Display log level counts."""
    print("\n" + "=" * 70)
    print("LOG LEVEL COUNTS")
    print("=" * 70)
    
    counts = analyzer.count_errors_warnings()
    
    print("\nBreakdown by Log Level:")
    print("-" * 70)
    print(f"Errors:          {counts['ERRORS']:6d}")
    print(f"Warnings:        {counts['WARNINGS']:6d}")
    print(f"Info:            {counts['INFO']:6d}")
    print(f"Unknown:         {counts['UNKNOWN']:6d}")
    print("-" * 70)
    print(f"Total:           {counts['TOTAL']:6d}")
    
    if counts['TOTAL'] > 0:
        print("\nPercentage Distribution:")
        print("-" * 70)
        for level in ['ERRORS', 'WARNINGS', 'INFO', 'UNKNOWN']:
            pct = (counts[level] / counts['TOTAL']) * 100
            bar_length = int(pct / 5)
            bar = "█" * bar_length
            print(f"{level:12s} {pct:5.1f}% {bar}")


def export_report(analyzer, log_file):
    """Export the analysis report to JSON."""
    print("\n" + "=" * 70)
    print("EXPORT REPORT")
    print("=" * 70)
    
    # Suggest output filename
    base_name = Path(log_file).stem
    suggested_output = f"log_analysis_{base_name}.json"
    
    output_file = input(f"Enter output filename (default: {suggested_output}): ").strip()
    if not output_file:
        output_file = suggested_output
    
    analyzer.export_to_json(output_file)
    print(f"\n✓ Report successfully exported to {output_file}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n✓ Program terminated by user.")
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        sys.exit(1)
