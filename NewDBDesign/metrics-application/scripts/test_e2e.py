#!/usr/bin/env python3
"""
End-to-end test script for the metrics application.
Tests all routes and functionality including:
- Team creation
- GitHub configuration
- Data loading
- API endpoints
"""

import os
import sys
import json
import requests
from datetime import datetime, timedelta

# Add the parent directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database_new import create_app, db
from models_new import Team, Configuration, Repository
from models_github_metrics import (
    GitHubOrganization, GitHubRepository, GitHubPullRequest,
    GitHubPRReview, GitHubCommit, GitHubFileChange,
    GitHubContributor, GitHubMetricsSnapshot
)

class E2ETester:
    def __init__(self):
        self.app = create_app()
        self.client = self.app.test_client()
        self.team_id = None
        self.org_id = None
        self.repo_id = None
        
    def run_tests(self):
        """Run all end-to-end tests"""
        print("\n🔍 Starting end-to-end tests...")
        
        with self.app.app_context():
            try:
                # 1. Create test team
                self._test_team_creation()
                
                # 2. Configure GitHub
                self._test_github_config()
                
                # 3. Load test data
                self._load_test_data()
                
                # 4. Test API routes
                self._test_api_routes()
                
                print("\n✅ All tests completed successfully!")
                
            except Exception as e:
                print(f"\n❌ Test failed: {str(e)}")
                raise
            finally:
                # Cleanup
                self._cleanup_test_data()
    
    def _test_team_creation(self):
        """Test team creation and management"""
        print("\n📝 Testing team creation...")
        
        # Create test team
        team = Team(name="E2E Test Team")
        db.session.add(team)
        db.session.commit()
        self.team_id = team.id
        
        print(f"✅ Created test team (ID: {self.team_id})")
    
    def _test_github_config(self):
        """Test GitHub configuration"""
        print("\n⚙️ Testing GitHub configuration...")
        
        # Create GitHub configuration
        config = Configuration(
            team_id=self.team_id,
            tool_name='github',
            url='https://github.com/test-org/test-repo',
            api_token='test-token',
            username='test-user'
        )
        db.session.add(config)
        db.session.commit()
        
        print("✅ Created GitHub configuration")
    
    def _load_test_data(self):
        """Load test data into the database"""
        print("\n📊 Loading test data...")
        
        # Create organization
        org = GitHubOrganization(
            team_id=self.team_id,
            name='test-org',
            url='https://github.com/test-org'
        )
        db.session.add(org)
        db.session.flush()
        self.org_id = org.id
        
        # Create repository
        repo = GitHubRepository(
            name='test-repo',
            full_name='test-org/test-repo',
            url='https://github.com/test-org/test-repo',
            organization_id=self.org_id,
            language='Python',
            size=1000,
            stars_count=10,
            forks_count=5
        )
        db.session.add(repo)
        db.session.flush()
        self.repo_id = repo.id
        
        # Create sample pull request
        pr = GitHubPullRequest(
            pr_number=1,
            repository_id=self.repo_id,
            title='Test PR',
            author='test-user',
            state='closed',
            created_at=datetime.utcnow() - timedelta(days=5),
            updated_at=datetime.utcnow() - timedelta(days=1),
            closed_at=datetime.utcnow(),
            additions=100,
            deletions=50,
            changed_files=5
        )
        db.session.add(pr)
        
        # Create sample commit
        commit = GitHubCommit(
            sha='abc123',
            repository_id=self.repo_id,
            author='test-user',
            message='Test commit',
            committed_at=datetime.utcnow() - timedelta(days=2),
            additions=50,
            deletions=25,
            changed_files=3
        )
        db.session.add(commit)
        
        # Create sample contributor
        contributor = GitHubContributor(
            repository_id=self.repo_id,
            username='test-user',
            contributions=10,
            last_contribution=datetime.utcnow(),
            total_commits=5,
            total_prs=2
        )
        db.session.add(contributor)
        
        # Create metrics snapshot
        snapshot = GitHubMetricsSnapshot(
            repository_id=self.repo_id,
            snapshot_date=datetime.utcnow(),
            total_prs=1,
            approved_prs=1,
            total_commits=1,
            total_contributors=1,
            active_contributors=1,
            total_lines=1000,
            languages=['Python'],
            complexity_score=0.5
        )
        db.session.add(snapshot)
        
        db.session.commit()
        print("✅ Loaded test data")
    
    def _test_api_routes(self):
        """Test all API routes"""
        print("\n🌐 Testing API routes...")
        
        # Test getting organizations
        response = self.client.get('/api/github/organizations')
        assert response.status_code == 200
        orgs = json.loads(response.data)
        assert len(orgs) > 0
        print("✅ GET /api/github/organizations")
        
        # Test getting repositories
        response = self.client.get(f'/api/github/repositories?organization_id={self.org_id}')
        assert response.status_code == 200
        repos = json.loads(response.data)
        assert len(repos) > 0
        print("✅ GET /api/github/repositories")
        
        # Test getting metrics
        response = self.client.get(f'/api/github/metrics?repository_ids[]={self.repo_id}&days=30')
        assert response.status_code == 200
        metrics = json.loads(response.data)
        assert 'pull_requests' in metrics
        assert 'commits' in metrics
        assert 'contributors' in metrics
        print("✅ GET /api/github/metrics")
        
        # Test creating snapshot
        response = self.client.post('/api/github/snapshot', json={
            'repository_id': self.repo_id
        })
        assert response.status_code == 200
        print("✅ POST /api/github/snapshot")
    
    def _cleanup_test_data(self):
        """Clean up test data"""
        print("\n🧹 Cleaning up test data...")
        
        if self.team_id:
            # Delete team (will cascade delete all related data)
            Team.query.filter_by(id=self.team_id).delete()
            db.session.commit()
            print("✅ Cleaned up test data")

def main():
    """Run the end-to-end tests"""
    tester = E2ETester()
    tester.run_tests()

if __name__ == '__main__':
    main() 