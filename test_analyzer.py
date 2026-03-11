#!/usr/bin/env python3
"""
Unit tests for the Log File Analyzer
Run with: pytest test_analyzer.py
or: python -m unittest test_analyzer.py
"""

import unittest
import tempfile
import os
from analyzer import LogAnalyzer


class TestLogAnalyzer(unittest.TestCase):
    """Test cases for LogAnalyzer class."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create a temporary log file
        self.temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log')
        self.temp_file.write("""[2026-03-12 08:15:32] ERROR: Database connection failed
[2026-03-12 08:15:45] INFO: User logged in
[2026-03-12 08:16:02] WARNING: High memory usage detected
[2026-03-12 08:16:15] ERROR: Database connection failed
[2026-03-12 08:16:30] INFO: Request processed successfully
[2026-03-12 08:16:45] ERROR: Timeout while connecting to database
[2026-03-12 08:17:00] WARNING: Disk space running low
[2026-03-12 08:17:15] INFO: Backup process started
[2026-03-12 08:17:30] ERROR: Permission denied accessing file
[2026-03-12 08:17:45] WARNING: CPU usage at 85%
""")
        self.temp_file.close()
        self.analyzer = LogAnalyzer(self.temp_file.name)
    
    def tearDown(self):
        """Clean up test fixtures."""
        os.unlink(self.temp_file.name)
    
    def test_read_logs(self):
        """Test reading log file."""
        self.analyzer.read_logs()
        self.assertEqual(len(self.analyzer.logs), 10)
    
    def test_parse_logs(self):
        """Test parsing logs."""
        self.analyzer.read_logs()
        self.analyzer.parse_logs()
        self.assertEqual(len(self.analyzer.errors), 4)
        self.assertEqual(len(self.analyzer.warnings), 3)
        self.assertEqual(len(self.analyzer.infos), 3)
    
    def test_count_errors_warnings(self):
        """Test error and warning counting."""
        self.analyzer.read_logs()
        self.analyzer.parse_logs()
        counts = self.analyzer.count_errors_warnings()
        
        self.assertEqual(counts['ERRORS'], 4)
        self.assertEqual(counts['WARNINGS'], 3)
        self.assertEqual(counts['INFO'], 3)
        self.assertEqual(counts['TOTAL'], 10)
    
    def test_most_frequent_error(self):
        """Test finding most frequent errors."""
        self.analyzer.read_logs()
        self.analyzer.parse_logs()
        top_errors = self.analyzer.get_most_frequent_error(1)
        
        self.assertEqual(len(top_errors), 1)
        self.assertEqual(top_errors[0][0], "Database connection failed")
        self.assertEqual(top_errors[0][1], 2)
    
    def test_error_patterns(self):
        """Test error pattern detection."""
        self.analyzer.read_logs()
        self.analyzer.parse_logs()
        patterns = self.analyzer.get_error_patterns()
        
        self.assertIn('Database Issues', patterns)
        self.assertIn('Connection Issues', patterns)
    
    def test_summary_report(self):
        """Test summary report generation."""
        self.analyzer.read_logs()
        self.analyzer.parse_logs()
        report = self.analyzer.generate_summary_report()
        
        self.assertIn('SUMMARY REPORT', report)
        self.assertIn('OVERVIEW STATISTICS', report)
        self.assertIn('Errors:', report)
        self.assertIn('Warnings:', report)
    
    def test_json_export(self):
        """Test JSON export functionality."""
        self.analyzer.read_logs()
        self.analyzer.parse_logs()
        
        # Create temp output file
        output_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        output_file.close()
        
        try:
            self.analyzer.export_to_json(output_file.name)
            
            # Verify file was created and has content
            self.assertTrue(os.path.exists(output_file.name))
            
            with open(output_file.name, 'r') as f:
                content = f.read()
                self.assertIn('statistics', content)
                self.assertIn('ERRORS', content)
        finally:
            os.unlink(output_file.name)
    
    def test_empty_log_file(self):
        """Test handling of empty log file."""
        # Create empty temp file
        empty_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log')
        empty_file.close()
        
        try:
            analyzer = LogAnalyzer(empty_file.name)
            analyzer.read_logs()
            analyzer.parse_logs()
            
            counts = analyzer.count_errors_warnings()
            self.assertEqual(counts['TOTAL'], 0)
        finally:
            os.unlink(empty_file.name)
    
    def test_nonexistent_file(self):
        """Test handling of nonexistent file."""
        analyzer = LogAnalyzer('/nonexistent/path/file.log')
        analyzer.read_logs()
        
        self.assertEqual(len(analyzer.logs), 0)


class TestLogParsing(unittest.TestCase):
    """Test log parsing with various formats."""
    
    def test_timestamp_parsing(self):
        """Test parsing logs with timestamps."""
        temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log')
        temp_file.write("[2026-03-12 08:15:32] ERROR: Test error\n")
        temp_file.close()
        
        try:
            analyzer = LogAnalyzer(temp_file.name)
            analyzer.read_logs()
            analyzer.parse_logs()
            
            self.assertEqual(len(analyzer.errors), 1)
            self.assertEqual(analyzer.errors[0]['timestamp'], '2026-03-12 08:15:32')
        finally:
            os.unlink(temp_file.name)
    
    def test_no_timestamp_parsing(self):
        """Test parsing logs without timestamps."""
        temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log')
        temp_file.write("ERROR: Test error\n")
        temp_file.close()
        
        try:
            analyzer = LogAnalyzer(temp_file.name)
            analyzer.read_logs()
            analyzer.parse_logs()
            
            self.assertEqual(len(analyzer.errors), 1)
        finally:
            os.unlink(temp_file.name)


if __name__ == '__main__':
    unittest.main()
