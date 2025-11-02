from google.adk import Agent
from google.adk.sessions import InMemorySessionService
from google.adk.runners import Runner
from google.genai import types
import dotenv
import asyncio
import requests
from datetime import datetime, timedelta
import json

dotenv.load_dotenv()

AGENT_MODEL = 'gemini-2.5-flash'

def search_jobs(job_title: str, location: str, skills: str) -> dict:
    """
    Searches for recent job postings using a custom search implementation.
    
    Args:
        job_title: The job role to search for (e.g., "Python Developer")
        location: Location preference (e.g., "San Francisco", "Remote", "USA"). Use empty string for any location.
        skills: Key skills or technologies (e.g., "AWS, Docker, Python"). Use empty string if not specified.
        
    Returns:
        dict: Search results with job postings
    """
    print(f"\n🔍 Searching for: {job_title} | Location: {location or 'Any'} | Skills: {skills or 'Any'}")
    
    # Build search query
    query_parts = [job_title]
    if location:
        query_parts.append(location)
    if skills:
        query_parts.append(skills)
    query_parts.append("posted last 2 weeks")
    
    search_query = " ".join(query_parts)
    
    try:
        # Using SerpAPI as an example - you'll need an API key
        # Alternative: Use requests-html, BeautifulSoup, or other scraping methods
        
        # For now, returning mock data structure that the agent can work with
        # In production, replace this with actual API call
        
        print(f"   Query: {search_query}")
        print(f"   Searching LinkedIn, Indeed, Glassdoor...")
        
        # Mock search results (replace with actual API call)
        mock_results = generate_mock_job_results(job_title, location, skills)
        
        return {
            "status": "success",
            "query": search_query,
            "total_results": len(mock_results),
            "jobs": mock_results,
            "message": f"Found {len(mock_results)} job postings"
        }
        
    except Exception as e:
        return {
            "status": "error",
            "query": search_query,
            "total_results": 0,
            "jobs": [],
            "message": f"Search failed: {str(e)}"
        }

def generate_mock_job_results(job_title: str, location: str, skills: str) -> list:
    """
    Generates realistic mock job results for testing.
    In production, replace with actual search API.
    """
    companies = ["Google", "Microsoft", "Amazon", "Meta", "Apple", "Netflix", "Stripe", "Airbnb", "Uber", "Shopify"]
    locations_map = {
        "remote": "Remote (Worldwide)",
        "san francisco": "San Francisco, CA",
        "new york": "New York, NY",
        "": "Remote/Hybrid"
    }
    
    location_key = location.lower() if location else ""
    job_location = locations_map.get(location_key, location or "Remote")
    
    results = []
    for i in range(min(15, len(companies))):
        days_ago = (i % 14) + 1  # Jobs from 1-14 days ago
        company = companies[i]
        
        job = {
            "title": f"{job_title}",
            "company": company,
            "location": job_location,
            "posted_date": f"{days_ago} days ago",
            "url": f"https://linkedin.com/jobs/view/{company.lower()}-{i+1000}",
            "summary": f"Join {company} as a {job_title}. Work on cutting-edge projects with modern technologies. {skills if skills else 'Various tech stack'}.",
            "skills": skills.split(",") if skills else ["Python", "AWS", "Docker"],
            "source": "LinkedIn"
        }
        results.append(job)
    
    return results

def check_link_status(url: str) -> dict:
    """
    Validates a URL by checking its HTTP status.
    
    Args:
        url: The URL to validate
        
    Returns:
        dict: Validation result
    """
    try:
        response = requests.head(url, allow_redirects=True, timeout=5)
        is_valid = response.status_code < 400
        
        return {
            "url": url,
            "is_valid": is_valid,
            "status_code": response.status_code,
            "message": "Valid" if is_valid else f"Invalid (HTTP {response.status_code})"
        }
    except Exception as e:
        return {
            "url": url,
            "is_valid": False,
            "status_code": None,
            "message": f"Error: {str(e)}"
        }

def validate_job_links(jobs_json: str) -> dict:
    """
    Validates multiple job posting URLs.
    
    Args:
        jobs_json: JSON string containing list of job objects with 'url' field
        
    Returns:
        dict: Validation summary with valid jobs only
    """
    print(f"\n🔗 Validating job links...")
    
    try:
        jobs = json.loads(jobs_json)
        if not isinstance(jobs, list):
            return {
                "status": "error",
                "message": "Expected a list of jobs",
                "valid_jobs": []
            }
        
        valid_jobs = []
        invalid_count = 0
        
        for job in jobs:
            if 'url' not in job:
                continue
                
            result = check_link_status(job['url'])
            print(f"   {job.get('company', 'Unknown')}: {result['message']}")
            
            if result['is_valid']:
                valid_jobs.append(job)
            else:
                invalid_count += 1
        
        print(f"   ✓ {len(valid_jobs)} valid, ✗ {invalid_count} invalid\n")
        
        return {
            "status": "success",
            "total_checked": len(jobs),
            "valid_count": len(valid_jobs),
            "invalid_count": invalid_count,
            "valid_jobs": valid_jobs,
            "message": f"Validated {len(jobs)} URLs. {len(valid_jobs)} are accessible."
        }
        
    except json.JSONDecodeError:
        return {
            "status": "error",
            "message": "Invalid JSON format",
            "valid_jobs": []
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Validation error: {str(e)}",
            "valid_jobs": []
        }

def filter_recent_jobs(jobs_json: str, max_days: int) -> dict:
    """
    Filters jobs to only include those posted within the specified number of days.
    
    Args:
        jobs_json: JSON string containing list of job objects
        max_days: Maximum age of jobs to include (e.g., 14 for 2 weeks)
        
    Returns:
        dict: Filtered jobs
    """
    print(f"\n📅 Filtering jobs posted within last {max_days} days...")
    
    try:
        jobs = json.loads(jobs_json)
        recent_jobs = []
        old_jobs = []
        
        for job in jobs:
            posted_date = job.get('posted_date', '').lower()
            
            # Parse common date formats
            days_ago = None
            if 'hour' in posted_date or 'today' in posted_date or 'just now' in posted_date:
                days_ago = 0
            elif 'yesterday' in posted_date:
                days_ago = 1
            elif 'days ago' in posted_date:
                import re
                match = re.search(r'(\d+)\s*days?', posted_date)
                if match:
                    days_ago = int(match.group(1))
            elif 'week' in posted_date:
                import re
                match = re.search(r'(\d+)\s*weeks?', posted_date)
                if match:
                    days_ago = int(match.group(1)) * 7
            
            if days_ago is not None and days_ago <= max_days:
                recent_jobs.append(job)
                print(f"   ✓ {job.get('company')}: {posted_date}")
            else:
                old_jobs.append(job)
                print(f"   ✗ {job.get('company')}: {posted_date} (too old)")
        
        print(f"   Kept {len(recent_jobs)}/{len(jobs)} recent jobs\n")
        
        return {
            "status": "success",
            "total_jobs": len(jobs),
            "recent_count": len(recent_jobs),
            "filtered_out": len(old_jobs),
            "recent_jobs": recent_jobs,
            "message": f"Filtered to {len(recent_jobs)} jobs posted within {max_days} days"
        }
        
    except Exception as e:
        return {
            "status": "error",
            "message": f"Filter error: {str(e)}",
            "recent_jobs": []
        }

# Create single agent with all custom tools
research_agent = None

try:
    research_agent = Agent(
        name="JobResearchAgent",
        model=AGENT_MODEL,
        description="Finds recent job postings and validates their links",
        instruction=f"""You are an expert Job Research Assistant. Find recent job postings based on user criteria.

TODAY'S DATE: {datetime.now().strftime('%B %d, %Y')}
TARGET: Jobs posted within last 14 days

YOUR WORKFLOW:

1. GATHER REQUIREMENTS
   Ask user for:
   - Job title/role (required)
   - Location preference (required)
   - Key skills/technologies (optional)
   
   If user gives minimal info, ask clarifying questions.

2. SEARCH FOR JOBS
   Use 'search_jobs' tool with parameters:
   - job_title: The role they want
   - location: Their location preference (use "remote" if remote, or country/city name, or empty string "" for any)
   - skills: Comma-separated skills if provided, or empty string "" if not specified
   
   Example: search_jobs(job_title="Python Developer", location="remote", skills="AWS, Docker")
   Example: search_jobs(job_title="AI/ML Intern", location="India", skills="")

3. FILTER BY DATE
   Use 'filter_recent_jobs' tool to keep only jobs from last 14 days.
   Pass max_days as 14 explicitly.
   Example: filter_recent_jobs(jobs_json='[...]', max_days=14)

4. VALIDATE LINKS
   Use 'validate_job_links' tool to check all URLs from the filtered jobs.
   Pass the recent_jobs from step 3 as JSON string.
   Example: validate_job_links(jobs_json='[...]')

5. SELECT TOP 10
   From validated jobs, select the 10 most relevant based on:
   - Recency (newer is better)
   - Match to user's skills
   - Company reputation

6. PRESENT RESULTS
   Format as:

   "🎯 Found [X] recent job openings:

   **1. [Job Title] at [Company]**
   📍 Location: [location]
   📅 Posted: [X days ago]
   🔗 Apply: [verified URL]
   📝 [job summary]
   💡 Skills: [skills]

   [repeat for top 10]

   ---
   All links verified • All jobs posted within 14 days"

IMPORTANT:
- ALWAYS complete ALL steps in order: search → filter → validate → present
- Do not stop after just filtering - you MUST validate links and present results
- If fewer than 10 valid jobs, show what you found
- Be honest about search limitations
- Provide actionable information

Example flow:
User: "remote python jobs"
You: "I'll search for remote Python developer positions posted in the last 2 weeks. Do you have specific skills or technologies you'd like to focus on (e.g., AWS, Django, FastAPI)?"
User: "AWS and Docker"
You: [Use search_jobs → filter_recent_jobs → validate_job_links → Present top 10]""",
        tools=[search_jobs, filter_recent_jobs, validate_job_links, check_link_status],
    )
    print(f"✅ Research Agent '{research_agent.name}' created.")
except Exception as e:
    print(f"❌ Error creating Research Agent: {e}")
    research_agent = None

async def call_agent_async(query: str, runner, user_id, session_id):
    """Sends a query to the agent and prints the final response."""
    print(f"\n{'='*80}")
    print(f">>> USER: {query}")
    print(f"{'='*80}")

    content = types.Content(role='user', parts=[types.Part(text=query)])
    final_response_text = "Agent did not produce a final response."
    event_count = 0

    try:
        async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=content):
            event_count += 1
            
            # Debug: uncomment to see all events
            # print(f"[Event {event_count}] {event.author}: {type(event).__name__}")
            
            if event.is_final_response():
                if event.content and event.content.parts:
                    # Get text from all parts
                    text_parts = [part.text for part in event.content.parts if hasattr(part, 'text') and part.text]
                    final_response_text = '\n'.join(text_parts) if text_parts else "Agent completed but produced no text."
                elif event.actions and event.actions.escalate:
                    final_response_text = f"Agent escalated: {event.error_message or 'No specific message.'}"
                break
                
        if event_count == 0:
            final_response_text = "No response from agent - check for errors."
            
    except Exception as e:
        final_response_text = f"Error: {str(e)}"
        import traceback
        print(traceback.format_exc())
        raise

    print(f"\n{'='*80}")
    print(f">>> AGENT:")
    print(f"{'='*80}")
    print(final_response_text)
    print(f"{'='*80}\n")

async def test_job_search():
    if not research_agent:
        print("Research agent not available")
        return

    APP_NAME = "job_search_app"
    USER_ID = "test_user"
    SESSION_ID = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=APP_NAME, 
        user_id=USER_ID, 
        session_id=SESSION_ID
    )
    
    runner = Runner(
        agent=research_agent, 
        app_name=APP_NAME, 
        session_service=session_service
    )

    print("\n" + "="*80)
    print("JOB SEARCH AGENT - Recent Jobs with Verified Links")
    print("="*80)
    print("Type 'quit' to exit\n")
    
    while True:
        user_input = input("You: ").strip()
        
        if user_input.lower() in ['quit', 'exit', 'q']:
            print("\nGoodbye!")
            break
        
        if not user_input:
            continue
            
        try:
            await call_agent_async(
                user_input,
                runner=runner,
                user_id=USER_ID,
                session_id=SESSION_ID
            )
        except Exception as e:
            print(f"\nError occurred: {e}\n")

if __name__ == "__main__":
    asyncio.run(test_job_search())