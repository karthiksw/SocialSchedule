import json
import os
from openai import OpenAI


class AIService:
    def __init__(self):
        # the newest OpenAI model is "gpt-4o" which was released May 13, 2024.
        # do not change this unless explicitly requested by the user
        self.client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
        self.model = "gpt-4o"

    def generate_team_insights(self, team, metrics, members):
        """Generate AI-powered insights for a team based on metrics and composition"""
        try:
            # Prepare context data
            context = self._prepare_team_context(team, metrics, members)

            prompt = f"""
            As a Senior Technical Project Manager and Performance Analytics Expert, analyze the following team data and provide comprehensive performance insights:

            Team: {team.name}

            Team Composition:
            {context['team_composition']}

            Performance Metrics:
            {context['metrics_summary']}

            Please provide:
            1. Overall team performance assessment
            2. Key strengths and areas for improvement
            3. Developer productivity insights
            4. Code quality analysis
            5. Recommendations for optimization
            6. Risk areas that need attention

            Format your response as a structured analysis with clear sections and actionable insights.
            """

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert technical project manager and performance analyst. Provide detailed, actionable insights based on team metrics and composition.",
                    },
                    {"role": "user", "content": prompt},
                ],
                max_tokens=1500,
                temperature=0.7,
            )

            return response.choices[0].message.content

        except Exception as e:
            return f"Error generating insights: {
                str(e)}. Please check your OpenAI API configuration."

    def chat_about_team(self, team, metrics, members, user_message):
        """Handle chat questions about team performance"""
        try:
            # Prepare context data
            context = self._prepare_team_context(team, metrics, members)

            system_prompt = f"""
            You are a Senior Technical Project Manager assistant helping with team performance analysis.

            Current team context:
            Team: {team.name}

            Team Composition:
            {context['team_composition']}

            Recent Metrics:
            {context['metrics_summary']}

            Answer questions about this team's performance, providing specific insights based on the available data.
            Be concise but informative in your responses.
            """

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                max_tokens=800,
                temperature=0.7,
            )

            return response.choices[0].message.content

        except Exception as e:
            return f"Error processing chat message: {
                str(e)}. Please check your OpenAI API configuration."

    def _prepare_team_context(self, team, metrics, members):
        """Prepare team context data for AI analysis"""
        # Team composition summary
        composition_summary = []
        total_cost = 0
        total_people = 0

        for member in members:
            composition_summary.append(
                f"- {
                    member.technology} ({
                    member.band}): {
                    member.number_of_people} people @ ${
                    member.cost_per_hour}/hour")
            total_cost += member.number_of_people * member.cost_per_hour
            total_people += member.number_of_people

        team_composition = f"""
        Total Team Size: {total_people} people
        Total Hourly Cost: ${total_cost}

        Breakdown:
        {chr(10).join(composition_summary)}
        """

        # Metrics summary
        metrics_summary = self._summarize_metrics(metrics)

        return {
            "team_composition": team_composition,
            "metrics_summary": metrics_summary,
        }

    def _summarize_metrics(self, metrics):
        """Summarize metrics data for AI context"""
        if not metrics:
            return "No metrics data available."

        github_metrics = [m for m in metrics if m.source == "github"]
        jira_metrics = [m for m in metrics if m.source == "jira"]
        sonar_metrics = [m for m in metrics if m.source == "sonar"]

        summary_parts = []

        # GitHub summary
        if github_metrics:
            summary_parts.append("GitHub Metrics:")
            for metric in github_metrics[-5:]:  # Last 5 metrics
                try:
                    data = json.loads(metric.value)
                    if metric.metric_type == "pull_requests":
                        summary_parts.append(
                            f"  - Pull Requests: {
                                data.get(
                                    'total_prs',
                                    0)} total, {
                                data.get(
                                    'approved_prs',
                                    0)} approved")
                    elif metric.metric_type == "commits":
                        summary_parts.append(
                            f"  - Commits: {data.get('total_commits', 0)} total"
                        )
                    elif metric.metric_type == "contributors":
                        summary_parts.append(
                            f"  - Contributors: {data.get('total_contributors', 0)} unique"
                        )
                except BaseException:
                    continue

        # Jira summary
        if jira_metrics:
            summary_parts.append("Jira Metrics:")
            for metric in jira_metrics[-5:]:  # Last 5 metrics
                try:
                    data = json.loads(metric.value)
                    if metric.metric_type == "issues_by_type":
                        by_type = data.get("by_type", {})
                        summary_parts.append(
                            f"  - Issues: {by_type.get('Story', 0)} Stories, {by_type.get('Bug', 0)} Bugs"
                        )
                    elif metric.metric_type == "bug_classification":
                        summary_parts.append(
                            f"  - Bugs: {
                                data.get(
                                    'internal_bugs',
                                    0)} internal, {
                                data.get(
                                    'user_reported_bugs',
                                    0)} user-reported")
                except BaseException:
                    continue

        # SonarCube summary
        if sonar_metrics:
            summary_parts.append("SonarCube Metrics:")
            for metric in sonar_metrics[-5:]:  # Last 5 metrics
                try:
                    data = json.loads(metric.value)
                    if metric.metric_type == "code_smells":
                        summary_parts.append(
                            f"  - Code Smells: {data.get('count', 0)}")
                    elif metric.metric_type == "code_coverage":
                        summary_parts.append(
                            f"  - Code Coverage: {data.get('percentage', 0)}%"
                        )
                    elif metric.metric_type == "vulnerabilities":
                        summary_parts.append(
                            f"  - Vulnerabilities: {data.get('count', 0)}"
                        )
                except BaseException:
                    continue

        return (
            "\n".join(summary_parts)
            if summary_parts
            else "No detailed metrics available."
        )
