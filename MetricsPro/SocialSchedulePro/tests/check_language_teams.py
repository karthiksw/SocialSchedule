#!/usr/bin/env python3
from database_new import create_app
from models_new import MetricEnhanced

app = create_app()
with app.app_context():
    # Check Team 6 specifically
    team6_lang = MetricEnhanced.query.filter_by(team_id=6, source='github', metric_type='languages').first()
    if team6_lang:
        print(f'Team 6 language metric found:')
        print(f'  Timestamp: {team6_lang.timestamp}')
        print(f'  Value: {team6_lang.value}')
    else:
        print('No language metric found for Team 6')
        
    # Check if it's a different team
    any_lang = MetricEnhanced.query.filter_by(source='github', metric_type='languages').first()
    if any_lang:
        print(f'Found language metric for team {any_lang.team_id}')
        print(f'  Timestamp: {any_lang.timestamp}')
        print(f'  Value: {any_lang.value}')
    else:
        print('No language metrics found at all') 