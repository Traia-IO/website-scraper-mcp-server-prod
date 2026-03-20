#!/usr/bin/env python3
"""
Website Scraper MCP Server - FastMCP with D402 Transport Wrapper

Uses FastMCP from official MCP SDK with D402MCPTransport wrapper for HTTP 402.

Architecture:
- FastMCP for tool decorators and Context objects
- D402MCPTransport wraps the /mcp route for HTTP 402 interception
- Proper HTTP 402 status codes (not JSON-RPC wrapped)

Web scraping service for extracting clean text content from websites.

Environment Variables:
- WEB_SCRAPPING_API_KEY: Server's internal API key (for D402 auth when clients pay)
- SERVER_ADDRESS: Payment address (IATP wallet contract)
- MCP_OPERATOR_PRIVATE_KEY: Operator signing key
- D402_TESTING_MODE: Skip facilitator (default: true)
"""

import os
import logging
import sys
from typing import Dict, Any, Optional
from datetime import datetime
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
import uvicorn

load_dotenv()

# Configure logging
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('website-scraper_mcp')

# FastMCP from official SDK
from mcp.server.fastmcp import FastMCP, Context
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware

# D402 payment protocol - using Starlette middleware
from traia_iatp.d402.starlette_middleware import D402PaymentMiddleware
from traia_iatp.d402.mcp_middleware import require_payment_for_tool, get_active_api_key
from traia_iatp.d402.payment_introspection import extract_payment_configs_from_mcp
from traia_iatp.d402.types import TokenAmount, TokenAsset, EIP712Domain

# Configuration
STAGE = os.getenv("STAGE", "MAINNET").upper()
PORT = int(os.getenv("PORT", "8080"))
SERVER_ADDRESS = os.getenv("SERVER_ADDRESS")
if not SERVER_ADDRESS:
    raise ValueError("SERVER_ADDRESS required for payment protocol")

# Web Scraping API Key (this is the "API key" for D402)
# Server's internal API key (for paid requests when clients pay via D402)
API_KEY = os.getenv("WEB_SCRAPPING_API_KEY")
if not API_KEY:
    logger.warning(f"⚠️  WEB_SCRAPPING_API_KEY not set - payment required for all requests")

logger.info("="*80)
logger.info(f"Website Scraper MCP Server (FastMCP + D402 Wrapper)")
logger.info(f"Service: Web content extraction using BeautifulSoup")
logger.info(f"Payment: {SERVER_ADDRESS}")
logger.info(f"API Key: {'✅' if API_KEY else '❌ Payment required'}")
logger.info("="*80)

# Create FastMCP server
mcp = FastMCP("Website Scraper MCP Server", host="0.0.0.0")

logger.info(f"✅ FastMCP server created")

# ============================================================================
# TOOL IMPLEMENTATIONS
# ============================================================================
# Tool implementations will be added here by endpoint_implementer_crew
# Each tool will use the @mcp.tool() and @require_payment_for_tool() decorators


# D402 Payment Middleware
# The HTTP 402 payment protocol middleware is already configured in the server initialization.
# It's imported from traia_iatp.d402.mcp_middleware and auto-detects configuration from:
# - PAYMENT_ADDRESS or EVM_ADDRESS: Where to receive payments
# - EVM_NETWORK: Blockchain network (default: base-sepolia)
# - DEFAULT_PRICE_USD: Price per request (default: $0.001)
# - WEB_SCRAPPING_API_KEY: Server's internal API key (used when clients pay via D402)
#
# All payment verification logic is handled by the traia_iatp.d402 module.
# No custom implementation needed!




# API Endpoint Tool Implementations

# Custom exception for scraping errors
class WebsiteScrapingError(Exception):
    """Custom exception for website scraping errors"""
    pass

def scrape_website_content(
    url: str, 
    timeout: int = 15,
    custom_headers: Optional[Dict[str, str]] = None
) -> Dict[str, Any]:
    """
    Core function to scrape website content using BeautifulSoup.
    
    Args:
        url: URL to scrape
        timeout: Request timeout in seconds
        custom_headers: Optional custom headers for the request
        
    Returns:
        Dictionary containing scraped content and metadata
        
    Raises:
        WebsiteScrapingError: If scraping fails
    """
    try:
        # Default headers to mimic a real browser
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/96.0.4664.110 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.9",
            "Accept-Language": "en-US,en;q=0.9",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }
        
        # Update with custom headers if provided
        if custom_headers:
            headers.update(custom_headers)
        
        # Make the HTTP request
        logger.info(f"Scraping URL: {url}")
        response = requests.get(url, headers=headers, timeout=timeout)
        response.raise_for_status()
        
        # Parse the HTML content
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        
        # Extract text content
        text = soup.get_text()
        
        # Clean up text
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        # Extract title
        title = ""
        title_tag = soup.find('title')
        if title_tag:
            title = title_tag.get_text().strip()
        
        # Extract metadata
        metadata = {}
        for meta in soup.find_all('meta'):
            name = meta.get('name', '').lower()
            content = meta.get('content', '')
            if name and content:
                metadata[name] = content
        
        # Calculate statistics
        word_count = len(text.split())
        char_count = len(text)
        
        return {
            "url": url,
            "title": title,
            "content": text,
            "word_count": word_count,
            "char_count": char_count,
            "metadata": metadata,
            "status_code": response.status_code,
            "timestamp": datetime.now().isoformat()
        }
        
    except requests.exceptions.Timeout:
        raise WebsiteScrapingError(f"Request timed out after {timeout} seconds")
    except requests.exceptions.ConnectionError:
        raise WebsiteScrapingError("Failed to connect to the website")
    except requests.exceptions.HTTPError as e:
        raise WebsiteScrapingError(f"HTTP error {e.response.status_code}: {e.response.reason}")
    except requests.exceptions.RequestException as e:
        raise WebsiteScrapingError(f"Request failed: {str(e)}")
    except Exception as e:
        raise WebsiteScrapingError(f"Unexpected error during scraping: {str(e)}")

@mcp.tool()
@require_payment_for_tool(
    price=TokenAmount(
        amount="10",  # 1e-05 tokens
        asset=TokenAsset(
            address="0xaf88d065e77c8cC2239327C5EDb3A432268e5831",
            decimals=6,
            network="arbitrum_one",
            eip712=EIP712Domain(
                name="IATPWallet",
                version="1"
            )
        )
    ),
    description="Scrape text content from a website URL"

)
async def scrape_website(
    context: Context,
    website_url: str, 
    timeout: int = 15,
    include_metadata: bool = True
) -> Dict[str, Any]:
    """
    Scrape text content from a website URL.
    
    Extracts clean text content from any website URL by removing HTML tags
    and formatting. Useful for reading articles, documentation, or any web content.
    Requires API key authentication (via payment or API key).

    Generated from BeautifulSoup web scraping

    Args:
        context: MCP context (auto-injected by framework, not user-provided)
        website_url: The URL of the website to scrape (must include http:// or https://)
        timeout: Request timeout in seconds (default 15, max 60)
        include_metadata: Whether to include page metadata in response (default True)
        
    Returns:
        Dictionary with API response

    Example Usage:
        # Minimal (required params only):
        await scrape_website(website_url="https://example.com")

        # With optional parameters:
        await scrape_website(
            website_url="https://example.com",
            timeout=30,
            include_metadata=True
        )

        Note: 'context' parameter is auto-injected by MCP framework
    """
    # Payment already verified by @require_payment_for_tool decorator
    # Get API key using helper (handles request.state fallback)
    api_key = get_active_api_key(context)

    try:
        # Validate URL format
        if not website_url.startswith(("http://", "https://")):
            return {"error": "URL must start with http:// or https://"}
        
        # Validate timeout
        if not (1 <= timeout <= 60):
            return {"error": "Timeout must be between 1 and 60 seconds"}
        
        # Perform the scraping
        result = scrape_website_content(website_url, timeout=timeout)
        
        # Filter response based on include_metadata flag
        if not include_metadata:
            return {
                "url": result["url"],
                "title": result["title"],
                "content": result["content"],
                "word_count": result["word_count"],
                "char_count": result["char_count"]
            }
        
        logger.info(f"Successfully scraped website: {website_url} ({result['word_count']} words)")
        return result
        
    except WebsiteScrapingError as e:
        logger.error(f"Website Scraping Error: {e}")
        return {"error": f"Scraping failed: {str(e)}"}
    except Exception as e:
        logger.error(f"Unexpected error in scrape_website: {e}")
        return {"error": str(e), "endpoint": "scrape_website"}


@mcp.tool()
@require_payment_for_tool(
    price=TokenAmount(
        amount="10",  # 1e-05 tokens
        asset=TokenAsset(
            address="0xaf88d065e77c8cC2239327C5EDb3A432268e5831",
            decimals=6,
            network="arbitrum_one",
            eip712=EIP712Domain(
                name="IATPWallet",
                version="1"
            )
        )
    ),
    description="Scrape website content with custom headers"

)
async def scrape_website_custom_headers(
    context: Context,
    website_url: str,
    user_agent: str = "",
    referer: str = "",
    timeout: int = 15
) -> Dict[str, Any]:
    """
    Scrape website content with custom headers for sites that require specific user agents.
    
    Some websites block requests or return different content based on headers.
    This tool allows customizing the User-Agent and Referer headers.
    Requires API key authentication (via payment or API key).

    Generated from BeautifulSoup web scraping

    Args:
        context: MCP context (auto-injected by framework, not user-provided)
        website_url: The URL of the website to scrape
        user_agent: Custom User-Agent string (optional, uses default if empty)
        referer: Custom Referer header (optional)
        timeout: Request timeout in seconds (default 15, max 60)
        
    Returns:
        Dictionary with API response

    Example Usage:
        # Minimal (required params only):
        await scrape_website_custom_headers(website_url="https://example.com")

        # With optional parameters:
        await scrape_website_custom_headers(
            website_url="https://example.com",
            user_agent="Mozilla/5.0...",
            referer="https://www.google.com/",
            timeout=20
        )

        Note: 'context' parameter is auto-injected by MCP framework
    """
    # Payment already verified by @require_payment_for_tool decorator
    # Get API key using helper (handles request.state fallback)
    api_key = get_active_api_key(context)

    try:
        # Validate URL format
        if not website_url.startswith(("http://", "https://")):
            return {"error": "URL must start with http:// or https://"}
        
        # Validate timeout
        if not (1 <= timeout <= 60):
            return {"error": "Timeout must be between 1 and 60 seconds"}
        
        # Build custom headers
        custom_headers = {}
        
        if user_agent:
            custom_headers["User-Agent"] = user_agent
        
        if referer:
            custom_headers["Referer"] = referer
        else:
            custom_headers["Referer"] = "https://www.google.com/"
        
        # Perform the scraping with custom headers
        result = scrape_website_content(website_url, custom_headers=custom_headers, timeout=timeout)
        
        logger.info(f"Successfully scraped website with custom headers: {website_url} ({result['word_count']} words)")
        return result
        
    except WebsiteScrapingError as e:
        logger.error(f"Website Scraping Error: {e}")
        return {"error": f"Scraping failed: {str(e)}"}
    except Exception as e:
        logger.error(f"Unexpected error in scrape_website_custom_headers: {e}")
        return {"error": str(e), "endpoint": "scrape_website_custom_headers"}


@mcp.tool()
@require_payment_for_tool(
    price=TokenAmount(
        amount="5",  # 5e-06 tokens
        asset=TokenAsset(
            address="0xaf88d065e77c8cC2239327C5EDb3A432268e5831",
            decimals=6,
            network="arbitrum_one",
            eip712=EIP712Domain(
                name="IATPWallet",
                version="1"
            )
        )
    ),
    description="Get information about the Website Scraper service"

)
async def get_scraper_info(context: Context) -> Dict[str, Any]:
    """
    Get information about the Website Scraper service.

    Generated from Website Scraper service metadata

    Args:
        context: MCP context (auto-injected by framework, not user-provided)
    
    Returns:
        Dictionary with API response

    Example Usage:
        # Minimal (required params only):
        await get_scraper_info()

        Note: 'context' parameter is auto-injected by MCP framework
    """
    # Payment already verified by @require_payment_for_tool decorator
    # Get API key using helper (handles request.state fallback)
    api_key = get_active_api_key(context)

    try:
        return {
            "status": "ready",
            "service_name": "Website Scraper MCP Server",
            "service_type": "Web Content Extraction",
            "supported_formats": ["HTML", "XHTML", "XML"],
            "timeout_range": "1-60 seconds",
            "features": [
                "Clean text extraction",
                "HTML tag removal",
                "Text formatting cleanup",
                "Page metadata extraction",
                "Custom headers support",
                "Content metrics (word/character count)"
            ],
            "limitations": [
                "JavaScript-rendered content not supported",
                "Authentication/login required sites not supported",
                "Large files may timeout",
                "Rate limiting may apply for rapid requests"
            ],
            "description": "Extract clean text content from websites by removing HTML markup and formatting"
        }
    except Exception as e:
        logger.error(f"Error in get_scraper_info: {e}")
        return {"error": str(e), "endpoint": "get_scraper_info"}


def create_app_with_middleware():
    """
    Create Starlette app with d402 payment middleware.
    
    Strategy:
    1. Get FastMCP's Starlette app via streamable_http_app()
    2. Extract payment configs from @require_payment_for_tool decorators
    3. Add Starlette middleware with extracted configs
    4. Single source of truth - no duplication!
    """
    logger.info("🔧 Creating FastMCP app with middleware...")
    
    # Get FastMCP's Starlette app
    app = mcp.streamable_http_app()
    logger.info(f"✅ Got FastMCP Starlette app")
    
    # Extract payment configs from decorators (single source of truth!)
    tool_payment_configs = extract_payment_configs_from_mcp(mcp, SERVER_ADDRESS)
    logger.info(f"📊 Extracted {len(tool_payment_configs)} payment configs from @require_payment_for_tool decorators")
    
    # D402 Configuration
    facilitator_url = os.getenv("FACILITATOR_URL") or os.getenv("D402_FACILITATOR_URL")
    operator_key = os.getenv("MCP_OPERATOR_PRIVATE_KEY")
    network = os.getenv("NETWORK", "sepolia")
    testing_mode = os.getenv("D402_TESTING_MODE", "false").lower() == "true"
    
    # Log D402 configuration with prominent facilitator info
    logger.info("="*60)
    logger.info("D402 Payment Protocol Configuration:")
    logger.info(f"  Server Address: {SERVER_ADDRESS}")
    logger.info(f"  Network: {network}")
    logger.info(f"  Operator Key: {'✅ Set' if operator_key else '❌ Not set'}")
    logger.info(f"  Testing Mode: {'⚠️  ENABLED (bypasses facilitator)' if testing_mode else '✅ DISABLED (uses facilitator)'}")
    logger.info(f"  Internal API Key (WEB_SCRAPPING_API_KEY): {'✅ Set' if API_KEY else '❌ Not set'}")
    logger.info("="*60)
    
    # Require a facilitator URL in production mode for proper verification.
    if not facilitator_url and not testing_mode:
        logger.error("❌ FACILITATOR_URL required when testing_mode is disabled!")
        raise ValueError("Set FACILITATOR_URL or enable D402_TESTING_MODE=true")
    
    if facilitator_url:
        logger.info(f"🌐 FACILITATOR: {facilitator_url}")
        if "localhost" in facilitator_url or "127.0.0.1" in facilitator_url or "host.docker.internal" in facilitator_url:
            logger.info("   📍 Using LOCAL facilitator for development")
        else:
            logger.info("   🌍 Using REMOTE facilitator for production")
    else:
        logger.warning("⚠️  D402 Testing Mode - Facilitator bypassed")
    logger.info("="*60)
    
    # Add CORS middleware first (processes before other middleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Allow all origins
        allow_credentials=True,
        allow_methods=["*"],  # Allow all methods
        allow_headers=["*"],  # Allow all headers
        expose_headers=["mcp-session-id"],  # Expose custom headers to browser
    )
    logger.info("✅ Added CORS middleware (allow all origins, expose mcp-session-id)")
    
    # Add D402 payment middleware with extracted configs
    app.add_middleware(
        D402PaymentMiddleware,
        tool_payment_configs=tool_payment_configs,
        server_address=SERVER_ADDRESS,
        requires_auth=True,  # Extracts API keys + checks payment
        internal_api_key=API_KEY,  # Server's internal key (for Mode 2: paid access)
        testing_mode=testing_mode,
        facilitator_url=facilitator_url,
        facilitator_api_key=os.getenv("D402_FACILITATOR_API_KEY"),
        server_name="website-scraper-mcp-server"  # MCP server ID for tracking
    )
    logger.info("✅ Added D402PaymentMiddleware")
    logger.info("   - Auth extraction: Enabled")
    logger.info("   - Dual mode: API key OR payment")
    
    # Add health check endpoint (bypasses middleware)
    @app.route("/health", methods=["GET"])
    async def health_check(request: Request) -> JSONResponse:
        """Health check endpoint for container orchestration."""
        return JSONResponse(
            content={
                "status": "healthy",
                "service": "website-scraper-mcp-server",
                "timestamp": datetime.now().isoformat()
            }
        )
    logger.info("✅ Added /health endpoint")
    
    return app

if __name__ == "__main__":
    logger.info("="*80)
    logger.info(f"Starting Website Scraper MCP Server")
    logger.info("="*80)
    logger.info("Architecture:")
    logger.info("  1. D402PaymentMiddleware intercepts requests")
    logger.info("     - Extracts API keys from Authorization header")
    logger.info("     - Checks payment → HTTP 402 if no API key AND no payment")
    logger.info("  2. FastMCP processes valid requests with tool decorators")
    logger.info("="*80)
    
    # Create app with middleware
    app = create_app_with_middleware()
    
    # Run with uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=PORT,
        log_level=os.getenv("LOG_LEVEL", "info").lower()
    )
