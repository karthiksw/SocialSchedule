#!/usr/bin/env python3
"""
Check what GitHub metric types exist in the database
"""

import sys
import os

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database_new import create_app
from models_new import MetricEnhanced

app = create_app()
with app.app_context():
    # Check for any languages metrics
    lang_metrics = MetricEnhanced.query.filter_by(source='github', metric_type='languages').all()
    print(f'Total languages metrics: {len(lang_metrics)}')
    
    # Check for any code_statistics metrics  
    code_metrics = MetricEnhanced.query.filter_by(source='github', metric_type='code_statistics').all()
    print(f'Total code_statistics metrics: {len(code_metrics)}')
    
    # Check all GitHub metric types
    all_github = MetricEnhanced.query.filter_by(source='github').all()
    types = {}
    for metric in all_github:
        t = metric.metric_type
        if t not in types:
            types[t] = 0
        types[t] += 1
    
    print('GitHub metric types:')
    for t, count in types.items():
        print(f'  {t}: {count}')
        
    print(f'\nTotal GitHub metrics: {len(all_github)}') 