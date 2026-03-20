# Website Scraper MCP Server

This is an MCP (Model Context Protocol) server that provides access to the Website Scraper API. It enables AI agents and LLMs to extract clean text content from websites through standardized tools.

## Features

- 🔧 **MCP Protocol**: Built on the Model Context Protocol for seamless AI integration
- 🌐 **Web Content Extraction**: Extracts readable text and metadata from HTML pages
- 🐳 **Docker Support**: Easy deployment with Docker and Docker Compose
- ⚡ **Async Operations**: Built with FastMCP for efficient async handling

## API Documentation

- **Website Scraper Website**: https://pypi.org/project/beautifulsoup4/
- **API Documentation**: https://www.crummy.com/software/BeautifulSoup/bs4/doc/

## Available Tools

This server provides the following tools:

- **`scrape_website`**: Extract clean text content from any website URL
- **`scrape_website_custom_headers`**: Scrape websites with custom User-Agent and Referer headers
- **`get_scraper_info`**: Get information about the scraper service capabilities

## Installation

### Using Docker (Recommended)

1. Clone this repository:
   ```bash
   git clone https://github.com/Traia-IO/website-scraper-mcp-server.git
   cd website-scraper-mcp-server
   ```

2. Run with Docker:
   ```bash
   ./run_local_docker.sh
   ```

### Using Docker Compose

1. Create a `.env` file with your configuration:
   ```env
   PORT=8000
   ```

2. Start the server:
   ```bash
   docker-compose up
   ```

### Manual Installation

1. Install dependencies using `uv`:
   ```bash
   uv pip install -e .
   ```

2. Run the server:
   ```bash
   uv run python -m server
   ```

## Usage

### Health Check

Test if the server is running:
```bash
python mcp_health_check.py
```

### Using with CrewAI

```python
from traia_iatp.mcp.traia_mcp_adapter import create_mcp_adapter

# Connect to the MCP server
with create_mcp_adapter(
    url="http://localhost:8000/mcp/"
) as tools:
    # Use the tools
    for tool in tools:
        print(f"Available tool: {tool.name}")

    # Basic website scraping
    result = await tools.scrape_website(website_url="https://example.com")
    print(f"Title: {result['title']}")
    print(f"Content: {result['content'][:200]}...")

    # Scraping with custom headers
    result = await tools.scrape_website_custom_headers(
        website_url="https://example.com",
        user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) AppleWebKit/605.1.15",
        referer="https://www.google.com/"
    )
    print(f"Custom headers result: {result['title']}")

    # Get service information
    info = await tools.get_scraper_info()
    print(f"Service: {info['service_name']}")
    print(f"Features: {info['features']}")
```

## Development

### Testing the Server

1. Start the server locally
2. Run the health check: `python mcp_health_check.py`
3. Test individual tools using the CrewAI adapter

### Adding New Tools

To add new tools, edit `server.py` and:

1. Create API client functions for Website Scraper endpoints
2. Add `@mcp.tool()` decorated functions
3. Update this README with the new tools
4. Update `deployment_params.json` with the tool names in the capabilities array

## Deployment

### Deployment Configuration

The `deployment_params.json` file contains the deployment configuration for this MCP server:

```json
{
  "github_url": "https://github.com/Traia-IO/website-scraper-mcp-server",
  "mcp_server": {
    "name": "website-scraper-mcp",
    "description": "Web scraping service for extracting clean text content from websites. provides tools for basic scraping, custom headers support, and content metadata extraction. useful for gathering information from web pages for analysis or data collection.",
    "server_type": "streamable-http",
    "requires_api_key": false,
    "payment_protocol": "402",
    "capabilities": [
      "scrape_website",
      "scrape_website_custom_headers",
      "get_scraper_info"
    ]
  },
  "deployment_method": "cloud_run",
  "gcp_project_id": "traia-mcp-servers",
  "gcp_region": "us-central1",
  "tags": ["website scraper", "web scraping", "content extraction", "text extraction", "api", "mcp", "d402", "payment-protocol", "http-402"],
  "ref": "main"
}
```

**Important**: Always update the `capabilities` array when you add or remove tools!

### Google Cloud Run

This server is designed to be deployed on Google Cloud Run. The deployment will:

1. Build a container from the Dockerfile
2. Deploy to Cloud Run with the specified configuration
3. Expose the `/mcp` endpoint for client connections

## Environment Variables

- `PORT`: Server port (default: 8000)
- `STAGE`: Environment stage (default: MAINNET, options: MAINNET, TESTNET)
- `LOG_LEVEL`: Logging level (default: INFO)
- `SERVER_ADDRESS`: Payment address (IATP wallet contract)
- `MCP_OPERATOR_PRIVATE_KEY`: Operator signing key for payment protocol
- `MCP_OPERATOR_ADDRESS`: Operator public address for settlement verification
- `D402_TESTING_MODE`: Skip facilitator for testing (default: false)
- `D402_FACILITATOR_URL`: Payment facilitator URL (optional if testing mode enabled)
- `D402_FACILITATOR_API_KEY`: Facilitator API key (optional)
- `DEFAULT_SETTLEMENT_TOKEN`: Default settlement token address
- `DEFAULT_SETTLEMENT_NETWORK`: Default settlement network
- `NETWORK`: Blockchain network (default: sepolia)

## Troubleshooting

1. **Server not starting**: Check Docker logs with `docker logs <container-id>`
2. **Connection errors**: Ensure the server is running on the expected port
3. **Tool errors**: Check the server logs for detailed error messages

## Contributing

1. Fork the repository
2. Create a feature branch
3. Implement new tools or improvements
4. Update the README and deployment_params.json
5. Submit a pull request

## License

[MIT License](LICENSE)
