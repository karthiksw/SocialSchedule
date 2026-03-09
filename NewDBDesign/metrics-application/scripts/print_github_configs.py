#!/usr/bin/env python3
"""
Print all teams and their GitHub configurations for E2E testing.
"""
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database_new import create_app
from models_new import Team, Configuration

def main():
    app = create_app()
    with app.app_context():
        teams = Team.query.all()
        print("\n=== Teams and GitHub Configurations ===")
        for team in teams:
            print(f"Team: {team.id} - {team.name}")
            configs = Configuration.query.filter_by(team_id=team.id, tool_name='github').all()
            if not configs:
                print("  No GitHub configuration.")
            for config in configs:
                print(f"  Config ID: {config.id}")
                print(f"    URL: {config.url}")
                print(f"    Username: {config.username}")
                print(f"    Token: {config.api_token[:6]}... (hidden)")
                print(f"    Project Key: {config.project_key}")

if __name__ == '__main__':
    main() 