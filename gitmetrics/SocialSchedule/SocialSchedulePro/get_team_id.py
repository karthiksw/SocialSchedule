from app import app
from database_new import db
from models_new import Team

with app.app_context():
    team = Team.query.filter_by(name='testteam1').first()
    print(f'Team ID: {team.id if team else None}') 