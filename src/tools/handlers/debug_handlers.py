"""
Debug and Utility Handlers

This module contains handlers for debug and utility MCP tools.
"""

import os
from typing import Dict, Any

# We'll import these dynamically to avoid circular imports
def get_jenkins_client():
    from .jenkins_handlers import jenkins_client
    return jenkins_client


async def handle_debug_connections(arguments: Dict[str, Any] = None) -> Dict[str, Any]:
    """Handle debug_connections tool call"""
    jenkins_client = get_jenkins_client()
    
    debug_info = {
        "jenkins": {
            "url": jenkins_client.jenkins_url,
            "user": jenkins_client.jenkins_user,
            "connection_status": "unknown"
        }
    }
    
    # Test Jenkins connection
    try:
        queue_info = jenkins_client.get_queue_info()
        debug_info["jenkins"]["connection_status"] = "connected"
        debug_info["jenkins"]["queue_items"] = len(queue_info)
    except (ConnectionError, TimeoutError, ValueError) as e:
        debug_info["jenkins"]["connection_status"] = f"failed: {str(e)}"
    
    return {
        "type": "debugInfo",
        "name": "Connection Debug Information",
        "environment": {
            "JENKINS_URL": os.getenv("JENKINS_URL", "not set"),
            "JENKINS_USER": os.getenv("JENKINS_USER", "not set"),
            "JENKINS_API_TOKEN": "***" if os.getenv("JENKINS_API_TOKEN") else "not set"
        },
        "connections": debug_info
    }
