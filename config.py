"""
Configuration file for Log File Analyzer
Customize patterns, colors, and behavior here
"""

# Error pattern definitions
# Add or modify patterns to customize error detection
ERROR_PATTERNS = {
    'Connection Issues': ['connection', 'connect', 'tcp', 'socket'],
    'Timeout': ['timeout', 'timed out', 'deadline exceeded'],
    'Permission Issues': ['permission denied', 'permission', 'denied', 'access denied'],
    'Memory Issues': ['memory', 'heap', 'oom', 'out of memory'],
    'Database Issues': ['database', 'db', 'sql', 'query', 'table'],
    'File/Path Issues': ['file', 'path', 'directory', 'not found'],
    'Authentication Issues': ['authentication', 'auth', 'login', 'password'],
    'Network Issues': ['network', 'socket', 'dns', 'endpoint'],
    'Service Issues': ['service', 'unavailable', 'offline', 'down'],
}

# Supported log levels (case-insensitive)
SUPPORTED_LOG_LEVELS = [
    'ERROR',
    'WARNING',
    'INFO',
    'DEBUG',
    'CRITICAL'
]

# Critical error threshold (%)
# If error rate exceeds this, system health is marked as CRITICAL
CRITICAL_ERROR_THRESHOLD = 20

# Warning threshold (%)
# If error rate exceeds this, system health shows as WARNING
WARNING_ERROR_THRESHOLD = 10

# Top N items to show by default
DEFAULT_TOP_N = 5

# JSON export settings
JSON_EXPORT_SETTINGS = {
    'indent': 4,
    'include_timestamp': True,
    'include_patterns': True,
}

# Report formatting
REPORT_SETTINGS = {
    'show_percentages': True,
    'show_patterns': True,
    'show_health_status': True,
    'max_errors_to_show': 20,
}

# Color codes for terminal output (for future enhancement)
COLORS = {
    'RESET': '\033[0m',
    'RED': '\033[91m',
    'GREEN': '\033[92m',
    'YELLOW': '\033[93m',
    'BLUE': '\033[94m',
    'CYAN': '\033[96m',
}

# Health status messages
HEALTH_STATUS = {
    'HEALTHY': '✓ HEALTHY - No errors or warnings detected',
    'ACCEPTABLE': '⚠ ACCEPTABLE - No errors, but warnings present',
    'WARNING': '⚠ WARNING - Errors detected, review recommended',
    'CRITICAL': '✗ CRITICAL - High error rate detected (>20%)',
}

# Logging regex patterns
# Modify these to match your specific log format
LOG_PATTERNS = {
    'standard': r'\[?(.*?)\]?\s*(ERROR|WARNING|INFO|DEBUG|CRITICAL):\s*(.*)',
    'syslog': r'(\w+\s+\d+\s+\d+:\d+:\d+)\s+(\w+)\s+(\w+)\[(\d+)\]:\s*(.*)',
    'json': None,  # For future JSON log support
}

# Output format
OUTPUT_FORMAT = 'text'  # Options: 'text', 'json', 'csv'

# Batch processing settings
BATCH_SETTINGS = {
    'max_files': 10,
    'merge_reports': True,
}

# For future use - real-time monitoring settings
REALTIME_SETTINGS = {
    'enabled': False,
    'check_interval': 5,  # seconds
    'buffer_size': 1000,
}
