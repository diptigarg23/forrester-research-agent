# Forrester Research Deep Research Agent (Based on Blogs Only)

A Streamlit-based deep research agent that uses OpenAI Agents SDK and Firecrawl to perform research exclusively from Forrester Research blogs.

## Features

- 🔍 **Forrester Blog Research**: Scrapes Forrester Research blogs (forrester.com/blogs/) to gather comprehensive information
- 🤖 **AI-Powered Analysis**: Leverages OpenAI Agents SDK for intelligent research and report generation
- 📊 **Enhanced Reports**: Two-stage process that first conducts research, then enhances the report with additional insights
- 💾 **Export Reports**: Download research reports as Markdown files

## Prerequisites

- Python 3.8 or higher
- OpenAI API key
- Firecrawl API key

## Installation

1. Install the required dependencies:

```bash
pip install -r requirements.txt
```

## Usage

1. Run the Streamlit app:

```bash
streamlit run deep_research_openai.py
```

2. Enter your API keys in the sidebar:
   - OpenAI API Key
   - Firecrawl API Key

3. Enter your research topic in the main input field

4. Click "Start Research" to begin the research process

5. The app will:
   - Scrape the Forrester Research blogs listing page
   - Extract blog post URLs
   - Scrape content from relevant blog posts
   - Display the initial research report
   - Enhance the report with additional insights
   - Provide a downloadable Markdown report

## How It Works

The application uses two agents:

1. **Research Agent**: 
   - Scrapes the Forrester Research blogs listing page (https://www.forrester.com/blogs/)
   - Extracts all blog post URLs from the listing
   - Scrapes content from up to 30 blog posts
   - Returns all content to the AI agent, which filters by relevance to your query
   
2. **Elaboration Agent**: Enhances the research report with additional information, examples, and insights

**Note**: All research is sourced exclusively from Forrester Research blogs. The AI agent analyzes the scraped content and identifies the most relevant blog posts for your query.

## API Keys

You'll need to obtain API keys from:
- **OpenAI**: https://platform.openai.com/api-keys
- **Firecrawl**: https://firecrawl.dev/

## License

This project is based on the code from [awesome-llm-apps](https://github.com/Shubhamsaboo/awesome-llm-apps).
