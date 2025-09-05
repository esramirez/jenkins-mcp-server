from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="jenkins-mcp-server",
    version="1.0.0",
    author="Jenkins MCP Server Contributors",
    description="A Model Context Protocol server for Jenkins CI/CD integration",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/esramirez/jenkins-mcp-server.git",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Software Development :: Build Tools",
        "Topic :: System :: Systems Administration",
    ],
    python_requires=">=3.7",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "jenkins-mcp-server=index:main",
        ],
    },
    keywords="jenkins, mcp, model-context-protocol, ci-cd, devops",
    project_urls={
        "Bug Reports": "https://github.com/esramirez/jenkins-mcp-server/issues",
        "Source": "https://github.com/esramirez/jenkins-mcp-server",
        "Documentation": "https://github.com/esramirez/jenkins-mcp-server/blob/main/README.md",
    },
)
