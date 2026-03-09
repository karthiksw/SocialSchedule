from services.github_service import GitHubService
from database_new import db
from github_model import Repository, Configuration
import os
from datetime import datetime
from app import create_app

def test_github_commits():
    # Create Flask application context
    app = create_app()
    with app.app_context():
        try:
            # Get GitHub configuration for a team
            github_config = Configuration.query.filter_by(
                tool_name='github'
            ).first()
            
            if not github_config or not github_config.api_token:
                print("❌ No GitHub configuration found")
                return
                
            print(f"🔍 Found GitHub configuration for team {github_config.team_id}")
            print(f"🔍 Using GitHub URL: {github_config.url}")
            
            # Initialize GitHub service
            github_service = GitHubService(
                base_url=github_config.url,
                api_token=github_config.api_token
            )
            
            # Get repositories for this team
            repositories = Repository.query.filter_by(
                team_id=github_config.team_id,
                selected=True
            ).all()
            
            if not repositories:
                print("❌ No selected repositories found for this team")
                return
                
            print(f"🔍 Found {len(repositories)} selected repositories")
            
            # Test commit collection for each repository
            for repo in repositories:
                print(f"\n📦 Testing commit collection for repository: {repo.name}")
                
                # Parse repository URL to get owner and repo name
                repo_url_parts = repo.url.split('/')
                if len(repo_url_parts) >= 2:
                    owner = repo_url_parts[-2]
                    repo_name = repo_url_parts[-1]
                else:
                    print(f"❌ Invalid repository URL format: {repo.url}")
                    continue
                    
                print(f"🔍 Repository details - Owner: {owner}, Name: {repo_name}")
                
                # Determine API base URL
                if 'github.com' in github_config.url and 'github.ibm.com' not in github_config.url:
                    base_api_url = 'https://api.github.com'
                else:
                    url_parts = github_config.url.split('/')
                    base_domain = f"{url_parts[0]}//{url_parts[2]}"
                    base_api_url = f'{base_domain}/api/v3'
                
                print(f"🔍 Using API base URL: {base_api_url}")
                
                # Test commit collection
                try:
                    # First delete existing commits for this repo
                    from github_model import GitHubCommit
                    GitHubCommit.query.filter_by(
                        repo_id=repo.id,
                        batch_id='manual'
                    ).delete()
                    db.session.commit()
                    print("✅ Cleared existing commits")
                    
                    # Fetch commits
                    page = 1
                    per_page = 100
                    all_commits = []
                    
                    while True:
                        url = f'{base_api_url}/repos/{owner}/{repo_name}/commits'
                        params = {'per_page': per_page, 'page': page}
                        response = github_service._make_request(url, params=params)
                        
                        if not response or not isinstance(response, list):
                            print(f"❌ Invalid response from GitHub API: {response}")
                            break
                            
                        if len(response) == 0:
                            break
                            
                        all_commits.extend(response)
                        print(f"📥 Fetched {len(response)} commits from page {page}")
                        
                        if len(response) < per_page:
                            break
                            
                        page += 1
                        if page > 10:  # Limit to 1000 commits
                            break
                    
                    print(f"📊 Total commits fetched: {len(all_commits)}")
                    
                    # Store commits in database
                    for commit in all_commits:
                        commit_data = commit.get('commit', {})
                        author = commit_data.get('author', {})
                        
                        # Calculate changes
                        stats = commit.get('stats', {})
                        additions = stats.get('additions', 0)
                        deletions = stats.get('deletions', 0)
                        total_changes = additions + deletions
                        
                        # Create commit record
                        commit_obj = GitHubCommit(
                            repo_id=repo.id,
                            sha=commit.get('sha'),
                            author_name=author.get('name'),
                            author_email=author.get('email'),
                            commit_date=author.get('date'),
                            message=commit_data.get('message'),
                            additions=additions,
                            deletions=deletions,
                            total_changes=total_changes,
                            batch_id='manual'
                        )
                        db.session.add(commit_obj)
                    
                    db.session.commit()
                    print(f"✅ Successfully stored {len(all_commits)} commits for {repo_name}")
                    
                except Exception as e:
                    print(f"❌ Error processing repository {repo_name}: {str(e)}")
                    db.session.rollback()
                    continue
            
            print("\n✨ Test completed")
            
        except Exception as e:
            print(f"❌ Test failed: {str(e)}")

if __name__ == "__main__":
    test_github_commits() 