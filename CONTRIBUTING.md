# Contributing to Jenkins MCP Server

We welcome contributions to the Jenkins MCP Server! This document outlines how to contribute to this project.

## Getting Started

1. Fork the repository
2. Clone your fork locally
3. Create a new branch for your feature or bug fix
4. Make your changes
5. Test your changes
6. Submit a pull request

## Development Setup

### Prerequisites

- Python 3.7 or higher
- pip for package management
- Access to a Jenkins server for testing

### Local Development

1. Clone the repository:
   ```bash
   git clone https://github.com/your-username/jenkins-mcp-server.git
   cd jenkins-mcp-server
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up environment variables (see README.md for details)

5. Run tests:
   ```bash
   python -m pytest tests/
   ```

## Code Style

- Follow PEP 8 guidelines
- Use meaningful variable and function names
- Add docstrings for all public functions and classes
- Keep functions focused and small
- Write tests for new functionality

## Testing

- All new features should include tests
- Ensure existing tests pass before submitting
- Use pytest for writing tests
- Place tests in the `tests/` directory

## Pull Request Process

1. Ensure your code follows the style guidelines
2. Add or update tests as needed
3. Update documentation if necessary
4. Ensure all tests pass
5. Create a pull request with a clear description of changes

## Reporting Issues

When reporting issues, please include:
- Clear description of the problem
- Steps to reproduce
- Expected vs actual behavior
- Environment details (OS, Python version, etc.)
- Any relevant logs or error messages

## Feature Requests

We welcome feature requests! Please:
- Check if the feature already exists
- Provide a clear use case
- Describe the expected behavior
- Consider implementation complexity

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

## Questions?

Feel free to open an issue for any questions about contributing.
