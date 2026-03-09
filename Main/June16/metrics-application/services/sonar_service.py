import requests
import json
from datetime import datetime
from database_new import db
from github_model import Metric
import logging


class SonarService:
    logger = logging.getLogger("SonarService")

    def __init__(self, base_url, api_token, project_key=None):
        # Extract base URL from SonarCube project URL
        if "/projects" in base_url:
            self.base_url = base_url.split("/projects")[0]
        else:
            self.base_url = base_url.rstrip("/")

        self.api_token = api_token
        self.project_key = project_key
        self.metrics = (
            "bugs,vulnerabilities,code_smells,coverage,duplicated_lines_density"
        )
        # Use basic authentication with token as username and empty password
        self.auth = (api_token, "")
        self.headers = {"Content-Type": "application/json"}

    def fetch_metrics(self, team_id):
        """Fetch SonarCube metrics for a team"""
        try:
            self.logger.info(f"Starting SonarCube fetch for team {team_id}...")
            self.logger.info(f"SonarCube URL: {self.base_url}")

            # Get all projects
            if self.project_key:
                # If project key is provided, fetch metrics for specific
                # project
                projects = [
                    {"key": self.project_key, "name": self.project_key}]
                self.logger.info(f"Using configured project key: {self.project_key}")
            else:
                # Get all projects if no specific project key
                projects = self._get_projects()
            self.logger.info(f"Found {len(projects)} SonarCube projects")

            # Aggregate metrics across all projects
            all_metrics = {
                "code_smells": 0,
                "coverage": 0,
                "vulnerabilities": 0,
                "security_rating": [],
                "technical_debt": 0,
                "duplicated_lines": 0,
                "duplicated_blocks": 0,
                "dead_code": 0,
                "project_count": len(projects),
                "projects_analyzed": [],
            }

            for project in projects:
                project_key = project.get("key")
                project_name = project.get("name", project_key)
                if project_key:
                    self.logger.info(f"Fetching metrics for project: {project_name}")
                    project_metrics = self._fetch_project_metrics(
                        team_id, project_key, project_name
                    )
                    if project_metrics:
                        # Aggregate metrics
                        all_metrics["code_smells"] += project_metrics.get(
                            "code_smells", 0
                        )
                        all_metrics["vulnerabilities"] += project_metrics.get(
                            "vulnerabilities", 0
                        )
                        all_metrics["technical_debt"] += project_metrics.get(
                            "technical_debt", 0
                        )
                        all_metrics["duplicated_lines"] += project_metrics.get(
                            "duplicated_lines", 0
                        )
                        all_metrics["duplicated_blocks"] += project_metrics.get(
                            "duplicated_blocks", 0)
                        all_metrics["dead_code"] += project_metrics.get(
                            "dead_code", 0)

                        # Coverage is averaged across projects
                        if project_metrics.get("coverage", 0) > 0:
                            all_metrics["coverage"] += project_metrics.get(
                                "coverage", 0
                            )

                        # Security ratings collected for overall assessment
                        if project_metrics.get("security_rating"):
                            all_metrics["security_rating"].append(
                                project_metrics.get("security_rating")
                            )

                        all_metrics["projects_analyzed"].append(
                            {
                                "name": project_name,
                                "key": project_key,
                                **project_metrics,
                            }
                        )

            # Calculate average coverage
            if all_metrics["projects_analyzed"]:
                coverage_sum = sum(
                    p.get("coverage", 0)
                    for p in all_metrics["projects_analyzed"]
                    if p.get("coverage", 0) > 0
                )
                coverage_count = len(
                    [
                        p
                        for p in all_metrics["projects_analyzed"]
                        if p.get("coverage", 0) > 0
                    ]
                )
                all_metrics["coverage"] = (
                    coverage_sum / coverage_count if coverage_count > 0 else 0
                )

            # Store aggregated metrics
            self._store_aggregated_metrics(team_id, all_metrics)

            self.logger.info(
                f"✓ SonarCube fetch completed for {len(all_metrics['projects_analyzed'])} projects"
            )

        except Exception as e:
            self.logger.error(f"SonarCube API Error: {str(e)}")
            raise Exception(f"Failed to fetch SonarCube metrics: {str(e)}")

    def _get_projects(self):
        """Get all projects from SonarCube"""
        try:
            self.logger.info(
                f"Fetching projects from: {
                    self.base_url}/api/projects/search")
            url = f"{self.base_url}/api/projects/search"

            self.logger.info(
                f"SonarCube authentication: using token {self.api_token[:8]}... with basic auth"
            )
            params = {
                "component": self.project_key,
                "metricKeys": self.metrics}
            # response = requests.get(url, auth=self.auth, headers=self.headers, timeout=30)
            response = requests.get(url, params=params, headers=self.headers)
            self.logger.info(f"SonarCube response status: {response.status_code}")

            if response.status_code == 401:
                self.logger.error("SonarCube authentication failed - please verify your token")
                raise Exception("SonarCube authentication failed")
            elif response.status_code == 403:
                self.logger.error("SonarCube access forbidden - token may lack permissions")
                raise Exception("SonarCube access forbidden")

            response.raise_for_status()

            result = response.json()
            projects = result.get("components", [])
            self.logger.info(f"Found {len(projects)} SonarCube projects")
            for project in projects:
                self.logger.info(
                    f"  - {project.get('name', 'Unknown')} ({project.get('key', 'No key')})"
                )
            return projects

        except requests.exceptions.RequestException as e:
            self.logger.error(f"SonarCube API request failed: {str(e)}")
            if hasattr(e, "response") and e.response is not None:
                self.logger.error(f"Response status: {e.response.status_code}")
                self.logger.error(f"Response text: {e.response.text[:500]}")
            return []

    def _fetch_project_metrics(self, team_id, project_key, project_name):
        """Fetch comprehensive metrics for a specific project"""
        try:
            # Comprehensive metrics for all your requirements
            metrics_to_fetch = [
                "code_smells",  # Code smells
                "coverage",  # Code coverage percentage
                "vulnerabilities",  # Security vulnerabilities
                "security_rating",  # Security posture rating (A-E)
                "sqale_index",  # Technical debt in minutes
                "duplicated_lines",  # Duplicate lines of code
                "duplicated_blocks",  # Duplicate code blocks
                "duplicated_files",  # Duplicate files
                "violations",  # Rule violations (indicator of dead code)
                "bugs",  # Bugs found
                "reliability_rating",  # Reliability rating
                "maintainability_rating",  # Maintainability rating
                "ncloc",  # Non-commented lines of code
                "complexity",  # Cyclomatic complexity
            ]

            metrics_str = ",".join(metrics_to_fetch)
            url = f"{self.base_url}/api/measures/component"

            params = {"component": project_key, "metricKeys": metrics_str}

            response = requests.get(
                url,
                auth=self.auth,
                headers=self.headers,
                params=params,
                timeout=30)
            response.raise_for_status()

            result = response.json()
            component = result.get("component", {})
            measures = component.get("measures", [])

            # Process comprehensive metrics for your requirements
            project_metrics = {}

            self.logger.info(f"Processing {len(measures)} measures for {project_name}")

            for measure in measures:
                metric_key = measure.get("metric")
                value = measure.get("value")

                if value:
                    # Convert and store all your requested metrics
                    if metric_key == "code_smells":
                        project_metrics["code_smells"] = int(float(value))
                    elif metric_key == "coverage":
                        project_metrics["coverage"] = float(value)
                    elif metric_key == "vulnerabilities":
                        project_metrics["vulnerabilities"] = int(float(value))
                    elif metric_key == "security_rating":
                        project_metrics["security_rating"] = self._convert_rating(
                            value)
                    elif metric_key == "sqale_index":
                        # Convert technical debt from minutes to hours
                        project_metrics["technical_debt"] = int(
                            float(value)) // 60
                    elif metric_key == "duplicated_lines":
                        project_metrics["duplicated_lines"] = int(float(value))
                    elif metric_key == "duplicated_blocks":
                        project_metrics["duplicated_blocks"] = int(
                            float(value))
                    elif metric_key == "violations":
                        # Use violations as indicator of dead code
                        project_metrics["dead_code"] = int(float(value))
                    elif metric_key == "bugs":
                        project_metrics["bugs"] = int(float(value))
                    elif metric_key == "reliability_rating":
                        project_metrics["reliability_rating"] = self._convert_rating(
                            value)
                    elif metric_key == "maintainability_rating":
                        project_metrics["maintainability_rating"] = (
                            self._convert_rating(value)
                        )

            # Store individual metrics in database
            for metric_key, metric_value in project_metrics.items():
                metric = Metric(
                    team_id=team_id,
                    source="sonar",
                    metric_type="quality",
                    metric_name=f"{project_name}_{metric_key}",
                    value=json.dumps(
                        {
                            "value": metric_value,
                            "project": project_name,
                            "project_key": project_key,
                        }
                    ),
                    timestamp=datetime.utcnow(),
                )
                db.session.add(metric)

            db.session.commit()
            self.logger.info(
                f"✓ Stored {
                    len(project_metrics)} metrics for {project_name}")

            return project_metrics

        except requests.exceptions.RequestException as e:
            self.logger.error(f"SonarCube API request failed for {project_key}: {str(e)}")
            if hasattr(e, "response") and e.response is not None:
                self.logger.error(f"Response status: {e.response.status_code}")
                self.logger.error(f"Response text: {e.response.text[:200]}")
            return None
        except Exception as e:
            self.logger.error(f"Error processing metrics for {project_key}: {str(e)}")
            return None

    def _store_aggregated_metrics(self, team_id, all_metrics):
        """Store aggregated metrics across all projects"""
        try:
            # Store overall summary metrics
            summary_metrics = [
                ("total_code_smells", all_metrics["code_smells"]),
                ("average_coverage", round(all_metrics["coverage"], 2)),
                ("total_vulnerabilities", all_metrics["vulnerabilities"]),
                ("total_technical_debt_hours", all_metrics["technical_debt"]),
                ("total_duplicated_lines", all_metrics["duplicated_lines"]),
                ("total_duplicated_blocks", all_metrics["duplicated_blocks"]),
                ("total_dead_code_violations", all_metrics["dead_code"]),
                ("projects_analyzed", all_metrics["project_count"]),
            ]

            for metric_name, value in summary_metrics:
                metric = Metric(
                    team_id=team_id,
                    source="sonar",
                    metric_type="summary",
                    metric_name=metric_name,
                    value=json.dumps({"value": value}),
                    timestamp=datetime.utcnow(),
                )
                db.session.add(metric)

            # Store security rating summary
            if all_metrics["security_rating"]:
                metric = Metric(
                    team_id=team_id,
                    source="sonar",
                    metric_type="summary",
                    metric_name="security_ratings",
                    value=json.dumps({"ratings": all_metrics["security_rating"]}),
                    timestamp=datetime.utcnow(),
                )
                db.session.add(metric)

            # Store detailed project breakdown
            metric = Metric(
                team_id=team_id,
                source="sonar",
                metric_type="detailed",
                metric_name="projects_breakdown",
                value=json.dumps(all_metrics["projects_analyzed"]),
                timestamp=datetime.utcnow(),
            )
            db.session.add(metric)

            db.session.commit()
            self.logger.info(f"✓ Stored aggregated SonarCube metrics for team {team_id}")

        except Exception as e:
            self.logger.error(f"Error storing aggregated metrics: {str(e)}")

    def _convert_rating(self, rating_value):
        """Convert SonarCube rating number to letter grade"""
        try:
            rating = int(float(rating_value))
            ratings = {1: "A", 2: "B", 3: "C", 4: "D", 5: "E"}
            return ratings.get(rating, "E")
        except (ValueError, TypeError):
            return "E"
