from app import app
from database_new import db
from models_new import Team, Configuration

with app.app_context():
    # Create team if it doesn't exist
    team = Team.query.filter_by(name='testteam1').first()
    if not team:
        team = Team(name='testteam1')
        db.session.add(team)
        db.session.commit()
        print(f'Created team with ID: {team.id}')
    else:
        print(f'Team already exists with ID: {team.id}')
    
    # Configure GitHub for the team
    github_config = Configuration.query.filter_by(team_id=team.id, tool_name='github').first()
    if not github_config:
        github_config = Configuration(
            team_id=team.id,
            tool_name='github',
            url='https://github.ibm.com/api/v3',
            api_token='6bb2533c6bc036e18cbf4fc4ad4c955c483c2d77'
        )
        db.session.add(github_config)
        db.session.commit()
        print('Added GitHub configuration')
    else:
        print('GitHub configuration already exists') 