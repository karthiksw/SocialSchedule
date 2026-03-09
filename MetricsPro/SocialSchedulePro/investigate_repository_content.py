#!/usr/bin/env python3
"""
Investigate the actual content of team1 repositories to understand why metrics are 0
"""

import sys
import os
import json
from datetime import datetime, timedelta

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def investigate_repositories():
    """Check what's actually in team1 repositories"""
    
    print("🔍 INVESTIGATING TEAM1 REPOSITORY CONTENT")
    print("=" * 60)
    
    try:
        from app import app
        from database_new import db
        from models_new import Team, Repository, Configuration
        from services.github_service import GitHubService
        
        with app.app_context():
            team1 = Team.query.get(1)
            
            if not team1:
                print("   ❌ Team1 not found!")
                return False
            
            print(f"1. Team1 Repository Analysis")
            print(f"   Team: {team1.name} (ID: {team1.id})")
            
            # Get GitHub configuration
            github_config = Configuration.query.filter_by(
                team_id=team1.id, 
                tool_name='github'
            ).first()
            
            if not github_config:
                print("   ❌ No GitHub configuration found!")
                return False
            
            print(f"   GitHub URL: {github_config.url}")
            print(f"   Has API Token: {'Yes' if github_config.api_token else 'No'}")
            
            # Get repositories
            repositories = Repository.query.filter_by(team_id=team1.id).all()
            selected_repos = [repo for repo in repositories if repo.selected]
            
            print(f"\n2. Repository Details:")
            print(f"   Total repositories: {len(repositories)}")
            print(f"   Selected repositories: {len(selected_repos)}")
            
            for repo in repositories:
                status = "✅ Selected" if repo.selected else "⚠️ Not selected"
                print(f"     - {repo.name}: {repo.url} ({status})")
            
            print(f"\n3. Testing GitHub API Access...")
            
            if github_config.api_token:
                try:
                    github_service = GitHubService(
                        github_config.url,
                        github_config.api_token
                    )
                    
                    print(f"   ✅ GitHub service initialized")
                    
                    # Test API connection
                    print(f"\n4. Checking Repository Content via GitHub API...")
                    
                    for repo in selected_repos:
                        print(f"\n   📁 Repository: {repo.name}")
                        print(f"      URL: {repo.url}")
                        
                        try:
                            # Extract owner and repo name from URL
                            if 'github.com' in repo.url or 'github.ibm.com' in repo.url:
                                # Handle both github.com and enterprise github
                                url_parts = repo.url.rstrip('/').split('/')
                                if len(url_parts) >= 2:
                                    repo_name = url_parts[-1]
                                    owner = url_parts[-2]
                                    
                                    print(f"      Owner: {owner}")
                                    print(f"      Repo: {repo_name}")
                                    
                                    # Try to get basic repository info
                                    print(f"      🔍 Checking repository existence...")
                                    
                                    # This would need the actual GitHub service method
                                    # For now, let's check what the service can tell us
                                    print(f"      📊 Attempting to fetch metrics...")
                                    
                                    # Check if we can access the repository
                                    try:
                                        metrics = github_service.fetch_metrics()
                                        print(f"      ✅ Repository accessible via API")
                                        
                                        # Look for commits
                                        if hasattr(metrics, 'get'):
                                            commits = metrics.get('commits', [])
                                            prs = metrics.get('pull_requests', [])
                                            print(f"      📈 Found {len(commits)} commits, {len(prs)} PRs")
                                        else:
                                            print(f"      📈 Metrics format: {type(metrics)}")
                                    except Exception as api_error:
                                        print(f"      ❌ API error: {api_error}")
                                        
                                        # Check if it's a permission issue
                                        if "404" in str(api_error):
                                            print(f"      💡 Repository might not exist or no access")
                                        elif "403" in str(api_error):
                                            print(f"      💡 Permission denied - check API token")
                                        elif "401" in str(api_error):
                                            print(f"      💡 Authentication failed - check API token")
                                
                                else:
                                    print(f"      ❌ Invalid repository URL format")
                            else:
                                print(f"      ❌ Not a GitHub URL")
                                
                        except Exception as repo_error:
                            print(f"      ❌ Error checking repository: {repo_error}")
                
                except Exception as service_error:
                    print(f"   ❌ GitHub service error: {service_error}")
                    
            else:
                print(f"   ❌ No GitHub API token configured")
                print(f"   💡 This might be why metrics are empty")
            
            print(f"\n5. Analysis and Recommendations:")
            
            # Analyze the situation
            issues_found = []
            recommendations = []
            
            if not github_config.api_token:
                issues_found.append("No GitHub API token configured")
                recommendations.append("Add a valid GitHub API token to the configuration")
            
            if len(selected_repos) == 0:
                issues_found.append("No repositories selected")
                recommendations.append("Select at least one repository to collect metrics from")
            
            # Check if repositories might be empty/new
            recommendations.extend([
                "Verify that the repositories contain actual commits and pull requests",
                "Check that the GitHub API token has access to these repositories",
                "Consider using repositories with existing development activity",
                "For testing, you can create sample commits and PRs in the repositories"
            ])
            
            print(f"\n   🔍 Issues Found:")
            for i, issue in enumerate(issues_found, 1):
                print(f"     {i}. {issue}")
            
            print(f"\n   💡 Recommendations:")
            for i, rec in enumerate(recommendations, 1):
                print(f"     {i}. {rec}")
            
            print(f"\n6. Sample Repository Setup Guide:")
            print(f"   To get meaningful metrics, your repositories should have:")
            print(f"     📝 Commit history (git commits)")
            print(f"     🔀 Pull requests with reviews")
            print(f"     👥 Multiple contributors")
            print(f"     📊 Code in various programming languages")
            print(f"     🏷️ Issues and project management data")
            
            print(f"\n   Quick test setup:")
            print(f"     1. Create a test repository with some commits")
            print(f"     2. Add it to the team configuration")
            print(f"     3. Run the metrics collection again")
            print(f"     4. Verify the dashboard shows updated values")
            
            return True
                
    except Exception as e:
        print(f"❌ Investigation failed: {e}")
        import traceback
        print("Full traceback:")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = investigate_repositories()
    exit_code = 0 if success else 1
    sys.exit(exit_code) 