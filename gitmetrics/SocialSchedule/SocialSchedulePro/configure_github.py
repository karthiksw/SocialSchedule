from app import app
from database_new import db
from models_new import Configuration

with app.app_context():
    # Configure GitHub for team ID 1
    github_config = Configuration.query.filter_by(team_id=1, tool_name='github').first()
    if not github_config:
        github_config = Configuration(
            team_id=1,
            tool_name='github',
            url='https://github.ibm.com/api/v3',
            api_token='6bb2533c6bc036e18cbf4fc4ad4c955c483c2d77'
        )
        db.session.add(github_config)
        db.session.commit()
        print('Added GitHub configuration')
    else:
        # Update existing configuration
        github_config.url = 'https://github.ibm.com/api/v3'
        github_config.api_token = '6bb2533c6bc036e18cbf4fc4ad4c955c483c2d77'
        db.session.commit()
        print('Updated GitHub configuration') 