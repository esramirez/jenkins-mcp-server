"""
Jenkins API Handlers

This module contains handlers for Jenkins-related MCP tools.
"""

import os
import requests
from urllib.parse import urljoin
from typing import Dict, Any, List
import json
import urllib3


class JenkinsClient:
    """Jenkins API client"""
    
    def __init__(self):
        self.jenkins_url = os.getenv("JENKINS_URL")
        self.jenkins_user = os.getenv("JENKINS_USER")
        self.jenkins_token = os.getenv("JENKINS_API_TOKEN")
        
        if not self.jenkins_url:
            raise ValueError("JENKINS_URL environment variable is required")
        if not self.jenkins_user:
            raise ValueError("JENKINS_USER environment variable is required")
        if not self.jenkins_token:
            raise ValueError("JENKINS_API_TOKEN environment variable is required")
        
        # Ensure URL ends with /
        if not self.jenkins_url.endswith('/'):
            self.jenkins_url += '/'
        
        self.session = requests.Session()
        self.session.auth = (self.jenkins_user, self.jenkins_token)
        
        # Disable SSL verification for HTTPS URLs and suppress warnings
        self.session.verify = False
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        
        # Set timeout for all requests
        self.session.timeout = 30
        
        # Add headers for better compatibility
        self.session.headers.update({
            'User-Agent': 'jenkins-mcp-client/1.0',
            'Accept': 'application/json',
        })
    
    def get_job_info(self, job_name: str) -> Dict[str, Any]:
        """Get job information from Jenkins"""
        job_api_url = urljoin(self.jenkins_url, f"job/{job_name}/api/json")
        response = self.session.get(job_api_url, timeout=30)
        response.raise_for_status()
        return response.json()
    
    def get_build_info(self, job_name: str, build_number: str = "lastBuild") -> Dict[str, Any]:
        """Get build information from Jenkins"""
        build_api_url = urljoin(self.jenkins_url, f"job/{job_name}/{build_number}/api/json")
        response = self.session.get(build_api_url, timeout=30)
        response.raise_for_status()
        return response.json()
    
    def get_build_logs(self, job_name: str, build_number: str = "lastBuild") -> str:
        """Get build console logs from Jenkins"""
        logs_url = urljoin(self.jenkins_url, f"job/{job_name}/{build_number}/consoleText")
        response = self.session.get(logs_url, timeout=60)  # Longer timeout for logs
        response.raise_for_status()
        return response.text
    
    def list_jobs(self, folder: str = None) -> List[Dict[str, Any]]:
        """List Jenkins jobs"""
        if folder:
            api_url = urljoin(self.jenkins_url, f"job/{folder}/api/json?tree=jobs[name,url,color]")
        else:
            api_url = urljoin(self.jenkins_url, "api/json?tree=jobs[name,url,color]")
        
        response = self.session.get(api_url, timeout=30)
        response.raise_for_status()
        return response.json().get("jobs", [])
    
    def trigger_job(self, job_name: str, parameters: Dict[str, Any] = None) -> Dict[str, Any]:
        """Trigger a Jenkins job build"""
        if parameters:
            trigger_url = urljoin(self.jenkins_url, f"job/{job_name}/buildWithParameters")
            response = self.session.post(trigger_url, data=parameters, timeout=30)
        else:
            trigger_url = urljoin(self.jenkins_url, f"job/{job_name}/build")
            response = self.session.post(trigger_url, timeout=30)
        
        response.raise_for_status()
        return {
            "message": f"Job {job_name} triggered successfully",
            "status_code": response.status_code,
            "job_url": urljoin(self.jenkins_url, f"job/{job_name}/")
        }
    
    def get_queue_info(self) -> List[Dict[str, Any]]:
        """Get Jenkins build queue information"""
        queue_url = urljoin(self.jenkins_url, "queue/api/json")
        print(">>>>>>>>>>>>>>>>>>>>>>>>>>")
        print(f"Requesting Jenkins queue info from: {queue_url}")
        response = self.session.get(queue_url, timeout=30)
        response.raise_for_status()
        return response.json().get("items", [])
    
    def is_multibranch_pipeline(self, job_name: str) -> bool:
        """Check if a job is a multibranch pipeline project"""
        try:
            job_info = self.get_job_info(job_name)
            job_class = job_info.get("_class", "")
            return "WorkflowMultiBranchProject" in job_class or "MultiBranchProject" in job_class
        except:
            return False
    
    def get_multibranch_jobs(self, project_name: str) -> List[Dict[str, Any]]:
        """Get all branch jobs from a multibranch pipeline project"""
        try:
            # For multibranch projects, branches are sub-jobs
            api_url = urljoin(self.jenkins_url, f"job/{project_name}/api/json?tree=jobs[name,url,color,lastBuild[number,result,timestamp,duration,building]]")
            response = self.session.get(api_url, timeout=30)
            response.raise_for_status()
            return response.json().get("jobs", [])
        except requests.RequestException as e:
            print(f"Error getting multibranch jobs: {e}")
            return []
    
    def get_branch_status(self, project_name: str, branch_name: str) -> Dict[str, Any]:
        """Get status of a specific branch in a multibranch pipeline"""
        try:
            # Branch jobs are typically accessed as project_name/branch_name
            # URL encode the branch name to handle special characters
            from urllib.parse import quote
            encoded_branch = quote(branch_name, safe='')
            branch_job_name = f"{project_name}/job/{encoded_branch}"
            return self.get_build_info(branch_job_name)
        except requests.RequestException as e:
            return {"error": f"Failed to get branch status: {str(e)}"}


# Global Jenkins client instance
jenkins_client = JenkinsClient()


def handle_get_job_status(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Handle get_job_status tool call"""
    job_name = arguments.get("job_name")
    
    try:
        build_data = jenkins_client.get_build_info(job_name)
        
        return {
            "type": "executionTrace",
            "name": f"Jenkins Job: {job_name}",
            "status": build_data.get("result"),
            "buildNumber": build_data.get("number"),
            "timestamp": build_data.get("timestamp"),
            "duration": build_data.get("duration"),
            "url": build_data.get("url"),
            "building": build_data.get("building", False),
            "description": build_data.get("description"),
            "fullDisplayName": build_data.get("fullDisplayName")
        }
    
    except requests.RequestException as e:
        return {"error": f"Failed to get job status: {str(e)}"}


def handle_get_build_logs(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Handle get_build_logs tool call"""
    job_name = arguments.get("job_name")
    build_number = arguments.get("build_number", "lastBuild")
    
    try:
        logs = jenkins_client.get_build_logs(job_name, str(build_number))
        
        return {
            "type": "buildLogs",
            "name": f"Build Logs: {job_name} #{build_number}",
            "job_name": job_name,
            "build_number": build_number,
            "logs": logs[:10000] if len(logs) > 10000 else logs,  # Truncate large logs
            "truncated": len(logs) > 10000
        }
    
    except requests.RequestException as e:
        return {"error": f"Failed to get build logs: {str(e)}"}


def handle_list_jobs(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Handle list_jobs tool call"""
    folder = arguments.get("folder")
    
    try:
        jobs = jenkins_client.list_jobs(folder)
        
        return {
            "type": "jobsList",
            "name": "Jenkins Jobs",
            "folder": folder,
            "jobs": [
                {
                    "name": job.get("name"),
                    "url": job.get("url"),
                    "status": job.get("color"),
                    "building": job.get("color", "").endswith("_anime")
                }
                for job in jobs
            ],
            "count": len(jobs)
        }
    
    except requests.RequestException as e:
        return {"error": f"Failed to list jobs: {str(e)}"}


def handle_trigger_job(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Handle trigger_job tool call"""
    job_name = arguments.get("job_name")
    parameters = arguments.get("parameters", {})
    
    try:
        result = jenkins_client.trigger_job(job_name, parameters)
        return result
    
    except requests.RequestException as e:
        return {"error": f"Failed to trigger job: {str(e)}"}


def handle_get_multibranch_branches(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Handle get_multibranch_branches tool call"""
    project_name = arguments.get("project_name")
    
    try:
        # First check if it's a multibranch project
        if not jenkins_client.is_multibranch_pipeline(project_name):
            return {"error": f"Job '{project_name}' is not a multibranch pipeline project"}
        
        branches = jenkins_client.get_multibranch_jobs(project_name)
        
        return {
            "type": "multibranchBranches",
            "name": f"Branches for {project_name}",
            "project_name": project_name,
            "branches": [
                {
                    "name": branch.get("name"),
                    "url": branch.get("url"),
                    "status": branch.get("color"),
                    "building": branch.get("color", "").endswith("_anime"),
                    "last_build": branch.get("lastBuild")
                }
                for branch in branches
            ],
            "count": len(branches)
        }
    
    except requests.RequestException as e:
        return {"error": f"Failed to get multibranch branches: {str(e)}"}


def handle_get_branch_status(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Handle get_branch_status tool call"""
    project_name = arguments.get("project_name")
    branch_name = arguments.get("branch_name")
    
    try:
        # First check if it's a multibranch project
        if not jenkins_client.is_multibranch_pipeline(project_name):
            return {"error": f"Job '{project_name}' is not a multibranch pipeline project"}
        
        build_data = jenkins_client.get_branch_status(project_name, branch_name)
        
        if "error" in build_data:
            return build_data
        
        return {
            "type": "branchStatus",
            "name": f"Branch Status: {project_name}/{branch_name}",
            "project_name": project_name,
            "branch_name": branch_name,
            "status": build_data.get("result"),
            "buildNumber": build_data.get("number"),
            "timestamp": build_data.get("timestamp"),
            "duration": build_data.get("duration"),
            "url": build_data.get("url"),
            "building": build_data.get("building", False),
            "description": build_data.get("description"),
            "fullDisplayName": build_data.get("fullDisplayName")
        }
    
    except requests.RequestException as e:
        return {"error": f"Failed to get branch status: {str(e)}"}


def handle_get_job_or_branch_status(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Handle intelligent job/branch status detection"""
    job_name = arguments.get("job_name")
    branch_name = arguments.get("branch_name")
    
    try:
        # If branch_name is provided, treat as multibranch pipeline
        if branch_name:
            return handle_get_branch_status({"project_name": job_name, "branch_name": branch_name})
        
        # Try regular job first
        try:
            return handle_get_job_status({"job_name": job_name})
        except:
            # If regular job fails, check if it's a multibranch project
            if jenkins_client.is_multibranch_pipeline(job_name):
                # Get all branches
                return handle_get_multibranch_branches({"project_name": job_name})
            else:
                raise
    
    except requests.RequestException as e:
        return {"error": f"Failed to get job or branch status: {str(e)}"}


def handle_get_queue_info(arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Handle get_queue_info tool call"""
    try:
        queue_items = jenkins_client.get_queue_info()
        
        return {
            "type": "queueInfo",
            "name": "Jenkins Build Queue",
            "items": [
                {
                    "id": item.get("id"),
                    "task_name": item.get("task", {}).get("name"),
                    "task_url": item.get("task", {}).get("url"),
                    "why": item.get("why"),
                    "blocked": item.get("blocked", False),
                    "buildable": item.get("buildable", False),
                    "stuck": item.get("stuck", False)
                }
                for item in queue_items
            ],
            "count": len(queue_items)
        }
    
    except requests.RequestException as e:
        return {"error": f"Failed to get queue info: {str(e)}"}
