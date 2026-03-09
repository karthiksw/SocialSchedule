from app import app
from database_new import db
from github_model import (
    GitHubCommit,
    GitHubPullRequest,
    GitHubPullRequestReview,
    GitHubLanguage,
    GitHubTeamMemberActivity,
    GitHubContributor,
    BatchJobAudit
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

def clear_metrics():
    with app.app_context():
        try:
            print("Clearing metrics tables...")
            
            # Delete all records from metrics tables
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
            
            # JIRA tables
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
            
            # Commit the changes
            db.session.commit()
            print("All metrics tables cleared successfully")
            
        except Exception as e:
            print(f"Error clearing metrics: {str(e)}")
            db.session.rollback()

if __name__ == '__main__':
    clear_metrics() 