#!/usr/bin/env python3

import asyncio
import sys
import os
import json
import logging
from typing import Any, Dict, List

# Since MCP SDK might not be available, let's create a simple implementation
# that follows MCP patterns but runs as a regular server

from flask import Flask, jsonify, request, make_response
import urllib3

# Import our handlers
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from tools.handlers.jenkins_handlers import (
    handle_get_job_status,
    handle_get_build_logs,
    handle_list_jobs,
    handle_trigger_job,
    handle_get_queue_info,
    handle_get_multibranch_branches,
    handle_get_branch_status,
    handle_get_job_or_branch_status
)

# Metabase handlers removed - out of scope for this project

from tools.handlers.debug_handlers import (
    handle_debug_connections
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mcp-server-jenkins")

# Disable SSL warnings for urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def create_app():
    """Create and configure Flask app"""
    app = Flask(__name__)
    
    # Add basic CORS headers manually
    @app.after_request
    def after_request(response):
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
        response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,OPTIONS')
        return response
    
    return app

# Create Flask app
app = create_app()

# Tool definitions following MCP patterns
JENKINS_TOOLS = [
    {
        "name": "get_job_status",
        "description": "Get the status of a Jenkins job including build number, result, duration, and timestamp",
        "inputSchema": {
            "type": "object",
            "properties": {
                "job_name": {
                    "type": "string",
                    "description": "Name of the Jenkins job to check"
                }
            },
            "required": ["job_name"]
        }
    },
    {
        "name": "get_build_logs",
        "description": "Retrieve console logs for a specific Jenkins job build",
        "inputSchema": {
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
    },
    {
        "name": "list_jobs",
        "description": "List all available Jenkins jobs",
        "inputSchema": {
            "type": "object",
            "properties": {
                "folder": {
                    "type": "string", 
                    "description": "Optional folder path to filter jobs"
                }
            }
        }
    },
    {
        "name": "trigger_job",
        "description": "Trigger a Jenkins job build",
        "inputSchema": {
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
    },
    {
        "name": "get_queue_info",
        "description": "Get information about jobs in the Jenkins build queue",
        "inputSchema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "get_multibranch_branches",
        "description": "List all branches in a Jenkins multibranch pipeline project",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_name": {
                    "type": "string",
                    "description": "Name of the multibranch pipeline project"
                }
            },
            "required": ["project_name"]
        }
    },
    {
        "name": "get_branch_status",
        "description": "Get the status of a specific branch in a Jenkins multibranch pipeline",
        "inputSchema": {
            "type": "object",
            "properties": {
                "project_name": {
                    "type": "string",
                    "description": "Name of the multibranch pipeline project"
                },
                "branch_name": {
                    "type": "string", 
                    "description": "Name of the branch (e.g., 'develop', 'main', 'feature/xyz')"
                }
            },
            "required": ["project_name", "branch_name"]
        }
    },
    {
        "name": "get_job_or_branch_status",
        "description": "Intelligently get status - handles both regular jobs and multibranch pipeline branches",
        "inputSchema": {
            "type": "object",
            "properties": {
                "job_name": {
                    "type": "string",
                    "description": "Name of the Jenkins job or multibranch project"
                },
                "branch_name": {
                    "type": "string",
                    "description": "Optional branch name for multibranch pipelines"
                }
            },
            "required": ["job_name"]
        }
    },
    {
        "name": "debug_connections",
        "description": "Debug Jenkins connections and list available resources",
        "inputSchema": {
            "type": "object",
            "properties": {}
        }
    }
]

# Tool handlers mapping
JENKINS_HANDLERS = {
    "get_job_status": handle_get_job_status,
    "get_build_logs": handle_get_build_logs,
    "list_jobs": handle_list_jobs,
    "trigger_job": handle_trigger_job,
    "get_queue_info": handle_get_queue_info,
    "get_multibranch_branches": handle_get_multibranch_branches,
    "get_branch_status": handle_get_branch_status,
    "get_job_or_branch_status": handle_get_job_or_branch_status,
    "debug_connections": handle_debug_connections
}

@app.route("/", methods=["POST"])
def mcp_jsonrpc():
    """Main MCP JSON-RPC endpoint"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "Invalid JSON"}), 400
        
        method = data.get("method")
        params = data.get("params", {})
        request_id = data.get("id")
        
        if method == "initialize":
            # MCP initialization handshake
            response = {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {
                        "tools": {}
                    },
                    "serverInfo": {
                        "name": "jenkins-mcp-server",
                        "version": "1.0.0"
                    }
                }
            }
            return jsonify(response)
        
        elif method == "notifications/initialized":
            # Client confirms initialization is complete
            return jsonify({}), 200
        
        elif method == "tools/list":
            response = {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "tools": JENKINS_TOOLS
                }
            }
            return jsonify(response)
        
        elif method == "tools/call":
            tool_name = params.get("name")
            arguments = params.get("arguments", {})
            
            if tool_name not in JENKINS_HANDLERS:
                return jsonify({
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -32601,
                        "message": f"Unknown tool: {tool_name}"
                    }
                }), 404
            
            # Get the handler for this tool
            handler = JENKINS_HANDLERS[tool_name]
            
            try:
                # Call the synchronous handler directly
                result = handler(arguments)
                
                response = {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(result, indent=2) if isinstance(result, dict) else str(result)
                            }
                        ]
                    }
                }
                return jsonify(response)
                
            except Exception as e:
                logger.error(f"Error calling tool {tool_name}: {e}")
                return jsonify({
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -32603,
                        "message": f"Internal error: {str(e)}"
                    }
                }), 500
        
        else:
            return jsonify({
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32601,
                    "message": f"Unknown method: {method}"
                }
            }), 404
            
    except Exception as e:
        logger.error(f"JSON-RPC error: {e}")
        return jsonify({
            "jsonrpc": "2.0",
            "id": None,
            "error": {
                "code": -32700,
                "message": "Parse error"
            }
        }), 400

@app.route("/mcp/tools", methods=["GET"])
def list_tools():
    """List all available tools (REST-style endpoint for testing)"""
    return jsonify({
        "tools": JENKINS_TOOLS
    })

@app.route("/mcp/tools/<tool_name>", methods=["POST"])
def call_tool(tool_name: str):
    """Call a specific tool (REST-style endpoint for testing)"""
    logger.info(f"Tool called: {tool_name}")
    
    if tool_name not in JENKINS_HANDLERS:
        return jsonify({"error": f"Unknown tool: {tool_name}"}), 404
    
    # Get arguments from request
    arguments = request.get_json() or {}
    
    # Get the handler for this tool
    handler = JENKINS_HANDLERS[tool_name]
    
    try:
        # Call the synchronous handler directly
        result = handler(arguments)
        
        return jsonify({
            "content": [
                {
                    "type": "text",
                    "text": json.dumps(result, indent=2) if isinstance(result, dict) else str(result)
                }
            ]
        })
    except Exception as e:
        logger.error(f"Error calling tool {tool_name}: {e}")
        return jsonify({
            "content": [
                {
                    "type": "text", 
                    "text": f"Error: {str(e)}"
                }
            ],
            "isError": True
        }), 500

# Legacy Flask endpoints for backward compatibility
@app.route("/context/job-status", methods=["GET"])
def get_job_status_legacy():
    """Legacy endpoint for job status"""
    job_name = request.args.get("job")
    if not job_name:
        return jsonify({"error": "Missing job name"}), 400
    
    try:
        result = handle_get_job_status({"job_name": job_name})
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# Legacy metabase endpoints removed - out of scope

@app.route("/context/debug", methods=["GET"])
def debug_connections_legacy():
    """Legacy endpoint for debug information"""
    import asyncio
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(handle_debug_connections({}))
        loop.close()
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/", methods=["GET"])
def root():
    """Root endpoint with server information"""
    return jsonify({
        "name": "Jenkins MCP Server",
        "version": "1.0.0",
        "description": "Model Context Protocol server for Jenkins CI/CD integration",
        "capabilities": {
            "tools": True,
            "resources": False,
            "prompts": False
        },
        "endpoints": {
            "mcp": {
                "tools": "/mcp/tools",
                "call_tool": "/mcp/tools/<tool_name>"
            },
            "legacy": {
                "job_status": "/context/job-status",
                "debug": "/context/debug"
            }
        }
    })

def get_tools():
    """Get the list of all available tools"""
    return JENKINS_TOOLS

def handle_stdio_message(message):
    """Handle a single JSON-RPC message over stdio"""
    try:
        data = json.loads(message)
        method = data.get("method")
        params = data.get("params", {})
        request_id = data.get("id")
        
        if method == "initialize":
            # MCP initialization handshake
            response = {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {
                        "tools": {}
                    },
                    "serverInfo": {
                        "name": "jenkins-mcp-server",
                        "version": "1.0.0"
                    }
                }
            }
            return json.dumps(response)
        
        elif method == "notifications/initialized":
            # Client confirms initialization is complete
            # No response needed for notifications
            return None
        
        elif method == "tools/list":
            response = {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "tools": JENKINS_TOOLS
                }
            }
            return json.dumps(response)
        
        elif method == "tools/call":
            tool_name = params.get("name")
            arguments = params.get("arguments", {})
            
            if tool_name not in JENKINS_HANDLERS:
                return json.dumps({
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -32601,
                        "message": f"Unknown tool: {tool_name}"
                    }
                })
            
            # Get the handler for this tool
            handler = JENKINS_HANDLERS[tool_name]
            
            try:
                # Call the synchronous handler directly
                result = handler(arguments)
                
                response = {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(result, indent=2) if isinstance(result, dict) else str(result)
                            }
                        ]
                    }
                }
                return json.dumps(response)
                
            except Exception as e:
                logger.error(f"Error calling tool {tool_name}: {e}")
                return json.dumps({
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -32603,
                        "message": f"Internal error: {str(e)}"
                    }
                })
        
        else:
            return json.dumps({
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32601,
                    "message": f"Unknown method: {method}"
                }
            })
            
    except Exception as e:
        logger.error(f"JSON-RPC error: {e}")
        return json.dumps({
            "jsonrpc": "2.0",
            "id": None,
            "error": {
                "code": -32700,
                "message": "Parse error"
            }
        })

def run_stdio_mode():
    """Run the server in stdio mode for VS Code MCP integration"""
    logger.info("Running in stdio mode for VS Code MCP")
    
    try:
        while True:
            line = sys.stdin.readline()
            if not line:
                break
                
            line = line.strip()
            if not line:
                continue
            
            response = handle_stdio_message(line)
            # Only print response if it's not None (notifications don't have responses)
            if response is not None:
                print(response, flush=True)
            
    except KeyboardInterrupt:
        logger.info("Stdio mode shutdown by user")
    except Exception as e:
        logger.error(f"Stdio mode error: {e}")

def main():
    """Main entry point for the MCP server."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Jenkins MCP Server")
    parser.add_argument("--mode", choices=["http", "stdio"], default="auto", 
                       help="Server mode: http for HTTP server, stdio for VS Code MCP")
    parser.add_argument("--port", type=int, default=5001,
                       help="Port for HTTP server mode (default: 5001)")
    parser.add_argument("--host", default="0.0.0.0",
                       help="Host for HTTP server mode (default: 0.0.0.0)")
    parser.add_argument("--debug", action="store_true",
                       help="Enable debug mode")
    
    args = parser.parse_args()
    
    logger.info("Starting Jenkins MCP Server...")
    
    # Check for required environment variables
    jenkins_url = os.getenv("JENKINS_URL")
    jenkins_user = os.getenv("JENKINS_USER") 
    jenkins_token = os.getenv("JENKINS_API_TOKEN")

    logger.info(f"Jenkins URL: {jenkins_url}, User: {jenkins_user}")

    if not all([jenkins_url, jenkins_user, jenkins_token]):
        logger.error("Jenkins environment variables not configured")
        logger.error("Set JENKINS_URL, JENKINS_USER, and JENKINS_API_TOKEN for functionality")
        logger.error("Example:")
        logger.error("  JENKINS_URL=https://your-jenkins-server/")
        logger.error("  JENKINS_USER=your-username")
        logger.error("  JENKINS_API_TOKEN=your-api-token")
        sys.exit(1)
    else:
        logger.info(f"Jenkins configured: {jenkins_url}")
    
    # Determine mode
    if args.mode == "stdio":
        run_stdio_mode()
    elif args.mode == "http":
        logger.info(f"Server starting on {args.host}:{args.port}")
        app.run(host=args.host, port=args.port, debug=args.debug)
    else:  # auto mode
        # Detect if running in stdio mode (when stdin is not a terminal)
        if not sys.stdin.isatty():
            run_stdio_mode()
        else:
            # Run the Flask HTTP server
            logger.info(f"Server starting on {args.host}:{args.port}")
            app.run(host=args.host, port=args.port, debug=args.debug)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Server shutdown by user")
    except Exception as e:
        logger.error(f"Server error: {e}")
        sys.exit(1)
