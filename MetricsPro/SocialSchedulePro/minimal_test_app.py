#!/usr/bin/env python3
"""
Minimal Flask app to test safe_strftime filter registration
"""

from database_new import create_app
from datetime import datetime

# Create app using the same method as main app
app = create_app()

# Test route
@app.route('/test-filter')
def test_filter():
    # Test the filter directly
    test_date = datetime.now()
    
    # Check if filter is registered
    if 'safe_strftime' not in app.jinja_env.filters:
        return f"❌ Filter not registered. Available filters: {list(app.jinja_env.filters.keys())}"
    
    # Test template rendering
    from flask import render_template_string
    try:
        template = "{{ test_date|safe_strftime('%B %d, %Y at %I:%M %p') }}"
        result = render_template_string(template, test_date=test_date)
        return f"✅ Filter works: {result}"
    except Exception as e:
        return f"❌ Filter failed: {e}"

@app.route('/test-index')
def test_index():
    """Test rendering the actual index template"""
    try:
        from models_new import Team
        from flask import session, render_template
        
        teams = Team.query.all()
        selected_team_id = session.get('selected_team_id')
        selected_team = None
        if selected_team_id:
            selected_team = Team.query.get(selected_team_id)
        
        return render_template('index.html', teams=teams, selected_team=selected_team)
    except Exception as e:
        return f"❌ Index template error: {e}"

if __name__ == '__main__':
    print("🧪 Starting minimal test app...")
    print(f"✅ safe_strftime registered: {'safe_strftime' in app.jinja_env.filters}")
    
    # Initialize database within app context
    with app.app_context():
        from database_new import db
        from models_new import Team, TeamMember, Configuration, Repository, Metric, DataRefresh, BatchJobAudit, BatchJobConfig, MetricEnhanced
        db.create_all()
        
        # Add context processor
        @app.context_processor
        def inject_navigation_data():
            """Inject navigation data into all templates"""
            from flask import session
            
            def get_all_teams():
                return Team.query.all()
            
            def get_current_team():
                if session.get('selected_team_id'):
                    return Team.query.get(session['selected_team_id'])
                return None
            
            return dict(
                get_all_teams=get_all_teams,
                get_current_team=get_current_team
            )
    
    app.run(host='0.0.0.0', port=5001, debug=True) 