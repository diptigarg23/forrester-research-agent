import asyncio
import streamlit as st
import re
from typing import Dict, Any, List
from agents import Agent, Runner, trace
from agents import set_default_openai_key
from firecrawl import FirecrawlApp
from agents.tool import function_tool

# Set page configuration
st.set_page_config(
    page_title="Forrester Research Deep Research Agent",
    page_icon="📘",
    layout="wide"
)

# Initialize session state for API keys if not exists
if "openai_api_key" not in st.session_state:
    st.session_state.openai_api_key = ""
if "firecrawl_api_key" not in st.session_state:
    st.session_state.firecrawl_api_key = ""

# Sidebar for API keys
with st.sidebar:
    st.title("API Configuration")
    openai_api_key = st.text_input(
        "OpenAI API Key", 
        value=st.session_state.openai_api_key,
        type="password"
    )
    firecrawl_api_key = st.text_input(
        "Firecrawl API Key", 
        value=st.session_state.firecrawl_api_key,
        type="password"
    )
    
    if openai_api_key:
        st.session_state.openai_api_key = openai_api_key
        set_default_openai_key(openai_api_key)
    if firecrawl_api_key:
        st.session_state.firecrawl_api_key = firecrawl_api_key

# Main content
st.title("📘 Forrester Deep Research Agent (Based on Blogs Only)")
st.markdown("This Forrester Research Agent from the OpenAI Agents SDK performs deep research on any topic using Firecrawl from Forrester's publicly available Blogs")

# Research topic input
research_topic = st.text_input("Enter your research topic:", placeholder="e.g., Latest developments in AI")

# Deep research tool using available Firecrawl methods
@function_tool
async def deep_research(query: str, max_depth: int, time_limit: int, max_urls: int) -> Dict[str, Any]:
    """
    Perform comprehensive web research by scraping Forrester Research blogs.
    Research is limited exclusively to Forrester Research blogs at forrester.com/blogs/
    
    This function:
    1. Scrapes the Forrester blogs listing page
    2. Extracts all blog post URLs from the listing
    3. Scrapes the content from those blog posts
    4. Returns all content for the AI agent to filter by relevance to the query
    """
    try:
        # Initialize FirecrawlApp with the API key from session state
        firecrawl_app = FirecrawlApp(api_key=st.session_state.firecrawl_api_key)
        
        # Step 1: Scrape the Forrester blogs listing page
        forrester_blogs_url = "https://www.forrester.com/blogs/"
        urls = []
        sources = []
        
        with st.spinner("Scraping Forrester Research blogs listing page..."):
            try:
                listing_result = firecrawl_app.scrape(
                    url=forrester_blogs_url,
                    formats=['markdown', 'html'],
                    only_main_content=False  # We need the full page to extract links
                )
            except Exception as e:
                error_msg = f"Failed to scrape Forrester blogs listing page: {str(e)}"
                st.error(error_msg)
                return {
                    "error": error_msg,
                    "success": False,
                    "sources_count": 0,
                    "sources": [],
                    "scraped_content": []
                }
        
        # Extract content from listing page
        listing_content = ""
        if hasattr(listing_result, 'markdown'):
            listing_content = listing_result.markdown
        elif hasattr(listing_result, 'html'):
            listing_content = listing_result.html
        elif isinstance(listing_result, dict):
            listing_content = listing_result.get('markdown', listing_result.get('html', listing_result.get('content', '')))
        else:
            listing_content = str(listing_result)
        
        # Step 2: Extract blog post URLs from the listing page
        with st.spinner("Extracting blog post URLs..."):
            # Pattern to match Forrester blog URLs
            # Look for URLs like: https://www.forrester.com/blogs/... or /blogs/...
            url_pattern = r'(?:https?://)?(?:www\.)?forrester\.com/blogs/[^\s\)"\']+'
            
            # Find all matching URLs
            found_urls = re.findall(url_pattern, listing_content, re.IGNORECASE)
            
            # Normalize URLs (add https:// if missing)
            normalized_urls = []
            seen_urls = set()
            
            for url in found_urls:
                # Remove trailing punctuation that might have been captured
                url = url.rstrip('.,;:!?)')
                
                # Normalize URL
                if url.startswith('/blogs/'):
                    url = f"https://www.forrester.com{url}"
                elif not url.startswith('http'):
                    url = f"https://{url}"
                
                # Remove query parameters and fragments to get clean blog post URLs
                # Keep only URLs that look like blog posts (not category pages)
                if url not in seen_urls and '/blogs/' in url.lower():
                    # Filter out category/tag pages and keep only blog post pages
                    if not any(excluded in url.lower() for excluded in ['/category/', '/tag/', '/author/', '/page/', '/?']):
                        normalized_urls.append(url)
                        seen_urls.add(url)
            
            # Limit to reasonable number (e.g., 50 most recent)
            urls = list(dict.fromkeys(normalized_urls))[:50]  # Remove duplicates and limit
        
        # Error handling: Check if we found any Forrester blog URLs
        if len(urls) == 0:
            error_msg = f"No Forrester Research blog post URLs found on the listing page. The page structure may have changed."
            st.error(error_msg)
            return {
                "error": error_msg,
                "success": False,
                "sources_count": 0,
                "sources": [],
                "scraped_content": []
            }
        
        # Step 3: Scrape content from all found blog post URLs
        scraped_content = []
        # Limit the number of blogs to scrape to avoid timeout (use max_urls as a guide, but scrape more for AI to filter)
        blogs_to_scrape = min(len(urls), max_urls * 3)  # Scrape more than needed, let AI filter
        
        with st.spinner(f"Scraping content from {blogs_to_scrape} Forrester blog posts..."):
            for idx, url in enumerate(urls[:blogs_to_scrape], 1):
                try:
                    # Show progress
                    if idx % 5 == 0:
                        st.info(f"Scraped {idx}/{blogs_to_scrape} blog posts...")
                    
                    scrape_result = firecrawl_app.scrape(
                        url=url,
                        formats=['markdown'],
                        only_main_content=True
                    )
                    
                    # Handle different response formats
                    if hasattr(scrape_result, 'markdown'):
                        content_text = scrape_result.markdown
                        title = getattr(scrape_result, 'title', '')
                    elif isinstance(scrape_result, dict):
                        if 'markdown' in scrape_result:
                            content_text = scrape_result['markdown']
                        elif 'content' in scrape_result:
                            content_text = scrape_result['content']
                        else:
                            content_text = str(scrape_result)
                        title = scrape_result.get('title', '')
                    else:
                        content_text = str(scrape_result)
                        title = ''
                    
                    # Only add if we got meaningful content
                    if content_text and len(content_text.strip()) > 100:  # At least 100 chars of content
                        scraped_content.append({
                            'url': url,
                            'content': content_text,
                            'title': title or url.split('/')[-1].replace('-', ' ').title(),
                            'description': ''
                        })
                        sources.append({
                            'url': url,
                            'title': title or url.split('/')[-1].replace('-', ' ').title(),
                            'description': ''
                        })
                except Exception as scrape_error:
                    st.warning(f"Could not scrape {url}: {str(scrape_error)}")
                    continue
        
        # Error handling: Check if we successfully scraped any blog posts
        if len(scraped_content) == 0:
            error_msg = f"Successfully found {len(urls)} Forrester blog URLs but could not scrape any content. Please check your Firecrawl API key and try again."
            st.error(error_msg)
            return {
                "error": error_msg,
                "success": False,
                "sources_count": 0,
                "sources": [],
                "scraped_content": []
            }
        
        # Step 4: Compile research results - return all content for AI agent to filter by relevance
        all_content = "\n\n---\n\n".join([
            f"## Source: {item.get('title', item['url'])}\n\nURL: {item['url']}\n\n{item.get('content', '')}"
            for item in scraped_content
        ])
        
        # Create a summary structure - note that AI agent will filter by relevance to the query
        final_analysis = f"""
# Research Summary for: {query}

## Overview
This research gathered information from {len(scraped_content)} Forrester Research blog posts. All sources are exclusively from Forrester Research blogs at forrester.com/blogs/. The AI agent will analyze and filter this content to identify the most relevant posts for your query: "{query}".

## Sources Available
Found {len(scraped_content)} Forrester Research blog posts:
{chr(10).join([f"- [{s.get('title', s['url'])}]({s['url']})" for s in sources[:20]])}
{f'... and {len(sources) - 20} more' if len(sources) > 20 else ''}

## Research Content
{all_content}

## Note
All content above is from Forrester Research blogs. Please analyze and identify the most relevant posts for the query: "{query}"
"""
        
        return {
            "success": True,
            "final_analysis": final_analysis,
            "sources_count": len(sources),
            "sources": sources,
            "scraped_content": scraped_content
        }
    except Exception as e:
        st.error(f"Deep research error: {str(e)}")
        import traceback
        st.error(f"Traceback: {traceback.format_exc()}")
        return {"error": str(e), "success": False}

# Keep the original agents
research_agent = Agent(
    name="research_agent",
    instructions="""You are a research assistant that performs deep research exclusively using Forrester Research blogs.

    When given a research topic or question:
    1. Use the deep_research tool to gather comprehensive information from Forrester Research blogs
       - All research is sourced exclusively from Forrester Research blogs at forrester.com/blogs/
       - Always use these parameters:
         * max_depth: 3 (for moderate depth)
         * time_limit: 180 (3 minutes)
         * max_urls: 10 (sufficient sources)
    2. The tool will search Forrester Research blogs, analyze multiple blog posts, and provide a synthesis
    3. Review the research results from Forrester's expert analysts and organize them into a well-structured report
    4. Include proper citations for all Forrester blog sources
    5. Highlight key findings and insights from Forrester's research
    6. Note that all sources are from Forrester Research, a leading research and advisory firm
    """,
    tools=[deep_research]
)

elaboration_agent = Agent(
    name="elaboration_agent",
    instructions="""You are an expert content enhancer specializing in research elaboration.

    When given a research report:
    1. Analyze the structure and content of the report
    2. Enhance the report by:
       - Adding more detailed explanations of complex concepts
       - Including relevant examples, case studies, and real-world applications
       - Expanding on key points with additional context and nuance
       - Adding visual elements descriptions (charts, diagrams, infographics)
       - Incorporating latest trends and future predictions
       - Suggesting practical implications for different stakeholders
    3. Maintain academic rigor and factual accuracy
    4. Preserve the original structure while making it more comprehensive
    5. Ensure all additions are relevant and valuable to the topic
    """
)

async def run_research_process(topic: str):
    """Run the complete research process."""
    # Step 1: Initial Research
    with st.spinner("Conducting initial research..."):
        research_result = await Runner.run(research_agent, topic)
        initial_report = research_result.final_output
    
    # Display initial report in an expander
    with st.expander("View Initial Research Report"):
        st.markdown(initial_report)
    
    # Step 2: Enhance the report
    with st.spinner("Enhancing the report with additional information..."):
        elaboration_input = f"""
        RESEARCH TOPIC: {topic}
        
        INITIAL RESEARCH REPORT:
        {initial_report}
        
        Please enhance this research report with additional information, examples, case studies, 
        and deeper insights while maintaining its academic rigor and factual accuracy.
        """
        
        elaboration_result = await Runner.run(elaboration_agent, elaboration_input)
        enhanced_report = elaboration_result.final_output
    
    return enhanced_report

# Main research process
if st.button("Start Research", disabled=not (openai_api_key and firecrawl_api_key and research_topic)):
    if not openai_api_key or not firecrawl_api_key:
        st.warning("Please enter both API keys in the sidebar.")
    elif not research_topic:
        st.warning("Please enter a research topic.")
    else:
        try:
            # Create placeholder for the final report
            report_placeholder = st.empty()
            
            # Run the research process
            enhanced_report = asyncio.run(run_research_process(research_topic))
            
            # Display the enhanced report
            report_placeholder.markdown("## Enhanced Research Report")
            report_placeholder.markdown(enhanced_report)
            
            # Add download button
            st.download_button(
                "Download Report",
                enhanced_report,
                file_name=f"{research_topic.replace(' ', '_')}_report.md",
                mime="text/markdown"
            )
            
        except Exception as e:
            st.error(f"An error occurred: {str(e)}")

# Footer
st.markdown("---")
st.markdown("Powered by OpenAI Agents SDK and Firecrawl")

