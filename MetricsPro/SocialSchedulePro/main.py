from database import create_app, init_database

# Create app instance
app = create_app()

# Add template context for navigation
@app.context_processor
def inject_navigation_data():
    """Inject navigation data into all templates"""
    from models_new import Team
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

# Add JSON filter
@app.template_filter('from_json')
def from_json_filter(s):
    """Convert JSON string to Python object"""
    import json
    try:
        return json.loads(s) if s else {}
    except (json.JSONDecodeError, TypeError):
        return {}

# Initialize database
init_database(app)

# Import and register routes
with app.app_context():
    from routes import main_bp
    app.register_blueprint(main_bp)

if __name__ == '__main__':
    # Run the application
    app.run(host='0.0.0.0', port=5000, debug=True)
