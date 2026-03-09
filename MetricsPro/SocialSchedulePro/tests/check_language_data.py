#!/usr/bin/env python3
"""
Check the exact language metrics data structure
"""

import sys
import os
import json

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database_new import create_app
from models_new import MetricEnhanced

app = create_app()
with app.app_context():
    lang_metrics = MetricEnhanced.query.filter_by(source='github', metric_type='languages').all()
    print(f'Found {len(lang_metrics)} language metrics:')
    
    for i, metric in enumerate(lang_metrics):
        print(f'\nLanguage Metric {i+1}:')
        print(f'  Team: {metric.team_id}')
        print(f'  Timestamp: {metric.timestamp}')
        
        if isinstance(metric.value, str):
            try:
                value = json.loads(metric.value)
            except:
                value = metric.value
        else:
            value = metric.value
            
        print(f'  Value type: {type(value)}')
        print(f'  Value: {value}')
        print(f'  Metadata: {metric.metric_metadata}')
        
        # Test the processing logic
        if isinstance(value, dict):
            total_lines = 0
            print(f'  Processing languages:')
            for lang, lines in value.items():
                if isinstance(lines, dict):
                    lines_count = lines.get('lines', 0) or lines.get('count', 0) or 0
                    print(f'    {lang}: {lines} -> {lines_count} lines')
                elif isinstance(lines, (int, float)):
                    lines_count = int(lines)
                    print(f'    {lang}: {lines_count} lines')
                else:
                    print(f'    {lang}: INVALID DATA TYPE {type(lines)}')
                    lines_count = 0
                total_lines += lines_count
            print(f'  Total lines calculated: {total_lines}')
        print('-' * 50) 