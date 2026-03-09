from app import app
from database_new import db
from github_model import (
    Team,
    GitHubCommit,
    GitHubPullRequest,
    GitHubPullRequestReview,
    GitHubLanguage,
    GitHubTeamMemberActivity,
    GitHubContributor,
    BatchJobAudit,
    Configuration,
    BatchJobConfig
)
from models_new import (
    JiraBugClassification,
    JiraIssuesByType,
    JiraOpenClosedTrend,
    JiraStoryPointsCompleted,
    JiraSprintCompletionRate,
    JiraBurndown,
    JiraVelocity,
    JiraSprintProgress,
    JiraCustomerSupportIssues,
    JiraReleaseDetails
)

def clear_teams():
    with app.app_context():
        try:
            print("Clearing all teams, configuration, and metrics tables (Github*, Jira*)...")

            # Clear configuration tables
            Configuration.query.delete()
            print("Cleared Configuration table")
            BatchJobConfig.query.delete()
            print("Cleared Batch Job Config table")

            # Clear Github metrics tables
            GitHubPullRequestReview.query.delete()
            print("Cleared GitHub PR Reviews")
            GitHubPullRequest.query.delete()
            print("Cleared GitHub PRs")
            GitHubCommit.query.delete()
            print("Cleared GitHub Commits")
            GitHubLanguage.query.delete()
            print("Cleared GitHub Languages")
            GitHubTeamMemberActivity.query.delete()
            print("Cleared GitHub Team Member Activities")
            GitHubContributor.query.delete()
            print("Cleared GitHub Contributors")
            BatchJobAudit.query.delete()
            print("Cleared Batch Job Audit")

            # Clear Jira metrics tables
            JiraBugClassification.query.delete()
            print("Cleared Jira Bug Classification")
            JiraIssuesByType.query.delete()
            print("Cleared Jira Issues By Type")
            JiraOpenClosedTrend.query.delete()
            print("Cleared Jira Open Closed Trend")
            JiraStoryPointsCompleted.query.delete()
            print("Cleared Jira Story Points Completed")
            JiraSprintCompletionRate.query.delete()
            print("Cleared Jira Sprint Completion Rate")
            JiraBurndown.query.delete()
            print("Cleared Jira Burndown")
            JiraVelocity.query.delete()
            print("Cleared Jira Velocity")
            JiraSprintProgress.query.delete()
            print("Cleared Jira Sprint Progress")
            JiraCustomerSupportIssues.query.delete()
            print("Cleared Jira Customer Support Issues")
            JiraReleaseDetails.query.delete()
            print("Cleared Jira Release Details")

            # Delete all teams
            Team.query.delete()
            print("Cleared all Teams")

            db.session.commit()
            print("All teams, configuration, and metrics tables cleared successfully (Teams deleted)")
        except Exception as e:
            print(f"Error clearing teams, configuration, and metrics: {str(e)}")
            db.session.rollback()

if __name__ == '__main__':
    clear_teams() 