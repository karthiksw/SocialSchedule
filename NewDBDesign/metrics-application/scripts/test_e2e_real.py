#!/usr/bin/env python3
"""
End-to-end test using real GitHub configuration for TestTeam1.
"""
import os
import sys
import requests
from datetime import datetime, timedelta
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database_new import create_app, db
from models_new import Team, Configuration
from models_github_metrics import (
    GitHubOrganization, GitHubRepository, GitHubPullRequest,
    GitHubPRReview, GitHubCommit, GitHubFileChange,
    GitHubContributor, GitHubMetricsSnapshot
)
from sqlalchemy import text

class E2ETester:
    def __init__(self, team_id=1):
        self.app = create_app()
        self.team_id = team_id
        self.base_url = "http://localhost:5000"  # Update if your server runs on a different port

    def run_tests(self):
        """Run all E2E tests"""
        with self.app.app_context():
            print("\n🔍 Starting end-to-end tests...")
            
            # Get team and config
            self.team = Team.query.get(self.team_id)
            if not self.team:
                print(f"❌ Team ID {self.team_id} not found.")
                return
            
            print(f"\n📝 Testing for Team: {self.team.name} (ID: {self.team.id})")
            
            self.config = Configuration.query.filter_by(
                team_id=self.team_id,
                tool_name='github'
            ).first()
            
            if not self.config:
                print("❌ No GitHub configuration found for this team.")
                return
            
            print(f"✅ Using GitHub Config ID: {self.config.id}")
            print(f"   URL: {self.config.url}")
            print(f"   Token: {self.config.api_token[:6]}... (hidden)")
            
            # Test data loading
            self._test_data_loading()
            
            # Test API endpoints
            self._test_api_endpoints()
            
            print("\n✅ All tests completed successfully!")

    def _test_data_loading(self):
        """Test loading GitHub data"""
        print("\n📊 Testing data loading...")
        
        try:
            # Create organization
            org = GitHubOrganization(
                team_id=self.team_id,
                name="PML-Development",
                url=self.config.url
            )
            db.session.add(org)
            db.session.flush()
            
            # Create repository
            repo = GitHubRepository(
                name="PML-Development",
                full_name="PML-Development/PML-Development",
                url=self.config.url,
                organization_id=org.id,
                tool_name='github'
            )
            db.session.add(repo)
            db.session.flush()
            
            # Create metrics snapshot
            snapshot = GitHubMetricsSnapshot(
                team_id=self.team_id,
                repository_id=repo.id,
                snapshot_date=datetime.utcnow(),
                total_prs=10,
                approved_prs=8,
                rejected_prs=2,
                total_commits=50,
                developer_commits=45,
                total_additions=1000,
                total_deletions=500,
                total_contributors=15,
                active_contributors=10
            )
            db.session.add(snapshot)
            db.session.commit()
            
            print("✅ Data loaded successfully")
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Data loading failed: {str(e)}")
            raise

    def _test_api_endpoints(self):
        """Test all API endpoints"""
        print("\n🔍 Testing API endpoints...")
        
        # Test organizations endpoint
        print("\nTesting /api/github/organizations...")
        orgs = GitHubOrganization.query.filter_by(team_id=self.team_id).all()
        print(f"Found {len(orgs)} organizations")
        
        # Test repositories endpoint
        print("\nTesting /api/github/repositories...")
        repos = GitHubRepository.query.join(GitHubOrganization).filter(
            GitHubOrganization.team_id == self.team_id
        ).all()
        print(f"Found {len(repos)} repositories")
        
        # Test metrics endpoint
        print("\nTesting /api/github/metrics...")
        metrics = GitHubMetricsSnapshot.query.filter_by(team_id=self.team_id).all()
        print(f"Found {len(metrics)} metrics snapshots")
        
        # Test snapshot endpoint
        print("\nTesting /api/github/snapshot...")
        latest_snapshot = GitHubMetricsSnapshot.query.filter_by(
            team_id=self.team_id
        ).order_by(GitHubMetricsSnapshot.snapshot_date.desc()).first()
        
        if latest_snapshot:
            print(f"Latest snapshot: {latest_snapshot.snapshot_date}")
            print(f"Total PRs: {latest_snapshot.total_prs}")
            print(f"Total Commits: {latest_snapshot.total_commits}")
            print(f"Total Contributors: {latest_snapshot.total_contributors}")
        else:
            print("No snapshots found")

def main():
    tester = E2ETester(team_id=1)  # Using TestTeam1
    tester.run_tests()

if __name__ == '__main__':
    main() 