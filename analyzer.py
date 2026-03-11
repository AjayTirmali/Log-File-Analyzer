import re
from collections import Counter, defaultdict
from datetime import datetime
from typing import Dict, List, Tuple
import json


class LogAnalyzer:
    """Analyzes server log files for errors, warnings, and patterns."""
    
    def __init__(self, log_file: str):
        """
        Initialize the LogAnalyzer.
        
        Args:
            log_file: Path to the log file to analyze
        """
        self.log_file = log_file
        self.logs = []
        self.errors = []
        self.warnings = []
        self.infos = []
        self.unknowns = []
        
    def read_logs(self) -> None:
        """Read logs from file and store them."""
        try:
            with open(self.log_file, 'r', encoding='utf-8') as f:
                self.logs = f.readlines()
            print(f"✓ Successfully read {len(self.logs)} log entries from {self.log_file}")
        except FileNotFoundError:
            print(f"✗ Error: File '{self.log_file}' not found.")
            self.logs = []
        except Exception as e:
            print(f"✗ Error reading file: {e}")
            self.logs = []
    
    def parse_logs(self) -> None:
        """Parse log entries and categorize them by log level."""
        # Regex pattern to match log format: [TIME] LEVEL: MESSAGE
        pattern = r'\[?(.*?)\]?\s*(ERROR|WARNING|INFO|DEBUG|CRITICAL):\s*(.*)'
        
        for log_line in self.logs:
            log_line = log_line.strip()
            if not log_line:
                continue
                
            match = re.match(pattern, log_line, re.IGNORECASE)
            
            if match:
                timestamp = match.group(1) if match.group(1) else "N/A"
                level = match.group(2).upper()
                message = match.group(3)
                
                log_entry = {
                    'timestamp': timestamp,
                    'level': level,
                    'message': message,
                    'raw': log_line
                }
                
                if level == 'ERROR':
                    self.errors.append(log_entry)
                elif level == 'WARNING':
                    self.warnings.append(log_entry)
                elif level == 'INFO':
                    self.infos.append(log_entry)
                else:
                    self.unknowns.append(log_entry)
            else:
                # Treat unmatched logs as unknown
                self.unknowns.append({
                    'timestamp': 'N/A',
                    'level': 'UNKNOWN',
                    'message': log_line,
                    'raw': log_line
                })
    
    def count_errors_warnings(self) -> Dict[str, int]:
        """
        Count total errors and warnings.
        
        Returns:
            Dictionary with counts
        """
        return {
            'ERRORS': len(self.errors),
            'WARNINGS': len(self.warnings),
            'INFO': len(self.infos),
            'UNKNOWN': len(self.unknowns),
            'TOTAL': len(self.logs)
        }
    
    def get_most_frequent_error(self, top_n: int = 5) -> List[Tuple[str, int]]:
        """
        Find the most frequent errors.
        
        Args:
            top_n: Number of top errors to return
            
        Returns:
            List of tuples (error_message, count)
        """
        if not self.errors:
            return []
        
        error_messages = [error['message'] for error in self.errors]
        error_counter = Counter(error_messages)
        return error_counter.most_common(top_n)
    
    def get_most_frequent_warning(self, top_n: int = 5) -> List[Tuple[str, int]]:
        """
        Find the most frequent warnings.
        
        Args:
            top_n: Number of top warnings to return
            
        Returns:
            List of tuples (warning_message, count)
        """
        if not self.warnings:
            return []
        
        warning_messages = [warning['message'] for warning in self.warnings]
        warning_counter = Counter(warning_messages)
        return warning_counter.most_common(top_n)
    
    def get_error_patterns(self) -> Dict[str, int]:
        """
        Extract common error patterns using regex.
        
        Returns:
            Dictionary of error patterns and their counts
        """
        patterns = defaultdict(int)
        
        for error in self.errors:
            message = error['message'].lower()
            
            # Extract key patterns
            if 'connection' in message or 'connect' in message:
                patterns['Connection Issues'] += 1
            if 'timeout' in message:
                patterns['Timeout'] += 1
            if 'permission' in message or 'denied' in message:
                patterns['Permission Issues'] += 1
            if 'memory' in message or 'heap' in message:
                patterns['Memory Issues'] += 1
            if 'database' in message or 'db' in message:
                patterns['Database Issues'] += 1
            if 'file' in message or 'path' in message:
                patterns['File/Path Issues'] += 1
            if 'authentication' in message or 'auth' in message:
                patterns['Authentication Issues'] += 1
            if 'network' in message or 'socket' in message:
                patterns['Network Issues'] += 1
            if not any(key in patterns for key in patterns.keys() 
                      if patterns[key] > 0):
                patterns['Other'] += 1
        
        return dict(patterns) if patterns else {}
    
    def generate_summary_report(self) -> str:
        """
        Generate a comprehensive summary report.
        
        Returns:
            Formatted summary report as string
        """
        counts = self.count_errors_warnings()
        
        report = []
        report.append("=" * 70)
        report.append("LOG FILE ANALYZER - SUMMARY REPORT")
        report.append("=" * 70)
        report.append(f"\nFile: {self.log_file}")
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Overview statistics
        report.append("\n" + "-" * 70)
        report.append("OVERVIEW STATISTICS")
        report.append("-" * 70)
        report.append(f"Total Log Entries:  {counts['TOTAL']}")
        report.append(f"Errors:             {counts['ERRORS']}")
        report.append(f"Warnings:           {counts['WARNINGS']}")
        report.append(f"Info Messages:      {counts['INFO']}")
        report.append(f"Unknown:            {counts['UNKNOWN']}")
        
        # Calculate percentages
        if counts['TOTAL'] > 0:
            error_pct = (counts['ERRORS'] / counts['TOTAL']) * 100
            warning_pct = (counts['WARNINGS'] / counts['TOTAL']) * 100
            report.append(f"\nError Rate:         {error_pct:.2f}%")
            report.append(f"Warning Rate:       {warning_pct:.2f}%")
        
        # Top Errors
        report.append("\n" + "-" * 70)
        report.append("TOP 5 MOST FREQUENT ERRORS")
        report.append("-" * 70)
        top_errors = self.get_most_frequent_error(5)
        if top_errors:
            for idx, (error, count) in enumerate(top_errors, 1):
                report.append(f"{idx}. [{count}] {error}")
        else:
            report.append("No errors found.")
        
        # Top Warnings
        report.append("\n" + "-" * 70)
        report.append("TOP 5 MOST FREQUENT WARNINGS")
        report.append("-" * 70)
        top_warnings = self.get_most_frequent_warning(5)
        if top_warnings:
            for idx, (warning, count) in enumerate(top_warnings, 1):
                report.append(f"{idx}. [{count}] {warning}")
        else:
            report.append("No warnings found.")
        
        # Error Patterns
        report.append("\n" + "-" * 70)
        report.append("ERROR PATTERNS DETECTED")
        report.append("-" * 70)
        patterns = self.get_error_patterns()
        if patterns:
            for pattern, count in sorted(patterns.items(), key=lambda x: x[1], reverse=True):
                if count > 0:
                    report.append(f"• {pattern}: {count}")
        else:
            report.append("No specific error patterns detected.")
        
        # Health Status
        report.append("\n" + "-" * 70)
        report.append("SYSTEM HEALTH STATUS")
        report.append("-" * 70)
        if counts['ERRORS'] == 0 and counts['WARNINGS'] == 0:
            report.append("✓ HEALTHY - No errors or warnings detected")
        elif counts['ERRORS'] == 0:
            report.append("⚠ ACCEPTABLE - No errors, but warnings present")
        elif error_pct > 20:
            report.append("✗ CRITICAL - High error rate detected (>20%)")
        else:
            report.append("⚠ WARNING - Errors detected, review recommended")
        
        report.append("\n" + "=" * 70)
        
        return "\n".join(report)
    
    def export_to_json(self, output_file: str = None) -> str:
        """
        Export analysis results to JSON format.
        
        Args:
            output_file: Output file path (default: log_analysis_report.json)
            
        Returns:
            JSON string
        """
        if output_file is None:
            output_file = "log_analysis_report.json"
        
        data = {
            'file': self.log_file,
            'timestamp': datetime.now().isoformat(),
            'statistics': self.count_errors_warnings(),
            'top_errors': [{'error': e[0], 'count': e[1]} for e in self.get_most_frequent_error()],
            'top_warnings': [{'warning': w[0], 'count': w[1]} for w in self.get_most_frequent_warning()],
            'error_patterns': self.get_error_patterns()
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4)
            
        print(f"✓ Report exported to {output_file}")
        return json.dumps(data, indent=4)
    
    def analyze(self) -> None:
        """Run complete analysis workflow."""
        self.read_logs()
        if self.logs:
            self.parse_logs()
            print(f"✓ Parsed {len(self.logs)} log entries")
