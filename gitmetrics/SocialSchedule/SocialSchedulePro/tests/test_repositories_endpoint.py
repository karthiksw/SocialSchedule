import unittest
import os
import uuid

# Set database URL before importing app
os.environ['DATABASE_URL'] = "postgresql://postgres:postgres@localhost:5432/perfinsight"

from app import create_app
from database_new import db
from models_new import Team, Repository, Configuration
from flask import session
from routes import main_bp

class TestRepositoriesEndpoint(unittest.TestCase):
    def setUp(self):
        """Set up test environment before each test"""
        # Create app with test configuration
        self.app = create_app()
        
        # Override app configuration
        self.app.config.update({
            'TESTING': True,
            'WTF_CSRF_ENABLED': False,
            'SQLALCHEMY_TRACK_MODIFICATIONS': False,
            'SERVER_NAME': 'localhost'  # Required for url_for to work in tests
        })
        
        # Register blueprint
        self.app.register_blueprint(main_bp)
        
        # Register context processor
        @self.app.context_processor
        def inject_navigation_data():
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
        
        # Create test client
        self.client = self.app.test_client()
        
        # Create application context
        self.app_context = self.app.app_context()
        self.app_context.push()
        
        # Initialize database
        db.create_all()
        
        # Store existing data to restore later
        self.existing_teams = Team.query.all()
        self.existing_repos = Repository.query.all()
        self.existing_configs = Configuration.query.all()
        
        # Create test data with unique team name
        self.test_team_name = f'Test Team {uuid.uuid4()}'
        test_team = Team(name=self.test_team_name)
        db.session.add(test_team)
        db.session.commit()
        
        test_repos = [
            Repository(
                team_id=test_team.id,
                name='repo1',
                url='https://github.com/test/repo1',
                selected=True
            ),
            Repository(
                team_id=test_team.id,
                name='repo2',
                url='https://github.com/test/repo2',
                selected=False
            )
        ]
        db.session.add_all(test_repos)
        
        github_config = Configuration(
            team_id=test_team.id,
            tool_name='github',
            api_token='test_token',
            url='https://api.github.com'
        )
        db.session.add(github_config)
        db.session.commit()
        
        self.team_id = test_team.id

    def tearDown(self):
        """Clean up after each test"""
        try:
            # Delete in correct order to handle foreign key constraints
            Configuration.query.filter_by(team_id=self.team_id).delete()
            Repository.query.filter_by(team_id=self.team_id).delete()
            Team.query.filter_by(name=self.test_team_name).delete()
            db.session.commit()
            
            # Restore existing data
            db.session.add_all(self.existing_teams)
            db.session.add_all(self.existing_repos)
            db.session.add_all(self.existing_configs)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            print(f"Error in tearDown: {e}")
        finally:
            db.session.close()
            self.app_context.pop()

    def test_repositories_endpoint_without_team(self):
        """Test /repositories endpoint without selecting a team"""
        response = self.client.get('/repositories')
        self.assertEqual(response.status_code, 302)  # Should redirect
        self.assertIn('/', response.location)  # Should redirect to root

    def test_repositories_endpoint_with_team(self):
        """Test /repositories endpoint with a selected team"""
        with self.client.session_transaction() as sess:
            sess['selected_team_id'] = self.team_id
            
        response = self.client.get('/repositories')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Repository Management', response.data)  # Check page title
        self.assertIn(b'repo1', response.data)  # Check if repositories are listed
        self.assertIn(b'repo2', response.data)

    def test_repositories_endpoint_with_invalid_team(self):
        """Test /repositories endpoint with an invalid team ID"""
        with self.client.session_transaction() as sess:
            sess['selected_team_id'] = 9999  # Non-existent team ID
            
        response = self.client.get('/repositories')
        self.assertEqual(response.status_code, 404)  # Should return Not Found

if __name__ == '__main__':
    unittest.main() 