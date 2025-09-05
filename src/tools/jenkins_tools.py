"""
Jenkins MCP Tools Registry

This module defines all available Jenkins tools and their handlers.
Each tool follows the MCP (Model Context Protocol) specification.
"""

from typing import Dict, List, Any, Callable
from mcp.types import Tool
import json

# Tool definitions
JENKINS_TOOLS: List[Tool] = [
    Tool(
        name="get_job_status",
        description="Get the status of a Jenkins job including build number, result, duration, and timestamp",
        inputSchema={
            "type": "object",
            "properties": {
                "job_name": {
                    "type": "string",
                    "description": "Name of the Jenkins job to check"
                }
            },
            "required": ["job_name"]
        }
    ),
    Tool(
        name="get_build_logs",
        description="Retrieve console logs for a specific Jenkins job build",
        inputSchema={
            "type": "object", 
            "properties": {
                "job_name": {
                    "type": "string",
                    "description": "Name of the Jenkins job"
                },
                "build_number": {
                    "type": "integer",
                    "description": "Build number (optional, defaults to latest build)"
                }
            },
            "required": ["job_name"]
        }
    ),
    Tool(
        name="list_jobs",
        description="List all available Jenkins jobs",
        inputSchema={
            "type": "object",
            "properties": {
                "folder": {
                    "type": "string", 
                    "description": "Optional folder path to filter jobs"
                }
            }
        }
    ),
    Tool(
        name="trigger_job",
        description="Trigger a Jenkins job build",
        inputSchema={
            "type": "object",
            "properties": {
                "job_name": {
                    "type": "string",
                    "description": "Name of the Jenkins job to trigger"
                },
                "parameters": {
                    "type": "object",
                    "description": "Optional build parameters as key-value pairs"
                }
            },
            "required": ["job_name"]
        }
    ),
    Tool(
        name="get_queue_info",
        description="Get information about jobs in the Jenkins build queue",
        inputSchema={
            "type": "object",
            "properties": {}
        }
    ),
    Tool(
        name="debug_connections",
        description="Debug Jenkins connections and list available resources",
        inputSchema={
            "type": "object",
            "properties": {}
        }
    )
]

# Import handlers
from tools.handlers.jenkins_handlers import (
    handle_get_job_status,
    handle_get_build_logs,
    handle_list_jobs,
    handle_trigger_job,
    handle_get_queue_info
)

from tools.handlers.debug_handlers import (
    handle_debug_connections
)

# Tool handlers mapping
JENKINS_HANDLERS: Dict[str, Callable] = {
    "get_job_status": handle_get_job_status,
    "get_build_logs": handle_get_build_logs,
    "list_jobs": handle_list_jobs,
    "trigger_job": handle_trigger_job,
    "get_queue_info": handle_get_queue_info,
    "debug_connections": handle_debug_connections
}
